# CLI Integration Plan for Consult7

## Current State Analysis

**Current Implementation:**
- Uses direct API calls with API keys for Google, OpenAI, and OpenRouter
- Requires users to provide API keys as command line arguments
- Each provider has its own SDK-based implementation in `src/consult7/providers/`

**Key Components:**
- `server.py`: Entry point, parses API keys from command line
- `providers/google.py`: Uses `google-genai` SDK with API key
- `providers/openai.py`: Uses `openai` SDK with API key
- `providers/openrouter.py`: Uses `httpx` for HTTP requests with API key

## Proposed CLI Integration

### Overview
Replace API key-based authentication with CLI tool execution for Gemini, while maintaining backward compatibility and adding future support for OpenAI Codex CLI.

### Architecture Changes

#### 1. Provider Interface Extension
**File:** `src/consult7/providers/base.py`
- Add `auth_method` property to `BaseProvider` (`"api_key"` or `"cli"`)
- Add `supports_cli()` method
- Extend `call_llm()` signature to support CLI mode

#### 2. New CLI Provider Implementation
**File:** `src/consult7/providers/gemini_cli.py`
```python
class GeminiCLIProvider(BaseProvider):
    auth_method = "cli"
    
    async def call_llm(self, content, query, model_name, cli_path="gemini", **kwargs):
        # Execute: gemini -p "{content}\n\nQuery: {query}" -m {model_name}
        # Handle file creation for large content (gemini supports @file syntax)
        # Parse and return response
```

#### 3. Server Configuration Changes
**File:** `src/consult7/server.py`
- Modify argument parsing to support both API key and CLI modes
- New command line format:
  ```bash
  # API mode (current)
  consult7 openrouter sk-or-v1-...
  
  # CLI mode (new)
  consult7 gemini-cli [--gemini-path /path/to/gemini]
  consult7 codex-cli [--codex-path /path/to/codex]
  ```

#### 4. Authentication Detection
**Logic:**
- If provider ends with `-cli`, use CLI mode
- Otherwise, use API key mode (backward compatibility)
- Validate CLI tool availability on startup

### Implementation Steps

#### Phase 1: Core CLI Infrastructure
1. **Extend BaseProvider interface**
   - Add CLI support methods
   - Update abstract methods for dual auth modes

2. **Create GeminiCLIProvider**
   - Implement subprocess execution for gemini CLI
   - Handle large content via temporary files (gemini supports `@file.txt` syntax)
   - Parse gemini CLI output and error handling
   - Support model selection via `-m` flag

3. **Update server.py**
   - Add CLI provider detection logic
   - Modify argument parsing for CLI modes
   - Add CLI tool validation

#### Phase 2: Advanced Features
1. **Content Optimization for CLI**
   - Use gemini's `@file.txt` syntax for large content
   - Implement temporary file management
   - Handle cleanup and error recovery

2. **Model Mapping**
   - Map Consult7 model names to gemini CLI model names
   - Handle thinking mode via appropriate gemini flags (if supported)

3. **Error Handling**
   - Parse gemini CLI exit codes and stderr
   - Provide meaningful error messages
   - Handle CLI tool not found scenarios

#### Phase 3: Codex CLI Support
1. **Create CodexCLIProvider** (codex CLI is available)
   - Use `codex exec` for non-interactive execution
   - Handle model selection via `-m` flag
   - Support file input and directory context with `-C` flag

### File Changes Required

#### New Files:
- `src/consult7/providers/gemini_cli.py` - Gemini CLI provider implementation
- `src/consult7/providers/codex_cli.py` - Codex CLI provider implementation
- `src/consult7/cli_utils.py` - Shared CLI execution utilities

#### Modified Files:
- `src/consult7/providers/base.py` - Extended interface for CLI support
- `src/consult7/providers/__init__.py` - Register new CLI providers
- `src/consult7/server.py` - Updated argument parsing and provider selection
- `src/consult7/constants.py` - Add CLI-related constants
- `src/consult7/tool_definitions.py` - Update help text for CLI modes

### Benefits

1. **Subscription Support**: Works with gemini CLI subscription instead of API keys
2. **Simplified Authentication**: No need to manage API keys
3. **Feature Parity**: Access to latest gemini CLI features and models
4. **Backward Compatibility**: Existing API key usage continues to work
5. **Immediate Codex Support**: Framework supports both gemini and codex CLI tools

### Technical Considerations

#### Gemini CLI Integration:
- **Large Content**: Use temporary files with `@file.txt` syntax
- **Model Selection**: Use `-m model_name` flag
- **Non-interactive Mode**: Use `-p "prompt"` for programmatic usage
- **Output Parsing**: Handle gemini CLI's text output format

#### Codex CLI Integration:
- **Non-interactive Mode**: Use `codex exec "prompt"` for programmatic usage
- **Model Selection**: Use `-m model_name` flag
- **Directory Context**: Use `-C /path/to/codebase` for working directory
- **File Input**: Can read from stdin or prompt argument
- **JSON Output**: Use `--json` flag for structured output
- **Output Control**: Use `--output-last-message` for capturing responses

#### Error Handling:
- CLI tool not found
- Invalid model names
- Content too large for CLI
- Subprocess execution failures

#### Performance:
- Subprocess overhead vs direct API calls
- Temporary file I/O for large content
- CLI startup time considerations

### Migration Path

1. **Phase 1**: Implement gemini CLI support alongside existing API providers
2. **Phase 2**: Users can choose between `gemini` (API) and `gemini-cli` providers
3. **Phase 3**: Add Codex CLI support
4. **Future**: Deprecate API providers if CLI becomes preferred method

This plan maintains full backward compatibility while adding modern CLI-based authentication and feature access.