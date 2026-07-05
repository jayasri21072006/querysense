import os
from fastapi import Header, HTTPException
from services.throttling_service import ThrottlingService, hash_api_key

# Reuse the global throttling service instance (import from logger_service)
from services.logger_service import throttling_service

def api_key_dependency(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    """FastAPI dependency that validates API key against throttling jail.
    Sets CURRENT_API_KEY env var for downstream logging.
    """
    api_key = x_api_key or os.getenv('DEFAULT_API_KEY', 'anonymous')
    # expose to logger via env var
    os.environ['CURRENT_API_KEY'] = api_key
    hashed_key = hash_api_key(api_key)
    if throttling_service.is_jailed(hashed_key):
        remaining = throttling_service.get_jail_remaining(hashed_key)
        raise HTTPException(status_code=403, detail=f"API key jailed for {remaining}s due to repeated violations.")
    return api_key
