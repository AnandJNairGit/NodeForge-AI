import typer

app = typer.Typer()

@app.callback(invoke_without_command=True)
def main():
    """Debug and fix issues in the current project."""
    typer.echo("Running fix command...")
