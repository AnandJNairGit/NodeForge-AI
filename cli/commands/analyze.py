import typer

app = typer.Typer()

@app.callback(invoke_without_command=True)
def main():
    """Analyze the codebase for improvements or errors."""
    typer.echo("Running analyze command...")
