# **QueryMind: Technical Architecture & Functional Strategy**

**Track:** Elastic MCP (Google Cloud Rapid Agent)  
 **Complexity:** Easy-Medium  
 **Build Time:** 24-30 hours

---

## **CORE CONCEPT**

NL question → Elastic MCP generates query → retrieves results → Gemini reasons → structured insight \+ visualization.

Single closed loop: discover → search → analyze → output.

---

## **ARCHITECTURE OVERVIEW**

┌─────────────────────────────────────────────────────────────────┐  
│ INPUT LAYER                                                       │  
│ User Query: "Which products declining reviews EU Q1?"            │  
└────────────────────────────┬────────────────────────────────────┘  
                             │  
                ┌────────────▼──────────────┐  
                │ QUERY TRANSLATION AGENT   │  
                │ (Gemini 3 Flash)          │  
                │ Step 1: Intent Parse      │  
                │ Step 2: Schema Link       │  
                │ Step 3: Query Draft       │  
                └────────────────────────────┘  
                             │  
                ┌────────────▼──────────────────────────────┐  
                │ ELASTIC MCP EXECUTION LAYER               │  
                │ • Semantic Search (find relevant indices) │  
                │ • ES|QL Query Runner                      │  
                │ • Result Validation                       │  
                │ • Error Handling & Retry                  │  
                └────────────────────┬─────────────────────┘  
                                     │  
                ┌────────────────────▼──────────────────┐  
                │ REASONING AGENT (Gemini 3 Pro)        │  
                │ • Result Interpretation                │  
                │ • Insight Generation                   │  
                │ • Confidence Scoring                   │  
                └────────────────────┬──────────────────┘  
                                     │  
                ┌────────────────────▼──────────────────┐  
                │ OUTPUT LAYER                           │  
                │ • Structured Insight JSON              │  
                │ • Chart Data (Chart.js / Looker)       │  
                │ • Markdown Report                      │  
                │ • Query Auditing Log                   │  
                └────────────────────────────────────────┘

---

## **LAYER 1: QUERY TRANSLATION AGENT**

### **Tools Required**

Gemini 3 Flash (for speed, not reasoning)

### **Logic Flow**

**Step 1: Intent Parsing**

* Extract: metric (reviews), entity (products), filter (EU, Q1), direction (declining)  
* Reject ambiguous queries immediately  
* Confirm user intent via structured output

**Step 2: Schema Linking** ⚠️ **CRITICAL FAILURE POINT**

