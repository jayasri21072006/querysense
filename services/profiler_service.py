class QueryProfiler:
    @staticmethod
    def get_performance_score(conn, sql: str):
        # Request the database engine's internal execution strategy
        plan = conn.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()
        
        # Heuristic: Scan TABLE is the "Performance Killer"
        is_slow = any("SCAN TABLE" in str(row) for row in plan)
        
        return {
            "status": "DEGRADED" if is_slow else "OPTIMAL",
            "details": [str(row) for row in plan]
        }