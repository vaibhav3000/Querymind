"""
QueryMind Data Schemas
Pydantic models for type safety throughout the pipeline.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from enum import Enum


class QueryStatus(str, Enum):
    SUCCESS = "success"
    NO_DATA = "no_data"
    ERROR = "error"
    TIMEOUT = "timeout"
    FALLBACK = "fallback"


class QueryType(str, Enum):
    AGGREGATION = "aggregation"
    TREND = "trend"
    COMPARISON = "comparison"
    LOOKUP = "lookup"
    UNKNOWN = "unknown"


class ChartType(str, Enum):
    BAR = "bar"
    LINE = "line"
    PIE = "pie"
    STAT = "stat"
    TABLE = "table"


# ─── Layer 1: Query Translation ───────────────────────────────────────────────

class RetryAttempt(BaseModel):
    attempt: int
    error: str
    action_taken: Optional[str] = None


class ParsedIntent(BaseModel):
    metric: str                         # e.g. "reviews", "revenue", "orders"
    entity: str                         # e.g. "products", "customers"
    filters: Dict[str, Any] = {}        # e.g. {"region": "EU", "quarter": "Q1"}
    direction: Optional[str] = None     # "declining", "increasing", "top", "bottom"
    time_range: Optional[Dict] = None
    query_type: QueryType = QueryType.UNKNOWN
    confidence: int = 0



class TranslationResult(BaseModel):
    intent: ParsedIntent
    indices: List[str]
    esql_query: str
    confidence: int
    schema_links: Dict[str, str] = {}   # user_term -> actual_field
    warnings: List[str] = []


# ─── Layer 2: Elastic Execution ───────────────────────────────────────────────

class ElasticRow(BaseModel):
    data: Dict[str, Any]


class ElasticResult(BaseModel):
    status: QueryStatus
    rows: List[Dict[str, Any]] = []
    row_count: int = 0
    execution_time_ms: int = 0
    indices_used: List[str] = []
    error_message: Optional[str] = None
    suggestion: Optional[str] = None
    fallback_applied: bool = False
    fallback_description: Optional[str] = None
    fallback_distance: int = 0



# ─── Layer 3: Reasoning ───────────────────────────────────────────────────────

class KeyFinding(BaseModel):
    finding: str
    data_point: Optional[str] = None
    significance: str = "medium"  # low, medium, high


class ReasoningResult(BaseModel):
    title: str
    key_findings: List[str]
    interpretation: str
    confidence: int
    caveats: List[str] = []
    recommended_action: Optional[str] = None


# ─── Layer 4: Output ─────────────────────────────────────────────────────────

class ChartDataset(BaseModel):
    label: str
    data: List[float]
    backgroundColor: Optional[List[str]] = None
    borderColor: Optional[str] = None


class ChartData(BaseModel):
    type: ChartType
    labels: List[str]
    datasets: List[ChartDataset]
    title: Optional[str] = None


class AuditLog(BaseModel):
    original_query: str
    schema_links: Dict[str, str]
    indices_searched: List[str]
    esql_generated: str
    execution_time_ms: int
    fallback_applied: bool
    fallback_description: Optional[str]
    retries: int = 0
    retry_history: List[RetryAttempt] = []
    pipeline_stage: str = "init"
    failure_reason: Optional[str] = None
    fallback_distance: int = 0
    confidence: int
    query_type: Optional[QueryType] = None


class QueryMindResponse(BaseModel):
    query: str
    status: QueryStatus
    insight: Optional[ReasoningResult] = None
    visualization: Optional[ChartData] = None
    raw_results: List[Dict[str, Any]] = []
    markdown_report: Optional[str] = None
    audit_log: Optional[AuditLog] = None
    error_message: Optional[str] = None
    fact_check_passed: Optional[bool] = None
    fact_check_warnings: List[str] = []
    query_type: Optional[QueryType] = None
    fact_status: Optional[str] = None
    fallback_distance: int = 0
    retries_used: int = 0




# ─── API Request/Response ─────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500, description="Natural language query")
    max_results: int = Field(default=10, ge=1, le=100)
    include_raw: bool = False
    stream: bool = False
    model: Optional[str] = None
