# Agent Brutus

<p align="center">
  <img src="assets/logo.png" width="280" alt="Agent Brutus — I will devour all"/>
</p>

```
    your agent said: "I have a plan."
    Brutus said: "Let me count the ways it will fail."
    your agent said: "..."
```

**Pre-flight adversarial validation for autonomous agents.**  
*Every plan has a weakness. Brutus finds it.*

---

## The Problem

Your agent has a plan. It sounds reasonable. It even sounds thorough. And then it fails — not because the code was wrong, but because the plan was never stress-tested against reality before implementation began.

The failure was predictable. It just wasn't predicted.

Brutus is the thing that predicts it.

---

## What Brutus Does

Brutus is not a debugger. It does not read code. It does not check syntax.

Brutus takes a **proposal** — a plan, a workflow design, a solution approach — and systematically tries to break it before a single line of implementation begins. It asks:

- What are the atomic steps in this plan?
- For each step: what are every way it can fail?
- If this step fails, what does it silently break downstream?
- Which failures are detectable? Which are invisible?
- Is this proposal resilient enough to proceed?

The output is a structured verdict: **PASS**, **CONDITIONAL**, or **FAIL**.

Nothing proceeds until Brutus says so.

---

## Why This Matters

Most agent failures are not implementation failures. They are design failures that were never challenged before implementation began.

A test suite that passes because test 2 relies on test 1's output — not independent. A supervisor that marks a pipeline complete before the delivery receipt exists — not independent. A clone workflow that inherits state from a prior clone instead of generating its own — not independent.

None of these required a debugger. They required someone to ask "what if this assumption is wrong?" before the work started.

Brutus asks that question. Exhaustively. For every step.

---

## Two Forms

### The Skill
A structured prompt for agents. Drop `BRUTUS-SKILL.md` into your agent's workspace. The agent must produce a `brutus-verdict.md` file before implementing anything. No infrastructure required.

### The Program
A FastAPI service and CLI. Send a proposal, receive a structured verdict. Hard gate — FAIL means the proposal is rejected and must be redesigned. Integrates with Agent Illuminator as a pre-flight `assertion` event.

---

## Quickstart — CLI

```bash
pip install agentbrutus
```

```bash
# Validate a proposal from a file
brutus validate --proposal proposal.md

# Validate inline
brutus validate --text "I will run three clone workflows and check if all pass"

# Strict mode — CONDITIONAL counts as FAIL
brutus validate --proposal proposal.md --strict

# Output as JSON for pipeline integration
brutus validate --proposal proposal.md --format json
```

---

## Quickstart — API

```bash
brutus serve --port 8900
```

```python
import httpx

response = httpx.post("http://localhost:8900/validate", json={
    "proposal": "I will run three clone workflows in parallel and verify each passes independently",
    "context": "multi-agent pipeline testing",
    "domain": "agentic-workflow",
    "strict": False
})

verdict = response.json()
# {
#   "verdict": "FAIL",
#   "score": 0.31,
#   "steps": [...],
#   "fatal_failures": [...],
#   "cascade_risks": [...],
#   "required_revisions": [...],
#   "summary": "..."
# }
```

---

## The Pipeline

Every proposal passes through five stages:

### Stage 1 — Decomposition
The proposal is broken into atomic steps. Each step is the smallest meaningful unit of work that can independently fail.

### Stage 2 — Adversarial Stress Test
For each step, Brutus enumerates failure modes across four categories:
- **Assumption failures** — what does this step assume that might not be true?
- **Dependency failures** — what does this step depend on that could be absent or stale?
- **Silent failures** — how could this step appear to succeed while actually failing?
- **Cascade triggers** — if this step fails, what else breaks as a consequence?

### Stage 3 — Cascade Analysis
The most important stage. If step N fails, what does it silently break in steps N+1 through N+end? Brutus traces the dependency graph of the proposal and identifies cascade chains — failures that propagate invisibly until the final output is wrong.

This is the stage that catches: tests that pass because they inherit state from a prior test rather than generating their own; supervisors that verify against internal state rather than external ground truth; workflows that assume prior steps completed when they only appeared to.

### Stage 4 — Resilience Scoring
Each step is scored:
- **ROBUST** — failure is detectable, recoverable, and contained
- **FRAGILE** — failure may be silent or have undetected downstream effects
- **FATAL** — failure is silent, cascades, and produces incorrect output without error

Any FATAL step is an automatic FAIL regardless of other scores.

