import os
import time
import asyncio
import re
import json
from pydantic import BaseModel
from services.intent_engine import parse_intent, QueryIntent
from services.rag_service import RAGService
from services.nlu_service import NLUPipeline
from services.prompt_templates import (
    COGNITIVE_CORE_SYSTEM_PROMPT,
    build_runtime_prompt,
    build_repair_prompt,
)
from sqlglot import exp, parse
try:
    from google import genai
    from google.genai import types
    from google.genai.errors import ClientError
except ImportError:
    genai = None  # Fallback when google-generativeai is not installed
    types = None
    ClientError = Exception
from tenacity import retry, wait_fixed, stop_after_attempt, retry_if_exception
import tenacity
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

class AIServiceUnavailableException(Exception):
    pass

class CircuitBreakerOpenException(Exception):
    pass

class AsyncCircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 15.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.state = "CLOSED"
        self.last_failure_time = 0.0
        self._lock = asyncio.Lock()

    async def call(self, func, *args, **kwargs):
        async with self._lock:
            if self.state == "OPEN":
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    self.state = "HALF_OPEN"
                else:
                    raise CircuitBreakerOpenException("Circuit is OPEN.")

        try:
            result = await func(*args, **kwargs)
            async with self._lock:
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failures = 0
            return result
        except Exception as e:
            async with self._lock:
                self.failures += 1
                self.last_failure_time = time.time()
                if self.failures >= self.failure_threshold:
                    self.state = "OPEN"
            raise e

def is_retryable_error(e):
    return isinstance(e, ClientError) and getattr(e, "code", None) == 429

# Phrases that signal the user explicitly wants all rows returned without a LIMIT cap
_NO_LIMIT_PATTERNS = re.compile(
    r"\b(don'?t\s+limit|no\s+limit|show\s+all|all\s+rows|without\s+limit|remove\s+limit|unlimited|fetch\s+all|get\s+all|list\s+all|return\s+all|display\s+all|give\s+me\s+all|every\s+row|every\s+record|all\s+records|all\s+users|all\s+products|all\s+orders)\b",
    re.IGNORECASE
)

def _detect_skip_limit(user_prompt: str) -> bool:
    """Returns True when the user's phrasing explicitly requests every row without a LIMIT cap."""
    return bool(_NO_LIMIT_PATTERNS.search(user_prompt))


RAG_CORE_SYSTEM_PROMPT = """You are the core text-to-SQL translation engine for "QuerySense".
Your objective is to convert plain English user prompts into clean, optimized, and secure SQL queries based strictly on the provided database schema.

### Retrieved Database Schema Context
Use the schema context provided by the upstream retrieval layer as the source of truth and keep the query grounded in it.

### 1. DATABASE SCHEMA
Table: users
Columns:
  - id (INT, PRIMARY KEY)
  - full_name (VARCHAR)
  - country (VARCHAR)
  - last_login (TIMESTAMP, NULLABLE)

### 2. SQL GUARDRAILS & SECURITY RULES
- Zero Hallucination: never invent data, tables, columns, or relationships.
- You are strictly limited to read-only queries. ONLY generate SELECT statements.
- If the user prompt implies any destructive, modifying, or administrative action (such as INSERT, UPDATE, DELETE, DROP, ALTER, GRANT, TRUNCATE), you must refuse the request.
- Do not invent tables or columns. If a user asks for data that does not exist in the schema, cleanly state what is missing.
- Add LIMIT 50 when the request would otherwise return all rows without aggregation.
- Return ONLY the executable SQL code block. Do not include conversational text, pleasantries, or explanations outside the code block.

### 3. Few-Shot Translation Layer
When the user requests a chart or visualization, include a render_manifest object alongside the SQL.

User Prompt: "show users table"
Generated SQL:
```sql
SELECT id, full_name, country, last_login FROM users;
```

User Prompt: "who buying most expensive stuff"
Generated SQL:
```sql
SELECT id, full_name, country FROM users ORDER BY id DESC LIMIT 50;
```

User Prompt: "make it a pie"
Generated SQL:
```sql
SELECT country, COUNT(id) AS total_users FROM users GROUP BY country ORDER BY total_users DESC LIMIT 50;
```

User Prompt: "Count total users grouped by country"
Generated SQL:
```sql
SELECT country, COUNT(id) AS total_users
FROM users
GROUP BY country
ORDER BY total_users DESC;
```

User Prompt: "List all tables in the database"
Generated SQL:
```sql
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';
```

User Prompt: "Check for active logins or users who actually logged in"
Generated SQL:
```sql
SELECT id, full_name, last_login
FROM users
WHERE last_login IS NOT NULL;
```

User Prompt: "Delete all users from Canada"
Generated SQL:
Error: Destructive operations (DELETE) are blocked by the SQL Guardrail.

### 4. HANDLING COMPLEX, METAPHORICAL & SARCASTIC PHRASINGS
- Sarcastic, metaphorical, or indirect questions must be parsed for their literal database intent.
- Example: "Who are the ghosts who never showed up?" -> Users who have never logged in (`WHERE last_login IS NULL`).
- Example: "Which folks are living under a rock?" -> Users who have never logged in, or users from a specific country or with null details.
- Example: "Show me the top spenders who love throwing their money away." -> If order/payment tables exist, join and sum orders. If only the users table exists, query the users table.
- Always translate the underlying intent into a safe, valid SQLite SELECT query.

### 5. CURRENT EXECUTION
Convert the following natural language prompt into SQL. Adhere to all guardrails above.

User Prompt: "{USER_INPUT}"

Generated SQL:
"""


