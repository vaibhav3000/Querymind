"""
QueryMind Configuration
All env vars and constants live here.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Call load_dotenv() before Config class definition to ensure defaults evaluate with env vars
load_dotenv()

@dataclass
class Config:
    # Elastic
    elastic_endpoint: str = os.getenv("ELASTIC_URL", "https://localhost:9200")
    elastic_api_key: str = os.getenv("ELASTIC_API_KEY", "")
    kibana_url: str = os.getenv("KIBANA_URL", "")

    # Gemini
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_flash_model: str = "gemini-2.5-flash"
    gemini_pro_model: str = "gemini-3.1-pro"

    # Query limits
    query_timeout_ms: int = 30000
    max_retries: int = 3
    max_results_limit: int = 1000

    # Confidence thresholds
    min_confidence: int = 60
    schema_confidence_threshold: int = 80

    mock_mode: bool = os.getenv("MOCK_MODE", "false").lower() == "true"

config = Config()
mock_mode = config.mock_mode

# Schema context - pre-loaded to prevent hallucination
SCHEMA_CONTEXT = {
    "products_index": {
        "fields": ["product_id", "name", "price", "category", "brand", "sku"],
        "description": "Product catalog with pricing and categorization"
    },
    "reviews_index": {
        "fields": ["review_id", "product_id", "rating", "text", "created_date", "country", "verified_purchase"],
        "description": "Customer reviews with ratings and regional data"
    },
    "orders_index": {
        "fields": ["order_id", "product_id", "quantity", "total_price", "order_date", "customer_id", "country", "status"],
        "description": "Order history with financial and regional data"
    }
}

REGION_MAPPINGS = {
    "EU": ["DE", "FR", "IT", "ES", "NL", "BE", "PT", "PL", "SE", "AT", "CH"],
    "NA": ["US", "CA", "MX"],
    "APAC": ["CN", "JP", "IN", "AU", "KR", "SG", "TH"],
    "LATAM": ["BR", "AR", "CO", "CL", "PE"]
}

DATE_RANGES = {
    "Q1": {"start": "2024-01-01", "end": "2024-03-31"},
    "Q2": {"start": "2024-04-01", "end": "2024-06-30"},
    "Q3": {"start": "2024-07-01", "end": "2024-09-30"},
    "Q4": {"start": "2024-10-01", "end": "2024-12-31"},
    "last_month": {"dynamic": True},
    "last_quarter": {"dynamic": True},
    "last_year": {"dynamic": True}
}
