"""
QueryMind — Layer 3: Reasoning Agent
Uses Gemini Pro to interpret Elastic results and generate grounded insights.
"""
import json
import statistics
import asyncio
from typing import List, Dict, Any
import google.generativeai as genai
from config import config
from models.schemas import ReasoningResult, ElasticResult, ChartData, ChartType, ChartDataset



class ReasoningAgent:
    """
    Interprets raw Elastic results and generates structured insights.
    RULE: Never invent data. All statements must reference actual rows.
    """

    def __init__(self):
        genai.configure(api_key=config.gemini_api_key)
        self.model = genai.GenerativeModel(config.gemini_pro_model)

    def _build_reasoning_prompt(
        self,
        user_query: str,
        elastic_result: ElasticResult,
        esql_query: str
    ) -> str:
        # Truncate to first 50 rows for context window safety
        sample_rows = elastic_result.rows[:50]
        rows_text = json.dumps(sample_rows, indent=2)

        stats = self._compute_basic_stats(elastic_result.rows)

        return f"""SYSTEM:
You are a senior data analyst. Interpret Elasticsearch query results.
CRITICAL RULES:
1. NEVER invent data points. Every statement must reference actual values in QUERY RESULTS.
2. Be specific: quote actual numbers, product names, ratings.
3. If sample size is small (<10 rows), flag as low confidence.
4. Output ONLY valid JSON. No markdown, no explanation.

USER QUESTION: "{user_query}"

EXECUTED QUERY:
{esql_query}

QUERY RESULTS ({elastic_result.row_count} total rows, showing first {len(sample_rows)}):
{rows_text}

BASIC STATS:
{json.dumps(stats, indent=2)}

OUTPUT FORMAT (strict JSON, no other text):
{{
  "title": "<concise descriptive title>",
  "key_findings": [
    "<specific finding with actual data point>",
    "<specific finding with actual data point>",
    "<optional third finding>"
  ],
  "interpretation": "<2-3 sentence narrative grounded in data, with actual numbers>",
  "confidence": <0-100 based on: sample size, data freshness, query precision>,
  "caveats": [
    "<limitation 1>",
    "<limitation 2>"
  ],
  "recommended_action": "<optional: what to do based on findings>"
}}"""

    def _compute_basic_stats(self, rows: List[Dict]) -> Dict:
        """Pre-compute stats to help Gemini ground its analysis."""
        if not rows:
            return {"count": 0}

        stats = {"row_count": len(rows), "columns": list(rows[0].keys())}

        # Compute stats for numeric columns
        for col in rows[0].keys():
            values = [r[col] for r in rows if isinstance(r.get(col), (int, float))]
            if values:
                stats[f"{col}_stats"] = {
                    "min": min(values),
                    "max": max(values),
                    "mean": round(statistics.mean(values), 2),
                    "median": round(statistics.median(values), 2)
                }

        return stats

    async def analyze(
        self,
        user_query: str,
        elastic_result: ElasticResult,
        esql_query: str
    ) -> ReasoningResult:
        """Generate grounded insights from query results."""
        if config.mock_mode:
            query_lower = user_query.lower()
            
            # Check for orders index (Query 1: Top 10 products by revenue)
            if "revenue" in query_lower or "orders" in query_lower:
                return ReasoningResult(
                    title="Top 10 Products by Revenue",
                    key_findings=[
                        "SuperNova Wireless Headphones generated highest revenue of $95000.50",
                        "QuantumX Mechanical Keyboard generated second highest revenue of $82300.00",
                        "CoreBase Ergonomic Chair generated lowest revenue among top 10: $12400.00"
                    ],
                    interpretation="Top products are dominated by Audio and Accessories categories, with SuperNova Wireless Headphones leading the revenue list.",
                    confidence=98,
                    caveats=["Demo Dataset enabled"],
                    recommended_action="Increase advertising for top performing accessories."
                )
                
            # Check for reviews index (Query 2 & 3: Declining reviews)
            elif "declining" in query_lower or "reviews" in query_lower:
                region = "Antarctica" if "antarctica" in query_lower else "EU"
                return ReasoningResult(
                    title="Product Review Trend Analysis",
                    key_findings=[
                        "SuperNova Wireless Headphones avg rating declined from 4.2 in Jan to 2.1 in Mar (DE)",
                        "ApexDrive 1TB SSD avg rating declined from 3.8 in Feb to 3.0 in Mar (IT)",
                        "AeroDesk Ergonomic Mouse average rating is stable at 3.2 (NL)"
                    ],
                    interpretation=f"Both SuperNova Wireless Headphones and ApexDrive 1TB SSD exhibit declining ratings month-over-month. Checked for region: {region}.",
                    confidence=95,
                    caveats=["Demo Dataset enabled"],
                    recommended_action="Investigate headset firmware issues in Germany and SSD controller durability in Italy."
                )
                
            # Check for products index lookup (Query 4 retry or simple details)
            elif "sentiment" in query_lower or "products" in query_lower:
                return ReasoningResult(
                    title="Product Catalog Details",
                    key_findings=[
                        "Catalog contains 3 items across Audio and Accessories categories.",
                        "SuperNova Wireless Headphones price is $129.99",
                        "AeroDesk Ergonomic Mouse price is $49.99"
                    ],
                    interpretation="Product catalog list showing available inventory. Sentiment score was unavailable, showing details instead.",
                    confidence=85,
                    caveats=["Demo Dataset enabled", "Sentiment field not found, fall back to lookup"],
                    recommended_action="Add sentiment score column to products schema."
                )
                
            else:
                return ReasoningResult(
                    title="Product Review Analysis",
                    key_findings=[
                        "SuperNova Wireless Headphones lowest avg rating: 2.1/5 (DE)",
                        "ApexDrive 1TB SSD avg rating: 3.0/5 (IT)",
                        "AeroDesk Ergonomic Mouse highest avg rating: 3.2/5 (NL)"
                    ],
                    interpretation="Demo analysis generated from 5 realistic sample products.",
                    confidence=95,
                    caveats=["Demo Dataset enabled"],
                    recommended_action="Use real Elastic and Gemini APIs for production."
                )

        if not elastic_result.rows:
            return ReasoningResult(
                title="No Data Found",
                key_findings=["The query returned no results for the specified criteria."],
                interpretation="There is no data matching the specified filters. Consider broadening the time range or removing regional constraints.",
                confidence=0,
                caveats=["No data available for analysis"]
            )

        try:
            import logging
            logging.getLogger("uvicorn").info("GEMINI CALL: Reasoner")
            prompt = self._build_reasoning_prompt(user_query, elastic_result, esql_query)
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.2,
                        max_output_tokens=1024,
                        response_mime_type="application/json"
                    )
                )
            )

            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]

            parsed = json.loads(raw_text)

            # Semantic validation: if data says ratings are high but Gemini says "declining"
            confidence = self._validate_semantic_consistency(parsed, elastic_result)

            return ReasoningResult(
                title=parsed["title"],
                key_findings=parsed["key_findings"],
                interpretation=parsed["interpretation"],
                confidence=confidence,
                caveats=parsed.get("caveats", []),
                recommended_action=parsed.get("recommended_action")
            )

        except Exception as e:
            import traceback
            print(f"ReasoningAgent exception: {e}")
            traceback.print_exc()
            # Fallback: generate basic insight from stats
            return self._generate_fallback_insight(user_query, elastic_result)


    def _validate_semantic_consistency(
        self,
        parsed: Dict,
        elastic_result: ElasticResult
    ) -> int:
        """
        Cross-check: if query was for 'declining reviews',
        results should have low avg_rating. Flag if not.
        """
        confidence = parsed.get("confidence", 70)

        # Check if ratings data exists and aligns with 'declining' framing
        if elastic_result.rows:
            rating_col = next(
                (col for col in elastic_result.rows[0].keys() if "rating" in col.lower()),
                None
            )
            if rating_col:
                values = [
                    r[rating_col]
                    for r in elastic_result.rows
                    if isinstance(r.get(rating_col), (int, float))
                ]
                if not values:
                    return confidence
                
                avg_rating = statistics.mean(values)
                interpretation = parsed.get("interpretation", "").lower()
                
                # If Gemini says "declining" but avg rating is high → semantic mismatch
                if "declining" in interpretation and avg_rating > 4.0:
                    confidence = min(confidence, 50)
                    parsed["caveats"] = parsed.get("caveats", []) + [
                        f"Note: Average rating ({avg_rating:.1f}) is relatively high — 'declining' framing may not match data."
                    ]

        return confidence

    def _generate_fallback_insight(
        self,
        user_query: str,
        elastic_result: ElasticResult
    ) -> ReasoningResult:
        """Template-based fallback when Gemini call fails."""
        rows = elastic_result.rows
        stats = self._compute_basic_stats(rows)

        findings = [f"Retrieved {elastic_result.row_count} records matching query criteria."]

        # Add basic stat findings
        for key, val in stats.items():
            if isinstance(val, dict) and "mean" in val:
                col_name = key.replace("_stats", "")
                findings.append(
                    f"{col_name}: range {val['min']} – {val['max']}, average {val['mean']}"
                )

        return ReasoningResult(
            title=f"Results: {user_query[:50]}",
            key_findings=findings[:3],
            interpretation=f"Query returned {elastic_result.row_count} results in {elastic_result.execution_time_ms}ms. See raw data for details.",
            confidence=60,
            caveats=["AI reasoning unavailable — showing statistical summary only"]
        )


