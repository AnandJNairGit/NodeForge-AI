import typer

app = typer.Typer()

@app.callback(invoke_without_command=True)
def main():
    """Index the project files into the vector database."""
    typer.echo("Running index command...")
