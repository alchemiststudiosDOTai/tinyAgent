#!/usr/bin/env python3
"""Run model-written Python in an isolated Floo sandbox as a TinyAgent tool.

The tool wraps the ``floo-sandbox`` SDK (``pip install floo-sandbox``) so an
agent can execute code without running it on the host machine. Each call
creates a fresh sandbox, writes the code to a file, runs it, and terminates
the sandbox, returning stdout, stderr, and the exit code as the tool result.

Set ``FLOO_API_KEY`` to a Floo API key (plus ``FLOO_ORG_ID`` for a person's
key). To run the full agent example, also set the model provider key, e.g.
``MINIMAX_API_KEY``:

    FLOO_API_KEY=... MINIMAX_API_KEY=... uv run python examples/example_floo_sandbox.py
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from typing import cast

from tinyagent import Agent, AgentOptions, AgentTool, AgentToolResult
from tinyagent.agent_types import JsonObject, TextContent
from tinyagent.alchemy_provider import OpenAICompatModel, stream_alchemy_openai_completions

_DEFAULT_TIMEOUT_SECONDS = 60
_MAX_TIMEOUT_SECONDS = 600


def _coerce_code_argument(args: JsonObject) -> str:
    code = args.get("code")
    if not isinstance(code, str) or not code.strip():
        raise RuntimeError("Tool argument `code` must be a non-empty string")
    return code


def _coerce_timeout_argument(args: JsonObject) -> int:
    raw = args.get("timeout_seconds", _DEFAULT_TIMEOUT_SECONDS)
    if isinstance(raw, bool) or not isinstance(raw, str | int | float):
        raise RuntimeError("Tool argument `timeout_seconds` must be numeric")
    timeout = int(raw)
    return max(1, min(timeout, _MAX_TIMEOUT_SECONDS))


def _run_in_floo_sandbox(code: str, timeout_seconds: int) -> dict[str, object]:
    """Execute ``code`` in a fresh Floo sandbox and return its output.

    Imported lazily so this module stays importable without the optional
    ``floo-sandbox`` package installed.
    """
    import floo_sandbox

    app = floo_sandbox.App.lookup("tinyagent-floo-sandbox", create_if_missing=True)
    sandbox = floo_sandbox.Sandbox.create(
        app=app,
        image=floo_sandbox.Image.debian_slim(),
        timeout=timeout_seconds,
    )
    try:
        sandbox.filesystem.write_text(code, "/tmp/main.py")
        process = sandbox.exec("python3", "/tmp/main.py", timeout=timeout_seconds)
        stdout = process.stdout.read()
        stderr = process.stderr.read()
        return {
            "stdout": stdout,
            "stderr": stderr,
            "returncode": process.wait(),
        }
    finally:
        sandbox.terminate()


async def run_python_code(
    tool_call_id: str,
    args: JsonObject,
    signal: asyncio.Event | None,
    on_update: Callable[[AgentToolResult], None],
) -> AgentToolResult:
    del tool_call_id, signal
    code = _coerce_code_argument(args)
    timeout_seconds = _coerce_timeout_argument(args)

    on_update(
        AgentToolResult(
            content=[TextContent(text="floo_sandbox_started")],
            details={"stage": "sandbox_execution_started", "timeout_seconds": timeout_seconds},
        )
    )

    # The floo-sandbox SDK is synchronous; keep the agent loop unblocked.
    output = await asyncio.to_thread(_run_in_floo_sandbox, code, timeout_seconds)

    stdout = str(output["stdout"])
    stderr = str(output["stderr"])
    returncode = int(cast(int, output["returncode"]))
    text = stdout if returncode == 0 else f"exit code {returncode}\n{stdout}\n{stderr}".strip()
    return AgentToolResult(
        content=[TextContent(text=text or "(no output)")],
        details=cast(
            JsonObject,
            {
                "input": {"code": code, "timeout_seconds": timeout_seconds},
                "output": {
                    "stdout": stdout,
                    "stderr": stderr,
                    "returncode": returncode,
                },
                "contract": {"isolation": "floo-sandbox", "output_type": "stdout+stderr+exit code"},
            },
        ),
    )


def build_floo_sandbox_tool() -> AgentTool:
    """Return the Floo sandbox code-execution tool for ``agent.set_tools``."""
    return AgentTool(
        name="run_python_code",
        description=(
            "Run Python code in an isolated Floo sandbox and return its "
            "stdout, stderr, and exit code. Use this instead of computing "
            "or guessing results that code can produce exactly."
        ),
        parameters={
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Self-contained Python source to execute.",
                },
                "timeout_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": _MAX_TIMEOUT_SECONDS,
                    "description": "Execution timeout in seconds (default 60).",
                },
            },
            "required": ["code"],
        },
        execute=run_python_code,
    )


def _resolve_api_key(provider: str) -> str | None:
    return os.getenv(f"{provider.upper().replace('-', '_')}_API_KEY")


async def main() -> None:
    if not os.getenv("FLOO_API_KEY"):
        raise RuntimeError("Set FLOO_API_KEY to a Floo API key before running this example")

    provider = os.getenv("FLOO_SANDBOX_EXAMPLE_PROVIDER", "minimax")
    agent = Agent(
        AgentOptions(
            stream_fn=stream_alchemy_openai_completions,
            get_api_key=_resolve_api_key,
            session_id="floo-sandbox-example",
        )
    )
    agent.set_model(
        OpenAICompatModel(
            provider=provider,
            api="minimax-completions" if provider.startswith("minimax") else "",
            id=os.getenv("FLOO_SANDBOX_EXAMPLE_MODEL", "MiniMax-M2.5"),
            base_url=os.getenv(
                "FLOO_SANDBOX_EXAMPLE_BASE_URL",
                "https://api.minimax.io/v1/chat/completions",
            ),
            max_tokens=512,
        )
    )
    agent.set_tools([build_floo_sandbox_tool()])
    agent.set_system_prompt(
        "You are a strict tool-using assistant. "
        "Call run_python_code exactly once before answering. "
        "Do not compute the result yourself."
    )

    result = await agent.prompt(
        "Use run_python_code exactly once to print the sum of the squares "
        "of the integers from 1 to 100. After the tool returns, answer with "
        "one short sentence."
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
