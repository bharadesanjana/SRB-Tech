"""
Shared Gemini service for all AI agents.

Provides a single, lazily-initialised interface to the Google Gemini API so that:
  - All agents share one client instance.
  - The backend starts successfully even if GEMINI_API_KEY is missing.
  - Every call has robust error handling with a clear fallback path.

Usage:
    from services.gemini_service import generate_text, generate_json, is_available
"""
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ── Lazy singleton ──────────────────────────────────────────────────────────────
_client: Any = None
_init_done: bool = False

DEFAULT_MODEL = "gemini-2.0-flash"


def _init_client() -> None:
    """Initialise the Gemini client exactly once at first use."""
    global _client, _init_done
    if _init_done:
        return

    # Import settings here (not at module level) to avoid circular imports
    from config.settings import settings

    api_key = settings.GEMINI_API_KEY.strip()

    if not api_key or api_key == "your-gemini-api-key-here":
        logger.warning(
            "[GeminiService] GEMINI_API_KEY is not set. "
            "AI features will use rule-based fallback responses. "
            "Set GEMINI_API_KEY in backend/.env to enable full AI."
        )
        _init_done = True
        return

    try:
        from google import genai  # type: ignore

        _client = genai.Client(api_key=api_key)
        logger.info("[GeminiService] [OK] Gemini client initialised successfully (model: %s).", DEFAULT_MODEL)

    except ImportError:
        logger.error(
            "[GeminiService] 'google-genai' package is not installed. "
            "Run:  pip install google-genai>=1.0.0"
        )
    except Exception as exc:
        logger.error("[GeminiService] Failed to initialise Gemini client: %s", exc)

    _init_done = True


# ── Public helpers ──────────────────────────────────────────────────────────────

def is_available() -> bool:
    """Return True if the Gemini client is ready to handle requests."""
    _init_client()
    return _client is not None


def generate_text(prompt: str, model: str = DEFAULT_MODEL) -> Optional[str]:
    """
    Generate plain text using the Gemini API.

    Args:
        prompt: The full prompt string to send.
        model:  Gemini model name (default: gemini-2.0-flash).

    Returns:
        The generated text string, or None if the call fails / client not available.
        Callers must handle the None case with a fallback response.
    """
    _init_client()
    if _client is None:
        return None

    try:
        response = _client.models.generate_content(
            model=model,
            contents=prompt,
        )
        return response.text
    except Exception as exc:
        logger.error("[GeminiService] generate_text() failed: %s", exc)
        return None


def generate_json(prompt: str, model: str = DEFAULT_MODEL) -> Optional[Dict[str, Any]]:
    """
    Generate structured JSON using the Gemini API.

    The model is instructed to return only valid JSON via response_mime_type.

    Args:
        prompt: The full prompt string to send.
        model:  Gemini model name (default: gemini-2.0-flash).

    Returns:
        A parsed dict, or None if the call or JSON parsing fails.
        Callers must handle the None case with a fallback dict.
    """
    _init_client()
    if _client is None:
        return None

    try:
        from google.genai import types  # type: ignore

        response = _client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7,
            ),
        )
        return json.loads(response.text)
    except json.JSONDecodeError as exc:
        logger.error("[GeminiService] generate_json() — could not parse Gemini response as JSON: %s", exc)
        return None
    except Exception as exc:
        logger.error("[GeminiService] generate_json() failed: %s", exc)
        return None