class ChartBuilder:
    """Converts Elastic result rows into Chart.js-compatible config."""

    COLORS = [
        "#60a5fa", "#34d399", "#f59e0b", "#f87171",
        "#a78bfa", "#fb7185", "#38bdf8", "#4ade80"
    ]

    def build_chart(
        self,
        rows: List[Dict],
        user_query: str,
        insight_title: str
    ) -> ChartData:
        """Auto-detect best chart type and build config."""
        try:
            if not rows:
                return None

            first_row = rows[0]
            cols = list(first_row.keys())
            numeric_cols = [c for c in cols if isinstance(first_row.get(c), (int, float))]
            text_cols = [c for c in cols if isinstance(first_row.get(c), str)]

            if not numeric_cols:
                return None

            # Pick best label column (product name, category, etc.)
            label_col = next(
                (c for c in text_cols if any(x in c.lower() for x in ["name", "product", "category", "country"])),
                text_cols[0] if text_cols else None
            )

            if not label_col:
                # Use index as label
                labels = [str(i) for i in range(len(rows))]
            else:
                labels = [str(r.get(label_col, i)) for i, r in enumerate(rows)]

            # Detect chart type
            query_lower = user_query.lower()
            if "trend" in query_lower or "over time" in query_lower or "monthly" in query_lower:
                chart_type = ChartType.LINE
            elif len(rows) <= 5 and "share" in query_lower:
                chart_type = ChartType.PIE
            else:
                chart_type = ChartType.BAR

            # Primary metric column
            value_col = next(
                (c for c in numeric_cols if any(x in c.lower() for x in ["avg", "rating", "count", "revenue", "value"])),
                numeric_cols[0]
            )

            chart_data_values = []
            for r in rows:
                val_raw = r.get(value_col, 0)
                try:
                    value = float(val_raw)
                except Exception:
                    value = 0.0
                chart_data_values.append(round(value, 2))

            datasets = [ChartDataset(
                label=value_col.replace("_", " ").title(),
                data=chart_data_values,
                backgroundColor=[self.COLORS[i % len(self.COLORS)] for i in range(len(rows))],
                borderColor="#60a5fa"
            )]

            labels = labels[:20]
            datasets[0].data = datasets[0].data[:20]

            return ChartData(
                type=chart_type,
                labels=labels,
                datasets=datasets,
                title=insight_title
            )
        except Exception:
            return None
