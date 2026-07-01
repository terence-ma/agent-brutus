"""
agentbrutus.cli
brutus — command-line interface for Agent Brutus.

Commands:
  validate    Validate a proposal file or inline text
  serve       Start the FastAPI validation server
  skill       Print the Brutus skill prompt for use in agent harnesses
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def cmd_validate(args: argparse.Namespace) -> None:
    from agentbrutus.core.pipeline import validate

    # Get proposal text
    if args.proposal:
        path = Path(args.proposal)
        if not path.exists():
            print(f"Error: proposal file not found: {args.proposal}", file=sys.stderr)
            sys.exit(1)
        proposal_text = path.read_text(encoding="utf-8")
    elif args.text:
        proposal_text = args.text
    else:
        print("Error: provide --proposal <file> or --text <string>", file=sys.stderr)
        sys.exit(1)

    api_key = args.api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print(
            "Error: no API key. Set ANTHROPIC_API_KEY or pass --api-key",
            file=sys.stderr,
        )
        sys.exit(1)

    print("🔪 Brutus is reading your proposal...\n", file=sys.stderr)

    verdict = validate(
        proposal=proposal_text,
        context=args.context or "",
        domain=args.domain or "agentic-workflow",
        strict=args.strict,
        api_key=api_key,
    )

    # Output
    if args.format == "json":
        print(json.dumps(verdict.to_dict(), indent=2))
    elif args.format == "markdown":
        print(verdict.to_markdown())
    else:
        # Default: human-readable summary
        icon = {"PASS": "✅", "CONDITIONAL": "⚠️", "FAIL": "❌"}[verdict.verdict.value]
        print(f"\n{icon}  VERDICT: {verdict.verdict.value}")
        print(f"   Score:   {verdict.score:.2f} / 1.00")
        print(f"   Summary: {verdict.summary}\n")

        if verdict.fatal_failures:
            print("FATAL FAILURES:")
            for f in verdict.fatal_failures:
                print(f"  ❌ {f}")
            print()

        if verdict.cascade_risks:
            print("CASCADE RISKS:")
            for r in verdict.cascade_risks:
                print(f"  ⚠️  {r}")
            print()

        if verdict.required_revisions:
            print("REQUIRED REVISIONS:")
            for i, r in enumerate(verdict.required_revisions, 1):
                print(f"  {i}. {r}")
            print()

        if verdict.integrity_violations:
            print("INTEGRITY VIOLATIONS:")
            for v in verdict.integrity_violations:
                print(f"  • {v}")
            print()

    # Write verdict file if requested
    if args.output:
        out_path = Path(args.output)
        if args.format == "json":
            out_path.write_text(json.dumps(verdict.to_dict(), indent=2))
        else:
            out_path.write_text(verdict.to_markdown())
        print(f"\nVerdict written to: {out_path}", file=sys.stderr)

    # Exit code: 0 = passed, 1 = failed
    sys.exit(0 if verdict.passed else 1)


def cmd_serve(args: argparse.Namespace) -> None:
    try:
        import uvicorn
        from agentbrutus.api.server import app
    except ImportError:
        print("uvicorn not installed. Run: pip install agentbrutus[api]")
        sys.exit(1)

    print(f"🔪 Brutus serving on http://0.0.0.0:{args.port}")
    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="warning")


def cmd_skill(args: argparse.Namespace) -> None:
    skill_path = Path(__file__).parent.parent / "skill" / "BRUTUS-SKILL.md"
    if skill_path.exists():
        print(skill_path.read_text())
    else:
        print(_SKILL_INLINE)


_SKILL_INLINE = """# BRUTUS SKILL — Agent Pre-flight Validation

## Mandatory Pre-flight Rule

Before implementing ANY solution, workflow, plan, or test design:

1. Write your proposed approach in a file called `brutus-proposal.md`
2. Submit it to Brutus validation:
   - Via CLI: `brutus validate --proposal brutus-proposal.md --output brutus-verdict.md`
   - Via API: POST to http://localhost:8900/validate
   - Via inline reasoning: apply the five-stage pipeline below manually
3. Produce `brutus-verdict.md` in the task workspace
4. Implementation proceeds ONLY if verdict is PASS or CONDITIONAL
5. CONDITIONAL: address all required revisions before implementation
6. FAIL: redesign the proposal and resubmit

The independent supervisor verifies brutus-verdict.md exists and contains
a passing verdict before accepting task closure.

## The Five-Stage Pipeline (manual application)

### Stage 1 — Decompose
Break the proposal into atomic steps. Each step must be able to independently fail.

### Stage 2 — Adversarial Stress Test (per step)
For each step, enumerate:
- ASSUMPTION failures: what does this step assume that might not be true?
- DEPENDENCY failures: what does this step depend on that could be absent or stale?
- SILENT failures: how could this step appear to succeed while actually failing?
- CASCADE triggers: if this step fails, what else breaks downstream?

### Stage 3 — Cascade Analysis
Trace: if step N fails, what silently breaks in steps N+1 through end?
Special attention to: shared state, inherited outputs, non-independent verification.

### Stage 4 — Score each step
- ROBUST: failure is detectable, recoverable, contained
- FRAGILE: failure may be silent or cascade without detection
- FATAL: failure is silent, cascades, produces wrong output with no error

### Stage 5 — Verdict
- PASS: all steps ROBUST or FRAGILE with mitigations. Proceed.
- CONDITIONAL: proceed after specified revisions.
- FAIL: one or more FATAL steps. Redesign required.

## Integrity Class Checklist
Check each step against these known failure patterns:
- Class 1: Surface fix not underlying?
- Class 2: Steps too coarse to identify failure points?
- Class 5: Plan describes intent without mechanism?
- Class 9: No verification that prior step actually completed?
- Class 13: Tests share state / pass conditions not independent?
- Class 14: Fallback exists in design but not in execution?
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="brutus",
        description="Agent Brutus — pre-flight adversarial validation for agent plans",
    )
    sub = parser.add_subparsers(dest="command")

    # validate
    p = sub.add_parser("validate", help="Validate a proposal")
    p.add_argument("--proposal", help="Path to proposal file")
    p.add_argument("--text", help="Inline proposal text")
    p.add_argument("--context", help="Additional context about the system")
    p.add_argument("--domain", default="agentic-workflow", help="Domain hint")
    p.add_argument("--strict", action="store_true",
                   help="CONDITIONAL counts as FAIL")
    p.add_argument("--format", choices=["human", "json", "markdown"],
                   default="human", help="Output format")
    p.add_argument("--output", help="Write verdict to file")
    p.add_argument("--api-key", dest="api_key", help="Anthropic API key")

    # serve
    p = sub.add_parser("serve", help="Start the API server")
    p.add_argument("--port", type=int, default=8900)

    # skill
    sub.add_parser("skill", help="Print the Brutus skill prompt")

    args = parser.parse_args()

    dispatch = {
        "validate": cmd_validate,
        "serve": cmd_serve,
        "skill": cmd_skill,
    }

    if args.command not in dispatch:
        parser.print_help()
        sys.exit(1)

    dispatch[args.command](args)


if __name__ == "__main__":
    main()