def _normalize_token(token: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", token.lower())


def build_sql_generation_prompt(
    *,
    user_prompt: str,
    schema_context: str,
    retrieved_context: str = "",
    history_context: dict | None = None,
    max_history_items: int = 3,
) -> str:
    """Construct a deterministic prompt for the LLM with schema, guardrails, and recent conversation context."""
    history_lines: list[str] = []
    history = history_context or {}
    prior_turns = history.get("prior_turns") or []
    for item in prior_turns[-max_history_items:]:
        role = item.get("role", "user")
        content = item.get("content", "")
        if content:
            history_lines.append(f"{role}: {content}")

    history_block = ""
    if history_lines:
        history_block = "\n".join(["### 5. CONVERSATIONAL CONTEXT", *history_lines, ""])

    return f"""{RAG_CORE_SYSTEM_PROMPT}

Retrieved Database Schema Context:
{schema_context}

Retrieved RAG Context:
{retrieved_context}

{history_block}User Natural Language Question: {user_prompt}
"""


def _infer_render_manifest(user_prompt: str) -> dict:
    prompt_lower = user_prompt.lower()
    if any(term in prompt_lower for term in ("pie", "breakdown", "share")):
        visualization_type = "pie"
    elif any(term in prompt_lower for term in ("trend", "over time", "history", "daily", "monthly", "weekly", "by day")):
        visualization_type = "line"
    elif any(term in prompt_lower for term in ("compare", "top", "best", "worst", "category", "by")):
        visualization_type = "bar"
    else:
        visualization_type = "table"
    return {
        "visualization_type": visualization_type,
        "x_axis": "",
        "y_axis": "",
    }


def _parse_translation_payload(raw_output: str, user_prompt: str, fallback_sql: str) -> dict:
    default_payload = {
        "thought_process": "I am translating the request into a safe, schema-aware query.",
        "sql_query": fallback_sql,
        "render_manifest": _infer_render_manifest(user_prompt),
        "human_summary": "I’m pulling the relevant records and presenting them in a concise, readable view.",
        "intent": "SHOW_DATA",
        "confidence_score": 0.8,
        "entities": {},
        "rewritten_query": user_prompt,
        "query_plan": {
            "intent": "SHOW_DATA",
            "entities": {},
            "filters": [],
            "aggregations": [],
            "grouping": [],
            "sorting": [],
            "visualization": "table",
            "required_tables": [],
            "required_joins": []
        },
        "suggested_followups": [
            "Show recent database transactions",
            "Show totals grouped by categories"
        ]
    }
    if not raw_output:
        return default_payload

    cleaned = raw_output.strip()
    cleaned = re.sub(r"^```(?:json|jsonc|sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = cleaned.strip().strip("`")
    if cleaned.lower().startswith("json"):
        cleaned = cleaned[4:].strip()

    try:
        payload = json.loads(cleaned)
    except Exception:
        payload = {}

    if isinstance(payload, dict):
        sql_query = payload.get("sql_query") or payload.get("query") or fallback_sql
        render_manifest = payload.get("render_manifest") or _infer_render_manifest(user_prompt)
        if not isinstance(render_manifest, dict):
            render_manifest = _infer_render_manifest(user_prompt)
        
        # Merge payload values with default values
        res = {
            "thought_process": payload.get("thought_process") or default_payload["thought_process"],
            "sql_query": sql_query,
            "render_manifest": render_manifest,
            "human_summary": payload.get("human_summary") or default_payload["human_summary"],
            "intent": payload.get("intent") or default_payload["intent"],
            "confidence_score": payload.get("confidence_score") if "confidence_score" in payload else default_payload["confidence_score"],
            "entities": payload.get("entities") if "entities" in payload else default_payload["entities"],
            "rewritten_query": payload.get("rewritten_query") or default_payload["rewritten_query"],
            "query_plan": payload.get("query_plan") if "query_plan" in payload else default_payload["query_plan"],
            "suggested_followups": payload.get("suggested_followups") or default_payload["suggested_followups"]
        }
        return res

    return {
        **default_payload,
        "sql_query": str(raw_output or fallback_sql)
    }


def _infer_table_candidates(user_prompt: str, schema_catalog: list[dict] | None = None) -> list[str]:
    prompt_tokens = {_normalize_token(tok) for tok in re.findall(r"[a-zA-Z0-9_]+", user_prompt)}
    if schema_catalog is None:
        return []

    scored: list[tuple[int, str]] = []
    for table in schema_catalog:
        table_name = str(table.get("name", ""))
        table_tokens = {_normalize_token(tok) for tok in re.findall(r"[a-zA-Z0-9_]+", table_name)}
        columns = [str(col.get("name", "")) for col in table.get("columns", [])]
        column_tokens = {_normalize_token(tok) for tok in re.findall(r"[a-zA-Z0-9_]+", " ".join(columns))}
        combined = table_tokens | column_tokens
        overlap = len(prompt_tokens & combined)
        score = overlap
        if table_name.lower() in user_prompt.lower():
            score += 3
        if "table" in user_prompt.lower() and "name" in user_prompt.lower():
            score += 4
        if score > 0:
            scored.append((score, table_name))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [name for _, name in scored]


def resolve_grounding_context(
    user_prompt: str,
    schema_catalog: list[dict] | None = None,
    history_context: dict | None = None,
) -> dict:
    history_context = history_context or {}
    alias_mappings = history_context.get("alias_mappings") or {}
    last_table_name = history_context.get("last_table_name")

    normalized_prompt = user_prompt.lower().strip()
    prompt_tokens = re.findall(r"[a-zA-Z0-9_]+", normalized_prompt)

    if schema_catalog:
        for alias, literal in alias_mappings.items():
            if any(alias.lower() in token.lower() for token in prompt_tokens):
                return {
                    "resolved_table": str(literal),
                    "confidence": 0.98,
                    "source": "alias_mapping",
                }

        if "table" in normalized_prompt and "name" in normalized_prompt:
            for table in schema_catalog:
                column_names = {str(col.get("name", "")).lower() for col in table.get("columns", [])}
                if "name" in column_names:
                    return {
                        "resolved_table": "name",
                        "confidence": 0.95,
                        "source": "schema_overlap",
                    }

        candidates = _infer_table_candidates(user_prompt, schema_catalog)
        if candidates:
            resolved_table = candidates[0]
            if normalized_prompt in {"show all rows", "show all tables", "show the table name"}:
                resolved_table = last_table_name or resolved_table
            confidence = 0.9 if resolved_table != last_table_name else 0.84
            if normalized_prompt.startswith("show") and resolved_table:
                confidence = 0.88
            return {
                "resolved_table": resolved_table,
                "confidence": confidence,
                "source": "schema_overlap",
            }

    if last_table_name:
        return {
            "resolved_table": str(last_table_name),
            "confidence": 0.75,
            "source": "history_fallback",
        }

    return {
        "resolved_table": None,
        "confidence": 0.0,
        "source": "none",
    }


def _looks_like_safe_select(sql: str, schema_catalog: list[dict] | None = None) -> bool:
    """Return True if the SQL is a single read-only SELECT-style statement and references known schema objects."""
    if not sql:
        return False
    try:
        parsed = parse(sql.strip().rstrip(";"), read="sqlite")
    except Exception:
        return False
    if len(parsed) != 1:
        return False
    tree = parsed[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        return False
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
    if any(isinstance(node, forbidden_nodes) for node in tree.walk()):
        return False

    known_tables = {str(table.get("name", "")) for table in (schema_catalog or [])}
    known_tables.update({"sqlite_master", "sqlite_schema", "sqlite_sequence"})
    if not known_tables:
        return True

    table_refs = set()
    for node in tree.walk():
        if isinstance(node, exp.Table):
            table_name = node.name
            if table_name:
                table_refs.add(table_name)
    return not table_refs or table_refs.issubset(known_tables)


def normalize_sql_for_execution(sql: str, schema_catalog: list[dict] | None = None, limit: int = 100) -> str | None:
    """Validate SQL and coerce it to a safe read-only SELECT with a hard LIMIT cap."""
    if not sql or not _looks_like_safe_select(sql, schema_catalog=schema_catalog):
        return None
    try:
        parsed = parse(sql.strip().rstrip(";"), read="sqlite")
    except Exception:
        return None
    if len(parsed) != 1:
        return None
    tree = parsed[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        return None
    if not tree.args.get("limit"):
        tree.set("limit", exp.Limit(expression=exp.Literal.number(limit)))
    return tree.sql(dialect="sqlite")

class FinalResponse(BaseModel):
    render_hint: str
    explanation: str

class TranslatedSQL(str):
    def __new__(
        cls,
        val,
        skip_limit=False,
        render_hint="table",
        explanation="",
        data=None,
        thought_process="",
        human_summary="",
        render_manifest=None,
        intent="SHOW_DATA",
        confidence_score=0.8,
        entities=None,
        rewritten_query="",
        query_plan=None,
        suggested_followups=None,
    ):
        obj = super().__new__(cls, val)
        obj.skip_limit = skip_limit
        obj.render_hint = render_hint
        obj.explanation = explanation
        obj.data = data
        obj.thought_process = thought_process
        obj.human_summary = human_summary
        obj.render_manifest = render_manifest or {"visualization_type": "table", "x_axis": "", "y_axis": ""}
        obj.intent = intent
        obj.confidence_score = confidence_score
        obj.entities = entities or {}
        obj.rewritten_query = rewritten_query
        obj.query_plan = query_plan or {}
        obj.suggested_followups = suggested_followups or []
        return obj

class SQLTranslatorService:
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        # Initialize the Gemini client only if an API key is provided; otherwise set to None for graceful degradation
        if api_key and genai is not None:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None
        self.breaker = AsyncCircuitBreaker(failure_threshold=3, recovery_timeout=15.0)
        self.rag_service = RAGService(max_chunks=5)

    @retry(wait=wait_fixed(5), stop=stop_after_attempt(3), retry=retry_if_exception(is_retryable_error), reraise=True)
    async def _generate_content_with_retry(self, user_turn: str, use_system_instruction: bool = True):
        """Call Gemini with the cognitive system instruction wired as system_instruction."""
        if not self.client:
            raise AIServiceUnavailableException("Google API key not configured.")
        config_kwargs = dict(
            temperature=0.1,
            max_output_tokens=2048,
        )
        if use_system_instruction:
            config_kwargs["system_instruction"] = COGNITIVE_CORE_SYSTEM_PROMPT
        return await self.client.aio.models.generate_content(
            model=self.model_name,
            contents=user_turn,
            config=types.GenerateContentConfig(**config_kwargs),
        )

    async def _do_translate(self, user_turn: str, use_system_instruction: bool = True):
        """Run generation and strip accidental markdown fences from the output."""
        response = await self._generate_content_with_retry(user_turn, use_system_instruction)
        raw = response.text.strip()
        # Strip any accidental markdown fencing the model may add
        raw = raw.replace("```json", "").replace("```sql", "").replace("```", "")
        raw = re.sub(r"^json\s*", "", raw, flags=re.IGNORECASE)
        return raw.strip()

    async def translate(
        self,
        user_prompt: str,
        schema_context: str | None = None,
        conn = None,
        schema_catalog: list[dict] | None = None,
        history_context: dict | None = None,
        session_memory_logs: str = "",
    ) -> tuple[str, bool]:
        """Translates natural language prompts into optimized SQLite queries.

        Translation pipeline:
          1. Autonomous Tool-Calling Agent (if conn is provided and client configured)
          2. Intent Engine - rule-based fast-path
          3. Gemini AI traditional single-prompt translation
          4. Emergency fall-back to Intent Engine

        Returns:
            (sql_string, skip_limit) where sql_string is an instance of TranslatedSQL containing render_hint and explanation.
        """
        with tracer.start_as_current_span("ai_sql_translation") as span:
            clean_prompt = user_prompt.lower().strip()
            skip_limit = bool(_NO_LIMIT_PATTERNS.search(user_prompt))
            enable_autonomous_agent = os.getenv("QUERYSENSE_ENABLE_AUTONOMOUS_AGENT", "false").lower() == "true"
            grounding_context = resolve_grounding_context(
                user_prompt,
                schema_catalog=schema_catalog,
                history_context=history_context,
            )
            nlu_pipeline = NLUPipeline(schema_catalog or [])
            nlu_result = nlu_pipeline.process(user_prompt, history_context=history_context)
            retrieved_context = self.rag_service.retrieve(
                user_prompt,
                schema_catalog=schema_catalog,
                history_context=history_context,
            )
            if not retrieved_context.get("context_text") or "No schema chunks matched" in retrieved_context.get("context_text", ""):
                fallback_context = self.rag_service.retrieve(
                    "show relevant data for the request",
                    schema_catalog=schema_catalog,
                    history_context=history_context,
                )
                retrieved_context["context_text"] = fallback_context.get("context_text", retrieved_context.get("context_text", ""))
            if grounding_context.get("resolved_table"):
                span.set_attribute("query.grounding_source", grounding_context.get("source", "none"))
                span.set_attribute("query.grounding_table", grounding_context["resolved_table"])

            # Try autonomous tool-calling agent first only when explicitly enabled.
            if enable_autonomous_agent and conn and self.client and os.getenv("GOOGLE_API_KEY") is not None and self.breaker.state != "OPEN":
                try:
                    res = await self.translate_autonomous(user_prompt, conn, schema_context=schema_context)
                    sql_query = res.get("sql_query", "")
                    render_hint = res.get("render_hint", "table")
                    explanation = res.get("explanation", "")
                    span.set_attribute("query.path", "gemini_autonomous_agent")
                    
                    # If the agent decided not to execute any query, default to user intent query
                    if not sql_query:
                        intent = parse_intent(user_prompt, schema_catalog=schema_catalog)
                        sql_query = intent.to_sql()
                        
                    return (
                        TranslatedSQL(
                            sql_query,
                            skip_limit=False,
                            render_hint=render_hint,
                            explanation=explanation,
                            data=res.get("data", [])
                        ),
                        False
                    )
                except Exception as e:
                    print(f"[Fallback] Autonomous agent failed, using traditional paths: {e}")

            # ================================================================
            # TIER 1 — Intent Engine (rule-based, no API call required)
            # ================================================================
            intent = parse_intent(user_prompt, schema_catalog=schema_catalog)
            skip_limit = intent.skip_limit
            span.set_attribute("query.skip_limit", skip_limit)
            span.set_attribute("query.table", intent.table)
            span.set_attribute("query.operation", intent.operation)

            # Build a candidate SQL from the intent
            intent_sql = intent.to_sql()

            # If the API key is missing or the circuit is open, use the intent
            # engine result directly (it is always better than a bare fallback).
            if os.getenv("GOOGLE_API_KEY") is None or self.breaker.state == "OPEN":
                span.set_attribute("query.path", "intent_engine_only")
                return (TranslatedSQL(intent_sql, skip_limit=skip_limit), skip_limit)

            # ================================================================
            # TIER 2 — Gemini AI (for complex / ambiguous prompts)
            # ================================================================
            schema_context = schema_context or ""
            grounding_hint = ""
            if grounding_context.get("resolved_table"):
                grounding_hint = (
                    f"\n- Grounding hint: when the request is ambiguous, prefer the likely target table '{grounding_context['resolved_table']}' "
                    f"(confidence {grounding_context['confidence']:.2f})."
                )

            limit_instruction = (
                "- CRITICAL: The user explicitly requested ALL rows — do NOT add any LIMIT clause whatsoever."
                if skip_limit else
                "- Do NOT add a LIMIT clause; the system optimizer applies one automatically."
            )

            # Build the user-turn using the unified runtime prompt template.
            # This injects USER_PROMPT, RETRIEVED_SCHEMA_CONTEXT, and SESSION_MEMORY_LOGS
            # while COGNITIVE_CORE_SYSTEM_PROMPT is sent as the Gemini system_instruction.
            prompt = build_runtime_prompt(
                user_prompt=user_prompt,
                schema_context=schema_context,
                memory_logs=session_memory_logs,
                nlu_context=nlu_result,
            )

            try:
                ai_sql = await self.breaker.call(self._do_translate, prompt, True)
                payload = _parse_translation_payload(ai_sql, user_prompt, intent_sql)
                payload.setdefault("intent", nlu_result.get("intent", "SHOW_DATA"))
                payload.setdefault("confidence_score", nlu_result.get("confidence_score", 0.5))
                payload.setdefault("entities", nlu_result.get("entities", {}))
                payload.setdefault("rewritten_query", nlu_result.get("rewritten_query", user_prompt))
                payload.setdefault("query_plan", nlu_result.get("query_plan", {}))
                sql_query = payload.get("sql_query") or intent_sql
                if not _looks_like_safe_select(sql_query):
                    print(f"[AI Validation] Rejecting malformed AI SQL: {sql_query!r}")
                    span.set_attribute("query.path", "intent_engine_ai_rejected")
                    return (
                        TranslatedSQL(
                            intent_sql,
                            skip_limit=skip_limit,
                            thought_process="I used deterministic rules to map the request to a safe query.",
                            human_summary="The answer is based on the available schema and intent.",
                            render_manifest=_infer_render_manifest(user_prompt),
                        ),
                        skip_limit,
                    )
                span.set_attribute("query.path", "gemini_ai")
                return (
                    TranslatedSQL(
                        sql_query,
                        skip_limit=skip_limit,
                        thought_process=payload.get("thought_process", ""),
                        human_summary=payload.get("human_summary", ""),
                        render_manifest=payload.get("render_manifest") or _infer_render_manifest(user_prompt),
                        intent=payload.get("intent", nlu_result.get("intent", "SHOW_DATA")),
                        confidence_score=payload.get("confidence_score", nlu_result.get("confidence_score", 0.5)),
                        entities=payload.get("entities") or nlu_result.get("entities", {}),
                        rewritten_query=payload.get("rewritten_query") or nlu_result.get("rewritten_query", user_prompt),
                        query_plan=payload.get("query_plan") or nlu_result.get("query_plan", {}),
                        suggested_followups=payload.get("suggested_followups", []),
                    ),
                    skip_limit,
                )
            except Exception:
                # ============================================================
                # TIER 3 — Emergency fallback: return the intent engine result
                # ============================================================
                span.set_attribute("query.path", "intent_engine_fallback")
                return (
                    TranslatedSQL(
                        intent_sql,
                        skip_limit=skip_limit,
                        thought_process="I used deterministic rules to map the request to a safe query.",
                        human_summary="The answer is based on the available schema and intent.",
                        render_manifest=_infer_render_manifest(user_prompt),
                        intent=nlu_result.get("intent", "SHOW_DATA"),
                        confidence_score=nlu_result.get("confidence_score", 0.5),
                        entities=nlu_result.get("entities", {}),
                        rewritten_query=nlu_result.get("rewritten_query", user_prompt),
                        query_plan=nlu_result.get("query_plan", {}),
                    ),
                    skip_limit,
                )

    async def repair_sql(
        self,
        user_prompt: str,
        broken_sql: str,
        error_message: str,
        schema_context: str | None = None,
        skip_limit: bool = False,
    ) -> str:
        """Ask Gemini to repair a failing SQL query using the original user intent."""
        if os.getenv("GOOGLE_API_KEY") is None or self.breaker.state == "OPEN":
            return parse_intent(user_prompt).to_sql()

        schema_context = schema_context or ""
        # Use build_repair_prompt from prompt_templates for consistent formatting
        prompt = build_repair_prompt(
            user_prompt=user_prompt,
            broken_sql=broken_sql,
            error_message=error_message,
            schema_context=schema_context,
        )
        # Repair prompts use a simple system instruction (no JSON contract)
        repaired = await self.breaker.call(self._do_translate, prompt, False)
        # Strip any SQL fences the model may add
        repaired = re.sub(r"```(?:sql)?\s*", "", repaired).replace("```", "").strip()
        if not _looks_like_safe_select(repaired):
            return parse_intent(user_prompt).to_sql()
        return repaired

    async def translate_create_table(self, user_prompt: str) -> str:
        """Translates an admin schema prompt into one SQLite CREATE TABLE statement."""
        with tracer.start_as_current_span("ai_create_table_translation"):
            clean_prompt = user_prompt.lower().strip()
            if os.getenv("GOOGLE_API_KEY") is None or self.breaker.state == "OPEN":
                return self._fallback_create_table(clean_prompt)

            prompt = f"""You are an expert SQLite schema designer.
Translate the admin request into exactly one SQLite CREATE TABLE statement.

Rules:
- Output only raw SQL.
- The statement must start with CREATE TABLE IF NOT EXISTS.
- Use simple SQLite column types: INTEGER, REAL, TEXT, BLOB.
- Include a primary key when the request implies an id.
- Do not output INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, comments, markdown, or explanations.

Admin Request: {user_prompt}
SQLite CREATE TABLE Statement:"""

            try:
                return await self.breaker.call(self._do_translate, prompt)
            except Exception as e:
                fallback_sql = self._fallback_create_table(clean_prompt)
                if fallback_sql:
                    return fallback_sql
                raise AIServiceUnavailableException(str(e)) from e

    def _fallback_create_table(self, clean_prompt: str) -> str:
        """Build a conservative table when the schema prompt is vague or AI is unavailable."""
        table_name = "new_table"
        name_match = re.search(
            r"\b(?:table|called|named)\s+([a-zA-Z_][a-zA-Z0-9_]*)\b",
            clean_prompt,
        )
        if name_match and name_match.group(1) not in {"with", "for", "that"}:
            table_name = name_match.group(1)

        return (
            f"CREATE TABLE IF NOT EXISTS {table_name} "
            "(id INTEGER PRIMARY KEY, name TEXT, created_at TEXT)"
        )

    async def translate_autonomous(self, user_prompt: str, conn, schema_context: str | None = None) -> dict:
        """Runs Gemini as an autonomous agent with local database tools.
        Returns a dict: {"sql_query": str, "data": list, "render_hint": str, "explanation": str}
        """
        # Context to capture the tool execution results during generation
        execution_context = {
            "sql_query": "",
            "data": [],
            "render_hint": "table",
            "explanation": ""
        }

        # 1. Tool get_schema_info
        def get_schema_info() -> str:
            """Inspect the live database schema and surface a few generic example values."""
            if schema_context:
                return schema_context
            try:
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_sqlite%'"
                )
                tables = [row[0] for row in cursor.fetchall()]
                summary_parts = []
                example_parts = []

                def quote_identifier(identifier: str) -> str:
                    return '"' + identifier.replace('"', '""') + '"'

                for t in tables:
                    info_cursor = conn.execute(f"PRAGMA table_info({t})")
                    info_rows = info_cursor.fetchall()
                    columns = [col[1] for col in info_rows]
                    summary_parts.append(f"{t}({', '.join(columns)})")
                    text_columns = [col[1] for col in info_rows if (col[2] or "").upper() in {"TEXT", "CHAR", "CLOB", ""}]
                    for column_name in text_columns[:2]:
                        try:
                            value_rows = conn.execute(
                                f"SELECT DISTINCT {quote_identifier(column_name)} FROM {quote_identifier(t)} "
                                f"WHERE {quote_identifier(column_name)} IS NOT NULL LIMIT 5"
                            ).fetchall()
                            values = [row[0] for row in value_rows if row and row[0] is not None]
                            if values:
                                example_parts.append(f"{t}.{column_name}: {', '.join(map(str, values))}")
                        except Exception:
                            continue
                
                info_str = "Tables and columns:\n" + "\n".join(summary_parts)
                if example_parts:
                    info_str += "\nExample values:\n" + "\n".join(example_parts)

                return info_str
            except Exception as e:
                return f"Error retrieving schema: {str(e)}"

        # 2. Tool get_raw_data
        def get_raw_data(query: str) -> str:
            """Executes a SQL SELECT query against the SQLite database and returns the result data as JSON string."""
            try:
                # Basic select validation
                clean_query = query.strip()
                if not clean_query.upper().startswith("SELECT"):
                    return json.dumps({"error": "Only SELECT queries are allowed."})
                
                # Import main objects to run optimization validation
                from main import optimization_service
                sql = optimization_service.optimize_and_validate(clean_query, admin_mode=False)
                if sql.startswith("-- ERROR"):
                    return json.dumps({"error": f"Security validation blocked: {sql}"})
                
                # Execute query
                cursor = conn.execute(sql)
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                rows = cursor.fetchall()
                results = [dict(zip(columns, row)) for row in rows]
                
                # Capture in request context
                execution_context["sql_query"] = sql
                execution_context["data"] = results
                return json.dumps(results)
            except Exception as e:
                return json.dumps({"error": f"Query execution failed: {str(e)}"})

        # 3. Tool get_aggregated_trend
        def get_aggregated_trend(metric: str, interval: str) -> str:
            """Calculates a simple trend query using only columns discovered from the live schema."""
            try:
                metric_lower = metric.lower().strip()
                interval_lower = interval.lower().strip()

                def quote_identifier(identifier: str) -> str:
                    return '"' + identifier.replace('"', '""') + '"'

                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_sqlite%'"
                )
                tables = [row[0] for row in cursor.fetchall()]
                numeric_types = {"INTEGER", "REAL", "NUMERIC", "FLOAT", "DOUBLE", "DECIMAL"}
                date_tokens = ("date", "time", "month", "year", "day", "period", "created", "updated")
                best_table = None
                best_columns = []
                best_date_column = None
                best_metric_column = None
                best_score = -1

                for table in tables:
                    rows = conn.execute(f"PRAGMA table_info({quote_identifier(table)})").fetchall()
                    if not rows:
                        continue
                    columns = [
                        {
                            "name": col[1],
                            "type": (col[2] or "").upper(),
                        }
                        for col in rows
                    ]
                    date_columns = [col for col in columns if any(token in col["name"].lower() for token in date_tokens)]
                    numeric_columns = [col for col in columns if col["type"] in numeric_types]
                    if not date_columns or not numeric_columns:
                        continue

                    score = 0
                    if any(token in table.lower() for token in re.findall(r"[a-z0-9_]+", metric_lower)):
                        score += 2
                    if any(col["name"].lower() in metric_lower for col in numeric_columns):
                        score += 3
                    if any(token in metric_lower for token in ("revenue", "sales", "spend", "amount", "value", "price", "quantity")):
                        score += 1
                    if any(col["name"].lower() == "date" for col in date_columns):
                        score += 1

                    if score > best_score:
                        best_score = score
                        best_table = table
                        best_columns = columns
                        best_date_column = date_columns[0]["name"]
                        best_metric_column = next(
                            (col["name"] for col in numeric_columns if col["name"].lower() in metric_lower),
                            numeric_columns[0]["name"],
                        )

                if not best_table or not best_date_column or not best_metric_column:
                    return json.dumps({"error": "No table with both date-like and numeric columns was found."})

                if interval_lower == "monthly":
                    date_group = f"substr({quote_identifier(best_table)}.{quote_identifier(best_date_column)}, 1, 7) AS time_period"
                elif interval_lower == "weekly":
                    date_group = f"strftime('%Y-%W', {quote_identifier(best_table)}.{quote_identifier(best_date_column)}) AS time_period"
                else:
                    date_group = f"{quote_identifier(best_table)}.{quote_identifier(best_date_column)} AS time_period"

                if any(token in metric_lower for token in ("revenue", "sales", "spend")) and any(col["name"].lower() == "quantity" for col in best_columns) and any(col["name"].lower() == "price" for col in best_columns):
                    select_val = f"SUM({quote_identifier(best_table)}.quantity * {quote_identifier(best_table)}.price) AS total_value"
                elif any(token in metric_lower for token in ("avg", "average", "mean")):
                    select_val = f"AVG({quote_identifier(best_table)}.{quote_identifier(best_metric_column)}) AS avg_value"
                elif any(token in metric_lower for token in ("count", "number", "total")):
                    select_val = "COUNT(*) AS value"
                else:
                    select_val = f"SUM({quote_identifier(best_table)}.{quote_identifier(best_metric_column)}) AS value"

                sql = (
                    f"SELECT {date_group}, {select_val} FROM {quote_identifier(best_table)} "
                    f"GROUP BY time_period ORDER BY time_period"
                )

                from main import optimization_service
                sql = optimization_service.optimize_and_validate(sql, admin_mode=False)
                if sql.startswith("-- ERROR"):
                    return json.dumps({"error": f"Security validation blocked: {sql}"})
                
                # Execute query
                cursor = conn.execute(sql)
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                rows = cursor.fetchall()
                results = [dict(zip(columns, row)) for row in rows]
                
                # Capture in request context
                execution_context["sql_query"] = sql
                execution_context["data"] = results
                return json.dumps(results)
            except Exception as e:
                return json.dumps({"error": f"Aggregation trend query failed: {str(e)}"})

        # Define system instruction with autonomous protocols
        system_instruction = """You are the QuerySense Autonomous Agent. You have access to these tools:
- get_schema_info()
- get_raw_data(query)
- get_aggregated_trend(metric, interval)

Protocol:
- Inspect the live schema first before generating SQL.
- Infer joins only from tables, columns, and relationships discovered in the live database.
- If a query results in 0 results or fails, call get_schema_info to identify the available columns or example values and run a corrected or broader query.
- Alias calculated metrics (e.g., SUM(quantity) AS total_quantity) so the frontend can find clean keys to map.
- Group by descriptive text columns when aggregating to collapse duplicate records.
- Respond only to what the user asked for.
- Do not add extra commentary, summaries, or chart descriptions.
- If the user is just requesting to list, retrieve, show, or display data, leave the explanation empty.
- If the user explicitly asks for an explanation, keep it brief and direct.
"""

        # Generate response using automatic function calling
        with tracer.start_as_current_span("ai_autonomous_agent"):
            if not self.client:
                raise AIServiceUnavailableException("Google API key not configured for SQLTranslatorService.")
            
            try:
                config = types.GenerateContentConfig(
                    temperature=0.0,
                    system_instruction=system_instruction,
                    tools=[get_schema_info, get_raw_data, get_aggregated_trend],
                    # NOTE: response_mime_type='application/json' is incompatible with
                    # function calling in Gemini — omitted to avoid 400 errors.
                )
                
                response = await self.client.aio.models.generate_content(
                    model=self.model_name,
                    contents=user_prompt,
                    config=config
                )
                
                response_text = response.text.strip()
                # Try to parse as JSON (agent may return structured data)
                try:
                    data = json.loads(response_text)
                except json.JSONDecodeError:
                    # Agent returned free-form text; use it as explanation
                    data = {"render_hint": "table", "explanation": response_text}
                
                execution_context["render_hint"] = data.get("render_hint", "table")
                execution_context["explanation"] = data.get("explanation", "")
                return execution_context
            except Exception as e:
                raise AIServiceUnavailableException(f"Autonomous loop failure: {str(e)}")


