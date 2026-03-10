import typer

app = typer.Typer()

@app.callback(invoke_without_command=True)
def main(component: str = typer.Argument(None, help="The component to generate (e.g., auth, router)")):
    """Generate code or full features."""
    if component:
        typer.echo(f"Generating component: {component}")
    else:
        typer.echo("Generating project...")
