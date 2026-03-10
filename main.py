"""
NodeForge AI - Main Entry Point.
This script loads environment variables, configures logging, and starts the CLI application.
"""
import os
from dotenv import load_dotenv
from cli.app import app
from config.logging_config import setup_logging

def main():
    """Main application entry point."""
    # Load environment variables from .env file
    load_dotenv()
    
    # Initialize logging based on configuration
    setup_logging()
    
    # Execute the Typer CLI application
    app()

if __name__ == "__main__":
    main()
