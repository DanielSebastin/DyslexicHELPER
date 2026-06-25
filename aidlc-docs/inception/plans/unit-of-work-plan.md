# Unit of Work Plan

## Context
This is a **monolithic FastAPI application** deployed on a single EC2 instance. "Units of work" here represent **logical modules** that will be built sequentially during Construction. Each unit goes through Functional Design → Infrastructure Design → Code Generation independently.

## Execution Checklist

- [x] Determine unit boundaries (which components group together)
- [x] Define unit build order (dependency-driven sequence)
- [x] Generate `unit-of-work.md` with unit definitions and responsibilities
- [x] Generate `unit-of-work-dependency.md` with dependency matrix
- [x] Generate `unit-of-work-story-map.md` mapping stories to units
- [x] Document code organization strategy in `unit-of-work.md`
- [x] Validate all stories are assigned to units

---

## Questions

### Question 1
How should the system be decomposed into build units? (Each unit gets its own Functional Design → Infrastructure Design → Code Generation cycle.)

A) By layer — Unit 1: Data layer (DB models + repos), Unit 2: Core services (scoring, sentence gen, focus), Unit 3: API layer (routes, auth), Unit 4: Agent, Unit 5: Admin

B) By feature flow — Unit 1: Foundation (DB + auth + config), Unit 2: Assessment pipeline (sentence gen + transcription + scoring + focus selection), Unit 3: Agent + progression, Unit 4: Admin

C) Fine-grained — one unit per component (10 units matching the 10 components)

D) Two large units — Unit 1: All user-facing (assessment pipeline + progression + auth + DB), Unit 2: Admin + Agent

X) Other (please describe after [Answer]: tag below)

[Answer]: D

### Question 2
What build order priority matters most?

A) Get the scoring pipeline working first (core value proposition) — even if auth/DB are stubbed initially

B) Build foundation first (DB + auth + config), then layer features on top in dependency order

C) Build end-to-end thin slice first (one sentence, one scoring pass) then widen

X) Other (please describe after [Answer]: tag below)

[Answer]: B
