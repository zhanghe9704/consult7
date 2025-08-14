"""Codex CLI provider implementation for Consult7."""

import json
import logging
import tempfile
from typing import Optional, Tuple

from .base import BaseProvider, process_llm_response
from ..cli_utils import run_cli_command, check_cli_tool_available, format_cli_prompt
from ..constants import DEFAULT_OUTPUT_TOKENS
from ..token_utils import estimate_tokens, TOKEN_SAFETY_FACTOR

logger = logging.getLogger("consult7")


class CodexCLIProvider(BaseProvider):
    """Codex CLI provider implementation."""
    
    auth_method = "cli"

    async def get_model_info(self, model_name: str, api_key: str = "") -> Optional[dict]:
        """Get model information for Codex CLI models.
        
        Codex CLI doesn't provide context length via CLI interface.
        We'll use reasonable defaults based on known models.
        """
        # Common model context lengths (approximate)
        context_lengths = {
            "o1": 200_000,
            "o1-mini": 128_000,
            "o1-preview": 128_000,
            "o3": 200_000,
            "o3-mini": 128_000,
            "gpt-4": 128_000,
            "gpt-4-turbo": 128_000,
            "gpt-4o": 128_000,
            "gpt-4o-mini": 128_000,
            "gpt-5": 200_000,
            "claude-3-5-sonnet": 200_000,
            "claude-3-5-haiku": 200_000,
            "claude-3-opus": 200_000,
        }
        
        # Handle model names with suffixes
        base_model = model_name.split("|")[0]
        
        # Try exact match first, then partial match
        context_length = context_lengths.get(base_model)
        if not context_length:
            for known_model, length in context_lengths.items():
                if known_model in base_model:
                    context_length = length
                    break
        
        if context_length:
            return {
                "context_length": context_length,
                "max_output_tokens": DEFAULT_OUTPUT_TOKENS,
                "provider": "codex-cli",
            }
        
        # Default for unknown models
        return {
            "context_length": 128_000,  # Conservative default
            "max_output_tokens": DEFAULT_OUTPUT_TOKENS,
            "provider": "codex-cli",
        }

    async def call_llm(
        self,
        content: str,
        query: str,
        model_name: str,
        api_key: str = "",
        thinking_mode: bool = False,
        thinking_budget: Optional[int] = None,
        **kwargs
    ) -> Tuple[str, Optional[str], Optional[int]]:
        """Call Codex CLI with the content and query.

        Returns:
            Tuple of (response, error, thinking_budget_used)
        """
        # Get CLI path from kwargs
        cli_path = kwargs.get("cli_path", "codex")
        
        # Check if CLI tool is available
        available, path_or_error = check_cli_tool_available("codex", cli_path if cli_path != "codex" else None)
        if not available:
            return "", f"Codex CLI not available: {path_or_error}", None
        
        actual_cli_path = path_or_error
        
        # Parse model and thinking mode
        actual_model = model_name.split("|")[0]
        
        # Get model context info for token estimation
        model_info = await self.get_model_info(actual_model)
        if not model_info:
            return "", f"Unknown model: {actual_model}", None
        
        context_length = model_info.get("context_length", 128_000)
        
        # Format the prompt
        full_prompt = format_cli_prompt(content, query)
        
        # Estimate tokens
        estimated_tokens = estimate_tokens(full_prompt)
        max_output_tokens = DEFAULT_OUTPUT_TOKENS
        available_for_input = int((context_length - max_output_tokens) * TOKEN_SAFETY_FACTOR)
        
        if estimated_tokens > available_for_input:
            return (
                "",
                (
                    f"Content too large: ~{estimated_tokens:,} tokens estimated, "
                    f"but model {model_name} has only ~{available_for_input:,} "
                    f"tokens available for input "
                    f"(total limit: {context_length:,}, "
                    f"reserved for output: {max_output_tokens:,}). "
                    f"Try reducing file count/size."
                ),
                None,
            )
        
        try:
            # Create temporary file for output capture
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as temp_output:
                temp_output_path = temp_output.name
            
            try:
                # Build codex exec command
                command = [actual_cli_path, "exec"]
                
                # Add model if specified
                if actual_model:
                    command.extend(["-m", actual_model])
                
                # Add JSON output for better parsing
                command.append("--json")
                
                # Add output capture
                command.extend(["--output-last-message", temp_output_path])
                
                # Add sandbox settings for safety
                command.extend(["--sandbox", "read-only"])
                
                # Add the prompt
                command.append(full_prompt)
                
                stdout, stderr, return_code = await run_cli_command(command, timeout=120)
                
                if return_code != 0:
                    error_msg = f"Codex CLI failed (exit code {return_code})"
                    if stderr:
                        error_msg += f": {stderr}"
                    return "", error_msg, None
                
                # Try to read the output from the file first
                try:
                    with open(temp_output_path, 'r') as f:
                        response_content = f.read().strip()
                except Exception:
                    response_content = ""
                
                # Fall back to stdout if file is empty
                if not response_content and stdout.strip():
                    # If JSON output, try to parse it
                    if stdout.strip().startswith('{'):
                        try:
                            json_output = json.loads(stdout)
                            # Extract message content from JSON structure
                            if isinstance(json_output, dict):
                                response_content = json_output.get('content', '') or json_output.get('message', '') or str(json_output)
                            else:
                                response_content = str(json_output)
                        except json.JSONDecodeError:
                            response_content = stdout
                    else:
                        response_content = stdout
                
                if not response_content:
                    return "", "Codex CLI returned empty response", None
                
                llm_response = process_llm_response(response_content)
                
                # Add note about thinking mode if requested
                if thinking_mode or "|thinking" in model_name:
                    if any(x in actual_model.lower() for x in ["o1", "o3"]):
                        llm_response += (
                            "\n\n[Note: o-series models use reasoning automatically. "
                            "The |thinking suffix is informational.]"
                        )
                    else:
                        llm_response += (
                            f"\n\n[Note: |thinking not directly supported for {actual_model} "
                            f"in Codex CLI. Some models may have internal reasoning.]"
                        )
                
                return llm_response, None, None
                
            finally:
                # Cleanup temp file
                try:
                    import os
                    os.unlink(temp_output_path)
                except Exception:
                    pass
            
        except Exception as e:
            return "", f"Error calling Codex CLI: {str(e)}", None