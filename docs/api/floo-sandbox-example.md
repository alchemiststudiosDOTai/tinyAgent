---
title: Floo Sandbox Code Execution Example
summary: One minimal example running model-written Python in an isolated Floo sandbox through a TinyAgent tool.
when_to_read:
  - When giving an agent isolated code execution instead of host execution
  - When wiring a sandbox-backed tool with AgentTool
last_updated: "2026-12-11"
ontological_relations:
  - extends: minimax-single-tool-example.md
  - implemented_by: ../../examples/example_floo_sandbox.py
  - composes_with: agent.md#AgentOptions
---

# Floo Sandbox Code Execution Example

[Floo](https://getfloo.com) runs isolated code-execution sandboxes for
agents: a sandbox's files live in a workspace, and a micro-VM attaches only
while a command runs. This example wraps that as a TinyAgent tool, so the
model can run Python it writes without executing anything on the host
machine.

It shows one tool:

- defined with OpenAI-style `parameters`
- exposed to the model via `AgentTool`
- executed in a fresh Floo sandbox per call via the `floo-sandbox` SDK
- returned as an `AgentToolResult` carrying stdout, stderr, and exit code
- followed by a short final assistant answer

## Requirements

- `tinyagent._alchemy` available in this repo, either by:
  - using a wheel that already includes the extension, or
  - building the in-repo `rust/` crate and staging the artifact into `tinyagent/`
- `pip install floo-sandbox`
- `FLOO_API_KEY` set to a Floo API key (plus `FLOO_ORG_ID` for a person's key)
- A model provider key, e.g. `MINIMAX_API_KEY`

Example `.env`:

```dotenv
FLOO_API_KEY=...
MINIMAX_API_KEY=...
```

## Run it

```bash
set -a
source .env >/dev/null 2>&1
set +a
uv run python examples/example_floo_sandbox.py
```

The example defaults to MiniMax; override provider, model, and base URL via
`FLOO_SANDBOX_EXAMPLE_PROVIDER`, `FLOO_SANDBOX_EXAMPLE_MODEL`, and
`FLOO_SANDBOX_EXAMPLE_BASE_URL`.

## The tool

`build_floo_sandbox_tool()` in `examples/example_floo_sandbox.py` returns an
`AgentTool` named `run_python_code`. Its `execute` function follows the same
contract as the other examples: it validates arguments, emits an
`on_update` progress result, runs the synchronous `floo-sandbox` SDK in a
worker thread so the agent loop stays unblocked, and returns structured
`details`. The SDK import is lazy, so the example module stays importable
without `floo-sandbox` installed; only calling the tool needs it.

```python
from examples.example_floo_sandbox import build_floo_sandbox_tool

agent.set_tools([build_floo_sandbox_tool()])
```

Each call creates a sandbox from `Image.debian_slim()`, writes the code to
`/tmp/main.py`, runs `python3 /tmp/main.py` with the requested timeout
(default 60 seconds, capped at 600), and terminates the sandbox in a
`finally` block, so a failed run never leaks a sandbox.

## Tool schema

```json
{
  "type": "object",
  "properties": {
    "code": { "type": "string" },
    "timeout_seconds": { "type": "integer", "minimum": 1, "maximum": 600 }
  },
  "required": ["code"]
}
```

## Expected flow

1. The user prompt asks the model to use `run_python_code`.
2. The model emits a tool call with the Python source as JSON arguments.
3. TinyAgent executes the tool, which runs the code in a Floo sandbox.
4. The tool returns stdout, stderr, and the exit code.
5. TinyAgent appends a `ToolResultMessage`.
6. The model sends the final natural-language answer.

## Expected result

Typical final answer:

```text
The sum of the squares of the integers from 1 to 100 is 338350.
```

Typical tool result details:

```json
{
  "input": { "code": "print(sum(i * i for i in range(1, 101)))", "timeout_seconds": 60 },
  "output": { "stdout": "338350\n", "stderr": "", "returncode": 0 }
}
```
