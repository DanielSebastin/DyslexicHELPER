# Agent Orchestration Design (logic only — no implementation)

## Problem
Today each agent is invoked at a hardcoded point in the request flow. They are
"stranded": there is no central brain that decides *what runs next* based on the
learner's state. This makes the system an AI-automated pipeline, not an
orchestrated agentic system.

## Goal
Introduce a single **Orchestrator** that owns the learner's journey, holds shared
state, and decides which agent to dispatch next using explicit routing rules.
The existing agents stay exactly as they are — they become "capabilities" the
orchestrator calls. Nothing about their internal logic changes.

---

## 1. Core Model: Blackboard + State Machine

Two ideas combined:

- **Blackboard** — one shared `LearnerState` object that every agent reads from
  and writes to. It is the single source of truth.
- **State Machine** — the orchestrator advances the learner through well-defined
  phases. Each transition has a precondition and an effect.

The orchestrator never hardcodes "call B after A". Instead it asks: *given the
current state, which agent is runnable, and which one moves the learner toward
their goal?*

---

## 2. The Shared State (Blackboard)

```
LearnerState {
  # identity / profile
  user_id
  domain, grade, age, language

  # phase
  phase            # ENUM: ONBOARDING | ASSESSMENT | FOCUS | LEVEL_PLANNING
                   #       | LESSON | EXERCISE | EVALUATION | REVIEW | COMPLETE
  level_id
  lesson_index
  exercise_index

  # data produced by agents
  assessment_sentences      # from Sentence Agent
  per_sentence_scores       # from Scoring Engine (EASY/DOMAIN/HARD)
  aggregated_scores         # 15 params (merged)
  focus_parameters          # from Focus Agent
  lessons                   # from Level Agent
  exercises                 # from Exercise Agent
  exercise_results          # per-exercise focus scores
  parameter_history         # trend per param within the level
  source_material_chunks    # from Material Agent (optional)

  # control signals
  flags                     # empty_audio, low_confidence, regression, etc.
  pending_input             # what we are waiting on the user for (e.g. "read EASY")
}
```

Every agent declares **what state it needs (preconditions)** and **what state it
writes (effects)**. The orchestrator uses these to decide runnability.

---

## 3. Agent Registry (capabilities, not pipeline steps)

| Agent | Preconditions (state needed) | Effect (state written) |
|-------|------------------------------|------------------------|
| Sentence Agent | profile complete, no current sentences | assessment_sentences |
| Scoring Engine | a sentence has audio + transcript | per_sentence_scores[difficulty] |
| Aggregator (det.) | all 3 sentences scored | aggregated_scores |
| Focus Agent | aggregated_scores present, no focus yet | focus_parameters |
| Level Agent | focus_parameters present, no lessons | lessons |
| Exercise Agent | active lesson, no exercises for it | exercises |
| Material Agent | PDF uploaded, not yet extracted | source_material_chunks |
| Progression Agent | lesson exercises all evaluated | lesson_index/level advance, difficulty, flags |

The orchestrator computes the set of **runnable agents** = those whose
preconditions are all satisfied and whose effect is not yet present.

---

## 4. The Orchestrator Loop

```
loop:
  1. OBSERVE   — read LearnerState
  2. CHECK GATES — is the system waiting on user input (audio)? If yes, stop
                   and surface pending_input to the frontend. (Voice is the only
                   true external dependency.)
  3. DECIDE    — compute runnable agents from the registry
                 if exactly one runnable -> pick it
                 if several runnable      -> apply ROUTING POLICY (Section 5)
                 if none runnable         -> either waiting on user, or phase
                                             is COMPLETE
  4. DISPATCH  — invoke the chosen agent, passing the slice of state it needs
  5. UPDATE    — write the agent's output back to the blackboard; update phase
  6. GUARDRAILS — run safety checks (Section 6); may override next action
  7. repeat
```

This is what makes it agentic: the **DECIDE** step is a reasoning step over
state, not a fixed sequence. Adding/removing an agent only changes the registry,
not the control flow.

---

## 5. Routing Policy (how to choose when multiple agents are runnable)

Tie-breaking is resolved by a layered policy — cheap deterministic rules first,
LLM meta-reasoning only for genuine ambiguity:

