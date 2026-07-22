# QueryMind - Implementation Roadmap

## Current Status

### Completed ✅

* FastAPI backend operational
* QueryMind 4-layer pipeline implemented
* Real Elasticsearch Cloud deployment connected
* Real ES|QL execution working
* Index creation and data ingestion working
* Natural Language → ES|QL translation working
* Visualization generation working
* Dynamic schema retrieval available
* Elasticsearch fallback executor integrated

### Verified End-to-End

User Query
→ Gemini Translation
→ ES|QL Generation
→ Elasticsearch Execution
→ Visualization
→ API Response

Example Working Query:
"What are the top revenue generating categories?"

Generated:
FROM orders_index
| STATS total_revenue = SUM(total_price) BY category
| SORT total_revenue DESC

Returned correct results from Elastic.

---

# Priority 1: Quota & Reliability (Immediate)

## 1. Remove Nested Translation Retries

Problem:

* main.py retries up to 4 times
* query_translator.py retries up to 3 times

Worst case:
4 × 3 = 12 Gemini calls

Action:

* Remove translator internal retry loop
* Keep main.py retry loop

Target:
1 Gemini call per translation attempt.

---

## 2. Cache Translations

Add:

CACHE HIT
CACHE MISS

logging.

Verify:
Repeated query should never call Gemini again.

Example:

Query:
"What are the top revenue generating categories?"

First call:
CACHE MISS
GEMINI CALL

Second call:
CACHE HIT
NO GEMINI CALL

---

## 3. Cache Key Fix

Current risk:
Retries modify query text:

Original:
Revenue by country

Retry:
Revenue by country [Available fields...]

Result:
Cache miss every retry.

Fix:
Cache against original user query.

---

## 4. Convert Quota Failures

Current:
HTTP 500

Desired:
HTTP 429

Implementation:

Gemini Quota Exceeded
→ return HTTP 429

Reason:
Makes system look healthy instead of broken.

---

## 5. Add Pipeline Metrics

Log:

Translation Time
Execution Time
Reasoning Time
Formatting Time

Example:

Translation: 1.4s
Execution: 220ms
Formatting: 40ms

---

# Priority 2: Reduce Gemini Usage

## 6. Disable Reasoning Temporarily

Add:

ENABLE_REASONING = False

Reason:
Reasoning consumes extra Gemini calls.

Temporary Pipeline:

User Query
→ Translation
→ Elastic
→ Visualization
→ Output

---

## 7. Make Validators Rule-Based

SemanticValidator
FactValidator

Should NOT call Gemini.

Use deterministic checks:

Revenue
→ total_price

Trend
→ requires date field

Country
→ requires country field

etc.

---

## 8. Translator Prompt Hardening

Force ES|QL syntax.

Examples:

FROM orders_index
| STATS revenue = SUM(total_price) BY category

FROM orders_index
| STATS avg_price = AVG(total_price) BY country

Prevent SQL syntax:

BAD:
SUM(total_price) AS revenue

GOOD:
revenue = SUM(total_price)

---

# Priority 3: Schema Grounding

## 9. Real-Time Schema Injection

Instead of static schema.

Fetch:

es.indices.get_mapping(index="*")

Pass into Gemini prompt.

Example:

orders_index:

* total_price
* category
* country
* quantity

Benefits:
Reduces hallucinated fields.

---

## 10. Schema Self-Correction

Flow:

User:
Revenue by region

Generated:
BY region

Elastic:
Unknown field region

Schema:
country
category

Retry:
BY country

Success

This is a key demo feature.

---

# Priority 4: Reasoning Improvements

## 11. Fix Reasoning Agent

Current:
Generic summary

Example:

Retrieved 8 records.

Desired:

Electronics generated over 6x more revenue than Sports and contributes the majority of total revenue.

---

## 12. Re-enable Reasoning

Only after:

Quota stable
Translation stable

Then:

ENABLE_REASONING = True

---

# Priority 5: Fact Validation

## 13. Fix False Positives

Current:

"Retrieved"
"Query"
"See"

treated as entities.

Fix:
Ignore system words.

Only validate:

metrics
countries
categories
products

---

## 14. Validate Numerical Claims

Example:

Revenue:
570,496

Should verify against raw rows.

No LLM required.

---

# Priority 6: Benchmarking

## 15. Create Benchmark Suite

Queries:

Show revenue by country

Top products by revenue

Average order value by country

Top spending customers

Electronics revenue

Furniture revenue

Most purchased products

Revenue trend over time

Country-wise sales

Highest revenue category

Record:

Generated ES|QL
Execution Time
Success/Fail

---

## 16. Build Accuracy Report

For each query:

NL Query
Generated ES|QL
Expected ES|QL
Execution Success

Used for judging/demo.

---

# Priority 7: Demo Readiness

## 17. Create Demo Dataset

Expand:

orders_index

reviews_index

products_index

Add:
100-500 realistic rows

Current dataset is too small.

---

## 18. Demo Scenarios

Scenario A:
Revenue Analysis

Scenario B:
Declining Reviews

Scenario C:
Country Performance

Scenario D:
Top Products

---

## 19. Swagger Demo

Ensure:

/health
/schema
/query
/samples

all function cleanly.

---

# Priority 8: Elastic Competition Features

## 20. MCP Integration

Current:
Direct Elastic Python Client

Future:
Elastic MCP Endpoint

Reason:
Competition differentiation.

Only after core stability.

---

# Success Criteria

A successful QueryMind demo should show:

User Query
↓
Gemini
↓
Valid ES|QL
↓
Real Elasticsearch
↓
Real Data
↓
Visualization
↓
Business Insight

with:

≤ 1 Gemini translation call/query
≤ 3 seconds response time
0 mock data
0 hardcoded responses
schema-aware self-correction enabled
