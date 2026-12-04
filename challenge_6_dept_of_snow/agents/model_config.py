"""Shared Gemini 3 model and retry configuration for Challenge 6 agents."""

from __future__ import annotations

import os

from google.adk.models.google_llm import Gemini
from google.adk.workflow import RetryConfig

MODEL_NAME = os.environ.get("ADS_MODEL_NAME", "gemini-3-flash-preview")
MODEL_LOCATION = os.environ.get("ADS_MODEL_LOCATION", "global")


def create_gemini_model(model_name: str = MODEL_NAME) -> Gemini:
    """Creates an ADK Gemini model configured for the Vertex AI global endpoint.

    Passing `client_kwargs={"location": "global"}` ensures Gemini 3.x models work
    even when `GOOGLE_CLOUD_LOCATION` is set to a regional value (e.g., `us-central1`).
    """
    return Gemini(
        model=model_name,
        client_kwargs={"location": MODEL_LOCATION},
    )


def create_retry_config() -> RetryConfig:
    """Returns the standard retry policy for Challenge 6 LLM agents."""
    return RetryConfig(
        max_attempts=4,
        initial_delay=2.0,
        backoff_factor=2.0,
    )
