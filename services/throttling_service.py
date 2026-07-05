import time
import os
import json
import hashlib
from collections import defaultdict

JAIL_FILE = "querysense_jail.json"

def hash_api_key(api_key: str) -> str:
    if not api_key or api_key == 'unknown' or api_key == 'anonymous':
        return api_key
    return hashlib.sha256(api_key.encode('utf-8')).hexdigest()

class ThrottlingService:
    """Tracks API key events and enforces throttling/jail.
    Configurable via environment variables:
      THROTTLE_WINDOW_SECONDS (default 60)
      THROTTLE_THRESHOLD (default 5)
      THROTTLE_JAIL_SECONDS (default 300)
    """
    def __init__(self):
        self.window_seconds = int(os.getenv('THROTTLE_WINDOW_SECONDS', '60'))
        self.threshold = int(os.getenv('THROTTLE_THRESHOLD', '5'))
        self.jail_seconds = int(os.getenv('THROTTLE_JAIL_SECONDS', '300'))
        # Mapping api_key_hash -> list of event timestamps (float seconds since epoch)
        self.events: defaultdict[str, list[float]] = defaultdict(list)
        # Mapping api_key_hash -> jail_until timestamp (float) or None
        self.jail_until: dict[str, float] = {}
        self._load_jail_state()

    def _load_jail_state(self):
        if os.path.exists(JAIL_FILE):
            try:
                with open(JAIL_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.jail_until = {k: float(v) for k, v in data.items()}
            except Exception as e:
                print(f"[Throttling] Failed to load jail state: {e}")
                self.jail_until = {}

    def _save_jail_state(self):
        try:
            with open(JAIL_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.jail_until, f, indent=2)
        except Exception as e:
            print(f"[Throttling] Failed to save jail state: {e}")

    def _cleanup(self, api_key_hash: str, now: float):
        # Remove events older than window
        window_start = now - self.window_seconds
        self.events[api_key_hash] = [ts for ts in self.events[api_key_hash] if ts >= window_start]
        # Remove expired jail entry
        if api_key_hash in self.jail_until and self.jail_until[api_key_hash] <= now:
            del self.jail_until[api_key_hash]
            self._save_jail_state()

    def record_event(self, api_key_hash: str, event_type: str):
        """Record a PERFORMANCE_DEGRADED or SECURITY_VIOLATION event.
        If the number of events for the key exceeds the threshold within the
        configured window, the key is jailed for the configured duration.
        """
        now = time.time()
        self._cleanup(api_key_hash, now)
        # Record the event timestamp
        self.events[api_key_hash].append(now)
        # Check for threshold breach
        if len(self.events[api_key_hash]) >= self.threshold:
            # Jail the key
            self.jail_until[api_key_hash] = now + self.jail_seconds
            # Reset events to avoid immediate re‑jailing after release
            self.events[api_key_hash] = []
            self._save_jail_state()

    def is_jailed(self, api_key_hash: str) -> bool:
        now = time.time()
        self._cleanup(api_key_hash, now)
        return api_key_hash in self.jail_until

    def get_jail_remaining(self, api_key_hash: str) -> int:
        """Return remaining jail time in seconds, or 0 if not jailed."""
        if not self.is_jailed(api_key_hash):
            return 0
        return int(max(0.0, self.jail_until[api_key_hash] - time.time()))

