# Build and Test Summary

## Project Status

| Component | Status | Notes |
|-----------|--------|-------|
| Project skeleton | ✅ Complete | pyproject.toml, requirements.txt, README, .env.example |
| Database models | ✅ Complete | 9 SQLAlchemy models, async engine, repositories |
| Alembic migrations | ✅ Setup | env.py configured, initial migration ready to generate |
| Authentication | ✅ Complete | Cognito JWT verification, FastAPI dependencies |
| Scoring pipeline | ✅ Complete | All 5 stages + aggregation + validation |
| Sentence generation | ✅ Complete | Nova Lite integration, prompt templates, parsing |
| Focus selection | ✅ Complete | Nova Lite, working_memory rule enforcement |
| Transcription | ✅ Complete | Transcribe streaming config, WebSocket protocol |
| Vocabulary | ✅ Complete | Read + write operations, Transcribe API |
| API routes | ✅ Complete | Profile, assessment, streaming, progression, admin |
| Agent | ✅ Complete | Background polling, strategies, regression detection |
| Deployment | ✅ Complete | Nginx, systemd, Dockerfile |
| Unit tests (PBT) | ✅ Complete | Normalization, Stage 5, Pipeline (Hypothesis) |
| Integration tests | ⬜ Template | Instructions provided, implementation pending |

---

## Build Verification Checklist

- [ ] `pip install -r requirements.txt` succeeds
- [ ] `.env` configured with valid values
- [ ] `alembic upgrade head` runs migrations successfully
- [ ] `uvicorn app.main:app --port 8000` starts without errors
- [ ] `GET /health` returns `{"status": "healthy"}`
- [ ] `GET /docs` shows Swagger UI with all endpoints
- [ ] `pytest` runs with no import errors

---

## Test Verification Checklist

- [ ] `pytest tests/unit/test_normalization.py` — all pass (example + PBT)
- [ ] `pytest tests/unit/test_stage5.py` — all pass (PBT: 500 examples)
- [ ] `pytest tests/unit/test_pipeline.py` — all pass (integration)
- [ ] No division-by-zero possible (guard rules verified)
- [ ] All 15 parameter scores bounded [0.0, 1.0] (PBT verified)
- [ ] Normalization is idempotent (PBT verified)
- [ ] Clamp is idempotent (PBT verified)

---

## PBT Extension Compliance

| Rule | Status | Evidence |
|------|--------|----------|
| PBT-01: Property Identification | ✅ | Documented in functional-design/business-logic-model.md |
| PBT-02: Round-Trip | ✅ | Schema serialize/deserialize (to_dict/from_dict) |
| PBT-03: Invariants | ✅ | All scores in [0,1], all rates in [0,1] |
| PBT-04: Idempotence | ✅ | normalize_text, clamp |
| PBT-05: Oracle | ⬜ Advisory | jiwer comparison recommended for stage3 |
| PBT-06: Stateful | N/A | No stateful components requiring stateful PBT |
| PBT-07: Generator Quality | ✅ | Domain-specific generators in conftest_scoring.py |
| PBT-08: Shrinking & Reproducibility | ✅ | Hypothesis defaults, seed logging |
| PBT-09: Framework Selection | ✅ | Hypothesis 6.119.3 in requirements.txt |
| PBT-10: Complementary Testing | ✅ | Both PBT + example-based in test files |

---

## Deployment Steps (EC2)

1. Launch EC2 (t3.medium, Amazon Linux 2023)
2. Attach IAM role with Bedrock, Transcribe, S3, SecretsManager
3. Install Python 3.11, Nginx, git
4. Clone repo, install requirements
5. Configure .env (DB URL from Secrets Manager, Cognito IDs)
6. Run `alembic upgrade head`
7. Copy Nginx config, enable systemd service
8. Start application: `sudo systemctl start dyslexia`
9. Verify: `curl https://your-domain/health`

---

## Known Limitations (Hackathon Scope)

- WebSocket streaming is protocol-ready but Transcribe streaming integration needs HTTP/2 SDK wiring
- Agent uses simple polling (10s interval) rather than event-driven triggers
- No rate limiting or request throttling
- No automated SSL certificate provisioning (manual Let's Encrypt)
- Custom vocabulary status polling not automated (admin checks manually)
- Security extension skipped (no input sanitization beyond Pydantic validation)
- Resiliency extension skipped (no circuit breakers, retries are minimal)
