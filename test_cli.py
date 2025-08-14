#!/usr/bin/env python3
"""Test script for CLI integration with Consult7."""

import asyncio
from src.consult7.consultation import consultation_impl

async def test_gemini_cli():
    """Test the gemini CLI integration."""
    files = ["/mnt/e/Work/Code/consult7/src/consult7/server.py"]
    query = "What does this file do? Keep it brief."
    model = "gemini-2.5-flash"
    provider = "gemini-cli"
    
    result = await consultation_impl(files, query, model, provider, "", {})
    print("Result:")
    print(result)

if __name__ == "__main__":
    asyncio.run(test_gemini_cli())