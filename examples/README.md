# Examples

Small, runnable examples for `roshan-baaz-mcp`. None of these require network
access — they introspect the server locally.

## `inspect_server.py`

Builds the FastMCP server and prints every registered tool, a one-line summary,
and its parameters, followed by the full JSON Schema for `baaz_semantic_search`.

```bash
python examples/inspect_server.py
```

This is handy for confirming what an MCP client will see when it lists tools,
and for double-checking that each tool exposes the optional `instance` argument.

## Calling a tool for real

To exercise a tool against a live Baaz deployment, configure an instance and run
the server under an MCP client (see the top-level [README](../README.md)):

```bash
export ROSHAN_BAAZ_BASE_URL=https://baaz.roshan-ai.ir
export ROSHAN_BAAZ_TOKEN=your-secret-token
python -m roshan_baaz_mcp
```

Then call, e.g., `baaz_semantic_search` with `{"index": "mydocs", "text": "..."}`
from your client. Omit `instance` to use the default, or pass
`"instance": "<name>"` to target a specific configured deployment (discover names
with the `list_instances` tool).
