from __future__ import annotations

from opentelemetry import trace

from services.planner_service import build_chart_spec, detect_chart_type

tracer = trace.get_tracer(__name__)


class VisualizationService:
    """Derives structured chart JSON from actual query results."""

    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key

    async def analyze(
        self,
        *,
        prompt: str,
        columns: list[str],
        data: list[dict],
        sql: str = "",
        preferred_view: str | None = None,
    ) -> dict:
        """Build a chart spec the frontend can render directly."""
        with tracer.start_as_current_span("visualization_analysis") as span:
            span.set_attribute("model.name", self.model_name)
            span.set_attribute("query.rows", len(data))

            chart_type = preferred_view or detect_chart_type(prompt)
            chart_spec = build_chart_spec(prompt=prompt, data=data, sql=sql, chart_type=chart_type)

            if chart_spec is None:
                fallback = {
                    "type": "table",
                    "title": prompt.strip() or "Query results",
                    "description": "Tabular view built from live query results.",
                    "data": data,
                    "x_key": columns[0] if columns else None,
                    "y_key": columns[1] if len(columns) > 1 else None,
                    "value_key": None,
                    "label_key": None,
                    "source_sql": sql,
                    "point_count": len(data),
                }
                span.set_attribute("visualization.chart_type", fallback["type"])
                return fallback

            span.set_attribute("visualization.chart_type", chart_spec["type"])
            return chart_spec
