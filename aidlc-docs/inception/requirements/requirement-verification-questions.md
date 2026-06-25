# Requirements Verification Questions

The product specification is comprehensive. The following questions address remaining gaps needed to build the backend correctly.

---

## Question 1
What authentication/authorization mechanism should the backend use?

A) AWS Cognito (user pools + JWT tokens)

B) Simple API key authentication (for MVP/hackathon speed)

C) OAuth 2.0 with a third-party provider (Google, etc.)

D) No authentication for now (open endpoints, add auth later)

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 2
What is the deployment target for the FastAPI backend?

A) AWS Lambda + API Gateway (serverless)

B) AWS ECS/Fargate (containerized)

C) AWS EC2 instance (traditional)

D) Local development only for now (deploy later)

X) Other (please describe after [Answer]: tag below)

[Answer]: C

---

## Question 3
The spec mentions "level_id" and "lesson_no" in the focus parameter LLM prompt. What is the progression/leveling system?

A) Simple linear progression (Level 1 → 2 → 3, lessons within each level)

B) Adaptive difficulty tiers based on parameter scores (no fixed level sequence)

C) Domain-specific levels (each domain has its own progression track)

D) Define this later — for now just track session count as lesson_no

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 4
How should the Strands Agent be implemented for the hackathon?

A) Full Strands Agents SDK integration with autonomous decision-making

B) Simplified rule-based logic in Python (mimics agent behavior without full SDK)

C) AWS Bedrock Agent with action groups

D) Implement the agent interface but stub the logic for now

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 5
For the Aurora PostgreSQL database, what is the preferred setup?

A) AWS Aurora Serverless v2 (auto-scaling, pay-per-use)

B) Aurora Provisioned (fixed instance size)

C) Regular RDS PostgreSQL (simpler, cheaper for hackathon)

D) Local PostgreSQL for development, migrate to Aurora later

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 6
The spec mentions streaming Transcribe for live word highlighting (frontend) and batch for final scoring. Since we're building backend only, should we:

A) Implement both streaming WebSocket endpoint AND batch processing Lambda pipeline

B) Implement batch processing only (upload audio → S3 → Lambda pipeline scores it)

C) Implement streaming endpoint only (real-time transcription + scoring)

D) Implement batch pipeline first, add streaming endpoint as a second phase

X) Other (please describe after [Answer]: tag below)

[Answer]: C

---

## Question 7
What AWS region should be the primary deployment region?

A) us-east-1 (N. Virginia — matches Nova Lite for sentence generation)

B) ap-south-1 (Mumbai — matches Nova Lite for focus parameters)

C) Both regions with cross-region calls as specified in the spec

D) Single region (specify which): ___

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 8
For the custom vocabulary strategy per domain × language, how many languages should be supported initially?

A) English only (single language MVP)

B) English + one additional language (specify which): ___

C) English + Hindi + one more

D) Multi-language from the start (all languages Transcribe supports)

X) Other (please describe after [Answer]: tag below)

[Answer]: D

---

## Question 9
Should the backend include an admin API for managing domains, custom vocabularies, and viewing user progress?

A) Yes — full admin CRUD endpoints

B) Minimal admin — just vocabulary management and user lookup

C) No admin API — manage via database directly for now

D) Admin endpoints stubbed but not implemented

X) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Question 10
What is the expected scale for the hackathon demo/MVP?

A) Single user testing (1-5 concurrent users)

B) Small group (10-50 concurrent users)

C) Medium scale (100+ concurrent users)

D) Scale doesn't matter now — design for correctness, optimize later

X) Other (please describe after [Answer]: tag below)

[Answer]: B

---

## Question 11: Security Extensions
Should security extension rules be enforced for this project?

A) Yes — enforce all SECURITY rules as blocking constraints (recommended for production-grade applications)

B) No — skip all SECURITY rules (suitable for PoCs, prototypes, and experimental projects)

X) Other (please describe after [Answer]: tag below)

[Answer]: B

---

## Question 12: Resiliency Extensions
Should the resiliency baseline be applied to this project?

A) Yes — apply the resiliency baseline as directional best practices and design-time guidance (recommended for business-critical workloads)

B) No — skip the resiliency baseline (suitable for PoCs, prototypes, and experimental projects where rapid iteration matters more than reliability)

X) Other (please describe after [Answer]: tag below)

[Answer]: B

---

## Question 13: Property-Based Testing Extension
Should property-based testing (PBT) rules be enforced for this project?

A) Yes — enforce all PBT rules as blocking constraints (recommended for projects with business logic, data transformations, serialization, or stateful components)

B) Partial — enforce PBT rules only for pure functions and serialization round-trips (suitable for projects with limited algorithmic complexity)

C) No — skip all PBT rules (suitable for simple CRUD applications, UI-only projects, or thin integration layers with no significant business logic)

X) Other (please describe after [Answer]: tag below)

[Answer]: A
