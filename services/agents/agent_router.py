import re
from services.agents.analytics_agent import AnalyticsAgent
from services.agents.query_agent import QueryAgent

class AgentRouter:
    def __init__(self, api_key: str = None):
        self.analytics = AnalyticsAgent(api_key)
        self.query_agent = QueryAgent(api_key)

    def route_intent(self, prompt: str) -> str:
        """
        Decides whether to route the prompt to the Analytics Agent or the Query Agent.
        """
        lower = prompt.lower()
        # Query/Engineering keywords that trigger performance tuning and query analysis
        query_keywords = [
            "optimize", "explain plan", "performance", "slow", 
            "index", "indexes", "ddl", "schema", "table structure",
            "tuning", "efficient", "faster", "query plan", "explain"
        ]
        if any(kw in lower for kw in query_keywords):
            return "query"
        return "analytics"

    async def process(self, query: str, data_sample: list, schema: str, sql: str, explain_plan: str = "") -> dict:
        agent_type = self.route_intent(query)
        
        if agent_type == "query":
            q_res = await self.query_agent.optimize_and_explain(sql, schema, explain_plan)
            return {
                "agent": "Query Agent",
                "sql": q_res.get("optimized_sql", sql),
                "suggestions": q_res.get("suggestions"),
                "indexes": q_res.get("indexes_recommended", []),
                "visualization": "table",
                "x_axis": None,
                "y_axis": None
            }
        else:
            analytics_res = await self.analytics.analyze_data(query, data_sample, schema)
            count = len(data_sample)
            fallback_insight = f"Evaluated live schema records ({count} rows returned)."
            return {
                "agent": "Analytics Agent",
                "sql": sql,
                "insights": analytics_res.get("insights", fallback_insight),
                "visualization": analytics_res.get("recommended_chart", "table"),
                "x_axis": analytics_res.get("x_axis"),
                "y_axis": analytics_res.get("y_axis")
            }
