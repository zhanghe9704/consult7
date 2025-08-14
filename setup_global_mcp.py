#!/usr/bin/env python3
"""
Script to add GLOBAL MCP servers to Claude Code configuration
This makes them available in all projects, not just the current one.
"""

import json
import os
from pathlib import Path

def setup_global_mcp():
    config_path = Path.home() / ".claude.json"
    backup_path = Path.home() / ".claude.json.backup"
    
    print(f"📁 Reading Claude config from: {config_path}")
    
    # Backup original config
    print(f"💾 Creating backup: {backup_path}")
    import shutil
    shutil.copy2(config_path, backup_path)
    
    # Read current config
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Define global MCP servers (will work in ALL projects)
    global_mcp_servers = {
        "context7": {
            "type": "stdio",
            "command": "npx",
            "args": ["-y", "@upstash/context7-mcp@latest"],
            "env": {}
        },
        "consult7-gemini": {
            "type": "stdio",
            "command": "/home/zhanghe/consult7/consult7-gemini-wrapper.sh",
            "args": [],
            "env": {}
        },
        "consult7-codex": {
            "type": "stdio",
            "command": "/home/zhanghe/consult7/consult7-codex-wrapper.sh", 
            "args": [],
            "env": {}
        },
	"gemini-cli": {
	     "command": "gemini-mcp"
	}
    }
    
    # Add or update global mcpServers section
    if "mcpServers" in config:
        print("🔄 Updating existing global mcpServers...")
        config["mcpServers"].update(global_mcp_servers)
    else:
        print("✨ Adding new global mcpServers section...")
        config["mcpServers"] = global_mcp_servers
    
    # Optional: Clean up project-specific duplicates
    print("🧹 Cleaning up project-specific MCP duplicates...")
    for project_path, project_config in config.get("projects", {}).items():
        if "mcpServers" in project_config:
            # Remove servers that are now global
            original_count = len(project_config["mcpServers"])
            project_config["mcpServers"] = {
                k: v for k, v in project_config["mcpServers"].items() 
                if k not in global_mcp_servers
            }
            new_count = len(project_config["mcpServers"])
            if original_count != new_count:
                print(f"  📂 {project_path}: {original_count} → {new_count} servers")
    
    # Write updated config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ Global MCP servers configured!")
    print("📝 Added servers:")
    for name in global_mcp_servers:
        print(f"  • {name}")
    
    print(f"\n🔄 Restart Claude Code to apply changes")
    print(f"🧪 Then test with: claude mcp list")
    print(f"🌍 These servers will now work in ALL projects!")

if __name__ == "__main__":
    setup_global_mcp()
