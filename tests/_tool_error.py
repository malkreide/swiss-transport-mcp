"""Assert that a tool call fails the way a client sees a failure.

Missing keys and upstream failures raise `ToolError`, so the SDK answers with
`isError: true`. The message text is unchanged, so these tests keep
asserting on the text, after first asserting that the call did not come
back as a result.
"""

from __future__ import annotations

from collections.abc import Awaitable

import pytest
from mcp.server.mcpserver.exceptions import ToolError


async def expect_tool_error(call: Awaitable[object]) -> str:
    """Await `call`, require a `ToolError`, return its message."""
    with pytest.raises(ToolError) as excinfo:
        await call
    return str(excinfo.value)
