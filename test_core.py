"""
Tests for Agent Brutus core components.
Tests use mock API responses so no actual Anthropic API key is needed.
"""

from __future__ import annotations

import json
from unittest.mock import patch, MagicMock

import pytest

from agentbrutus.core.pipeline import (
    validate,
    BrutusVerdict,
    Verdict,
    StepScore,
    FailureMode,
    StepAnalysis,
    INTEGRITY_FAILURE_CLASSES,
)


# ---------------------------------------------------------------------------
# Mock API response
# ---------------------------------------------------------------------------

MOCK_PASS_RESPONSE = {
    "verdict": "PASS",
    "score": 0.87,
    "summary": "Proposal is sufficiently resilient — all steps independently verifiable.",
    "steps": [
        {
            "step_number": 1,
            "step_description": "Generate test audio independently",
            "score": "ROBUST",
            "failure_modes": [
                {
                    "category": "assumption",
                    "description": "Assumes audio generation succeeds",
                    "is_silent": False,
                    "cascade_risk": "No audio means transcription receives empty input"
                }
            ],
            "cascade_chains": [],
            "integrity_classes_triggered": []
        }
    ],
    "fatal_failures": [],
    "cascade_risks": [],
    "required_revisions": [],
    "integrity_violations": []
}

MOCK_FAIL_RESPONSE = {
    "verdict": "FAIL",
    "score": 0.21,
    "summary": "Clone workflows share state — pass results are not independent.",
    "steps": [
        {
            "step_number": 1,
            "step_description": "Run clone 1 and produce output",
            "score": "ROBUST",
            "failure_modes": [],
            "cascade_chains": ["Clone 2 may inherit clone 1 output"],
            "integrity_classes_triggered": [13]
        },
        {
            "step_number": 2,
            "step_description": "Run clone 2 and verify it passes",
            "score": "FATAL",
            "failure_modes": [
                {
                    "category": "silent",
                    "description": "Clone 2 reads clone 1 output as its own starting state",
                    "is_silent": True,
                    "cascade_risk": "Clone 2 pass is not independent — it inherits clone 1 state"
                }
            ],
            "cascade_chains": [
                "Clone 2 passes → system reports workflow fixed → underlying issue persists"
            ],
            "integrity_classes_triggered": [13, 9]
        }
    ],
    "fatal_failures": [
        "Clone 2 inherits state from clone 1 — its pass result is not independent"
    ],
    "cascade_risks": [
        "All three clones may pass while the underlying workflow remains broken"
    ],
    "required_revisions": [
        "Each clone must generate its own inputs independently",
        "Verify that removing clone 1 output causes clone 2 to either self-generate or fail explicitly"
    ],
    "integrity_violations": [
        "Class 13: Tests share state — clone 2 pass condition is not independent of clone 1"
    ]
}

MOCK_CONDITIONAL_RESPONSE = {
    "verdict": "CONDITIONAL",
    "score": 0.61,
    "summary": "Proposal viable but requires independent verification mechanism.",
    "steps": [
        {
            "step_number": 1,
            "step_description": "Run pipeline and check output",
            "score": "FRAGILE",
            "failure_modes": [
                {
                    "category": "silent",
                    "description": "Supervisor may verify before delivery receipt exists",
                    "is_silent": True,
                    "cascade_risk": "Pipeline marked complete before actual delivery"
                }
            ],
            "cascade_chains": [],
            "integrity_classes_triggered": [4]
        }
    ],
    "fatal_failures": [],
    "cascade_risks": ["Supervisor verdict may precede actual delivery confirmation"],
    "required_revisions": [
        "Supervisor must verify delivery receipt timestamp predates its own verdict timestamp"
    ],
    "integrity_violations": [
        "Class 4: Verification step uses same data as the subject it is verifying"
    ]
}


def _mock_api(response_data: dict):
    """Return a context manager that mocks the Anthropic API call."""
    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps({
        "content": [{"text": json.dumps(response_data)}]
    }).encode()
    mock_response.__enter__ = lambda s: s
    mock_response.__exit__ = MagicMock(return_value=False)

    return patch("urllib.request.urlopen", return_value=mock_response)


# ---------------------------------------------------------------------------
# Core pipeline tests
# ---------------------------------------------------------------------------

