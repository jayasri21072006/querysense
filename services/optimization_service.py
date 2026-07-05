import re
import re as _re
from sqlglot import exp, parse
from services.logger_service import AuditLogger

class QueryOptimizationService:
    def __init__(self, max_row_limit: int = 100):
        self.max_row_limit = max_row_limit
        # Prohibited destructive mutation keywords
        self.destructive_keywords = re.compile(
            r"\b(drop|delete|update|insert|alter|create|truncate|grant|revoke|replace)\b", 
            re.IGNORECASE
        )

    def optimize_and_validate(self, sql: str, admin_mode: bool = False, skip_limit: bool = False) -> str:
        """
        Validates the security profile and injects structural optimizations 
        into the compiled query string before live execution.

        Args:
            sql:        The raw SQL string to validate and optimize.
            admin_mode: When True, skips SELECT-only and limit guardrails (used for seed/schema ops).
            skip_limit: When True, suppresses automatic LIMIT injection and cap enforcement.
                        Use this when the user has explicitly requested all rows ("show all", "no limit").
        """
        clean_sql = sql.strip().rstrip(";")
        
        # 1. Strict Write-Block Security Guardrail
        if not admin_mode and self.destructive_keywords.search(clean_sql):
            # Identify the specific prohibited keyword for the audit trail
            kw_match = self.destructive_keywords.search(clean_sql)
            op_type = kw_match.group(0).upper() if kw_match else "UNKNOWN_DDL"
            blocked_msg = "-- ERROR: Destructive write operations are strictly prohibited on this analytic canvas."
            AuditLogger.log_security_violation(
                operation_type=op_type,
                blocked_sql=clean_sql,
                user_prompt=clean_sql,
                client_context="optimization_service.optimize_and_validate",
                severity="HIGH",
            )
            return blocked_msg

        if admin_mode:
            return f"{clean_sql};"

        try:
            parsed = parse(clean_sql, read="sqlite")
        except Exception as exc:
            AuditLogger.log_security_violation(
                operation_type="SQL_PARSE_ERROR",
                blocked_sql=clean_sql,
                user_prompt=clean_sql,
                client_context="optimization_service.optimize_and_validate",
                severity="HIGH",
            )
            return f"-- ERROR: Invalid SQL syntax detected. {str(exc)}"

        if len(parsed) != 1:
            AuditLogger.log_security_violation(
                operation_type="MULTI_STATEMENT",
                blocked_sql=clean_sql,
                user_prompt=clean_sql,
                client_context="optimization_service.optimize_and_validate",
                severity="HIGH",
            )
            return "-- ERROR: Only a single SQL statement is permitted."

        tree = parsed[0]
        if not isinstance(tree, (exp.Select, exp.Union)):
            AuditLogger.log_security_violation(
                operation_type="NON_SELECT",
                blocked_sql=clean_sql,
                user_prompt=clean_sql,
                client_context="optimization_service.optimize_and_validate",
                severity="HIGH",
            )
            return "-- ERROR: Only SELECT queries are permitted on this analytic canvas."

        # 2. Prevent access to system schema metadata outside the allowed structures
        lower_sql = clean_sql.lower()
        if "sqlite_" in lower_sql and not any(x in lower_sql for x in ["sqlite_master", "sqlite_schema"]):
            AuditLogger.log_security_violation(
                operation_type="SYSTEM_TABLE_ACCESS",
                blocked_sql=clean_sql,
                user_prompt=clean_sql,
                client_context="optimization_service.optimize_and_validate",
                severity="CRITICAL",
            )
            return "-- ERROR: Unauthorized system metadata table access detected."

        # Reject any lingering mutation / DDL nodes even if they are nested.
        forbidden_nodes = (
            exp.Insert,
            exp.Update,
            exp.Delete,
            exp.Create,
            exp.Drop,
            exp.Alter,
            exp.TruncateTable,
            exp.Command,
            exp.Merge,
            exp.Grant,
            exp.Revoke,
        )
        for node in tree.walk():
            if isinstance(node, forbidden_nodes):
                AuditLogger.log_security_violation(
                    operation_type=type(node).__name__.upper(),
                    blocked_sql=clean_sql,
                    user_prompt=clean_sql,
                    client_context="optimization_service.optimize_and_validate",
                    severity="HIGH",
                )
                return "-- ERROR: Only read-only SELECT statements are permitted."

        # 3. Dynamic Safety Limit Injection
        # If the user explicitly requested all rows, honour that intent and skip limit enforcement.
        if skip_limit:
            clean_sql = re.sub(r"\bLIMIT\s+\d+\b", "", clean_sql, flags=re.IGNORECASE).strip()
            if re.search(r"\bselect\s+\*\b", clean_sql, flags=re.IGNORECASE):
                clean_sql = f"{clean_sql} LIMIT {self.max_row_limit}"
            return f"{clean_sql};"

        # If the query doesn't specify a LIMIT clause, automatically append one to save database bandwidth
        if not tree.args.get("limit"):
            tree.set("limit", exp.Limit(expression=exp.Literal.number(self.max_row_limit)))
            clean_sql = tree.sql(dialect="sqlite")
        else:
            existing_limit = tree.args["limit"].expression
            if isinstance(existing_limit, exp.Literal) and existing_limit.is_int:
                requested_limit = int(existing_limit.this)
                if requested_limit > self.max_row_limit:
                    tree.set("limit", exp.Limit(expression=exp.Literal.number(self.max_row_limit)))
                    clean_sql = tree.sql(dialect="sqlite")

        return f"{clean_sql};"

    def validate_create_table(self, sql: str) -> str:
        """
        Allows a dedicated admin endpoint to create tables without opening the
        general analytics endpoint to destructive SQL.
        """
        clean_sql = sql.strip().rstrip(";")

        if ";" in clean_sql:
            return "-- ERROR: Only one CREATE TABLE statement is permitted."

        if not re.match(
            r"^\s*create\s+table\s+(if\s+not\s+exists\s+)?[a-zA-Z_][a-zA-Z0-9_]*\s*\(",
            clean_sql,
            re.IGNORECASE | re.DOTALL,
        ):
            return "-- ERROR: Admin schema creation only permits CREATE TABLE statements."

        blocked_keywords = re.compile(
            r"\b(drop|delete|update|insert|alter|truncate|grant|revoke|replace)\b",
            re.IGNORECASE,
        )
        if blocked_keywords.search(clean_sql):
            return "-- ERROR: CREATE TABLE requests cannot include mutation or permission commands."

        return f"{clean_sql};"
