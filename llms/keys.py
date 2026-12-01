import json
import os
from pathlib import Path
from typing import Dict, Optional

# In-memory registry of API keys
_API_KEYS: Dict[str, str] = {}


def _app_keys_path() -> Optional[Path]:
    try:
        from ecos.paths import get_keys_file
        return get_keys_file()
    except Exception:
        return None


def load_saved_keys() -> None:
    """Load persisted API keys from AppData keys.json if present."""
    path = _app_keys_path()
    if not path or not path.exists():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for provider, key in data.items():
                if isinstance(provider, str) and isinstance(key, str) and key:
                    set_api_key(provider, key, persist=False)
    except Exception:
        pass


def set_api_key(provider: str, api_key: str, persist: bool = True) -> None:
    """
    Set an API key for a specific provider (e.g., 'openai', 'anthropic', 'deepseek', 'mistral').
    This takes precedence and also exports to os.environ.
    """
    provider_normalized = provider.strip().lower()
    _API_KEYS[provider_normalized] = api_key
    # Also set in environment for any adapters that might read os.environ directly
    env_var = f"{provider_normalized.upper()}_API_KEY"
    os.environ[env_var] = api_key

    if persist:
        path = _app_keys_path()
        if path:
            try:
                existing = {}
                if path.exists():
                    existing = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(existing, dict):
                    existing = {}
                existing[provider_normalized] = api_key
                path.write_text(json.dumps(existing, indent=2), encoding="utf-8")
            except Exception:
                pass

def get_api_key(provider: str) -> Optional[str]:
    """
    Retrieve an API key for a specific provider.
    Checks in-memory registry first, then environment variables.
    """
    provider_normalized = provider.strip().lower()
    
    # 1. Check in-memory registry
    if provider_normalized in _API_KEYS:
        return _API_KEYS[provider_normalized]
    
    # 2. Check environment variables
    env_var = f"{provider_normalized.upper()}_API_KEY"
    if env_var in os.environ:
        return os.environ[env_var]
        
    return None

def load_dotenv(filepath: str = ".env") -> None:
    """
    Lightweight .env loader to load API keys securely without external dependencies.
    """
    if not os.path.exists(filepath):
        return
        
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("\"'")
                os.environ[key] = val
                
                # If it's an API key format provider_API_KEY, auto-register
                if key.endswith("_API_KEY"):
                    provider = key.replace("_API_KEY", "").lower()
                    _API_KEYS[provider] = val