**Layer 1 — Phase priority (deterministic):**
Each phase has an ordered preference of agents. Example: in EVALUATION phase,
"score the just-submitted exercise" outranks "generate the next lesson".

**Layer 2 — Goal proximity (deterministic):**
Prefer the agent whose effect most directly reduces the learner's weakest focus
parameter. (e.g. if decoding_ability is the lowest, prefer exercises targeting it.)

**Layer 3 — Dependency root-cause (deterministic):**
Reuse the existing dependency chain
(working_memory → all; phoneme → phonological → decoding → ...). Fix the root
blocker before the symptom.

**Layer 4 — LLM meta-decision (only if Layers 1-3 tie):**
Hand the orchestrator a compact summary of state + the candidate agents and ask
a single Nova Lite call: "which action best helps this learner next, and why?"
This is the *one* place the LLM acts as the decision-maker rather than a content
generator — and it only triggers on real ambiguity, keeping cost/latency low.

---

## 6. Guardrails (run after every dispatch)

- **Validity gate** — if Scoring Engine flags `empty_audio` / `too_short`, the
  orchestrator does NOT advance; it re-issues `pending_input` (ask the child to
  re-read) instead of polluting scores.
- **Regression gate** — if Progression Agent reports 3+ session decline on
  working_memory, the orchestrator escalates (flag for human review) and holds
  difficulty instead of increasing it.
- **Confidence gate** — if `low_confidence` flag set, mark the session for review
  and weight its contribution to aggregates lower (or exclude).
- **Loop guard** — cap how many times the same agent can fire without new user
  input, to prevent infinite agent cycles.

---

## 7. Phase Graph (the journey)

```
ONBOARDING ──profile complete──> ASSESSMENT
ASSESSMENT ──3 sentences read & scored──> FOCUS
FOCUS ──focus params chosen──> LEVEL_PLANNING
LEVEL_PLANNING ──lessons generated──> LESSON
LESSON ──exercises generated──> EXERCISE
EXERCISE ──child reads──> EVALUATION
EVALUATION ──more exercises in lesson?──> EXERCISE
           ──lesson done?──> REVIEW
REVIEW (Progression Agent: average → update master → advance)
       ──more lessons?──> LESSON
       ──level done?──> ASSESSMENT (new cycle)   # re-assess on updated profile
```

The Material Agent runs as a **side-branch**: when a PDF is uploaded, the
orchestrator routes the next EXERCISE generation through the grounded path
(Exercise Agent + source_material_chunks) instead of the invented path. Same
phase, different data source — chosen by state, not by a separate flow.

---

## 8. Where the existing code plugs in (no changes to agents)

- The orchestrator is a thin new layer (a `Conductor`/`Orchestrator` service)
  that sits above the current endpoints.
- Each existing function (generate_sentences, run_pipeline, select_focus,
  generate_level_lessons, generate_exercises, Progression Agent) becomes a
  registered capability with declared preconditions/effects.
- The current REST endpoints become **two kinds**:
  1. *Input endpoints* — receive user audio/PDF, write to the blackboard, then
     call `orchestrator.advance()`.
  2. *State endpoint* — `GET /journey/state` returns the current phase +
     pending_input so the frontend always knows what to show next.
- The background Strands service becomes the REVIEW-phase executor the
  orchestrator delegates to, rather than an independent poller.

---

## 9. Why this is genuinely "agentic" (for the pitch)

1. **Central decision-making** — one orchestrator reasons over state to pick the
   next action; the sequence is emergent, not hardcoded.
2. **Tool/capability model** — agents are capabilities with pre/post-conditions;
   the orchestrator dispatches them like tools.
3. **Goal-directed** — routing is driven by reducing the learner's weakest
   parameters via the dependency chain.
4. **Autonomous with guardrails** — it self-advances but stops for user voice
   input and escalates on regression.
5. **Extensible** — new agents (e.g. a "motivation agent", a "parent-report
   agent") just register; control flow is untouched.

---

## 10. Minimal vs Full implementation (for time budgeting)

- **Minimal (hackathon)**: implement the `Orchestrator` with Layers 1-3
  (deterministic routing) + the blackboard + `GET /journey/state`. Skip the
  Layer-4 LLM meta-decision. This already demos as orchestration.
- **Full**: add Layer-4 LLM meta-decision and convert the background service
  into an orchestrator-delegated REVIEW executor.
