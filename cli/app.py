"""
CLI Application Definition.
Registers Typer subcommands for the nodeforge-ai terminal interface.
"""
import typer
from .commands import generate, fix, analyze, index

app = typer.Typer(
    name="node-agent",
    help="NodeForge AI CLI - Scaffolds and manages Node.js backends using LLMs and RAG.",
    add_completion=False,
)

# Register subcommands
app.add_typer(generate.app, name="generate", help="Generate code or full features based on prompts.")
app.add_typer(fix.app, name="fix", help="Debug and fix issues in the current project.")
app.add_typer(analyze.app, name="analyze", help="Analyze the codebase for improvements or errors.")
app.add_typer(index.app, name="index", help="Index the project files into the vector database.")

if __name__ == "__main__":
    app()
