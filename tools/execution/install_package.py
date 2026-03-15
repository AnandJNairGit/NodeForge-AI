"""
Install Package Tool.
Installs Node.js packages via npm.
"""
import os
import subprocess
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

DEFAULT_TIMEOUT = 120  # package installs can take a while


class InstallPackageTool(BaseTool):
    """Installs Node.js packages using npm."""

    @property
    def name(self) -> str:
        return "install_package"

    @property
    def description(self) -> str:
        return (
            "Install a Node.js package using npm. "
            "Runs 'npm install <package>' in the specified working directory. "
            "Use save_dev=true for dev dependencies (--save-dev)."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "package",
                "type": "string",
                "description": "Package name to install (e.g. 'express', 'mongoose', 'jsonwebtoken').",
                "required": True,
            },
            {
                "name": "cwd",
                "type": "string",
                "description": "Working directory (must contain package.json). Defaults to current directory.",
                "required": False,
                "default": ".",
            },
            {
                "name": "save_dev",
                "type": "boolean",
                "description": "Install as a dev dependency (--save-dev). Default is false.",
                "required": False,
                "default": False,
            },
            {
                "name": "global_install",
                "type": "boolean",
                "description": "Install globally (--global). Default is false.",
                "required": False,
                "default": False,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        package = kwargs["package"]
        cwd = kwargs.get("cwd", ".")
        save_dev = kwargs.get("save_dev", False)
        global_install = kwargs.get("global_install", False)

        abs_cwd = os.path.abspath(cwd)

        if not os.path.isdir(abs_cwd):
            return ToolResult.fail(f"Working directory not found: {abs_cwd}")

        # Warn if no package.json exists (unless global install)
        if not global_install and not os.path.exists(os.path.join(abs_cwd, "package.json")):
            return ToolResult.fail(
                f"No package.json found in {abs_cwd}. "
                f"Run 'npm init -y' first to initialize the Node.js project."
            )

        # Build the npm install command
        cmd = f"npm install {package}"
        if save_dev:
            cmd += " --save-dev"
        if global_install:
            cmd += " --global"

        try:
            result = subprocess.run(
                cmd,
                shell=True,
                cwd=abs_cwd,
                capture_output=True,
                text=True,
                timeout=DEFAULT_TIMEOUT,
            )

            stdout = result.stdout or ""
            stderr = result.stderr or ""
            exit_code = result.returncode

            if exit_code == 0:
                dep_type = "dev dependency" if save_dev else "dependency"
                scope = "globally" if global_install else f"as {dep_type}"
                output = f"Successfully installed '{package}' {scope}."
                if stdout.strip():
                    # Show condensed output
                    output_lines = stdout.strip().splitlines()
                    if len(output_lines) > 10:
                        output += "\n" + "\n".join(output_lines[-10:])
                    else:
                        output += "\n" + stdout.strip()

                return ToolResult.ok(
                    output,
                    package=package,
                    exit_code=exit_code,
                    dev=save_dev,
                )
            else:
                return ToolResult.fail(
                    f"Failed to install '{package}'.\n"
                    f"Exit code: {exit_code}\n"
                    f"Error: {stderr.strip()}"
                )

        except subprocess.TimeoutExpired:
            return ToolResult.fail(
                f"Install timed out after {DEFAULT_TIMEOUT}s: {cmd}"
            )
        except Exception as e:
            return ToolResult.fail(f"Install failed: {str(e)}")
