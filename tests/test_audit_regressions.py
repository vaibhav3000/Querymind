import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

# Ensure sys.path includes root directory
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import app
from query_translator import QueryTranslationAgent
from elastic_executor import ElasticMCPExecutor
from models.schemas import TranslationResult, ParsedIntent, QueryType, ElasticResult, QueryStatus
from fact_validator import FactCheckResult


class TestAuditRegressions(unittest.TestCase):

    def test_env_example_supports_offline_smoke_runs(self):
        """1. .env.example offline default consistency for smoke runs."""
        env_example_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env.example"))
        self.assertTrue(os.path.exists(env_example_path), ".env.example file not found")
        
        with open(env_example_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        self.assertIn("MOCK_MODE=true", content, "MOCK_MODE should be true in .env.example")

    def test_requirements_include_template_dependency(self):
        """2. Required template dependency in requirements."""
        req_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "requirements.txt"))
        self.assertTrue(os.path.exists(req_path), "requirements.txt not found")
        
        with open(req_path, "r", encoding="utf-8") as f:
            content = f.read().lower()
            
        self.assertIn("jinja2", content, "jinja2 should be listed in requirements.txt")

    def test_schema_validation_allows_known_functions_and_aliases(self):
        """3. Schema validator acceptance of valid ES|QL aliases/functions."""
        agent = QueryTranslationAgent()
        
        # Mock TranslationResult with valid ES|QL query containing function SUM and alias revenue
        tr = TranslationResult(
            intent=ParsedIntent(
                metric="revenue",
                entity="products",
                query_type=QueryType.AGGREGATION,
                confidence=95
            ),
            indices=["orders_index"],
            esql_query="FROM orders_index | STATS revenue = SUM(total_price) BY product_id | LIMIT 10",
            confidence=95,
            schema_links={"revenue": "total_price"},
            warnings=[]
        )
        
        validated = agent._validate_schema(tr)
        
        # Verify confidence is not penalized (which drops it to 50 or less)
        self.assertGreater(validated.confidence, 50, "Confidence was penalized for valid ES|QL functions/aliases")
        # Verify warnings doesn't contain unknown field flags for 'revenue' or 'sum'
        unknown_warnings = [w for w in validated.warnings if "Unknown fields referenced" in w]
        self.assertEqual(len(unknown_warnings), 0, f"Got unknown fields warnings: {validated.warnings}")

    def test_remove_region_filter_preserves_non_region_predicates(self):
        """4. Region-filter fallback preserving non-region predicates."""
        executor = ElasticMCPExecutor()
        
        query = (
            "FROM reviews_index\n"
            "| WHERE rating < 3.5 AND country IN (\"AQ\") AND created_date >= \"2024-01-01\"\n"
            "| LIMIT 10"
        )
        
        cleaned = executor._remove_region_filter(query)
        
        # Check rating filter is preserved
        self.assertIn("rating < 3.5", cleaned)
        # Check date filter is preserved
        self.assertIn("created_date >= \"2024-01-01\"", cleaned)
        # Check country filter is removed
        self.assertNotIn("country IN", cleaned)
        self.assertNotIn("AQ", cleaned)
        
        # Check it retains valid WHERE clause syntax
        self.assertIn("WHERE", cleaned)

    def test_mock_mode_average_order_value_query_is_not_generic_catalog_fallback(self):
        """5. Mock-mode semantic correctness for AOV-by-country query."""
        with patch("config.config.mock_mode", True):
            with TestClient(app) as client:
                response = client.post("/query", json={"query": "Average order value by country", "include_raw": True})
                self.assertEqual(response.status_code, 200)
                
                data = response.json()
                # Check status and that it executed on orders_index, not products_index catalog
                self.assertEqual(data.get("status"), "success")
                
                raw_results = data.get("raw_results", [])
                self.assertTrue(len(raw_results) > 0, "No raw results returned")
                
                # Check that columns in results correspond to AOV aggregations by country
                first_row = raw_results[0]
                self.assertIn("country", first_row, "Expected 'country' in output rows")
                self.assertIn("avg_order_value", first_row, "Expected 'avg_order_value' in output rows")
                self.assertNotIn("price", first_row, "Should not return products catalog fields like 'price'")

    def test_fact_check_warning_details_exposed_in_api_responses(self):
        """6. Fact-check warning details exposed in API responses."""
        # Force FactValidator to return a failure and warning list
        mock_result = FactCheckResult(passed=False, warnings=["Hallucinated brand name 'MegaGlow'"])
        
        with patch("fact_validator.FactValidator.validate", return_value=mock_result):
            with TestClient(app) as client:
                response = client.post("/query", json={"query": "Top 10 products by revenue last month", "include_raw": True})
                self.assertEqual(response.status_code, 200)
                
                data = response.json()
                self.assertEqual(data.get("fact_check_passed"), False)
                self.assertIn("fact_check_warnings", data)
                self.assertIn("Hallucinated brand name 'MegaGlow'", data.get("fact_check_warnings"))


if __name__ == "__main__":
    unittest.main()