### Stage 5 — Verdict
- **PASS** — proposal is sufficiently resilient. Proceed.
- **CONDITIONAL** — proceed only after the specified required revisions are implemented
- **FAIL** — proposal is fundamentally flawed. Redesign required.

---

## The Skill (for agents)

Drop this into your agent's workspace and add to their SOUL.md or harness:

```
Before implementing any solution, workflow, or plan, you must:

1. Submit your proposal to Brutus validation
2. Produce a file called brutus-verdict.md in the task workspace
3. The file must contain the full Brutus pipeline output for your proposal
4. Implementation may only begin if the verdict is PASS or CONDITIONAL
5. If CONDITIONAL, all required revisions must be addressed before implementation
6. If FAIL, the proposal must be redesigned and re-submitted

This is not optional. The independent supervisor will verify brutus-verdict.md
exists and contains a passing verdict before accepting task closure.
```

See `skill/BRUTUS-SKILL.md` for the full structured prompt.

---

## Agent Illuminator Integration

Brutus emits structured events that Agent Illuminator captures as `assertion` events:

```python
# In your pipeline
from agentbrutus import validate

verdict = validate(proposal_text, context="my-pipeline")

# Emits to Illuminator automatically if ILLUMINATOR_URL is set
# event_type: "assertion"
# summary: f"Brutus [{verdict.verdict}] — {verdict.summary}"
# status: "pass" if verdict.passed else "fail"
```

---

## How It Compares

| | Code review | Unit tests | Pre-mortems | **Brutus** |
|---|---|---|---|---|
| Catches implementation bugs | ✅ | ✅ | ❌ | ❌ |
| Catches design flaws | Partial | ❌ | ✅ | ✅ |
| Runs before implementation | ❌ | ❌ | Manual | ✅ Automated |
| Catches silent cascade failures | ❌ | Partial | Partial | ✅ |
| Works on plans, not code | ❌ | ❌ | ✅ | ✅ |
| Enforces a hard gate | ❌ | Partial | ❌ | ✅ |

---

## agentic-workflow-integrity Integration

Brutus uses the failure taxonomy from [agentic-workflow-integrity](https://github.com/terence-ma/agentic-workflow-integrity) as its adversarial test suite. Each proposal is checked against the known failure classes:

- Class 1: Surface fix not underlying
- Class 2: Insufficient decomposition
- Class 3: Too many blocking gates instead of repair actions
- Class 5: Acknowledged but not implemented
- Class 7: False no-tools/no-access pattern matching
- Class 14: Safety-net not instantiated
- ...and all others

A proposal that doesn't account for applicable failure classes is flagged before implementation begins.

---

## Use Cases

**Multi-agent pipeline design.** Before wiring three agents together, submit the pipeline design to Brutus. It will identify which handoffs are fragile, which failure modes are silent, and whether the supervisor can actually verify what it claims to verify.

**Test suite design.** Before writing tests, submit the test plan. Brutus will identify whether tests are truly independent, whether pass conditions are meaningful, and whether a test can pass while the underlying issue persists.

**Workflow automation.** Before automating a workflow, submit the automation plan. Brutus identifies where human judgment was implicit and is now absent, where retry logic is missing, and where a silent failure produces a confidently wrong output.

**Agent skill design.** Before deploying a new agent skill, submit the skill design. Brutus identifies unreachable states, missing error paths, and assumptions the skill makes about its environment.

**Incident post-mortems run forward.** After an incident, extract the design assumptions that failed and run them through Brutus to find other plans in flight that share the same assumptions.

---

## Roadmap

- [ ] Domain-specific failure libraries (agentic, financial, medical, legal)
- [ ] Proposal diff — compare two versions, show resilience delta
- [ ] GitHub Action — block PRs that contain unvalidated workflow changes
- [ ] Agent Illuminator native adapter
- [ ] agentic-workflow-integrity failure class auto-mapping
- [ ] Team mode — multiple reviewers, quorum verdict

---

## Contributing

MIT licensed. Best contributions: new failure mode libraries, domain-specific stress test prompts, and real-world proposals that Brutus missed.

```bash
git clone https://github.com/terence-ma/agent-brutus
cd agent-brutus
pip install -e ".[dev]"
pytest
```

---

## License

MIT. See [LICENSE](LICENSE).

---

*Part of a suite of agent infrastructure primitives:*
*[Agent Illuminator](https://github.com/terence-ma/agent-illuminator) — workflow observability*
*[Agent Ambit](https://github.com/terence-ma/agent-ambit) — policy-enforced state and memory*
*[agentic-workflow-integrity](https://github.com/terence-ma/agentic-workflow-integrity) — failure taxonomy*
