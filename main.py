"""
QueryMind — Main FastAPI Application
Orchestrates the 4-layer pipeline: translate → execute → reason → output
"""
import time
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import json
import os
import logging

# Ensure logs directory exists
os.makedirs("logs", exist_ok=True)

# Custom formatter to highlight "QueryMind" in terminal with a solid yellow background and black text
class YellowHighlightFormatter(logging.Formatter):
    def format(self, record):
        formatted = super().format(record)
        return formatted.replace("QueryMind", "\x1b[30;43mQueryMind\x1b[0m")

# Setup console and file formatting
console_formatter = YellowHighlightFormatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

file_handler = logging.FileHandler(os.path.join("logs", "app.log"))
file_handler.setFormatter(file_formatter)

stream_handler = logging.StreamHandler()
stream_handler.setFormatter(console_formatter)

# Configure logger
logger = logging.getLogger("QueryMind")
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(stream_handler)

from agents.query_translator import QueryTranslationAgent
from agents.elastic_executor import ElasticMCPExecutor
from agents.reasoning_agent import ReasoningAgent, ChartBuilder
from agents.output_formatter import OutputFormatter
from models.schemas import QueryRequest, QueryMindResponse, QueryStatus, RetryAttempt, QueryType

from semantic_validator import SemanticValidator
from fact_validator import FactValidator
from config import config



# ─── App Lifecycle ────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize agents on startup
    app.state.translator = QueryTranslationAgent()
    app.state.executor = ElasticMCPExecutor()
    app.state.reasoner = ReasoningAgent()
    app.state.chart_builder = ChartBuilder()
    app.state.formatter = OutputFormatter()
    logger.info("QueryMind agents initialized")
    yield
    logger.info("QueryMind shutting down")


