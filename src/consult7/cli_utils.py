"""Shared utilities for CLI-based providers."""

import asyncio
import os
import tempfile
import logging
from pathlib import Path
from typing import List, Optional, Tuple

logger = logging.getLogger("consult7")


async def run_cli_command(
    command: List[str],
    input_text: Optional[str] = None,
    cwd: Optional[str] = None,
    timeout: int = 300
) -> Tuple[str, str, int]:
    """Run a CLI command asynchronously.
    
    Args:
        command: List of command parts (e.g., ["gemini", "-p", "prompt"])
        input_text: Optional text to send to stdin
        cwd: Optional working directory
        timeout: Timeout in seconds
        
    Returns:
        Tuple of (stdout, stderr, return_code)
    """
    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE if input_text else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )
        
        stdout, stderr = await asyncio.wait_for(
            process.communicate(input_text.encode() if input_text else None),
            timeout=timeout
        )
        
        return stdout.decode(), stderr.decode(), process.returncode
        
    except asyncio.TimeoutError:
        return "", f"Command timed out after {timeout} seconds", 1
    except FileNotFoundError:
        return "", f"Command not found: {command[0]}", 1
    except Exception as e:
        return "", f"Error running command: {str(e)}", 1


def check_cli_tool_available(tool_name: str, custom_path: Optional[str] = None) -> Tuple[bool, str]:
    """Check if a CLI tool is available.
    
    Args:
        tool_name: Name of the CLI tool (e.g., "gemini", "codex")
        custom_path: Optional custom path to the tool
        
    Returns:
        Tuple of (is_available, path_or_error_message)
    """
    if custom_path:
        if os.path.isfile(custom_path) and os.access(custom_path, os.X_OK):
            return True, custom_path
        else:
            return False, f"Custom path not found or not executable: {custom_path}"
    
    # Check in PATH
    import shutil
    tool_path = shutil.which(tool_name)
    if tool_path:
        return True, tool_path
    else:
        return False, f"CLI tool '{tool_name}' not found in PATH"


async def create_temp_file_with_content(content: str, suffix: str = ".txt") -> str:
    """Create a temporary file with the given content.
    
    Args:
        content: Content to write to the file
        suffix: File suffix (e.g., ".txt", ".md")
        
    Returns:
        Path to the temporary file
    """
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False)
    try:
        temp_file.write(content)
        temp_file.flush()
        return temp_file.name
    finally:
        temp_file.close()


def cleanup_temp_file(file_path: str) -> None:
    """Clean up a temporary file.
    
    Args:
        file_path: Path to the temporary file to remove
    """
    try:
        os.unlink(file_path)
    except Exception as e:
        logger.warning(f"Failed to cleanup temp file {file_path}: {e}")


def format_cli_prompt(content: str, query: str) -> str:
    """Format content and query into a CLI prompt.
    
    Args:
        content: The file content to analyze
        query: The user's query
        
    Returns:
        Formatted prompt string
    """
    return f"""You are a helpful assistant analyzing code and files. Be concise and specific in your responses.

Here are the files to analyze:

{content}

Query: {query}"""