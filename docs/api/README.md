---
title: API Reference
when_to_read:
  - When navigating the API docs
  - When choosing which module reference to open next
summary: Index of the TinyAgent API reference pages by module and feature area.
last_updated: "2026-06-21"
---

# API Reference

Complete API documentation for the tinyagent package.

## Core Modules

| Module | Description |
|--------|-------------|
| [agent](agent.md) | `Agent` class - main entry point |
| [agent_types](agent_types.md) | Type definitions (messages, events, tools) |
| [agent_loop](agent_loop.md) | Core execution loop |
| [agent_tool_execution](agent_tool_execution.md) | Tool execution helpers |

## Features

| Module | Description |
|--------|-------------|
| [caching](caching.md) | Prompt caching for reduced cost and latency |
| [tool-loop-controls](tool-loop-controls.md) | Terminal tool results and host-side loop-control hooks |
| [usage-semantics](usage-semantics.md) | Canonical usage contract and token semantics for the built-in provider path |

## Providers

| Module | Description |
|--------|-------------|
| [providers](providers.md) | Optional alchemy binding adapter and Proxy providers |
| [openai-compatible-endpoints](openai-compatible-endpoints.md) | Using `OpenAICompatModel.base_url` with OpenAI-compatible endpoints |
| [minimax-single-tool-example](minimax-single-tool-example.md) | One minimal live MiniMax tool-call example |
| [floo-sandbox-example](floo-sandbox-example.md) | Run model-written Python in an isolated Floo sandbox via an `AgentTool` |
| [usage-semantics](usage-semantics.md) | Canonical `usage` schema, field mapping, and precedence rules |

## Quick Reference

### Common Imports

```python
# Agent
from tinyagent import Agent, AgentOptions

# Types
from tinyagent import (
    AgentMessage,
    UserMessage,
    AssistantMessage,
    ToolResultMessage,
    AgentTool,
    AgentToolResult,
    ToolLoopControl,
    AgentEvent,
    AgentState,
)

# Providers
from tinyagent.alchemy_provider import (
    OpenAICompatModel,
    stream_alchemy_openai_completions,
)

# Helpers
from tinyagent import (
    extract_text,
    default_convert_to_llm,
)
```

### Type Hierarchy

```
AgentMessage
├── Message (LLM-compatible)
│   ├── UserMessage
│   ├── AssistantMessage
│   └── ToolResultMessage
└── CustomAgentMessage (custom roles)

AgentEvent
├── AgentStartEvent / AgentEndEvent
├── TurnStartEvent / TurnEndEvent
├── MessageStartEvent / MessageUpdateEvent / MessageEndEvent
└── ToolExecutionStartEvent / ToolExecutionUpdateEvent / ToolExecutionEndEvent

Content Types
├── TextContent
├── ImageContent
├── ThinkingContent
└── ToolCallContent
```

### Callback Signatures

```python
import asyncio
from typing import Awaitable, Callable
from tinyagent import AgentMessage, Message, AgentToolResult

# Convert messages before LLM call
ConvertToLlmCallback = Callable[
    [list[AgentMessage]],
    list[Message] | Awaitable[list[Message]]
]

# Transform context before LLM call
TransformContextCallback = Callable[
    [list[AgentMessage], asyncio.Event | None],
    Awaitable[list[AgentMessage]]
]

# Resolve API key dynamically
ApiKeyResolverCallback = Callable[
    [str],  # provider name
    str | None | Awaitable[str | None]
]

# Tool progress updates
AgentToolUpdateCallback = Callable[[AgentToolResult], None]

# Host-side tool-loop controls
BeforeToolCallFn = Callable[..., ToolLoopControl | None]
AfterToolCallFn = Callable[..., ToolLoopControl | None]
ShouldStopAfterTurnFn = Callable[..., bool]
```

## Runtime Cutover Validation

After installing the optional external binding, validate the typed event/model
contract with the live harness:

```bash
uv run python docs/harness/tool_call_types_harness.py
```

The harness prints only model type names and performs one real tool-call validation.
```
