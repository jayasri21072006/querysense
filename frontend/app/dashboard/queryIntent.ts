export function looksLikeSchemaPrompt(text: string) {
  const normalized = text.trim().toLowerCase();
  if (!normalized) {
    return false;
  }

  const explicitTableAction = /^(show|display|view|get|open)\s+(?:the\s+)?([a-z_][\w]*)(?:\s+(?:table|tables))?$/i.exec(normalized);
  if (explicitTableAction) {
    const target = explicitTableAction[2]?.toLowerCase();
    if (target && target !== 'all' && target !== 'me' && target !== 'the') {
      return false;
    }
  }

  const hasSchemaTerms = /\b(table|tables|schema|column|columns|database structure|table names)\b/.test(normalized);
  const hasDataTerms = /\b(count|sum|total|avg|average|join|where|group|order by|having|limit|top|most|least|highest|lowest|filter|compare|trend|row|rows|record|records|data)\b/.test(normalized);
  return hasSchemaTerms && !hasDataTerms;
}
