# Integration Test Instructions

## Overview

Integration tests verify that units work together correctly. They test:
- API endpoints with real database (using test DB)
- Scoring pipeline → database persistence flow
- Admin operations → Transcribe vocabulary registration
- Agent processing → next-session plan generation

---

## Setup

### Test Database
```bash
# Create a separate test database
createdb dyslexia_test

# Set TEST_DATABASE_URL in environment
export TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/dyslexia_test
```

### Mocking AWS Services
Use `moto` for mocking S3, Transcribe, and Cognito in integration tests:

```python
# Example conftest.py for integration tests
import pytest
from moto import mock_s3, mock_transcribe, mock_cognitoidp

@pytest.fixture
def aws_mocks():
    with mock_s3(), mock_transcribe(), mock_cognitoidp():
        yield
```

---

## Integration Test Scenarios

### 1. Assessment Flow (End-to-End)
```
POST /api/v1/profile → create profile
POST /api/v1/assess/sentences → generate 3 sentences (mock Bedrock)
POST /api/v1/assess/score/{id}/EASY → score EASY sentence
POST /api/v1/assess/score/{id}/DOMAIN → score DOMAIN sentence
POST /api/v1/assess/score/{id}/HARD → score HARD sentence
POST /api/v1/assess/aggregate/{id} → aggregate + focus selection
GET /api/v1/sessions → verify session in list
GET /api/v1/progression → verify sessions_completed incremented
```

### 2. Admin Vocabulary Flow
```
POST /api/v1/admin/domains → create domain
POST /api/v1/admin/vocabularies → create vocab (verify Transcribe called)
PUT /api/v1/admin/vocabularies/{id} → update terms (verify Transcribe updated)
DELETE /api/v1/admin/vocabularies/{id} → delete (verify Transcribe deleted)
```

### 3. Agent Processing
```
# Create a scored session in DB
# Run agent_service.process_session()
# Verify: NextSessionPlan created
# Verify: Session status = 'agent_processed'
# Verify: Progression updated
```

### 4. Auth Enforcement
```
GET /api/v1/profile (no token) → 401
GET /api/v1/admin/domains (user token) → 403
GET /api/v1/admin/domains (admin token) → 200
```

---

## Running Integration Tests

```bash
# Run integration tests only
pytest tests/integration/ -v

# Run with test database
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/dyslexia_test pytest tests/integration/
```

---

## CI/CD Integration

```yaml
# Example GitHub Actions step
- name: Run integration tests
  env:
    TEST_DATABASE_URL: postgresql+asyncpg://postgres:postgres@localhost:5432/dyslexia_test
    AWS_DEFAULT_REGION: us-east-1
  run: |
    createdb dyslexia_test
    alembic upgrade head
    pytest tests/integration/ -v
```
