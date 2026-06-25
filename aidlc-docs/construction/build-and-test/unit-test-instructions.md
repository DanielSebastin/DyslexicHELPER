# Unit Test Instructions

## Running Tests

### All tests
```bash
pytest
```

### With coverage report
```bash
pytest --cov=app --cov-report=term-missing
```

### Specific test modules
```bash
# Scoring pipeline (core)
pytest tests/unit/test_normalization.py
pytest tests/unit/test_stage5.py
pytest tests/unit/test_pipeline.py

# PBT tests only
pytest -k "hypothesis or pbt"
```

### Property-Based Tests with seed logging
```bash
# Run PBT with verbose output (shows seed on failure)
pytest tests/unit/test_normalization.py -v --hypothesis-seed=0
pytest tests/unit/test_stage5.py -v --hypothesis-seed=0

# Reproduce a failure with specific seed
pytest tests/unit/test_stage5.py --hypothesis-seed=<seed_from_failure>
```

---

## Test Structure

```
tests/
├── conftest.py                    # Shared fixtures (mock DB, mock Bedrock, sample data)
├── unit/
│   ├── conftest_scoring.py        # Hypothesis strategies for scoring domain types
│   ├── test_normalization.py      # Normalization: example + PBT (idempotence)
│   ├── test_stage5.py             # 15 params: PBT (all scores in [0,1]) + examples
│   ├── test_pipeline.py           # End-to-end pipeline integration
│   └── __init__.py
└── integration/
    └── __init__.py
```

---

## PBT Compliance (PBT-08)

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| Shrinking enabled | ✅ | Hypothesis default (not disabled) |
| Seed logged on failure | ✅ | Hypothesis default behavior |
| CI seed logging | ✅ | Use `--hypothesis-seed=0` for deterministic or log random seed |
| Framework selected (PBT-09) | ✅ | Hypothesis 6.119.3 in requirements.txt |

---

## Test Coverage Expectations

| Module | Test Type | Key Properties Tested |
|--------|-----------|----------------------|
| `scoring/normalization.py` | PBT + Example | Idempotence, lowercase, no-punctuation output |
| `scoring/stage5_scores.py` | PBT + Example | All 15 scores in [0,1], clamp idempotence |
| `scoring/pipeline.py` | Example (integration) | End-to-end correctness, flag generation |
| `scoring/stage3_alignment.py` | Example | Substitution/omission/insertion counting |
| `scoring/aggregation.py` | PBT | Output bounded [0,1] (weighted sum of bounded inputs) |

---

## Adding New Tests

When adding PBT for new functionality:
1. Add domain-specific generators to `tests/unit/conftest_scoring.py`
2. Use `@given()` decorator with strategies
3. Set `@hyp_settings(max_examples=200)` for CI balance
4. Ensure shrinking is NOT disabled
5. Separate PBT from example-based tests (different test classes or files)