* Elastic has: product\_reviews index, geo\_data lookup, time\_series data  
* Agent must map: "reviews" → product\_reviews.rating, "EU" → geo\_data.region, "Q1" → timestamp range  
* **FAILURE MODE:** Schema hallucination (inventing columns that don't exist)  
* **MITIGATION:** Pre-cache schema in prompt context. Provide only 3-5 relevant indices. Reject if column confidence \< 80%

**Step 3: Query Generation**

* Gemini generates ES|QL syntax  
* Validate syntax against Elastic 9.2 docs (pre-downloaded)  
* Add safety checks: LIMIT 1000, timeout 30s

### **Prompt Template**

SYSTEM PROMPT:  
You are query translator. Convert English to Elastic query.  
Never invent column names. Only use provided schema.  
Output JSON: {"intent": "...", "indices": \[...\], "query": "...", "confidence": 0-100}

SCHEMA CONTEXT (provided):  
products\_index: {product\_id, name, price, category}  
reviews\_index: {review\_id, product\_id, rating, text, created\_date, country}  
Supported regions: EU={DE,FR,IT,ES,NL,BE,etc}, NA={US,CA,MX}, APAC={CN,JP,IN,AU}  
Date ranges: 2024 Q1 \= 2024-01-01 to 2024-03-31

USER QUERY: \[INPUT\]

OUTPUT: JSON only, no explanation

### **Failure Modes & Mitigations**

| Failure Mode | Signal | Fix |
| ----- | ----- | ----- |
| Column hallucination | Query fails: "column X not found" | Retry with reduced schema. Fallback: suggest to user "Did you mean Y?" |
| Semantic mismatch | Query valid but answers empty | Add fuzziness (±5% date ranges, ≥3 star reviews) |
| Over-filtering | Correct schema, 0 results | Suggest looser criteria: extend Q1 → Q1-Q2, all regions instead of EU |
| Timeout (\>30s) | Elastic returns timeout | Reduce data window: daily instead of monthly aggregation |

---

## **LAYER 2: ELASTIC MCP EXECUTION**

### **Elastic MCP Endpoint**

**Requirement:** Elasticsearch 9.2+  
 **Endpoint:** `https://{KIBANA_URL}/api/agent_builder/mcp`  
 **Auth:** API key with `read` \+ `view_index_metadata` privileges

### **Pre-Setup (Hour 1\)**

\# 1\. Create API key with read-only access  
POST /\_security/api\_key  
{  
  "name": "querymind-agent",  
  "expiration": "90d",  
  "role\_descriptors": {  
    "search-only": {  
      "indices": \[{"names": \["\*"\], "privileges": \["read", "view\_index\_metadata"\]}\]  
    }  
  }  
}

\# 2\. Load sample data  
\# Use Elastic's e-commerce dataset OR public Kibana sample (flights, logs)  
\# Validate: curl {ES\_URL}/\_cat/indices?v

\# 3\. Test MCP connectivity  
\# Use Cloud Code / Cursor to test endpoint connectivity

### **MCP Tool Catalog (Elastic Agent Builder)**

1. **search\_indices()** \- Find relevant indices via semantic search  
2. **run\_esql\_query()** \- Execute ES|QL query, timeout 30s  
3. **get\_index\_stats()** \- Row count, date ranges per index  
4. **get\_field\_names()** \- Available fields in index

### **Execution Flow**

**Step 1: Semantic Index Search**

AGENT CALL: search\_indices("product reviews declining EU")  
RESULT: \[products\_index: 0.92, reviews\_index: 0.89, orders\_index: 0.45\]  
USE: Top 2 indices for schema context

**Step 2: Generate ES|QL Query**

Query Template:  
FROM products\_index, reviews\_index  
| WHERE country IN ("DE", "FR", "IT", "ES", "NL")  
  AND created\_date \>= "2024-01-01"  
  AND rating \< 3.5  
| STATS avg\_rating BY product\_id  
| SORT avg\_rating ASC  
| LIMIT 10

**Step 3: Execute Query with Guardrails**

// Pseudo-code  
try {  
  result \= await elastic\_mcp.run\_esql\_query(query, timeout\_ms=30000);  
    
  if (result.error) {  
    // Silent failure: syntax valid, 0 results  
    if (result.rows.length \=== 0\) {  
      return {status: "no\_data", suggestion: "Broaden filters or extend time window"};  
    }  
    // Hard failure: syntax error  
    return {status: "error", retry: true, message: result.error};  
  }  
    
  // Validate result shape  
  if (result.rows.length \=== 0\) {  
    // Try fallback: remove country filter  
    return fallback\_query();  
  }  
    
  return {status: "success", rows: result.rows, meta: result.meta};  
    
} catch (timeout\_error) {  
  return {status: "timeout", suggestion: "Query too complex. Use aggregation instead."};  
}

### **Failure Modes & Mitigations**

| Failure | Signal | Fix |
| ----- | ----- | ----- |
| Schema mismatch | `field 'x' not found` | Retry: get\_field\_names() \+ regenerate query |
| Empty results | 0 rows returned | Loosen filters: remove region or extend dates |
| Timeout | Query \>30s | Suggest dashboard instead of ad-hoc query |
| API rate limit | 429 error | Exponential backoff: wait 2^n seconds |
| MCP endpoint down | Connection refused | Fall back to REST API directly |

---

## **LAYER 3: REASONING AGENT**

### **Model Selection**

**Gemini 3.1 Pro** (NOT Flash)

Why Pro: Needs to hold multi-step reasoning (query → result → insight generation).

### **Reasoning Prompt**

SYSTEM:  
You are data analyst. Interpret Elastic results.  
Do NOT invent insights. Ground all statements in data.  
Output JSON: {  
  "title": "...",  
  "key\_findings": \[...\],  
  "interpretation": "...",  
  "confidence": 0-100,  
  "caveats": \[...\]  
}

USER QUERY: "Which products declining reviews EU Q1?"  
QUERY RESULT:   
{  
  "products": \[  
    {"product\_id": "P123", "name": "Widget X", "avg\_rating": 2.1, "review\_count": 45},  
    {"product\_id": "P456", "name": "Gadget Y", "avg\_rating": 2.8, "review\_count": 12}  
  \]  
}

OUTPUT JSON:  
{  
  "title": "2 EU Products Declining Q1 Reviews",  
  "key\_findings": \[  
    "Widget X (P123) lowest avg rating: 2.1/5 (45 reviews)",  
    "Gadget Y (P456) avg rating: 2.8/5 (12 reviews)"  
  \],  
  "interpretation": "Widget X shows strong decline signal (low rating \+ high volume). Gadget Y has limited data.",  
  "confidence": 85,  
  "caveats": \[  
    "Only Q1 data; no year-over-year comparison",  
    "Gadget Y: small sample size (12 reviews)",  
    "No text analysis of review content"  
  \]  
}

### **Confidence Scoring**

Confidence \= min(data\_freshness%, sample\_size%, schema\_coverage%)

* data\_freshness: Is query within 30 days? \-10 pts per week older  
* sample\_size: N\>100 reviews? 100pts. N\<10? 40pts.  
* schema\_coverage: All requested fields found? 100pts. Fallback fields? 70pts.

---

## **LAYER 4: OUTPUT LAYER**

### **Output Formats**

**1\. Structured JSON (API)**

{  
  "query": "Which products declining reviews EU Q1?",  
  "generated\_esql": "FROM reviews | WHERE ...",  
  "results": \[...\],  
  "insight": {...},  
  "visualization": {  
    "type": "bar\_chart",  
    "data": \[...\],  
    "config": {...}  
  },  
  "audit\_log": {  
    "schema\_links": \[...\],  
    "indices\_searched": \[...\],  
    "execution\_time\_ms": 245,  
    "confidence": 85  
  }  
}

**2\. Markdown Report**

\# Product Review Decline Analysis: EU Q1

\#\# Query  
"Which products declining reviews EU Q1?"

\#\# Key Findings  
\- Widget X: 2.1/5 rating (45 reviews)  
\- Gadget Y: 2.8/5 rating (12 reviews)

\#\# Generated Query  
FROM reviews | WHERE ...

\#\# Confidence: 85%  
See caveats below.

**3\. Chart Data (Chart.js / Looker Studio)**

{  
  "type": "bar",  
  "data": {  
    "labels": \["Widget X", "Gadget Y"\],  
    "datasets": \[{  
      "label": "Avg Rating",  
      "data": \[2.1, 2.8\]  
    }\]  
  }  
}

---

## **DEPLOYMENT ARCHITECTURE**

### **Tech Stack**

| Layer | Tech | Rationale |
| ----- | ----- | ----- |
| AI Orchestration | Google Cloud Agent Builder | Native Gemini integration |
| Search/Query | Elastic Agent Builder MCP | 9.2+ endpoint, full tool access |
| Gemini Models | Gemini 3 Flash (translate) \+ Pro (reason) | Flash \= speed, Pro \= depth |
| Frontend | React \+ Chart.js | Simple, no Looker setup needed |
| Backend | Cloud Run (Python) | Serverless, scales to 0 |
| Data | Elastic Cloud (free trial) OR self-hosted | 9.2+ required for MCP |

### **Deployment Flow**

**Day 1 Setup (Hour 0-4)**

1. Create Elastic Cloud trial instance (9.2+)  
2. Load sample e-commerce dataset  
3. Create Elastic API key  
4. Set up Google Cloud project \+ Gemini API  
5. Clone repo, install dependencies

**Day 1 Build (Hour 4-16)**

1. Implement query translation agent  
2. Integrate Elastic MCP endpoint  
3. Implement reasoning layer  
4. Build React frontend with Chart.js  
5. Test end-to-end with 5 sample queries

**Day 1 Polish (Hour 16-24)**

1. Add fallback strategies for query failures  
2. Implement confidence scoring  
3. Create demo video  
4. Write README

**Day 2 Submission (Hour 24-30)**

1. Deploy to Cloud Run  
2. Final testing  
3. Submit to Devpost

---

## **FAILURE MODES & REAL-WORLD FIXES**

### **Silent Failure: Query Executes But Answers Wrong**

**Symptom:** Query syntax valid, returns 10 rows, user says "that's not what I asked."

**Root Cause:** Schema linking error. Agent guessed wrong column. Example: "declining" → WHERE rating \< 3.5 instead of WHERE trend IS NEGATIVE.

**Fix:**

\# BEFORE: Allow any generated query  
result \= elastic\_mcp.run\_esql\_query(agent\_query)

\# AFTER: Validate result semantics  
result \= elastic\_mcp.run\_esql\_query(agent\_query)  
if result.rows\_count \> 0:  
    \# Cross-check: Does result make logical sense?  
    \# E.g., "declining reviews" should have low avg\_rating  
    if avg\_rating\_in\_result \> 4.0:  
        \# Semantically invalid. Retry with hint.  
        hint \= "Reviews are declining (rating getting worse). Look for rating \< 3.5."  
        agent\_query \= regenerate\_query(user\_query, hint)  
        result \= elastic\_mcp.run\_esql\_query(agent\_query)

### **Empty Result Set**

**Symptom:** Query valid, 0 rows. User: "There should be products."

**Root Cause:** Filters too tight (e.g., country="EU" misspelled as country="EUROPE").

**Fix:**

if result.rows\_count \=== 0 and result.error \=== None:  
    \# Fallback 1: Expand time window  
    suggestion \= "No Q1 data. Trying Q1-Q2..."  
    result \= retry\_with\_expanded\_window()  
      
    if result.rows\_count \=== 0:  
        \# Fallback 2: Remove regional filter  
        suggestion \= "No EU-only data. Showing all regions..."  
        result \= retry\_without\_regional\_filter()  
          
    if result.rows\_count \=== 0:  
        \# Give up, ask user  
        return {  
            "status": "no\_data",  
            "suggestion": suggestion,  
            "user\_prompt": "Would you like to broaden search (all products, all dates)?"  
        }

### **Timeout After 30 Seconds**

**Symptom:** Elastic MCP times out.

**Root Cause:** Query joins too many indices, aggregation too expensive.

**Fix:**

try:  
    result \= elastic\_mcp.run\_esql\_query(query, timeout\_ms=30000)  
except TimeoutError:  
    \# Degrade gracefully: suggest alternative  
    return {  
        "status": "timeout",  
        "suggestion": "Query too complex. Use dashboard instead.",  
        "dashboard\_link": "https://kibana.../app/dashboards/..."  
    }

### **Schema Hallucination**

**Symptom:** Agent invents column name: "WHERE sentiment\_score \> 0.5" (column doesn't exist).

**Root Cause:** LLM confidence too high on missing schema context.

**Fix:**

\# CRITICAL: Pre-populate schema context  
schema \= elastic\_mcp.get\_field\_names("products\_index")  
\# schema \= \["product\_id", "name", "price", "category", ...\]

prompt \= f"""  
You ONLY use these columns (no others):  
{schema}

User query: {user\_query}  
Generate query using ONLY these columns. If column not in list, REJECT.  
"""

\# If agent tries to use column not in schema:  
if query\_uses\_invalid\_column:  
    agent\_query \= regenerate\_query(constraint="ONLY use provided columns")

---

## **TESTING STRATEGY (4 Hours)**

### **Test Queries (Runbook)**

| Query | Expected Behavior | Pass Criteria |
| ----- | ----- | ----- |
| "Top 10 products by revenue last month" | Simple aggregation | Returns 10 rows, sorted correctly |
| "Which products declining reviews EU Q1?" | Regional \+ temporal filter | Confidence ≥80%, returns products with declining trend |
| "Average order value by country" | Multi-country grouping | No timeout, result \< 30s |
| "Weird query with typos" | Graceful degradation | Asks clarifying question or suggests correction |
| "Very old query (2020 data)" | Temporal edge case | Returns "No data for that period" instead of hallucinating |

### **Validation Checklist**

* \[ \] Query translation: ≥8/10 accuracy on sample queries  
* \[ \] Elastic MCP: Connection stable, no auth errors  
* \[ \] Reasoning: Insights grounded in data, no hallucinations  
* \[ \] Fallback: At least 2 retry strategies per failure mode  
* \[ \] Frontend: Chart renders, JSON exports, no 500 errors  
* \[ \] Latency: End-to-end \<5s for simple queries, \<15s complex

---

## **RESUME ANGLE**

**What This Proves**

1. **Semantic Search \+ Agentic Reasoning:** Can extract intent from ambiguous NL  
2. **Multi-Layer Orchestration:** Separate agents for translation vs. reasoning (best practices)  
3. **Enterprise Resilience:** Handles failures gracefully (timeouts, schema mismatches, empty results)  
4. **Structured Output:** Not just a chatbot; returns actionable insights \+ charts \+ audit logs  
5. **MCP Mastery:** Deep Elastic Agent Builder integration (not shallow demo)

**Pitch to Hiring Manager**

"Built autonomous business intelligence agent on Elastic \+ Gemini. Translated free-form questions into ES|QL queries with 85%+ accuracy, implemented 4-layer orchestration (translate → retrieve → reason → visualize), and solved the NL-to-SQL silent failure problem with semantic validation layer. Deployed to production with sub-5s latency. No SQL knowledge required."

---

## **GOTCHAS & PRE-SUBMISSION CHECKLIST**

### **Gotchas**

* ⚠️ **Elastic 9.2+ required** for Agent Builder MCP. Test connectivity on Day 1\.  
* ⚠️ **Schema must be pre-populated in prompt.** LLMs hallucinate columns without explicit list.  
* ⚠️ **ES|QL has different syntax than legacy Query DSL.** Ensure all queries use ES|QL.  
* ⚠️ **Timeout cascades.** If Elastic times out, agent keeps retrying forever. Add max\_retries=3.  
* ⚠️ **Chart.js is minimal.** Pre-build 3 chart types (bar, line, stat) and reuse.  
* ⚠️ **Google Cloud Agent Builder UI can be slow.** Use REST API for faster iteration.

### **Pre-Submission Checklist**

* \[ \] Elastic instance running 9.2+, sample data loaded  
* \[ \] MCP endpoint tested with cURL: `curl -H "Authorization: ApiKey ..." {MCP_URL}`  
* \[ \] Gemini API key configured in Cloud Run env  
* \[ \] React frontend deployed to Cloud Run OR Netlify  
* \[ \] 3-min demo video recorded: show 2 queries end-to-end  
* \[ \] README includes: setup steps, sample queries, expected latency  
* \[ \] GitHub repo public, Apache 2.0 license, no secrets in code  
* \[ \] Architecture diagram in repo root (ASCII or PNG)  
* \[ \] Devpost form filled: track (Elastic), description, video link, repo link

---

## **QUICK START (Cursor / Claude Code)**

\# Clone & setup  
git clone \<repo\>  
cd querymind  
python \-m venv venv && source venv/bin/activate  
pip install \-r requirements.txt

\# Set env vars  
export ELASTIC\_ENDPOINT="https://..."  
export ELASTIC\_API\_KEY="..."  
export GEMINI\_API\_KEY="..."

\# Run locally  
python main.py \--mode dev

\# Deploy  
gcloud run deploy querymind \\  
  \--source . \\  
  \--platform managed \\  
  \--region us-central1 \\  
  \--set-env-vars ELASTIC\_ENDPOINT=$ELASTIC\_ENDPOINT,GEMINI\_API\_KEY=$GEMINI\_API\_KEY

---

## **FINAL ESTIMATE**

**Realistic Timeline:**

* Setup & infrastructure: 4 hours  
* Query translation layer: 6 hours  
* Elastic MCP integration: 4 hours  
* Reasoning \+ output: 4 hours  
* Frontend: 4 hours  
* Testing \+ polish: 4 hours  
* **Total: 26 hours** (leaves 22 hours buffer)

**Risk Level:** LOW

Everything pre-built (MCP, Gemini 3, Elastic SDK). Main work \= prompt engineering \+ fallback logic.

**Win Probability:** HIGH

✅ Uses Elastic MCP directly (judges love this)  
 ✅ Closed-loop (query → insight)  
 ✅ Practical (real e-commerce use case)  
 ✅ Defensive (handles failures)  
 ✅ Demo-able (3 min video, live endpoint)

