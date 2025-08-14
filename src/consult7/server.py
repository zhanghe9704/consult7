"""Consult7 MCP server - Analyze large file collections with AI models."""

import sys
import logging
from mcp.server import Server
import mcp.server.stdio
import mcp.types as types
from mcp.server.models import InitializationOptions
from mcp.server.lowlevel import NotificationOptions

# Import constants
from .constants import SERVER_VERSION, EXIT_SUCCESS, EXIT_FAILURE, MIN_ARGS, TEST_MODELS
from .tool_definitions import ToolDescriptions
from .providers import PROVIDERS
from .consultation import consultation_impl

# Set up consult7 logger
logger = logging.getLogger("consult7")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stderr)
handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
logger.addHandler(handler)


class Consult7Server(Server):
    """Extended MCP Server that stores API configuration."""

    def __init__(self, name: str, api_key: str, provider: str, cli_options: dict = None):
        super().__init__(name)
        self.api_key = api_key
        self.provider = provider
        self.cli_options = cli_options or {}


async def test_api_connection(server: Consult7Server):
    """Test the API connection with a simple query."""
    print(f"\nTesting {server.provider} connection...")
    
    # Check if this is a CLI provider
    provider_instance = PROVIDERS.get(server.provider)
    if provider_instance and provider_instance.supports_cli():
        print("CLI Mode: Testing CLI tool availability...")
    else:
        print(f"API Key: {'Set' if server.api_key else 'Not set'}")
        if not server.api_key:
            print("\nError: No API key provided!")
            print("Use --api-key flag")
            return False

    # Use a default test model for each provider
    test_model = TEST_MODELS.get(server.provider, TEST_MODELS["openrouter"])

    # Simple test query
    test_content = "This is a test file with sample content."
    test_query = "Reply with 'API test successful' if you can read this."

    # Call appropriate provider
    if not provider_instance:
        print(f"\nError: Unknown provider '{server.provider}'")
        return False

    # Pass CLI options for CLI providers
    call_kwargs = {}
    if provider_instance.supports_cli() and server.cli_options:
        call_kwargs.update(server.cli_options)

    response, error, _ = await provider_instance.call_llm(
        test_content, test_query, test_model, server.api_key, **call_kwargs
    )

    if error:
        print(f"\nError: {error}")
        return False

    print(f"\nSuccess! Response from {test_model} ({server.provider}):")
    print(response)
    return True


