# utility/utils_workflow.py
# -----------------------------------------------------------------------------
# Minimal OpenAI helpers for Session 7 workflows (NO response_format).
# - llm_text(): plain text completion via Responses API
# - llm_json(): plain-prompt JSON with robust parsing + retries
# - parse helpers to strip code fences and extract trailing JSON blocks
#
# Usage:
#   from utility.utils_workflow import llm_text, llm_json
#   data = llm_json("Return ONLY JSON: {\"ok\": true}")
# -----------------------------------------------------------------------------

from __future__ import annotations
import os
import re
import json
import time
from typing import Any, Dict, Iterable, Optional, Sequence

from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

# Single client (reads OPENAI_API_KEY from env)
_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# -----------------------------
# Internal parsing utilities
# -----------------------------
def _extract_text(resp) -> str:
    """
    Pull text out of Responses API result *without* relying on response_format.
    Supports newer SDK fields (.output_text) and falls back to content blocks.
    """
    # Preferred convenience field (newer SDKs)
    txt = getattr(resp, "output_text", None)
    if txt:
        return txt

    # Fallback to raw output blocks
    blocks = getattr(resp, "output", [])
    if blocks and getattr(blocks[0], "content", []):
        first = blocks[0].content[0]
        # Some SDKs expose .text, others .__dict__ with { "type":"output_text", "text": ... }
        if hasattr(first, "text") and first.text is not None:
            return first.text
        # Extremely defensive fallback
        maybe_text = getattr(first, "value", None) or getattr(first, "text", None)
        if maybe_text:
            return maybe_text

    raise ValueError("Empty model response (no output_text/content).")


_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.DOTALL)

def _strip_code_fences(s: str) -> str:
    """Remove triple-backtick fences if present."""
    if s.strip().startswith("```"):
        return _CODE_FENCE_RE.sub("", s).strip()
    return s.strip()

def _last_json_object(s: str) -> str:
    """
    Heuristic: grab the last {...} block in the string.
    Useful if the model added short pre/post text despite strict prompting.
    """
    m = re.search(r"\{[\s\S]*\}\s*$", s.strip())
    if not m:
        raise ValueError("No JSON object found in model output.")
    return m.group(0)

def _parse_json_maybe(text: str) -> Dict[str, Any]:
    """
    Try multiple strategies to parse JSON from model output.
    """
    text = _strip_code_fences(text)

    # Try direct parse first
    try:
        return json.loads(text)
    except Exception:
        pass

    # Then try grabbing the last JSON object
    return json.loads(_last_json_object(text))


# -----------------------------
# Public LLM helpers (no response_format)
# -----------------------------
def llm_text(
    prompt: str,
    *,
    model: str = "gpt-4o-mini",
    temperature: float = 0.0,
    max_retries: int = 3,
    backoff_sec: float = 1.5,
) -> str:
    """
    Plain text generation using the Responses API (no response_format).
    """
    last_err: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = _client.responses.create(model=model, input=prompt, temperature=temperature)
            return _extract_text(resp)
        except Exception as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(backoff_sec * attempt)
            else:
                raise
    # Not reached
    raise last_err  # type: ignore[misc]


def llm_json(
    prompt: str,
    *,
    model: str = "gpt-4o-mini",
    temperature: float = 0.0,
    max_retries: int = 3,
    backoff_sec: float = 1.5,
    required_keys: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Ask the model (via prompt) to return ONLY a JSON object, then parse it locally.
    No response_format is used. Robust to minor formatting like code fences.

    Args:
      prompt: Your task prompt (we’ll append strict JSON-only instructions).
      model:  OpenAI model (e.g., gpt-4o, gpt-4o-mini).
      required_keys: If provided, assert these keys exist in the parsed dict.

    Returns:
      Parsed JSON dict.
    """
    strict_prompt = (
        f"{prompt}\n\n"
        "Return ONLY a valid JSON object. No prose, no code fences, no explanations."
    )

    last_err: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = _client.responses.create(model=model, input=strict_prompt, temperature=temperature)
            text = _extract_text(resp)
            data = _parse_json_maybe(text)

            if required_keys:
                missing = [k for k in required_keys if k not in data]
                if missing:
                    raise ValueError(f"Missing JSON keys: {missing}")

            return data
        except Exception as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(backoff_sec * attempt)
            else:
                raise
    # Not reached
    raise last_err  # type: ignore[misc]


# -----------------------------
# Optional tiny helpers for workflows
# -----------------------------
def ensure_keys(d: Dict[str, Any], keys: Iterable[str]) -> Dict[str, Any]:
    """
    Validate required keys exist; return dict for chaining.
    """
    missing = [k for k in keys if k not in d]
    if missing:
        raise KeyError(f"Missing required keys: {missing}")
    return d


def pretty_json(d: Dict[str, Any]) -> str:
    """Consistent pretty-print (useful in logs)."""
    return json.dumps(d, indent=2, ensure_ascii=False, sort_keys=False)
