"""Reusable Google Gemini AI engine for BrainBytes.

Uses Google's official `google-genai` SDK. Reads credentials exclusively from
environment variables (`GEMINI_API_KEY` and `GEMINI_MODEL`) via python-dotenv
(with an optional safe fallback to Streamlit Cloud secrets when deployed).
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

from utils.validators import extract_json_object, is_valid_api_key

# Load variables from local .env file if one exists (never overrides real env vars)
load_dotenv(override=False)

# Used ONLY when GEMINI_MODEL is left blank in .env
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class AIEngineError(Exception):
    """User-friendly exception raised when Gemini requests cannot complete."""

    def __init__(self, message: str, error_type: str = "general") -> None:
        super().__init__(message)
        self.error_type = error_type


def _read_secret_or_env(var_name: str) -> str:
    """Read a config value from environment variables (or Streamlit secrets)."""
    value = os.getenv(var_name, "").strip()
    if value:
        return value

    # Optional Streamlit Cloud support without crashing when run outside Streamlit
    try:
        import streamlit as st

        if var_name in st.secrets:
            secret_value = str(st.secrets[var_name]).strip()
            if secret_value:
                return secret_value
    except Exception:
        pass

    return ""


def load_gemini_config() -> tuple[str, str, bool]:
    """Load Gemini API key and model name from the environment.

    Returns:
        (api_key, model_name, is_model_explicitly_configured)
    """
    api_key = _read_secret_or_env("GEMINI_API_KEY")
    configured_model = _read_secret_or_env("GEMINI_MODEL")
    if configured_model:
        return api_key, configured_model, True
    return api_key, DEFAULT_GEMINI_MODEL, False


class BrainBytesAIEngine:
    """Wrapper around Google's `google-genai` SDK for structured JSON analysis."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        env_key, env_model, env_model_explicit = load_gemini_config()
        self._api_key = (api_key if api_key is not None else env_key).strip()
        if model is not None and model.strip():
            self.model = model.strip()
            self.model_explicitly_configured = True
        else:
            self.model = env_model
            self.model_explicitly_configured = env_model_explicit

        self._client: Any | None = None

    def is_configured(self) -> bool:
        """Return True if a usable GEMINI_API_KEY is available."""
        return is_valid_api_key(self._api_key)

    def get_status(self) -> dict[str, Any]:
        """Return safe connection status info (NEVER exposes the API key)."""
        configured = self.is_configured()
        if configured:
            message = f"Ready — using model `{self.model}`."
        else:
            message = (
                "GEMINI_API_KEY is not configured. Copy `.env.example` to `.env`, "
                "add your Gemini API key, and restart the app."
            )
        return {
            "configured": configured,
            "model": self.model,
            "model_explicit": self.model_explicitly_configured,
            "message": message,
        }

    def _get_client(self) -> Any:
        """Lazily create the `google.genai.Client` instance."""
        if not self.is_configured():
            raise AIEngineError(
                "No valid GEMINI_API_KEY was found. Please create a `.env` file "
                "(copied from `.env.example`), paste your Gemini API key after "
                "`GEMINI_API_KEY=`, and restart BrainBytes.",
                error_type="missing_key",
            )

        if self._client is not None:
            return self._client

        try:
            from google import genai
        except ImportError as exc:
            raise AIEngineError(
                "The `google-genai` package is not installed. Run "
                "`pip install -r requirements.txt` and restart BrainBytes.",
                error_type="sdk_missing",
            ) from exc

        try:
            self._client = genai.Client(api_key=self._api_key)
        except Exception as exc:
            raise AIEngineError(
                f"Could not initialize the Gemini client: {exc}",
                error_type="auth_error",
            ) from exc

        return self._client

    def generate_json(
        self,
        prompt: str,
        system_instruction: str,
        image_bytes: bytes | None = None,
        image_mime_type: str | None = None,
        pdf_bytes: bytes | None = None,
        pdf_mime_type: str = "application/pdf",
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Send a text or multimodal request to Gemini and return parsed JSON."""
        client = self._get_client()

        try:
            from google.genai import types
        except ImportError as exc:
            raise AIEngineError(
                "The `google-genai` package is not installed. Run "
                "`pip install -r requirements.txt` and restart BrainBytes.",
                error_type="sdk_missing",
            ) from exc

        contents: list[Any] = []

        if image_bytes and image_mime_type:
            contents.append(
                types.Part.from_bytes(data=image_bytes, mime_type=image_mime_type)
            )

        if pdf_bytes:
            contents.append(
                types.Part.from_bytes(data=pdf_bytes, mime_type=pdf_mime_type)
            )

        contents.append(types.Part.from_text(text=prompt))

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=temperature,
        )

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            raise self._translate_api_error(exc) from exc

        raw_text = getattr(response, "text", None)
        if not raw_text or not str(raw_text).strip():
            raise AIEngineError(
                "Gemini returned an empty response. Please try again or rephrase your submission.",
                error_type="invalid_response",
            )

        try:
            return extract_json_object(str(raw_text))
        except ValueError as exc:
            raise AIEngineError(
                f"Gemini returned a response that could not be parsed as JSON ({exc}). "
                "Please try clicking Analyse again.",
                error_type="invalid_response",
            ) from exc

    def _translate_api_error(self, exc: Exception) -> AIEngineError:
        """Convert raw SDK errors into clear, beginner-friendly messages."""
        detail = str(exc)
        lowered = detail.lower()

        if any(token in lowered for token in ("api_key_invalid", "api key not valid", "401", "unauthenticated")):
            return AIEngineError(
                "Your GEMINI_API_KEY was rejected by Google. Double-check the key in your "
                "`.env` file (with no extra quotes or spaces) and restart the app.",
                error_type="auth_error",
            )

        if any(token in lowered for token in ("resource_exhausted", "quota", "rate limit", "429")):
            return AIEngineError(
                "The Gemini free-tier rate limit or quota was reached. Wait a few seconds "
                "and try again.",
                error_type="quota_error",
            )

        if any(token in lowered for token in ("not_found", "404", "model", "unsupported")):
            return AIEngineError(
                f"Model `{self.model}` could not be used ({detail}). "
                "Check `GEMINI_MODEL` in your `.env` file (for example, `gemini-2.5-flash`).",
                error_type="model_error",
            )

        if any(
            token in lowered
            for token in ("connection", "timeout", "timed out", "network", "dns", "ssl", "socket")
        ):
            return AIEngineError(
                "Could not connect to the Gemini API. Please check your internet connection "
                "and try again.",
                error_type="network_error",
            )

        return AIEngineError(
            f"An unexpected Gemini API error occurred: {detail}",
            error_type="general",
        )
