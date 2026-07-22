# QueryMind Expected Flow & Mock Pipeline Details

This document outlines the expected flow of work for the QueryMind application, which connects natural language business questions to Elasticsearch via ES|QL and Google Gemini. It also details the deeply integrated **Mock Pipeline** used for demonstration and offline testing.

## Expected Application Flow 

The QueryMind application processes queries through a robust 4-layer pipeline, accompanied by validation guardrails to ensure accuracy:

### Layer 1: Intent Translation (`QueryTranslationAgent`)
- Receives the free-form natural language query from the user.
- Utilizes Google Gemini to translate the intent into a syntactically correct ES|QL query.
- Employs strict "schema grounding": It restricts the query generation to a local schema map to prevent hallucinated index or column names.

### Layer 2: Elastic Execution (`ElasticMCPExecutor`)
- Takes the generated ES|QL query and triggers an execution request against the designated Elasticsearch cluster.
- Built-in failure recovery: If the query fails due to a schema mismatch (e.g., trying to query a non-existent field), this layer catches the error, retrieves the actual available fields from the index mapping, and signals the Translator to generate a revised query. Handled in a retry loop (up to 3 retries).

### Layer 3: Reasoning Agent (`ReasoningAgent`)
- Intercepts the raw `ElasticResult` data returned by Layer 2.
- Employs a secondary Gemini call to process the raw output, calculate statistics, and generate structured insights. 
- Performs **Semantic Consistency Validation**: for example, ensuring that if Gemini outputs that reviews are "declining," the actual numbers in the data are consistently poor (vs falsely identifying a 4.5/5 streak as declining).
- Automatically assigns a confidence score to its output.

### Layer 4: Output Formatting (`OutputFormatter` & Frontend)
- Evaluates the reasoning insights and orchestrates final deliverable formats.
- Produces clean Markdown reports, determines the correct data visualization structure (e.g., mapping line charts or bar charts), and returns a standard JSON envelope to the frontend UI (`ChartBuilder` handles Chart.js configurations).

### Cross-Layer Guardrails
- **Semantic Validator**: Analyzes if the logic matches the intent. For example, enforcing that "trend" queries must feature a `SORT` by a date field.
- **Fact Validator**: Intervenes to double-check AI responses against actual data, avoiding silent hallucinations.

---

## The Mock Pipeline (`MOCK_MODE=true`)

Because QueryMind processes live data and interacts with billable APIs (Elasticsearch, Gemini), it features a sophisticated, offline sandbox known as the "Mock Pipeline". This is enabled via setting `MOCK_MODE=true` in the `.env` file (parsed by `config.py`). 

When activated, the mock pipeline creates a deterministic, offline execution of the 4-layer flow by bypassing API requests and responding to specific keyword categorizations in queries. 

Here is exactly how the Mock Pipeline behaves across each layer.

### 1. Mocking the Translation Layer (`QueryTranslationAgent`)
When translating the user's natural language, the application categorizes intent by checking exact keywords in `user_query.lower()`:

- **Schema Mismatch Demo** (keywords: `sentiment`): Deliberately hallucinates an ES|QL query searching for a fake `sentiment_score` field. On a subsequent retry (where `available fields` is mentioned), it translates back to a safe fallback query.
- **Gibberish Demo** (keywords: `asdj`, `blah`, etc.): Returns a `QueryType.UNKNOWN` intent confidence with a generic product query.
- **Revenue queries** (keywords: `revenue`, `top`): Generates a specific ES|QL `orders_index` query summing `total_price` between dates to find the top 10 sellers.
- **Review/Declining queries** (keywords: `declining`, `reviews`): Generates a specific `reviews_index` query calculating average ratings over Q1. It also catches the `antarctica`/`aq` parameter to narrow the region filter dynamically.
- **AOV queries** (keywords: `average order value`, `aov`): Generates an ES|QL query extracting average order values per country.
- **Default Catch-all**: Translates to a simple `FROM products_index | LIMIT 10` lookup.

### 2. Mocking the Execution Layer (`ElasticMCPExecutor`)
Instead of hitting the HTTP `/_query` Elasticsearch endpoint, the executor parses the literal ES|QL text string sent to it and returns local dictionary arrays:

- **Handling the Hallucination**: If the query requests `sentiment_score`, it instantly returns a `QueryStatus.ERROR` stating `Unknown field sentiment_score`, injecting real fields back into the prompt. This triggers the real Layer 1 translation retry mechanic exactly as it works in production!
- **`orders_index` Data**:
  - If querying for country-based AOV, it returns 5 mocked country records (`US`, `DE`, `FR`, `GB`, `JP`) with values.
  - Otherwise, it returns 10 mocked products (like "SuperNova Wireless Headphones" and "QuantumX Mechanical Keyboard") with highly sorted `revenue` statistics.
- **`reviews_index` Data**: 
  - If the query string has `aq` (Antarctica filter), it deliberately returns 0 rows. This tests the application's "No Data" UI handling/Reasoning features.
  - Otherwise, it returns 6 realistic review objects documenting consecutive rating drops (e.g., dropping over 3 months from 4.2 to 2.1 in `DE`).
- **`products_index` Data**: Returns a static 3-item catalog result including prices and categories.

### 3. Mocking the Reasoning Layer (`ReasoningAgent`)
Instead of invoking Gemini Pro to interpret the returned JSON tables, the reasoner evaluates the user's query keywords one last time to inject predetermined, human-readable insights:

- **Revenue queries**: Pre-determines the key findings: `"SuperNova Wireless Headphones generated highest revenue of $95000.50"` and returns a `98%` confidence score.
- **Review queries**: Generates a dynamic interpretation depending on if the user queried the EU or Antarctica, noting that both SuperNova and ApexDrive items exhibit declining month-over-month ratings.
- **Product lookups**: Concludes that the catalog contains 3 items, explaining that the `sentiment` field requested was unavailable, so details were shown instead.
- **Empty queries**: Evaluates if the `elastic_result.rows` array is empty, dropping confidence to `0` and explaining that no data matched the criteria.

*Note: All Mock analyses are flagged rigorously, appending a `"Demo Dataset enabled"` warning to the `caveats` array output to ensure transparency in the UI.*