# Consult7 CLI Integration for Claude Code

This guide shows how to install and use Consult7 with CLI tools (Gemini CLI & Codex CLI) in Claude Code for analyzing large codebases without API keys.

## Prerequisites

### 1. Install CLI Tools

**Gemini CLI:**
```bash
npm install -g @google/gemini-cli
gemini auth login
```

**Codex CLI:**
```bash
# Install from OpenAI (requires subscription)
npm install -g codex-cli
codex login
```

### 2. Verify CLI Tools Work
```bash
# Test Gemini CLI
gemini -p "Hello, reply with 'Gemini working'"

# Test Codex CLI  
codex exec "Hello, reply with 'Codex working'"
```

## Installation

### Method 1: Direct Installation (Recommended)

1. **Clone and install Consult7:**
```bash
git clone https://github.com/your-username/consult7.git
cd consult7
git checkout dev  # Use the CLI-enabled branch
pip install -e .
```

2. **Verify installation:**
```bash
# Test Gemini CLI integration
consult7 gemini-cli --test

# Test Codex CLI integration  
consult7 codex-cli --test
```

### Method 2: MCP Server Configuration

1. **Add to Claude Code MCP settings** (`~/.claude/mcp_servers.json`):
```json
{
  "mcpServers": {
    "consult7-gemini": {
      "command": "consult7",
      "args": ["gemini-cli"]
    },
    "consult7-codex": {
      "command": "consult7", 
      "args": ["codex-cli"]
    }
  }
}
```

2. **Restart Claude Code** to load the MCP servers.

## Usage in Claude Code

### Basic File Analysis

**Single file analysis:**
```
Use the consultation tool to analyze this file:
- files: ["/path/to/your/project/main.py"]
- query: "What does this file do and what are its main functions?"
- model: "gemini-2.5-flash" (for Gemini CLI) or "gpt-5" (for Codex CLI)
```

**Multiple files:**
```
Analyze these components:
- files: ["/path/src/*.py", "/path/tests/*.py", "/path/README.md"]
- query: "Analyze the architecture and explain how the tests relate to the source code"
- model: "gemini-2.5-pro"
```

### Advanced Usage Examples

**1. Architecture Analysis:**
```
- files: ["/project/src/**/*.js", "/project/package.json"]
- query: "Analyze the project architecture, dependencies, and identify potential issues"
- model: "gpt-5"
```

**2. Code Review:**
```
- files: ["/project/src/auth/*.py"]
- query: "Review this authentication module for security issues and best practices"
- model: "gemini-2.5-flash"
```

**3. Documentation Generation:**
```
- files: ["/project/api/*.go"]
- query: "Generate API documentation for these Go files"
- model: "gpt-5"
```

### Available Models

**Gemini CLI Models:**
- `gemini-2.5-pro` - Most intelligent, 2M context
- `gemini-2.5-flash` - Fast, 1M context  
- `gemini-1.5-pro` - Legacy intelligent
- `gemini-1.5-flash` - Legacy fast

**Codex CLI Models:**
- `gpt-5` - Latest GPT model (default)
- `o1` - Advanced reasoning
- `o1-mini` - Compact reasoning
- `o3` - Latest reasoning model
- `claude-3-5-sonnet` - Via Codex proxy

### Thinking/Reasoning Mode

Add `|thinking` suffix for deeper analysis:

```
- files: ["/complex/algorithm/*.py"]
- query: "Analyze the algorithmic complexity and suggest optimizations"
- model: "gemini-2.5-pro|thinking"
```

## File Specification Rules

- **Absolute paths only:** `/home/user/project/src/main.py`
- **Wildcards in filenames:** `/path/src/*.py` ✅
- **No wildcards in directories:** `/path/*/src.py` ❌
- **Extension required:** `/path/*.py` ✅, `/path/*` ❌

## Size Limits

- **Per file:** 1MB maximum
- **Total:** 4MB maximum  
- **Context:** ~1M tokens (optimized for large codebases)

## Troubleshooting

### Common Issues

**1. "CLI tool not found"**
```bash
# Check if tools are in PATH
which gemini
which codex

# Reinstall if needed
npm install -g @google/gemini-cli codex-cli
```

**2. "Authentication failed"**
```bash
# Re-authenticate
gemini auth login
codex login
```

**3. "Model not found"**
- Use default models: `gemini-2.5-flash` or `gpt-5`
- Check available models in your subscription

**4. "Content too large"**
- Reduce file count or use more specific patterns
- Use models with larger context (e.g., `gemini-2.5-pro`)

### Debug Mode

Enable detailed logging:
```bash
# Test with verbose output
consult7 gemini-cli --test
consult7 codex-cli --test
```

## Benefits vs API Mode

### CLI Mode Advantages:
- ✅ **No API keys needed** - Uses your CLI subscriptions
- ✅ **Latest models** - Access to newest releases
- ✅ **Subscription billing** - Predictable costs
- ✅ **Authentication handled** - Via CLI login

### API Mode (Still Available):
```bash
# Traditional API usage still works
consult7 openrouter sk-or-v1-your-key
consult7 google your-api-key  
consult7 openai sk-proj-your-key
```

## Example Workflow

1. **Start Claude Code** in your project directory

2. **Analyze project structure:**
```
Use consultation with:
- files: ["/your/project/**/*.py", "/your/project/requirements.txt"]
- query: "Give me a high-level overview of this Python project"
- model: "gemini-2.5-flash"
```

3. **Deep dive into specific components:**
```
Use consultation with:
- files: ["/your/project/src/database/*.py"]
- query: "Analyze the database layer and identify potential performance issues"
- model: "gpt-5|thinking"
```

4. **Generate documentation:**
```
Use consultation with:
- files: ["/your/project/api/*.py"]
- query: "Create comprehensive API documentation with examples"
- model: "gemini-2.5-pro"
```

## Tips for Best Results

1. **Be specific in queries** - Better results than generic "analyze this"
2. **Use appropriate models** - Flash for quick analysis, Pro for complex reasoning
3. **Batch related files** - Group logically related files together
4. **Use thinking mode** - For complex architectural decisions
5. **Start broad, then narrow** - Overview first, then specific components

This setup gives you powerful codebase analysis capabilities directly in Claude Code without managing API keys!