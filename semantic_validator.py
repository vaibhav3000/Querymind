"""
QueryMind - Semantic Validator Layer
Classifies user queries and validates generated ES|QL structures.
"""
import re
from typing import Optional
from pydantic import BaseModel
from schemas import QueryType

class ValidationResult(BaseModel):
    is_valid: bool
    reason: Optional[str] = None
    hint: Optional[str] = None

class SemanticValidator:
    """
    Validates that the generated ES|QL aligns semantically with user intent and query type.
    """

    def classify_query(self, user_query: str) -> QueryType:
        """Classify user query into one of the QueryType categories."""
        q = user_query.lower()
        
        # Unrecognized check (gibberish or unrecognized search)
        if len(q.split()) < 3 or "asdj" in q or "blah" in q or "xyz" in q:
            return QueryType.UNKNOWN
            
        # Trend checking
        trend_keywords = [
            "declining", "increasing", "trend", "over time", "monthly", "weekly",
            "daily", "quarterly", "yearly", "change over", "growth", "decline",
            "rise", "fall", "trends", "historical", "over Q", "over month"
        ]
        if any(kw in q for kw in trend_keywords):
            return QueryType.TREND
            
        # Comparison checking
        comparison_keywords = [
            "compare", "vs", "versus", "difference", "compared to", "compared with",
            "split by", "comparison"
        ]
        if any(kw in q for kw in comparison_keywords):
            return QueryType.COMPARISON
            
        # Aggregation checking
        aggregation_keywords = [
            "sum", "average", "avg", "mean", "max", "min", "total", "revenue",
            "count", "most", "least", "top", "bottom", "highest", "lowest", "aov", "stats"
        ]
        if any(kw in q for kw in aggregation_keywords):
            return QueryType.AGGREGATION
            
        # Lookup checking
        lookup_keywords = [
            "what is", "find", "show", "get", "list", "where", "select", "details"
        ]
        if any(kw in q for kw in lookup_keywords):
            return QueryType.LOOKUP
            
        return QueryType.UNKNOWN

    def validate(
        self,
        user_query: str,
        query_type: QueryType,
        esql_query: str
    ) -> ValidationResult:
        """
        Validate the generated ES|QL against the classified query type.
        """
        esql_lower = esql_query.lower()
        
        if query_type == QueryType.UNKNOWN:
            return ValidationResult(
                is_valid=False,
                reason="Query classification could not determine a valid intent category.",
                hint="Please clarify your query by specifying if you want a trend, top items, or a lookup."
            )
            
        if query_type == QueryType.TREND:
            # Level 1 check: Date field, grouping, and stats
            date_fields = ["created_date", "order_date", "date"]
            has_date_field = any(df in esql_lower for df in date_fields)
            has_stats = "stats" in esql_lower
            has_by = "by" in esql_lower
            
            if not (has_date_field and has_stats and has_by):
                return ValidationResult(
                    is_valid=False,
                    reason="Trend query lacks date fields or statistical grouping.",
                    hint="Need a trend comparison over time. Use temporal grouping like 'STATS ... BY created_date' or 'order_date', not a static threshold filter."
                )
                
            # Level 2 check: Sorting or window function comparison
            has_sort = "sort" in esql_lower
            has_window = any(wf in esql_lower for wf in ["lag", "moving_avg"])
            
            # Make sure we sort by date to compute a trend
            sorts_by_date = False
            if has_sort:
                for df in date_fields:
                    if f"sort {df}" in esql_lower or f"sort  {df}" in esql_lower:
                        sorts_by_date = True
                        break
            
            if not (sorts_by_date or has_window):
                return ValidationResult(
                    is_valid=False,
                    reason="Trend query has grouping but lacks sorting by date or window comparison.",
                    hint="Ensure you sort the aggregated values by the date field (e.g. '| SORT created_date ASC') or use a window function to show sequence."
                )
                
        elif query_type == QueryType.AGGREGATION:
            # Must contain stats/aggregation functions
            has_agg_func = any(f in esql_lower for f in ["sum", "average", "avg", "count", "min", "max", "stats"])
            if not has_agg_func:
                return ValidationResult(
                    is_valid=False,
                    reason="Aggregation query is missing statistical aggregation functions (SUM, AVERAGE, COUNT).",
                    hint="Use statistical operations to compute the metric, e.g. 'STATS revenue = SUM(total_price)'."
                )
                
        elif query_type == QueryType.COMPARISON:
            # Must check for grouping (BY) or comparison filters
            has_by = "by" in esql_lower
            has_in = "in" in esql_lower or "or" in esql_lower or "==" in esql_lower or "=" in esql_lower
            if not (has_by or has_in):
                return ValidationResult(
                    is_valid=False,
                    reason="Comparison query is missing division/grouping parameters (e.g., BY country) or comparative filters.",
                    hint="Incorporate grouping (e.g. '| STATS ... BY country') or specific comparison filters (e.g. 'country IN (\"US\", \"DE\")')."
                )
                
        return ValidationResult(is_valid=True)
