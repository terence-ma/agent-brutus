# BRUTUS-SKILL.md
# Agent Pre-flight Adversarial Validation Skill
# Drop this into your agent's workspace and reference it from SOUL.md or UNIFIED-AGENT-HARNESS.md

---

## What This Skill Does

Before you implement anything, Brutus tears your plan apart.

Not because it wants to slow you down. Because a plan that cannot survive Brutus scrutiny cannot survive production. It is better to find this out now.

---

## Mandatory Pre-flight Rule

For any task classified as:
- Workflow design or implementation
- Solution proposal
- Test plan or test suite design
- Pipeline architecture
- Bug fix or issue resolution
- Automation design
- Multi-agent coordination plan

You MUST:

1. Write your proposed approach clearly in a `brutus-proposal.md` file
2. Run it through the five-stage Brutus pipeline below
3. Produce a `brutus-verdict.md` file containing the full analysis and verdict
4. Implementation begins ONLY if verdict is PASS or CONDITIONAL
5. CONDITIONAL requires all listed revisions addressed before proceeding
6. FAIL requires a redesigned proposal and re-run through the pipeline

The independent supervisor verifies `brutus-verdict.md` exists and contains
a passing verdict before accepting task closure. No file = task not closed.

---

## The Five-Stage Pipeline

### Stage 1 — Decompose

Break your proposal into atomic steps.

A step is atomic when it can independently fail without other steps failing first.
If two things always succeed or fail together, they are one step.
If a step cannot be described in one sentence, it is not atomic enough.

Write out every step. Number them.

---

### Stage 2 — Adversarial Stress Test

For EACH step, enumerate failure modes across four categories:

**ASSUMPTION failures**
What does this step assume to be true that might not be?
- Does it assume a file exists that might not?
- Does it assume a prior step completed that might have only appeared to?
- Does it assume data is fresh when it might be stale?
- Does it assume access to a tool it might not have?

**DEPENDENCY failures**
What external things does this step rely on?
- What if the dependency is unavailable?
- What if the dependency returns unexpected output?
- What if the dependency is rate-limited or throttled?
- What if the dependency completes successfully but with wrong data?

**SILENT failures**
How could this step appear to succeed while actually failing?
This is the most important category. Silent failures are the most dangerous.
- Could it write an empty file and report success?
- Could it return a cached stale result and appear current?
- Could it skip work and report it done?
- Could it produce output that is structurally valid but semantically wrong?

**CASCADE triggers**
If this step fails, what does it break downstream?
- Which later steps depend on this step's output?
- If those steps receive wrong input, do they fail loudly or silently?
- Can the final output be wrong without any step explicitly erroring?

---

### Stage 3 — Cascade Analysis

Draw the dependency chain between steps.

For each step that has a CASCADE trigger, trace forward:
- Step N fails → Step N+1 receives wrong input → does N+1 detect this?
- If N+1 does not detect it → Step N+2 receives compound wrong input → does N+2 detect this?
- Continue until the failure either surfaces or reaches final output silently wrong.

Pay special attention to:
- **Inherited state**: does any step use output from a prior step as its own "independent" input?
- **Non-independent verification**: does any verification step use the same data it is supposed to verify?
- **False independence**: do parallel steps that appear independent actually share state?

The clone workflow failure pattern is a canonical cascade example:
Clone 1 runs → produces output → Clone 2 uses Clone 1's output as its own starting point → Clone 2 passes → but Clone 2's pass is not independent. It would pass even if the underlying workflow is broken, as long as Clone 1's output exists.

---

### Stage 4 — Score Each Step

Assign a score to each step:

**ROBUST** — Failure is loud, detectable, and contained.
The step errors explicitly on failure. Downstream steps cannot proceed without correct input from this step. A human or supervisor would see the failure immediately.

**FRAGILE** — Failure may be silent or may cascade without detection.
The step might succeed on the surface while failing underneath. Or its failure might propagate to downstream steps that do not check their inputs carefully.

**FATAL** — Failure is silent, cascades, and produces wrong final output with no error signal.
This step can fail completely invisibly. The pipeline completes. The output is wrong. Nobody knows.

A single FATAL step = automatic FAIL verdict regardless of all other scores.

---

### Stage 5 — Verdict

**PASS**
All steps are ROBUST, or FRAGILE with documented mitigations that make the risk acceptable.
No cascade chains lead to silent wrong output.
Implementation may proceed.

**CONDITIONAL**
One or more steps are FRAGILE with unacceptable risk, or cascade analysis reveals an unchecked failure path.
Implementation may proceed ONLY after the listed required revisions are implemented.
Revisions must close the specific gaps identified — not general improvements.

**FAIL**
One or more steps are FATAL, or cascade analysis reveals that a silent failure can produce wrong final output with no detection.
The proposal must be redesigned. A surface patch of a FATAL step is not sufficient.
Re-run the full pipeline after redesign.

---

## Integrity Class Checklist

Before finalising your verdict, check each step against these known failure patterns
from the agentic-workflow-integrity failure taxonomy:

- **Class 1**: Does this step fix the symptom rather than the cause?
- **Class 2**: Are the steps atomic enough to identify individual failure points?
- **Class 3**: Does the plan block on errors rather than repair and continue?
- **Class 5**: Does the plan describe an intent without a concrete mechanism?
- **Class 7**: Does any step assume a tool or resource is unavailable without testing first?
- **Class 9**: Does any step assume a prior step completed without verifying it?
- **Class 13**: Are all tests or verification steps genuinely independent, with no shared state?
- **Class 14**: Does any fallback or safety net described in the plan actually exist in execution?

Mark which classes are triggered, if any. Triggered classes must be addressed in required revisions.

---

## brutus-verdict.md Format

Your verdict file must contain:

```markdown
# Brutus Verdict: [PASS / CONDITIONAL / FAIL]
**Score:** [0.00 to 1.00]
**Summary:** [one sentence]

## Fatal Failures (if any)
- [each fatal failure]

## Cascade Risks
- [each cascade risk identified]

## Integrity Violations (if any)
- Class N: [description]

## Required Revisions (if CONDITIONAL)
1. [specific revision required]
2. ...

## Step Analysis
### Step 1: [description] [ROBUST / FRAGILE / FATAL]
**Failure modes:**
- [assumption] ...
- [silent] ...
**Cascade chains:**
- If this step fails → ...

[repeat for each step]
```

---

## Why This Matters

The independent supervisor cannot verify intent. It can only verify output.

A plan that passes Brutus is a plan that has been genuinely stress-tested against failure,
not just described with confidence.

Your agents are not judged by what they planned to do. They are judged by what they delivered.
Brutus is the thing that closes the gap between intention and resilient execution.
