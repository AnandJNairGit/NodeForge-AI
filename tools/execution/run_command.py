"""
Run Command Tool.
Executes a shell command in a subprocess and returns the output.
"""
import os
import subprocess
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Maximum output length to prevent context overflow
MAX_OUTPUT_CHARS = 10_000
DEFAULT_TIMEOUT = 60  # seconds


class RunCommandTool(BaseTool):
    """Runs shell commands and returns stdout, stderr, and exit code."""

    @property
    def name(self) -> str:
        return "run_command"

    @property
    def description(self) -> str:
        return (
            "Execute a shell command in a subprocess. "
            "Returns stdout, stderr, and exit code. "
            "Supports working directory and timeout. "
            "Output is capped to prevent context overflow."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "command",
                "type": "string",
                "description": "The shell command to execute.",
                "required": True,
            },
            {
                "name": "cwd",
                "type": "string",
                "description": "Working directory for the command. Defaults to current directory.",
                "required": False,
                "default": ".",
            },
            {
                "name": "timeout",
                "type": "integer",
                "description": "Timeout in seconds. Default is 60.",
                "required": False,
                "default": 60,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        command = kwargs["command"]
        cwd = kwargs.get("cwd", ".")
        timeout = kwargs.get("timeout", DEFAULT_TIMEOUT)

        abs_cwd = os.path.abspath(cwd)

        if not os.path.isdir(abs_cwd):
            return ToolResult.fail(f"Working directory not found: {abs_cwd}")

        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=abs_cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            stdout = result.stdout or ""
            stderr = result.stderr or ""
            exit_code = result.returncode

            # Truncate output if too long
            stdout_truncated = False
            stderr_truncated = False

            if len(stdout) > MAX_OUTPUT_CHARS:
                stdout = stdout[:MAX_OUTPUT_CHARS] + "\n... [output truncated]"
                stdout_truncated = True

            if len(stderr) > MAX_OUTPUT_CHARS:
                stderr = stderr[:MAX_OUTPUT_CHARS] + "\n... [stderr truncated]"
                stderr_truncated = True

            # Build output
            output_parts = [f"Exit code: {exit_code}"]

            if stdout.strip():
                output_parts.append(f"\n--- stdout ---\n{stdout}")

            if stderr.strip():
                output_parts.append(f"\n--- stderr ---\n{stderr}")

            output = "\n".join(output_parts)
            success = exit_code == 0

            return ToolResult(
                success=success,
                output=output,
                error=stderr.strip() if not success else None,
                metadata={
                    "exit_code": exit_code,
                    "cwd": abs_cwd,
                    "stdout_truncated": stdout_truncated,
                    "stderr_truncated": stderr_truncated,
                },
            )

        except subprocess.TimeoutExpired:
            return ToolResult.fail(
                f"Command timed out after {timeout} seconds: {command}"
            )
        except FileNotFoundError:
            return ToolResult.fail(f"Command not found: {command}")
        except Exception as e:
            return ToolResult.fail(f"Command execution failed: {str(e)}")
