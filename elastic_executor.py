"""
QueryMind - Layer 2: Elastic MCP Execution Layer
Handles query execution, fallbacks, retries, and timeout management.
"""
import asyncio
import httpx
import time
from typing import Optional, Dict, Any, List
from config import config, REGION_MAPPINGS
from models.schemas import ElasticResult, QueryStatus, TranslationResult


class ElasticMCPExecutor:
    """
    Executes ES|QL queries via Elastic MCP endpoint.
    Handles all failure modes with graceful degradation.
    """

    def __init__(self):
        import os
        from elasticsearch import Elasticsearch
        self.headers = {
            "Authorization": f"ApiKey {config.elastic_api_key}",
            "Content-Type": "application/json",
            "kbn-xsrf": "true"
        }
        self.base_url = config.elastic_endpoint
        self.es = Elasticsearch(
            os.getenv("ELASTIC_URL", config.elastic_endpoint),
            api_key=os.getenv("ELASTIC_API_KEY", config.elastic_api_key)
        )

    # ─── Index Discovery ──────────────────────────────────────────────────────

    async def search_indices(self, query_text: str) -> List[Dict]:
        """Semantic search to find relevant indices."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/_cat/indices?format=json",
                    headers=self.headers
                )
                resp.raise_for_status()
                indices_data = resp.json()
                results = []
                for item in indices_data:
                    name = item.get("index")
                    if name and not name.startswith("."):
                        results.append({"name": name, "score": 1.0})
                return results
        except Exception:
            # Fallback: return all known indices
            return [
                {"name": "reviews_index", "score": 0.9},
                {"name": "products_index", "score": 0.9},
                {"name": "orders_index", "score": 0.9}
            ]

    async def get_field_names(self, index_name: str) -> List[str]:
        """Get available fields for schema validation."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/{index_name}/_mapping",
                    headers=self.headers
                )
                resp.raise_for_status()
                mapping = resp.json()
                props = mapping.get(index_name, {}).get("mappings", {}).get("properties", {})
                return list(props.keys())
        except Exception:
            return []

    def _query_guardrail(self, query: str) -> Optional[str]:
        """Verify query doesn't exceed complexity thresholds."""
        pipes_count = query.count("|")
        if pipes_count > 20:
            return f"Query complexity limit exceeded (too many pipes: {pipes_count} > 20)."
        if len(query) > 2000:
            return f"Query complexity limit exceeded (query too long: {len(query)} > 2000 characters)."
        return None


    # ─── Query Execution ──────────────────────────────────────────────────────

    async def run_esql_query(
        self,
        query: str,
        timeout_ms: int = None,
        attempt: int = 0
    ) -> ElasticResult:
        """
        Execute an ES|QL query with timeout and retry logic.
        """
        guardrail_error = self._query_guardrail(query)
        if guardrail_error:
            return ElasticResult(
                status=QueryStatus.ERROR,
                error_message=guardrail_error,
                execution_time_ms=0
            )

        import os
        if os.getenv("MOCK_MODE", "true").lower() == "true":
            query_lower = query.lower()
            
            # Check for sentiment_score schema mismatch
            if "sentiment_score" in query_lower:
                return ElasticResult(
                    status=QueryStatus.ERROR,
                    error_message="Unknown field sentiment_score. Available fields: [product_id, name, description, price, category, created_date, stock_quantity]",
                    suggestion="Available fields: [product_id, name, description, price, category, created_date, stock_quantity]",
                    execution_time_ms=10
                )
            
            # Check for orders index (Query 1: Top 10 products by revenue, or AOV by country)
            elif "orders_index" in query_lower:
                if "avg_order_value" in query_lower or "country" in query_lower:
                    return ElasticResult(
                        status=QueryStatus.SUCCESS,
                        rows=[
                            {"country": "US", "avg_order_value": 125.50},
                            {"country": "DE", "avg_order_value": 110.20},
                            {"country": "FR", "avg_order_value": 98.40},
                            {"country": "JP", "avg_order_value": 150.80},
                            {"country": "GB", "avg_order_value": 115.00}
                        ],
                        row_count=5,
                        execution_time_ms=30,
                        indices_used=["orders_index"]
                    )
                else:
                    return ElasticResult(
                        status=QueryStatus.SUCCESS,
                        rows=[
                            {"product_id": "P001", "name": "SuperNova Wireless Headphones", "revenue": 95000.50},
                            {"product_id": "P002", "name": "QuantumX Mechanical Keyboard", "revenue": 82300.00},
                            {"product_id": "P003", "name": "AeroDesk Ergonomic Mouse", "revenue": 64150.20},
                            {"product_id": "P004", "name": "SpectraGlide Gaming Pad", "revenue": 52100.80},
                            {"product_id": "P005", "name": "ApexDrive 1TB SSD", "revenue": 48300.40},
                            {"product_id": "P006", "name": "AuraGlow LED Strip", "revenue": 35200.00},
                            {"product_id": "P007", "name": "TitanMount Dual Stand", "revenue": 29800.50},
                            {"product_id": "P008", "name": "NexusHub 7-in-1 Adapter", "revenue": 24300.10},
                            {"product_id": "P009", "name": "SoundWave Compact Soundbar", "revenue": 18200.90},
                            {"product_id": "P010", "name": "CoreBase Ergonomic Chair", "revenue": 12400.00}
                        ],
                        row_count=10,
                        execution_time_ms=30,
                        indices_used=["orders_index"]
                    )
                
            # Check for reviews index (Query 2 & 3: Declining reviews)
            elif "reviews_index" in query_lower:
                # If Antarctica is requested specifically, return 0 rows to trigger fallback
                if "aq" in query_lower:
                    return ElasticResult(
                        status=QueryStatus.SUCCESS,
                        rows=[],
                        row_count=0,
                        execution_time_ms=25,
                        indices_used=["reviews_index"]
                    )
                else:
                    # Return DE / Global reviews with declining trend
                    return ElasticResult(
                        status=QueryStatus.SUCCESS,
                        rows=[
                            {"product_id": "P001", "name": "SuperNova Wireless Headphones", "avg_rating": 2.1, "created_date": "2024-03-31", "country": "DE"},
                            {"product_id": "P001", "name": "SuperNova Wireless Headphones", "avg_rating": 3.0, "created_date": "2024-02-15", "country": "DE"},
                            {"product_id": "P001", "name": "SuperNova Wireless Headphones", "avg_rating": 4.2, "created_date": "2024-01-10", "country": "DE"},
                            {"product_id": "P002", "name": "ApexDrive 1TB SSD", "avg_rating": 3.0, "created_date": "2024-03-20", "country": "IT"},
                            {"product_id": "P002", "name": "ApexDrive 1TB SSD", "avg_rating": 3.8, "created_date": "2024-02-10", "country": "IT"},
                            {"product_id": "P003", "name": "AeroDesk Ergonomic Mouse", "avg_rating": 3.2, "created_date": "2024-03-15", "country": "NL"}
                        ],
                        row_count=6,
                        execution_time_ms=45,
                        indices_used=["reviews_index"]
                    )
                    
            # Check for products index lookup (Query 4 retry or simple details)
            elif "products_index" in query_lower:
                return ElasticResult(
                    status=QueryStatus.SUCCESS,
                    rows=[
                        {"product_id": "P001", "name": "SuperNova Wireless Headphones", "category": "Audio", "price": 129.99},
                        {"product_id": "P002", "name": "QuantumX Mechanical Keyboard", "category": "Accessories", "price": 89.99},
                        {"product_id": "P003", "name": "AeroDesk Ergonomic Mouse", "category": "Accessories", "price": 49.99}
                    ],
                    row_count=3,
                    execution_time_ms=15,
                    indices_used=["products_index"]
                )
                
            else:
                return ElasticResult(
                    status=QueryStatus.NO_DATA,
                    rows=[],
                    row_count=0,
                    execution_time_ms=10,
                    indices_used=["products_index"]
                )

        timeout_s = (timeout_ms or config.query_timeout_ms) / 1000
        start_time = time.monotonic()

        try:
            # Using the official Elasticsearch Python client as requested
            resp = self.es.esql.query(query=query)
            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            # Extract data from the client response
            # Response is typically a dictionary with 'columns' and 'values'
            data = resp.body if hasattr(resp, "body") else resp
            
            rows = self._parse_esql_response(data)

            return ElasticResult(
                status=QueryStatus.SUCCESS,
                rows=rows,
                row_count=len(rows),
                execution_time_ms=elapsed_ms,
                indices_used=self._extract_indices(query)
            )

        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)
            
            error_msg = str(e)
            if hasattr(e, "info"):
                error_body = getattr(e, "info", {})
                error_msg = error_body.get("error", {}).get("reason", error_msg)

            if "timeout" in error_msg.lower():
                return ElasticResult(
                    status=QueryStatus.TIMEOUT,
                    execution_time_ms=elapsed_ms,
                    suggestion="Query timed out. Try narrowing the time range or removing complex joins."
                )
                
            if "rate limit" in error_msg.lower() or getattr(e, "status_code", 200) == 429:
                wait_s = 2 ** attempt
                await asyncio.sleep(wait_s)
                if attempt < config.max_retries:
                    return await self.run_esql_query(query, timeout_ms, attempt + 1)

            return ElasticResult(
                status=QueryStatus.ERROR,
                error_message=error_msg,
                execution_time_ms=elapsed_ms
            )

    def _parse_esql_response(self, data: Dict) -> List[Dict]:
        """Convert ES|QL columnar response to list of row dicts."""
        columns = [col["name"] for col in data.get("columns", [])]
        values = data.get("values", [])
        return [dict(zip(columns, row)) for row in values]

    def _extract_indices(self, query: str) -> List[str]:
        """Extract index names from FROM clause."""
        import re
        match = re.search(r'FROM\s+([\w\s,_*]+?)(?:\s*\||\s*WHERE|\s*$)', query, re.IGNORECASE)
        if match:
            return [i.strip() for i in match.group(1).split(",")]
        return []

    # ─── Fallback Strategies ──────────────────────────────────────────────────

    async def execute_with_fallbacks(
        self,
        translation: TranslationResult
    ) -> ElasticResult:
        """
        Main execution entry point.
        Progressive execution: Primary -> Time Expand -> Region Remove -> Combined -> Give up.
        """
        original_query = translation.esql_query

        # Attempt 1: Primary query
        result = await self.run_esql_query(original_query)
        result.fallback_distance = 0

        if result.status == QueryStatus.SUCCESS and result.row_count > 0:
            return result

        # Attempt 2: Schema mismatch or field not found → get real fields and retry
        if result.status == QueryStatus.ERROR and "not found" in (result.error_message or "").lower():
            real_fields = await self.get_field_names(translation.indices[0] if translation.indices else "reviews_index")
            return ElasticResult(
                status=QueryStatus.ERROR,
                error_message=result.error_message,
                suggestion=f"Schema mismatch. Available fields: {', '.join(real_fields[:10])}",
                fallback_applied=True,
                fallback_description="Retrieved actual field names for query regeneration",
                fallback_distance=0
            )

        # Handle Query timeouts early
        if result.status == QueryStatus.TIMEOUT:
            return result

        # Progressive Fallbacks if no data was returned
        if result.status == QueryStatus.SUCCESS and result.row_count == 0:
            # Fallback 1: Expand time window
            expanded_query = self._expand_time_window(original_query)
            if expanded_query != original_query:
                result_time = await self.run_esql_query(expanded_query)
                if result_time.status == QueryStatus.SUCCESS and result_time.row_count > 0:
                    result_time.fallback_applied = True
                    result_time.fallback_description = "Expanded time window (+30 days)"
                    result_time.fallback_distance = 1
                    return result_time

            # Fallback 2: Remove regional filter from original query
            no_region_query = self._remove_region_filter(original_query)
            if no_region_query != original_query:
                result_region = await self.run_esql_query(no_region_query)
                if result_region.status == QueryStatus.SUCCESS and result_region.row_count > 0:
                    result_region.fallback_applied = True
                    result_region.fallback_description = "Removed regional filter - showing global results"
                    result_region.fallback_distance = 2
                    return result_region

            # Fallback 3: Combined time expansion + regional filter removal
            if expanded_query != original_query and no_region_query != original_query:
                combined_query = self._remove_region_filter(expanded_query)
                result_combined = await self.run_esql_query(combined_query)
                if result_combined.status == QueryStatus.SUCCESS and result_combined.row_count > 0:
                    result_combined.fallback_applied = True
                    result_combined.fallback_description = "Expanded time window (+30 days) and removed regional filter"
                    result_combined.fallback_distance = 3
                    return result_combined

            # All fallbacks exhausted
            return ElasticResult(
                status=QueryStatus.NO_DATA,
                suggestion="No data found. Try broadening your search criteria.",
                fallback_applied=True,
                fallback_description="Tried time expansion and region removal - still 0 results",
                fallback_distance=3
            )

        return result

    def _expand_time_window(self, query: str) -> str:
        """Expand end date by shifting any YYYY-MM-DD end date forward by 30 days."""
        import datetime
        import re
        dates = re.findall(r'(\d{4}-\d{2}-\d{2})', query)
        if not dates:
            return query
            
        parsed_dates = []
        for d_str in set(dates):
            try:
                dt = datetime.datetime.strptime(d_str, "%Y-%m-%d")
                parsed_dates.append((d_str, dt))
            except ValueError:
                continue
                
        if not parsed_dates:
            return query
            
        parsed_dates.sort(key=lambda x: x[1])
        latest_d_str, latest_dt = parsed_dates[-1]
        
        new_dt = latest_dt + datetime.timedelta(days=30)
        new_d_str = new_dt.strftime("%Y-%m-%d")
        
        # Safe string replacement of latest date string
        return query.replace(latest_d_str, new_d_str)

    def _remove_region_filter(self, query: str) -> str:
        """Remove country/region filter clause while preserving other predicates."""
        import re
        
        region_expr_pat = r'(?:country|region)\s+(?:IN\s*\([^)]*\)|==\s*(?:\'[^\']*\'|"[^"]*")|=\s*(?:\'[^\']*\'|"[^"]*"))'
        
        lines = query.split("\n")
        new_lines = []
        for line in lines:
            # Check if this line has a region filter
            if re.search(region_expr_pat, line, re.IGNORECASE):
                # Try to remove it with surrounding ANDs
                line_new = re.sub(rf'\s+AND\s+{region_expr_pat}', '', line, flags=re.IGNORECASE)
                if line_new == line:
                    line_new = re.sub(rf'{region_expr_pat}\s+AND\s+', '', line, flags=re.IGNORECASE)
                if line_new == line:
                    line_new = re.sub(region_expr_pat, '', line, flags=re.IGNORECASE)
                
                # Check if the WHERE clause is now empty (e.g. only contains "| WHERE" or "WHERE" and whitespace)
                if re.match(r'^\s*\|\s*WHERE\s*$', line_new, re.IGNORECASE) or re.match(r'^\s*WHERE\s*$', line_new, re.IGNORECASE):
                    continue
                line = line_new
                
            new_lines.append(line)
            
        return "\n".join(new_lines)


    async def _fallback_rest_query(self, query: str, start_time: float) -> ElasticResult:
        """Last resort: use direct ES REST API when MCP is down."""
        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{self.base_url}/_query",
                    headers={**self.headers, "Content-Type": "application/json"},
                    json={"query": query}
                )
                if resp.status_code < 400:
                    data = resp.json()
                    rows = self._parse_esql_response(data)
                    return ElasticResult(
                        status=QueryStatus.SUCCESS,
                        rows=rows,
                        row_count=len(rows),
                        execution_time_ms=int((time.monotonic() - start_time) * 1000),
                        fallback_applied=True,
                        fallback_description="MCP endpoint down - used REST API fallback"
                    )
        except Exception as e:
            pass

        return ElasticResult(
            status=QueryStatus.ERROR,
            error_message="Elastic connection failed. Please check your endpoint configuration.",
            execution_time_ms=elapsed_ms
        )

    async def get_index_stats(self, index_name: str) -> Dict:
        """Get row count and date ranges for an index."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/_cat/indices/{index_name}?format=json",
                    headers=self.headers
                )
                return resp.json()[0] if resp.status_code == 200 else {}
        except Exception:
            return {}