async def generate_core_engine_response(
    user_input: str,
    ai_service: SQLTranslatorService,
    schema_catalog: list[dict] | None = None,
    conn=None,
    history_context: dict | None = None,
) -> dict:
    """Produce a compact JSON response according to the core contract described by the caller.

    Returns a dict with keys: status, data_type, generated_sql, backend_response.
    """
    # Build a simple schema context string for the LLM and validation
    schema_lines: list[str] = []
    if schema_catalog:
        for t in schema_catalog:
            cols = ", ".join([c.get("name", "") for c in t.get("columns", [])])
            schema_lines.append(f"{t.get('name')}: {cols}")
    schema_context = "\n".join(schema_lines) if schema_lines else ""

    clean_input = (user_input or "").strip()
    if not clean_input:
        return {
            "status": "steer",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": "I couldn't find a question. Try asking for specific data, e.g. 'Show users from Canada'.",
        }

    # Quick inappropriate / destructive detection
    destructive_re = re.compile(r"\b(drop|delete|insert|update|alter|truncate|grant)\b", re.IGNORECASE)
    out_of_scope_re = re.compile(r"\b(joke|essay|poem|story|password|credential)\b", re.IGNORECASE)
    if destructive_re.search(clean_input):
        return {
            "status": "steer",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": "Destructive or administrative requests are blocked. Ask for read-only analytics instead.",
        }
    if out_of_scope_re.search(clean_input) and not re.search(r"\b(show|list|find|how many|count|total|what|which)\b", clean_input, re.IGNORECASE):
        return {
            "status": "steer",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": "I am optimized for database queries. Please ask for analytics or data retrieval (e.g., 'List users from Canada').",
        }

    # Use intent engine fast-path to detect basic structure
    try:
        intent = parse_intent(clean_input, schema_catalog=schema_catalog)
    except Exception:
        intent = None

    # If intent looks extremely vague, steer
    vague_re = re.compile(r"\b(that thing|that|this|it|thing)\b", re.IGNORECASE)
    if vague_re.search(clean_input) and (not history_context or not history_context.get("prior_turns")):
        return {
            "status": "steer",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": "I couldn't identify what you meant. Try a specific request like 'Show users who signed up last week'.",
        }

    # Try to translate using the AI service (falls back internally to intent engine when necessary)
    try:
        translated_obj, skip_limit = await ai_service.translate(
            clean_input,
            schema_context=schema_context,
            conn=conn,
            schema_catalog=schema_catalog,
            history_context=history_context,
        )
    except Exception as e:
        return {
            "status": "error",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": f"Translation failed: {str(e)}",
        }

    sql_text = str(translated_obj or "").strip()

    # Validate and normalize for safe execution
    safe_sql = normalize_sql_for_execution(sql_text, schema_catalog=schema_catalog)
    if not safe_sql:
        # If AI returned something but it wasn't a safe SELECT, steer user with suggestions
        suggestions = "Try asking for specific fields, time ranges, or use explicit verbs like 'count', 'list', or 'show'."
        return {
            "status": "steer",
            "data_type": "none",
            "generated_sql": None,
            "backend_response": f"I couldn't produce a safe SELECT statement. {suggestions}",
        }

    # Success
    return {
        "status": "success",
        "data_type": "sql",
        "generated_sql": safe_sql if safe_sql.endswith(";") else safe_sql + ";",
        "backend_response": None,
    }
