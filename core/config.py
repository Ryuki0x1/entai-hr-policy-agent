"""Small explicit configuration loader. Never executes .env contents."""
import os
from pathlib import Path

from core.runtime import ROOT


def settings(path: Path | None = None) -> dict:
    allowed = {'GEMINI_API_KEY', 'GEMINI_MODEL', 'FREE_TIER_CONFIRMED'}
    values = {}
    path = path or ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            key, sep, value = line.partition('=')
            if sep and key.strip() in allowed:
                values[key.strip()] = value.strip().strip('\"\'')
    for key in allowed:
        if key in os.environ:
            values[key] = os.environ[key]
    return values


def configured_model(values: dict):
    if values.get('FREE_TIER_CONFIRMED', '').lower() != 'true':
        return None
    key = values.get('GEMINI_API_KEY', '').strip()
    model = values.get('GEMINI_MODEL', '').strip()
    # Restrict this demo to the model whose free-tier terms were checked.
    if not key or key.startswith('your_') or model != 'gemini-3.5-flash-lite':
        return None
    from core.models import GeminiModel
    return GeminiModel(model=model, api_key=key)
