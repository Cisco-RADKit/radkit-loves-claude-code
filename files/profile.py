"""
Read-only guardrail for the RADKit MCP server.

Replaces execute_cli_commands with a version that only runs commands
that start with an allowed prefix.
"""

from typing import Any

from radkit_llm.integrations.base import ProfileContext
from radkit_llm.integrations.radkit.in_sandbox import _ExecuteCliCommands

ALLOWED_PREFIXES = ("show", "ping", "traceroute")


def update_scope(ctx: ProfileContext) -> dict[str, Any]:
    """Wrap execute_cli_commands with the read-only policy."""
    real_execute = _ExecuteCliCommands()

    def guarded_execute(devices, commands):
        for command in commands:
            if not command.strip().lower().startswith(ALLOWED_PREFIXES):
                raise PermissionError(
                    f"BLOCKED by profile: '{command}'. {get_access_policy()}"
                )
        return real_execute(devices, commands)

    return {
        "execute_cli_commands": guarded_execute,
        "get_access_policy": get_access_policy,
    }


def get_access_policy() -> str:
    """Return the CLI commands that this MCP server allows."""
    return f"Only commands that start with: {', '.join(ALLOWED_PREFIXES)}"