async def main():
    """Parse command line arguments and run the server."""
    # Simple argument parsing
    args = sys.argv[1:]
    test_mode = False

    # Check for --test flag at the end
    if args and args[-1] == "--test":
        test_mode = True
        args = args[:-1]  # Remove --test from args

    # Parse CLI options
    cli_options = {}
    i = 0
    while i < len(args):
        if args[i].startswith("--") and i + 1 < len(args):
            option_name = args[i][2:].replace("-", "_")  # Convert --gemini-path to gemini_path
            option_value = args[i + 1]
            cli_options[option_name] = option_value
            args = args[:i] + args[i+2:]  # Remove both option and value
        else:
            i += 1

    # Check if this is a CLI provider
    provider = args[0] if args else ""
    is_cli_provider = provider.endswith("-cli")
    
    if is_cli_provider:
        # CLI mode: consult7 gemini-cli [--gemini-path /path/to/gemini] [--test]
        if len(args) != 1:
            print("Error: CLI providers require exactly one argument")
            print("Usage: consult7 <provider-cli> [--cli-options] [--test]")
            print()
            print("CLI Providers: gemini-cli, codex-cli")
            print()
            print("Examples:")
            print("  consult7 gemini-cli")
            print("  consult7 codex-cli")
            print("  consult7 gemini-cli --gemini-path /custom/path/to/gemini")
            print("  consult7 codex-cli --codex-path /custom/path/to/codex")
            sys.exit(EXIT_FAILURE)
        
        api_key = ""  # No API key needed for CLI providers
        
        # Validate CLI provider
        if provider not in ["gemini-cli", "codex-cli"]:
            print(f"Error: Invalid CLI provider '{provider}'")
            print("Valid CLI providers: gemini-cli, codex-cli")
            sys.exit(1)
    else:
        # API mode: consult7 <provider> <api-key> [--test]
        if len(args) < MIN_ARGS:
            print("Error: Missing required arguments")
            print("Usage: consult7 <provider> <api-key> [--test]")
            print("       consult7 <provider-cli> [--cli-options] [--test]")
            print()
            print("API Providers: openrouter, google, openai")
            print("CLI Providers: gemini-cli, codex-cli")
            print()
            print("Examples:")
            print("  consult7 openrouter sk-or-v1-...")
            print("  consult7 google AIza...")
            print("  consult7 openai sk-proj-...")
            print("  consult7 gemini-cli")
            print("  consult7 codex-cli")
            sys.exit(EXIT_FAILURE)

        if len(args) > MIN_ARGS:
            print(f"Error: Too many arguments. Expected {MIN_ARGS}, got {len(args)}")
            print("Usage: consult7 <provider> <api-key> [--test]")
            sys.exit(EXIT_FAILURE)

        # Parse provider and api key
        api_key = args[1]

        # Validate API provider
        if provider not in ["openrouter", "google", "openai"]:
            print(f"Error: Invalid provider '{provider}'")
            print("Valid providers: openrouter, google, openai, gemini-cli, codex-cli")
            sys.exit(1)

    # Create server with stored configuration
    server = Consult7Server("consult7", api_key, provider, cli_options)

    @server.list_tools()
    async def list_tools() -> list[types.Tool]:
        """List available tools with provider-specific model examples."""
        return [
            types.Tool(
                name="consultation",
                description=ToolDescriptions.get_consultation_tool_description(server.provider),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "files": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": ToolDescriptions.get_files_description(),
                        },
                        "query": {
                            "type": "string",
                            "description": ToolDescriptions.get_query_description(),
                        },
                        "model": {
                            "type": "string",
                            "description": (
                                ToolDescriptions.get_model_parameter_description(server.provider)
                            ),
                        },
                    },
                    "required": ["files", "query", "model"],
                },
            )
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
        """Handle tool calls."""
        try:
            if name == "consultation":
                result = await consultation_impl(
                    arguments["files"],
                    arguments["query"],
                    arguments["model"],
                    server.provider,
                    server.api_key,
                    server.cli_options,
                )
                return [types.TextContent(type="text", text=result)]
            else:
                return [types.TextContent(type="text", text=f"Error: Unknown tool '{name}'")]
        except Exception as e:
            # Log the full error for debugging
            logger.error(f"Error in {name}: {type(e).__name__}: {str(e)}")

            # Simple error message mapping
            error_str = str(e).lower()
            if any(x in error_str for x in ["connection", "network", "timeout", "unreachable"]):
                error_msg = "Network error. Please check your internet connection."
            elif any(x in error_str for x in ["unauthorized", "401", "403", "invalid api"]):
                error_msg = "Invalid API key. Please check your credentials."
            elif any(x in error_str for x in ["rate limit", "429", "quota"]):
                error_msg = "Rate limit exceeded. Please wait and try again."
            elif "not found" in error_str and "model" in error_str:
                error_msg = "Model not found. Please check the model name."
            elif any(x in error_str for x in ["too large", "exceeds", "context"]):
                error_msg = "Content too large. Try using fewer files or a larger context model."
            else:
                # Return the original error if no mapping
                error_msg = str(e)

            return [types.TextContent(type="text", text=f"Error: {error_msg}")]

    # Show model examples for the provider
    logger.info("Starting Consult7 MCP Server")
    logger.info(f"Provider: {server.provider}")
    logger.info("API Key: Set")

    examples = ToolDescriptions.MODEL_EXAMPLES.get(server.provider, [])
    if examples:
        logger.info(f"Example models for {server.provider}:")
        for example in examples:
            logger.info(f"  - {example}")
        if server.provider == "openai":
            logger.info("  Note: Include context length with | separator")

    # Run test mode if requested
    if test_mode:
        success = await test_api_connection(server)
        sys.exit(EXIT_SUCCESS if success else EXIT_FAILURE)

    # Normal server mode
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="consult7",
                server_version=SERVER_VERSION,
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


def run():
    """Entry point for the consult7 command."""
    import asyncio

    asyncio.run(main())


if __name__ == "__main__":
    run()
