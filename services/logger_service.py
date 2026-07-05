import logging
import json
import os
from datetime import datetime
from services.throttling_service import ThrottlingService, hash_api_key

# Configure a dedicated file handler for database and AI metrics
LOG_FILE = "querysense_audit.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()  # Still prints cleanly to your terminal
    ]
)

# Global throttling service instance
throttling_service = ThrottlingService()

class AuditLogger:
    @staticmethod
    def log_transaction(prompt: str, sql: str, row_count: int, execution_time_ms: float, mode: str, status: str, error_detail: str = None):
        log_payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "execution_mode": mode,
            "status": status,
            "metrics": {
                "execution_time_ms": round(execution_time_ms, 2),
                "returned_rows": row_count,
                "prompt_length": len(prompt)
            },
            "payload": {
                "user_prompt": prompt,
                "compiled_sql": sql
            }
        }
        if error_detail:
            log_payload["error_detail"] = error_detail
        logging.info(f"AUDIT_TRAIL | {json.dumps(log_payload)}")

    @staticmethod
    def log_security_violation(operation_type: str, blocked_sql: str, user_prompt: str, client_context: str = "user_query_path", severity: str = "HIGH"):
        raw_key = os.getenv('CURRENT_API_KEY', 'unknown')
        hashed_key = hash_api_key(raw_key)
        payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "SECURITY_VIOLATION",
            "severity": severity,
            "client_context": client_context,
            "operation_type": operation_type,
            "blocked_sql": blocked_sql,
            "user_prompt": user_prompt,
            "api_key_hash": hashed_key,
        }
        logging.warning(f"SECURITY_VIOLATION | {json.dumps(payload)}")
        # Record the event for throttling
        throttling_service.record_event(hashed_key, 'SECURITY_VIOLATION')

    @staticmethod
    def log_performance_degradation(sql: str, execution_time_ms: float, explain_plan: list, table: str = ""):
        raw_key = os.getenv('CURRENT_API_KEY', 'unknown')
        hashed_key = hash_api_key(raw_key)
        payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "PERF_DEGRADATION",
            "severity": "MEDIUM",
            "table": table,
            "execution_time_ms": round(execution_time_ms, 2),
            "compiled_sql": sql,
            "explain_plan": explain_plan,
            "api_key_hash": hashed_key,
        }
        logging.warning(f"PERF_DEGRADATION | {json.dumps(payload)}")
        throttling_service.record_event(hashed_key, 'PERF_DEGRADATION')