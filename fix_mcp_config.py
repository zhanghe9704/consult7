#!/usr/bin/env python3
"""Fix MCP configuration with proper paths"""

import json
import sys
import os
from pathlib import Path

def fix_mcp_config():
    config_path = Path.home() / ".claude.json"
    
    # Read current config
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Get current Python path
    python_path = sys.executable
    current_dir = os.getcwd()
    
    print(f"Python path: {python_path}")
    print(f"Current directory: {current_dir}")
    
    # Update MCP servers in current project
    project_path = "/mnt/e/Work/Code/consult7"
    if project_path in config.get("projects", {}):
        project_config = config["projects"][project_path]
        
        # Update MCP servers with proper commands
        mcp_servers = {
            "consult7-gemini": {
                "type": "stdio",
                "command": python_path,
                "args": ["-m", "src.consult7.server", "gemini-cli"],
                "env": {"PYTHONPATH": current_dir}
            },
            "consult7-codex": {
                "type": "stdio",
                "command": python_path,
                "args": ["-m", "src.consult7.server", "codex-cli"],
                "env": {"PYTHONPATH": current_dir}
            }
        }
        
        project_config["mcpServers"] = mcp_servers
        
        # Write updated config
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        print("✅ Updated MCP configuration")
        print("🔄 Please restart Claude Code")
        print("🧪 Then run: claude mcp list")
    else:
        print(f"❌ Project {project_path} not found in config")

if __name__ == "__main__":
    fix_mcp_config()