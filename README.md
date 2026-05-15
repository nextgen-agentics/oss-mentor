# OSS Mentor 🧑‍💻

> **AI agent that helps developers make their first open-source contribution**

An MCP (Model Context Protocol) server built with **FastMCP** + **Prefab UI** that guides developers through finding, understanding, and contributing to open-source projects — all from Claude Desktop.

---

## What it does

1. 🔍 **Researches beginner-friendly issues** from any GitHub repo
2. 🗂️ **Analyzes repo structure** — README, folder tree, package config
3. 🎯 **Selects a suitable issue** based on your skill level
4. 📖 **Explains the codebase** in plain language
5. 📝 **Generates implementation steps** tailored to the issue
6. 🗃️ **Creates starter files** locally (TODO.md, code stubs, test templates)
7. 📊 **Shows a live Prefab dashboard** with contribution progress, skill match, and PR readiness

---

## MCP Capabilities

### Tools
| Tool | Description |
|------|-------------|
| `research_issues` | Fetches & ranks beginner-friendly GitHub issues |
| `analyze_repo` | Reads repo structure, package config, and documentation |
| `create_workspace` | Scaffolds local TODO.md + starter files |
| `show_dashboard` | Opens the interactive Prefab contribution dashboard |
| `update_progress` | Updates progress steps from the dashboard UI |

### Prompts
| Prompt | Description |
|--------|-------------|
| `mentor_intro` | Guides the initial onboarding conversation |
| `implementation_plan` | Generates step-by-step contribution plan |
| `pr_review` | Simulates maintainer feedback on your PR |

### Resources
| URI | Description |
|-----|-------------|
| `repo://context/{owner}/{repo}` | Cached repo architecture after analysis |
| `skill://profiles` | Skill level definitions (beginner/intermediate/advanced) |
| `workspace://current` | Lists files in the active workspace |

---

## Setup

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Install

```bash
# Clone / navigate to this directory
cd code/

# Install dependencies with uv
uv sync

# Or with pip
pip install -e .
```

### Configure (optional)

```bash
cp .env.example .env
# Edit .env if you want to add a GitHub token to avoid rate limits
```

The server works **without** a GitHub token (60 req/hr unauthenticated). If you hit rate limits, add `GITHUB_TOKEN` to your `.env`.

---

## Running

### With Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "oss-mentor": {
      "command": "uv",
      "args": ["run", "--project", "/path/to/session5/code", "oss-mentor"],
      "env": {}
    }
  }
}
```

### Development / Inspection

```bash
# Run MCP Inspector (browser UI to test all tools)
fastmcp dev src/oss_mentor/server.py

# Or run directly
uv run oss-mentor
```

---

## Usage

In Claude Desktop, start a conversation:

> "Help me contribute to this repo: https://github.com/langchain-ai/langgraph — I'm a beginner with Python"

The agent will:
1. Call `research_issues` to find beginner-friendly issues
2. Call `analyze_repo` to understand the codebase
3. Call `show_dashboard` to open the Prefab contribution board
4. Guide you through implementation with `create_workspace`

---

## Project Structure

```
code/
├── .gitignore
├── .env.example
├── pyproject.toml
├── README.md
└── src/
    └── oss_mentor/
        ├── __init__.py
        ├── server.py           # FastMCP entry point
        ├── models.py           # Shared Pydantic models
        ├── tools/
        │   ├── github_tools.py     # GitHub API tools
        │   ├── workspace_tools.py  # File creation tools
        │   └── dashboard_tools.py  # Prefab UI tools
        ├── prompts/
        │   └── mentor_prompts.py   # MCP prompts
        └── resources/
            └── repo_resources.py   # MCP resources
```

---

## Tech Stack

- **[FastMCP](https://github.com/PrefectHQ/fastmcp)** — MCP server framework
- **[Prefab UI](https://prefab.prefect.io)** — Generative UI rendered in Claude Desktop
- **[httpx](https://www.python-httpx.org/)** — Async GitHub API client
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation

---

## License

MIT
