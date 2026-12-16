"""Talks to the model server set in config.toml."""
import json, re, tomllib
from pathlib import Path
import httpx

CONFIG = tomllib.loads((Path(__file__).parent / "config.toml").read_text())

class ModelError(Exception):
    pass

def ask(messages, fields):
    """Returns a dict with exactly the given text fields."""
    schema = {"type": "object", "properties": {f: {"type": "string"} for f in fields},
              "required": list(fields), "additionalProperties": False}
    body = {"messages": messages, "temperature": CONFIG["temperature"], "max_tokens": CONFIG["max_tokens"],
            "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}}
    try:
        r = httpx.post(CONFIG["model_url"].rstrip("/") + "/v1/chat/completions", json=body, timeout=CONFIG["timeout_seconds"])
    except httpx.HTTPError as e:
        raise ModelError(f"cannot reach the model at {CONFIG['model_url']}: {e}") from e
    if r.status_code != 200:
        raise ModelError(f"model server returned {r.status_code}: {r.text[:300]}")
    text = r.json()["choices"][0]["message"].get("content") or ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    try:
        out = json.loads(text)
        return {f: str(out[f]).strip() for f in fields}
    except (ValueError, KeyError, TypeError):
        return None          # cut off or malformed; the caller retries
