# Application Design Plan

## Execution Checklist

- [x] Identify main functional components from requirements and stories
- [x] Define component responsibilities and boundaries
- [x] Define component method signatures (high-level interfaces)
- [x] Design service layer (orchestration patterns)
- [x] Map component dependencies and communication patterns
- [x] Validate design completeness against all FR-x requirements

## Mandatory Artifacts
- [x] Generate `components.md`
- [x] Generate `component-methods.md`
- [x] Generate `services.md`
- [x] Generate `component-dependency.md`
- [x] Generate `application-design.md` (consolidated view)

---

## Design Questions

### Question 1
How should the streaming transcription endpoint be structured?

A) Single WebSocket endpoint that handles the full flow: receive audio chunks → stream to Transcribe → return word timestamps → trigger scoring when stream ends

B) Separate concerns: WebSocket for audio streaming/transcription only, then a REST endpoint to trigger scoring after stream completes

C) Single WebSocket that streams audio and returns real-time transcription, with scoring triggered automatically on stream close (no separate call needed)

X) Other (please describe after [Answer]: tag below)

[Answer]: B

### Question 2
How should the Strands Agent interact with the rest of the system?

A) Agent is called synchronously at the end of the scoring pipeline (blocking — user waits for next-session plan)

B) Agent runs asynchronously after scoring completes (non-blocking — next-session plan available on next request)

C) Agent is a background service that polls for completed sessions and processes them independently

X) Other (please describe after [Answer]: tag below)

[Answer]: C

### Question 3
Should the FastAPI application be structured as a single module or as a modular package with internal sub-packages?

A) Single-package monolith with logical separation by file (e.g., `routers/`, `services/`, `models/`, `scoring/`)

B) Multi-package with clear internal boundaries (e.g., `app.api`, `app.scoring`, `app.agent`, `app.transcription` as sub-packages with their own models)

C) Plugin-style architecture (each component is independently loadable)

X) Other (please describe after [Answer]: tag below)

[Answer]: B