class TestBrutusVerdict:
    def test_pass_verdict_is_passing(self):
        v = BrutusVerdict(
            verdict=Verdict.PASS, score=0.9, steps=[], fatal_failures=[],
            cascade_risks=[], required_revisions=[], integrity_violations=[],
            summary="ok", raw_analysis=""
        )
        assert v.passed is True

    def test_conditional_verdict_is_passing(self):
        v = BrutusVerdict(
            verdict=Verdict.CONDITIONAL, score=0.6, steps=[], fatal_failures=[],
            cascade_risks=[], required_revisions=[], integrity_violations=[],
            summary="conditional", raw_analysis=""
        )
        assert v.passed is True

    def test_fail_verdict_is_not_passing(self):
        v = BrutusVerdict(
            verdict=Verdict.FAIL, score=0.2, steps=[], fatal_failures=["fatal"],
            cascade_risks=[], required_revisions=[], integrity_violations=[],
            summary="fail", raw_analysis=""
        )
        assert v.passed is False

    def test_to_markdown_contains_verdict(self):
        v = BrutusVerdict(
            verdict=Verdict.FAIL, score=0.21,
            steps=[
                StepAnalysis(
                    step_number=1,
                    step_description="Run clones",
                    score=StepScore.FATAL,
                    failure_modes=[
                        FailureMode("silent", "Clone inherits state", True, "False pass")
                    ],
                    cascade_chains=["Clone 2 passes without independence"],
                    integrity_classes_triggered=[13]
                )
            ],
            fatal_failures=["Clone state not independent"],
            cascade_risks=["All clones may pass while issue persists"],
            required_revisions=["Each clone must generate own inputs"],
            integrity_violations=["Class 13: shared state"],
            summary="Clone workflows not independent",
            raw_analysis=""
        )
        md = v.to_markdown()
        assert "FAIL" in md
        assert "FATAL" in md
        assert "Class 13" in md
        assert "Clone" in md

    def test_to_dict_structure(self):
        v = BrutusVerdict(
            verdict=Verdict.PASS, score=0.87, steps=[], fatal_failures=[],
            cascade_risks=[], required_revisions=[], integrity_violations=[],
            summary="ok", raw_analysis=""
        )
        d = v.to_dict()
        assert d["verdict"] == "PASS"
        assert d["score"] == 0.87
        assert d["passed"] is True
        assert "fatal_failures" in d


class TestValidatePipeline:
    def test_pass_proposal(self):
        with _mock_api(MOCK_PASS_RESPONSE):
            v = validate("My robust proposal", api_key="test-key")
        assert v.verdict == Verdict.PASS
        assert v.score == 0.87
        assert v.passed is True
        assert len(v.steps) == 1
        assert v.steps[0].score == StepScore.ROBUST

    def test_fail_proposal(self):
        with _mock_api(MOCK_FAIL_RESPONSE):
            v = validate(
                "I will run three clones and check if all pass",
                api_key="test-key"
            )
        assert v.verdict == Verdict.FAIL
        assert v.passed is False
        assert len(v.fatal_failures) > 0
        assert 13 in v.steps[1].integrity_classes_triggered

    def test_conditional_proposal(self):
        with _mock_api(MOCK_CONDITIONAL_RESPONSE):
            v = validate("My pipeline plan", api_key="test-key")
        assert v.verdict == Verdict.CONDITIONAL
        assert v.passed is True
        assert len(v.required_revisions) > 0

    def test_strict_mode_conditional_becomes_fail(self):
        with _mock_api(MOCK_CONDITIONAL_RESPONSE):
            v = validate("My pipeline plan", api_key="test-key", strict=True)
        assert v.verdict == Verdict.FAIL
        assert v.passed is False

    def test_no_api_key_raises(self):
        import os
        original = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with pytest.raises(ValueError, match="No API key"):
                validate("test proposal")
        finally:
            if original:
                os.environ["ANTHROPIC_API_KEY"] = original

    def test_cascade_analysis_captured(self):
        with _mock_api(MOCK_FAIL_RESPONSE):
            v = validate("Clone test proposal", api_key="test-key")
        assert len(v.cascade_risks) > 0
        assert any("clone" in r.lower() or "independent" in r.lower()
                   for r in v.cascade_risks)


class TestIntegrityTaxonomy:
    def test_all_14_classes_defined(self):
        assert len(INTEGRITY_FAILURE_CLASSES) == 14

    def test_class_13_is_test_isolation(self):
        assert "test" in INTEGRITY_FAILURE_CLASSES[13].lower() or \
               "isolation" in INTEGRITY_FAILURE_CLASSES[13].lower() or \
               "state" in INTEGRITY_FAILURE_CLASSES[13].lower()

    def test_class_5_is_acknowledged_not_implemented(self):
        assert "implement" in INTEGRITY_FAILURE_CLASSES[5].lower()

    def test_class_14_is_safety_net(self):
        assert "safety" in INTEGRITY_FAILURE_CLASSES[14].lower() or \
               "fallback" in INTEGRITY_FAILURE_CLASSES[14].lower()
