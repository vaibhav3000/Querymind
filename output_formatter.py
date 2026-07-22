"""
QueryMind — Layer 4: Output Formatter
Generates Markdown reports, structured JSON, and audit logs.
"""
from datetime import datetime
from models.schemas import (
    QueryMindResponse, ReasoningResult, ElasticResult,
    ChartData, AuditLog, TranslationResult, QueryType, RetryAttempt
)



class OutputFormatter:
    """
    Assembles the final QueryMindResponse from all pipeline layers.
    Also produces human-readable Markdown reports.
    """

    def build_response(
        self,
        user_query: str,
        translation: TranslationResult,
        elastic_result: ElasticResult,
        insight: ReasoningResult,
        chart: ChartData,
        total_time_ms: int,
        retries: int = 0,
        retry_history: list = None,
        fact_status: str = None,
        fact_check_passed: bool = None,
        fact_check_warnings: list = None
    ) -> QueryMindResponse:

        query_type = translation.intent.query_type if (translation and translation.intent) else None
        fallback_distance = getattr(elastic_result, "fallback_distance", 0)

        # Apply Fallback Distance Confidence Penalty: -15% per fallback level (0 to 3)
        if fallback_distance > 0:
            penalty = 15 * fallback_distance
            if insight:
                insight.confidence = max(0, insight.confidence - penalty)
            if translation:
                translation.confidence = max(0, translation.confidence - penalty)

        audit_log = AuditLog(
            original_query=user_query,
            schema_links=translation.schema_links,
            indices_searched=elastic_result.indices_used or (translation.indices if translation else []),
            esql_generated=translation.esql_query if translation else "",
            execution_time_ms=elastic_result.execution_time_ms,
            fallback_applied=elastic_result.fallback_applied,
            fallback_description=elastic_result.fallback_description,
            retries=retries,
            retry_history=retry_history or [],
            query_type=query_type,
            fallback_distance=fallback_distance,
            confidence=insight.confidence if insight else 0
        )

        markdown = self._build_markdown(user_query, translation, elastic_result, insight)

        return QueryMindResponse(
            query=user_query,
            status=elastic_result.status,
            insight=insight,
            visualization=chart,
            raw_results=elastic_result.rows[:100] if elastic_result.rows else [],
            markdown_report=markdown,
            audit_log=audit_log,
            error_message=elastic_result.error_message,
            query_type=query_type,
            fact_status=fact_status,
            fact_check_passed=fact_check_passed,
            fact_check_warnings=fact_check_warnings or [],
            fallback_distance=fallback_distance,
            retries_used=retries
        )


    def _build_markdown(
        self,
        user_query: str,
        translation: TranslationResult,
        elastic_result: ElasticResult,
        insight: ReasoningResult
    ) -> str:
        ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            f"# QueryMind Report",
            f"*Generated: {ts}*",
            f"",
            f"## Query",
            f"> {user_query}",
            f"",
        ]

        if insight and insight.key_findings:
            lines += [
                f"## Key Findings",
                *[f"- {f}" for f in insight.key_findings],
                f"",
                f"## Analysis",
                insight.interpretation,
                f"",
                f"**Confidence:** {insight.confidence}%",
                f"",
            ]

            if insight.caveats:
                lines += [
                    f"## Caveats",
                    *[f"- {c}" for c in insight.caveats],
                    f"",
                ]

            if insight.recommended_action:
                lines += [
                    f"## Recommended Action",
                    insight.recommended_action,
                    f"",
                ]

        lines += [
            f"## Generated Query",
            f"```esql",
            translation.esql_query,
            f"```",
            f"",
            f"## Execution Stats",
            f"- **Rows returned:** {elastic_result.row_count}",
            f"- **Execution time:** {elastic_result.execution_time_ms}ms",
            f"- **Indices:** {', '.join(elastic_result.indices_used or translation.indices)}",
        ]

        if elastic_result.fallback_applied:
            lines += [
                f"- **Fallback applied:** {elastic_result.fallback_description}"
            ]

        return "\n".join(lines)
