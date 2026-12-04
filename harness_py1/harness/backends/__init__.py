"""Backend registry. Each module exposes run(prompt, max_turns, model, log)."""

from __future__ import annotations

from . import agent_sdk, anthropic_sdk, stub

BACKENDS = {
    "stub": stub.run,
    "anthropic": anthropic_sdk.run,
    "agent-sdk": agent_sdk.run,
}
