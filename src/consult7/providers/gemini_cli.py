"""Gemini CLI provider implementation for Consult7."""

import logging
from typing import Optional, Tuple

from .base import BaseProvider, process_llm_response
from ..cli_utils import run_cli_command, check_cli_tool_available, create_temp_file_with_content, cleanup_temp_file, format_cli_prompt
from ..constants import DEFAULT_OUTPUT_TOKENS
from ..token_utils import estimate_tokens, TOKEN_SAFETY_FACTOR

logger = logging.getLogger("consult7")


class GeminiCLIProvider(BaseProvider):
    """Gemini CLI provider implementation."""
    
    auth_method = "cli"

    async def get_model_info(self, model_name: str, api_key: str = "") -> Optional[dict]:
        """Get model information for Gemini CLI models.
        
        Gemini CLI doesn't provide context length via CLI interface.
        We'll use reasonable defaults based on known models.
        """
        # Common Gemini model context lengths
        context_lengths = {
            "gemini-2.5-pro": 2_000_000,
            "gemini-2.5-flash": 1_000_000,
            "gemini-1.5-pro": 2_000_000,
            "gemini-1.5-flash": 1_000_000,
        }
        
        # Handle model names with suffixes like |thinking
        base_model = model_name.split("|")[0]
        
        context_length = context_lengths.get(base_model)
        if context_length:
            return {
                "context_length": context_length,
                "max_output_tokens": DEFAULT_OUTPUT_TOKENS,
                "provider": "gemini-cli",
            }
        
        # Default for unknown models
        return {
            "context_length": 1_000_000,  # Conservative default
            "max_output_tokens": DEFAULT_OUTPUT_TOKENS,
            "provider": "gemini-cli",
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
        """Call Gemini CLI with the content and query.

        Returns:
            Tuple of (response, error, thinking_budget_used)
        """
        # Get CLI path from kwargs
        cli_path = kwargs.get("cli_path", "gemini")
        
        # Check if CLI tool is available
        available, path_or_error = check_cli_tool_available("gemini", cli_path if cli_path != "gemini" else None)
        if not available:
            return "", f"Gemini CLI not available: {path_or_error}", None
        
        actual_cli_path = path_or_error
        
        # Parse model and thinking mode
        actual_model = model_name.split("|")[0]
        
        # Get model context info for token estimation
        model_info = await self.get_model_info(actual_model)
        if not model_info:
            return "", f"Unknown model: {actual_model}", None
        
        context_length = model_info.get("context_length", 1_000_000)
        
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
        
        # Always use direct prompt to avoid file permission issues
        use_file_input = False  # Gemini CLI may have file access restrictions
        
        try:
            if use_file_input:
                # Create temporary file and use @file syntax
                temp_file_path = await create_temp_file_with_content(full_prompt, ".txt")
                try:
                    command = [actual_cli_path, "-p", f"@{temp_file_path}"]
                    if actual_model != "gemini-2.5-pro":  # Only add -m if not default
                        command.extend(["-m", actual_model])
                    
                    stdout, stderr, return_code = await run_cli_command(command)
                    
                finally:
                    cleanup_temp_file(temp_file_path)
            else:
                # Use direct prompt
                command = [actual_cli_path, "-p", full_prompt]
                if actual_model != "gemini-2.5-pro":  # Only add -m if not default
                    command.extend(["-m", actual_model])
                
                stdout, stderr, return_code = await run_cli_command(command)
            
            if return_code != 0:
                error_msg = f"Gemini CLI failed (exit code {return_code})"
                if stderr:
                    error_msg += f": {stderr}"
                return "", error_msg, None
            
            if not stdout.strip():
                return "", "Gemini CLI returned empty response", None
            
            llm_response = process_llm_response(stdout)
            
            # Add note about thinking mode if requested
            if thinking_mode or "|thinking" in model_name:
                llm_response += (
                    "\n\n[Note: Thinking mode for Gemini CLI depends on the CLI's "
                    "internal handling. The |thinking suffix is informational.]"
                )
            
            return llm_response, None, None
            
        except Exception as e:
            return "", f"Error calling Gemini CLI: {str(e)}", None