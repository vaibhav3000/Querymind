# QueryMind

Natural Language Analytics and Intelligence powered by **Elasticsearch** (ES|QL) and **Google Gemini**.

QueryMind translates free-form natural language business questions into highly optimized ES|QL queries, runs them against your Elasticsearch indexes directly, and uses Gemini to analyze results and output structured JSON, markdown reports, and dynamic visualizations.

---

## Key Features

- **Layer 1: Intent Translation**: Gemini-powered translation from NL to ES|QL syntax with local schema validation to prevent column hallucination.
- **Layer 2: Elastic Execution**: Direct query execution against Elasticsearch clusters with automatic fallback strategies.
- **Layer 3: Reasoning Agent**: Structured insights, averages, key findings, and semantic validation to resolve silent query translation bugs.
- **Layer 4: Visual Output & Formatting**: Automatically builds Chart.js visualization configurations and formatted Markdown reports.
- **Demo Mode**: Built-in mock pipeline mode which bypasses Elastic and Gemini APIs, returning a realistic mock product dataset with 5 items for demonstration purposes.

---

## Installation & Setup

1. **Clone the repository and navigate into it**:
   ```bash
   cd QueryMind
   ```

2. **Create a virtual environment and activate it**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Unix/macOS:
   source venv/bin/activate
   ```

3. **Install the required dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the environment configuration**:
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and fill in the values:
   * `ELASTIC_ENDPOINT`: Elasticsearch cluster endpoint (default: `https://localhost:9200`)
   * `ELASTIC_API_KEY`: API Key with indices read/view metadata privileges.
   * `GEMINI_API_KEY`: Google Gemini API Key.
   * `KIBANA_URL`: Kibana cluster URL.
   * `MOCK_MODE`: Set to `true` to use the offline sandbox demo dataset.

---

## Running the Application

### Local Dev Server
Start the FastAPI server:
```bash
uvicorn main:app --port 8000
```
Open your browser and visit `http://127.0.0.1:8000/` to access the QueryMind Dashboard.

### Testing the API
You can run the integration test suite to verify the pipeline across 5 sample queries:
```bash
python test_pipeline.py
```

### Docker Deployment
Build and run the container locally:
```bash
# Build the image
docker build -t querymind .

# Run the container
docker run -p 8000:8000 --env-file .env querymind
```
