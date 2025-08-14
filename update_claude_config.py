#!/usr/bin/env python3
"""
Script to add global MCP servers to Claude Code configuration
"""

import json
import os
from pathlib import Path

def update_claude_config():
    config_path = Path.home() / ".claude.json"
    backup_path = Path.home() / ".claude.json.backup"
    
    # Backup original config
    print(f"Backing up {config_path} to {backup_path}")
    import shutil
    shutil.copy2(config_path, backup_path)
    
    # Read current config
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Add global MCP servers
    global_mcp_servers = {
        "context7": {
            "type": "stdio",
            "command": "npx",
            "args": ["-y", "@upstash/context7-mcp@latest"],
            "env": {}
        },
        "consult7-gemini": {
            "type": "stdio",
            "command": "consult7",
            "args": ["gemini-cli"],
            "env": {}
        },
        "consult7-codex": {
            "type": "stdio",
            "command": "consult7",
            "args": ["codex-cli"],
            "env": {}
        }
    }
    
    # Add global mcpServers section
    config["mcpServers"] = global_mcp_servers
    
    # Clean up old project-specific MCP servers (optional)
    print("Cleaning up project-specific MCP configurations...")
    for project_path, project_config in config.get("projects", {}).items():
        if "mcpServers" in project_config:
            # Remove old broken servers but keep any working ones
            old_servers = project_config["mcpServers"]
            cleaned_servers = {}
            
            for server_name, server_config in old_servers.items():
                # Keep newly added consult7 servers in current project for now
                if server_name in ["consult7-gemini", "consult7-codex"]:
                    print(f"Keeping {server_name} in project {project_path} (will use global version)")
                    # Could remove these to avoid duplication, but keeping for safety
                    continue
                elif server_name not in ["consult7", "gemini-cli"]:  # Remove broken ones
                    cleaned_servers[server_name] = server_config
            
            project_config["mcpServers"] = cleaned_servers
            print(f"Cleaned project {project_path}: {len(old_servers)} -> {len(cleaned_servers)} servers")
    
    # Write updated config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ Updated {config_path}")
    print("🔄 Please restart Claude Code to apply changes")
    print("🧪 Then run: claude mcp list")

if __name__ == "__main__":
    update_claude_config()