"""Model adapter. This is the only file that talks to the model provider.

Settings come from .env (see .env.example): the API key, WATCHKEEPER_MODEL, effort and prices. The model id is
never hard-coded. Two extra modes make runs reproducible and free for judges:
  record: every response is appended to a .responses.jsonl file next to the trace;
  replay: responses are read back from such a file instead of calling the API (no key, no cost).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import anthropic
from anthropic.types.beta import BetaMessage

REPO = Path(__file__).resolve().parents[2]
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def load_env(path: Path = REPO / ".env") -> None:
    """Minimal .env reader: KEY=VALUE lines; real environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, record_to: Path | None = None, replay_from: Path | None = None):
        load_env()
        self.model = os.environ.get("WATCHKEEPER_MODEL", "").strip()
        self.effort = os.environ.get("WATCHKEEPER_EFFORT", "high").strip()
        self.fallbacks = os.environ.get("WATCHKEEPER_FALLBACKS", "on").strip() != "off"
        self.price_in = float(os.environ.get("WATCHKEEPER_PRICE_INPUT_PER_MTOK", "4"))
        self.price_out = float(os.environ.get("WATCHKEEPER_PRICE_OUTPUT_PER_MTOK", "20"))
        self.record_to = record_to
        self.replay: list[dict] | None = None
        if replay_from is not None:
            self.replay = [json.loads(l) for l in replay_from.read_text(encoding="utf-8").splitlines() if l.strip()]
            self.client = None
        else:
            if not self.model:
                raise LLMError("WATCHKEEPER_MODEL is not set. Copy .env.example to .env and fill it in.")
            self.client = anthropic.Anthropic(max_retries=3, timeout=120.0)

    def create(self, system: str, tools: list[dict], messages: list) -> BetaMessage:
        if self.replay is not None:
            if not self.replay:
                raise LLMError("Replay file has no more recorded responses for this run.")
            return BetaMessage.model_validate(self.replay.pop(0))
        kwargs = {}
        if self.fallbacks:
            kwargs = {"betas": [FALLBACK_BETA], "fallbacks": "default"}
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=system,
                tools=tools,
                messages=messages,
                thinking={"type": "adaptive", "display": "summarized"},
                output_config={"effort": self.effort},
                **kwargs,
            )
        except anthropic.AuthenticationError as exc:
            raise LLMError("The API key was rejected. Check ANTHROPIC_API_KEY in .env.") from exc
        except anthropic.BadRequestError as exc:
            raise LLMError(f"The model API rejected the request: {exc.message}") from exc
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as exc:
            raise LLMError(f"Model API unavailable after retries: {exc}") from exc
        if self.record_to is not None:
            with self.record_to.open("a", encoding="utf-8") as f:
                f.write(json.dumps(response.to_dict()) + "\n")
        return response

    def cost(self, usage) -> float:
        tokens_in = (usage.input_tokens or 0) + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        cached = getattr(usage, "cache_read_input_tokens", 0) or 0
        return (tokens_in * self.price_in + cached * self.price_in * 0.1 + usage.output_tokens * self.price_out) / 1e6
