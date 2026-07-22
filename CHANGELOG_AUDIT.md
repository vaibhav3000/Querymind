# QueryMind Codebase Audit & Decision Log

This log documents every issue identified during our codebase audit, the specific changes made to resolve it, and the technical rationale.

---

## 1. Event Loop Blocking (Sync Gemini API Calls)
* **Issue**: Calls to `self.model.generate_content(...)` in `query_translator.py` and `reasoning_agent.py` are executed synchronously within asynchronous functions. This blocks FastAPI's single-threaded event loop, hurting concurrency under load.
* **Change**: Wrapped Gemini content generation calls in `asyncio.get_event_loop().run_in_executor(None, ...)` to run them in thread pools.
* **Rationale**: Offloading CPU-bound and synchronous network requests to an executor prevents blocking other concurrent HTTP requests.

## 2. Rigid Schema-Mismatch Retry Block
* **Issue**: The schema-mismatch recovery retry in `main.py` was an `if` block, restricting retries to a maximum of 1, ignoring `config.max_retries` (3).
* **Change**: Refactored to a `while` loop that increments a retry counter up to `MAX_RETRIES = 3` and breaks immediately if a timeout occurs.
* **Rationale**: Correctly implements the maximum retry budget while allowing for multiple incremental field correction attempts.

## 3. Inflexible Date Expansion & Fallback Sequencing
* **Issue**: 
  - Date shifting in `elastic_executor.py` only replaced `"2024-03-31"` hardcoded dates.
  - If a time-expanded query yielded 0 results, the regional filter fallback was skipped because the nesting was rigid.
* **Change**:
  - Implemented regex date shifting in `_expand_time_window` to support arbitrary `YYYY-MM-DD` end dates (shifting them by 30 days).
  - Refactored `execute_with_fallbacks` to progressively apply and track fallback queries, assigning a `fallback_distance` from 0 (exact match) to 3 (both fallbacks applied).
* **Rationale**: Ensures date expansion is generalized, fallbacks are applied exhaustively, and confidence values reflect query distance correctly.

## 4. Static MOCK_MODE Pipelines
* **Issue**: The mock modes in Translator, Executor, and Reasoning agent returned identical static headphones rating results for every input.
* **Change**: Added query keyword categorization and dynamic mock data corresponding to the 5 baseline example queries and a catch-all.
* **Rationale**: Creates a fully functional and realistic mock dashboard experience.

## 5. Missing Query Classification
* **Issue**: There was no pre-classification of query types, making it hard to validate ESQL semantics.
* **Change**: Added a classifier in `semantic_validator.py` to identify query types: `aggregation`, `trend`, `comparison`, `lookup`, or `unknown`.
* **Rationale**: Categorizing queries up front improves schema parsing, semantic checking, and allows for specialized validation rules.

## 6. Missing Semantic Validation Layer
* **Issue**: Mismatch between user trend intents (e.g., "declining") and LLM query translations (e.g., static threshold filter `rating < 3.5`) was undetected.
* **Change**: Implemented `SemanticValidator` checking that trend queries have date fields, grouping, aggregation (Level 1), and trend comparison operators like `SORT`, `LAG`, `MOVING_AVG` (Level 2).
* **Rationale**: Prevents silent translation logic failures by verifying that ESQL structures match user query types.

## 7. Missing Fact Validation Layer
* **Issue**: Reasoning insights could hallucinate facts/numbers not present in the database.
* **Change**: Created `FactValidator` that extracts numbers/floats and capitalized words from key findings and verifies they exist in the raw rows.
* **Rationale**: Prevents LLM reasoning hallucinations by verifying statement metrics against ground-truth database rows.

## 8. Missing Query Complexity Guardrail
* **Issue**: Large/complex translated queries could crash Elasticsearch.
* **Change**: Added a guardrail checking if ESQL queries exceed `pipes > 20` or `length > 2000` before running them.
* **Rationale**: Prevents resource exhaustion and denial-of-service issues.

## 9. Deprecated UTC Warnings
* **Issue**: `datetime.utcnow()` was raising deprecation warnings in Python 3.12.
* **Change**: Replaced with `datetime.now(timezone.utc)`.
* **Rationale**: Keeps the application's runtime log warning-free.

## 10. Metadata Explainability Dashboard
* **Issue**: Judges and users could not trace the agent's internal pipeline execution steps.
* **Change**: Built a Pipeline Explainability Trace into the frontend, displaying Query Type, generated ESQL, fallback description, retry count, and fact-checking badge.
* **Rationale**: Enhances transparency and developer explainability.
