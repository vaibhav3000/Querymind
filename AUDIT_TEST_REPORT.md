# QueryMind Audit Regression Test Report

Date: 2026-06-10
Command:

```bash
python -m unittest -v tests/test_audit_regressions.py
```

## Summary

- Total tests: 6
- Passed: 1
- Failed: 5
- Status: FAIL (regressions detected)

## Added Audit Suite

- tests/test_audit_regressions.py

The suite is designed to fail when known weak spots regress (or remain unfixed):

1. `.env.example` offline default consistency for smoke runs.
2. Required template dependency in requirements.
3. Schema validator acceptance of valid ES|QL aliases/functions.
4. Region-filter fallback preserving non-region predicates.
5. Mock-mode semantic correctness for AOV-by-country query.
6. Fact-check warning details exposed in API responses.

## Current Failures

### 1) test_env_example_supports_offline_smoke_runs
- Expected: `MOCK_MODE=true` in `.env.example` for keyless offline run path.
- Actual: `MOCK_MODE=false`.

### 2) test_schema_validation_allows_known_functions_and_aliases
- Expected: confidence should remain high for valid ES|QL (`SUM`, alias `revenue`).
- Actual: confidence dropped to 50 with unknown-field warning behavior.

### 3) test_remove_region_filter_preserves_non_region_predicates
- Expected: only region predicate removed; rating/date predicates retained.
- Actual: entire `WHERE` line removed, dropping rating/date constraints.

### 4) test_mock_mode_average_order_value_query_is_not_generic_catalog_fallback
- Expected: aggregation semantics for AOV query.
- Actual: query classified as trend and routed to generic fallback behavior.

### 5) test_fact_check_details_are_returned_to_api_clients
- Expected: non-empty `fact_check_warnings` when validator fails.
- Actual: warnings absent from API response payload.

## Passes

### test_requirements_include_template_dependency
- Passes after adding `jinja2` to requirements.

## Files Changed During This Task

- requirements.txt
- tests/test_audit_regressions.py
- AUDIT_TEST_REPORT.md
