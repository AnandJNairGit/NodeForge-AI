"""
Check Ollama connection and Qwen 2.5 Coder availability.
"""
import sys
import os

# Add the current directory to path so we can import internal modules
sys.path.append(os.getcwd())

from llm.llm_client import LLMClient
from config.logging_config import setup_logging
from rich.console import Console

console = Console()

def test_connection():
    setup_logging()
    console.print("[bold blue]Testing Ollama Connection...[/bold blue]")
    
    try:
        client = LLMClient()
        console.print(f"Targeting Model: [green]{client.model}[/green]")
        
        console.print("\n[yellow]Sending Test Prompt: 'Who are you?'[/yellow]")
        response = client.generate_response(
            system_prompt="You are a helpful coding assistant.",
            user_prompt="Quickly introduce yourself in one sentence."
        )
        
        console.print(f"\n[bold green]Success![/bold green] Response form {client.model}:")
        console.print(f"[white]{response}[/white]")
        
    except Exception as e:
        console.print(f"\n[bold red]Failed to connect to Ollama![/bold red]")
        console.print(f"Error: {e}")
        console.print("\n[dim]Make sure Ollama is running (`ollama serve`) and the model is pulled (`ollama pull qwen2.5-coder`)[/dim]")

if __name__ == "__main__":
    test_connection()