app = FastAPI(
    title="QueryMind API",
    description="Natural Language → Elasticsearch Intelligence",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ─── Frontend Root ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    with open("templates/index.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/schema")
async def get_schema():
    """Return available indices and fields for frontend display."""
    return app.state.translator.get_schema_summary()


# ─── Main Query Endpoint ──────────────────────────────────────────────────────

@app.post("/query", response_model=QueryMindResponse)
async def run_query(request: QueryRequest):
    """
    Full pipeline: NL query → ES|QL → results → insights → visualization.
    Includes validation retries, semantic checker, and fact validator.
    """
    ENABLE_REASONING = False
    pipeline_start = time.monotonic()
    retries = 0
    retry_history = []

    current_query = request.query
    translation = None
    elastic_result = None

    try:
        # Run translation & execution loop up to 3 retries (4 total attempts)
        for attempt in range(4):
            # ── Layer 1: Translate ────────────────────────────────────────────────
            logger.info("STEP 1: Translation")
            translation = await app.state.translator.translate(
                user_query=current_query, 
                original_query=request.query,
                model_name=request.model
            )

            # ── Layer 2: Execute ──────────────────────────────────────────────────
            logger.info("STEP 2: Execution")
            elastic_result = await app.state.executor.execute_with_fallbacks(translation)

            # Timeout check: break immediately
            if elastic_result.status == QueryStatus.TIMEOUT:
                logger.warning(f"Query timed out on attempt {attempt}. Breaking retry loop.")
                retry_history.append(RetryAttempt(
                    attempt=attempt,
                    error="Query execution timed out.",
                    action_taken="None (Timeout early break)"
                ))
                break

            # Semantic validation
            semantic_val = SemanticValidator()
            query_type = translation.intent.query_type if (translation and translation.intent) else QueryType.UNKNOWN
            val_res = semantic_val.validate(
                user_query=request.query,
                query_type=query_type,
                esql_query=translation.esql_query if translation else ""
            )
            semantic_success = val_res.is_valid
            semantic_reason = val_res.reason or ""


            # Check for failure states
            has_schema_mismatch = (
                elastic_result.status == QueryStatus.ERROR
                and "Available fields:" in (elastic_result.suggestion or "")
            )
            has_semantic_failure = not semantic_success

            # If clean, break loop
            if not has_schema_mismatch and not has_semantic_failure:
                break

            # Prepare retry if budget remains
            if attempt >= 3:
                logger.warning("Max pipeline retries reached.")
                break

            if has_schema_mismatch:
                error_msg = f"Schema mismatch: {elastic_result.error_message}"
                action = "Augmented translation query with real schema fields suggestion."
                current_query = f"{request.query} [Available fields: {elastic_result.suggestion}]"
            else:
                error_msg = f"Semantic validation failed: {semantic_reason}"
                action = f"Enforced validation guideline: {semantic_reason}."
                current_query = f"{request.query} [VALIDATION REMINDER: Trend query must sort by created_date/order_date/date to analyze decline/increase.]"

            retry_history.append(RetryAttempt(
                attempt=attempt,
                error=error_msg,
                action_taken=action
            ))
            retries += 1
            logger.info(f"Pipeline retry {retries}: query = {current_query}")

        # ── Layer 3: Reason ───────────────────────────────────────────────────
        logger.info("STEP 3: Reasoning (Skipped temporarily)")
        insight = None
        if ENABLE_REASONING and elastic_result:
            insight = await app.state.reasoner.analyze(
                user_query=request.query,
                elastic_result=elastic_result,
                esql_query=translation.esql_query if translation else ""
            )

        # ── Fact Validation ───────────────────────────────────────────────────
        fact_val = FactValidator()
        fact_verified = True
        fact_warnings = []
        if insight and elastic_result:
            fact_res = fact_val.validate(
                findings=insight.key_findings or [],
                interpretation=insight.interpretation or "",
                rows=elastic_result.rows or []
            )
            fact_verified = fact_res.passed
            fact_warnings = fact_res.warnings
        fact_status = "✓ Findings verified" if fact_verified else "⚠️ Verification Warning"

        # ── Build Chart ───────────────────────────────────────────────────────
        chart = None
        if elastic_result and elastic_result.rows:
            chart = app.state.chart_builder.build_chart(
                rows=elastic_result.rows,
                user_query=request.query,
                insight_title=insight.title if insight else ""
            )

        # ── Layer 4: Output ───────────────────────────────────────────────────
        logger.info("STEP 4: Formatting")
        total_ms = int((time.monotonic() - pipeline_start) * 1000)
        response = app.state.formatter.build_response(
            user_query=request.query,
            translation=translation,
            elastic_result=elastic_result,
            insight=insight,
            chart=chart,
            total_time_ms=total_ms,
            retries=retries,
            retry_history=retry_history,
            fact_status=fact_status,
            fact_check_passed=fact_verified,
            fact_check_warnings=fact_warnings
        )

        import os, json
        os.makedirs("logs", exist_ok=True)
        with open("logs/evaluation_dataset.jsonl", "a") as f:
            log_entry = {
                "query": request.query,
                "generated_esql": translation.esql_query if translation else "",
                "execution_success": elastic_result.status == QueryStatus.SUCCESS if elastic_result else False,
                "insight_title": insight.title if insight else ""
            }
            f.write(json.dumps(log_entry) + "\n")

        if not request.include_raw:
            response.raw_results = []

        return response


    except Exception as e:
        import traceback
        traceback.print_exc()
        error_str = str(e)
        if "429" in error_str:
            raise HTTPException(status_code=429, detail="Gemini Quota Exceeded. Please wait for the rate limit to reset.")
        raise HTTPException(status_code=500, detail=f"Pipeline error: {error_str}")


# ─── Sample Queries Endpoint ──────────────────────────────────────────────────

@app.get("/samples")
async def get_sample_queries():
    """Return sample queries for the UI."""
    return {
        "samples": [
            "Which products have declining reviews in EU Q1?",
            "Top 10 products by revenue last month",
            "Average order value by country",
            "Products with less than 3 star rating in Germany",
            "Most reviewed products in APAC this quarter"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
