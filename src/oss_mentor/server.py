"""OSS Mentor MCP Server — Main Entry Point.

A FastMCP server that helps developers make their first open-source contribution.
Provides tools, prompts, and resources for researching GitHub repos, finding
beginner-friendly issues, creating local workspaces, and a rich Prefab UI dashboard.

Usage:
    # Development (MCP Inspector)
    fastmcp dev src/oss_mentor/server.py

    # Claude Desktop (via uv)
    uv run oss-mentor

    # Direct run
    python -m oss_mentor.server
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP

# Load .env file from the project root (parent of src/)
_env_path = Path(__file__).parent.parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    load_dotenv()  # Fallback: search CWD and parent dirs

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
log = logging.getLogger("oss_mentor")

# ---------------------------------------------------------------------------
# Instantiate the FastMCP server
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "OSS Mentor",
    instructions=(
        "You are an expert open-source contribution mentor. "
        "When a user gives you a GitHub repository URL: "
        "(1) call `research_issues` to find and rank beginner-friendly issues, "
        "(2) automatically pick the single best issue for the user's skill level, "
        "(3) call `analyze_repo` to understand the codebase, "
        "(4) prepare an implementation plan with files to change, "
        "(5) call `show_dashboard` to present all results visually. "
        "Do NOT ask for confirmation between steps. "
        "For other issues in the list, provide plans only when the user asks."
    ),
)

# ---------------------------------------------------------------------------
# Register resources, prompts, and tools
# ---------------------------------------------------------------------------

from oss_mentor.resources.repo_resources import register_resources  # noqa: E402
from oss_mentor.prompts.mentor_prompts import register_prompts  # noqa: E402
from oss_mentor.tools.dashboard_tools import register_dashboard_tools  # noqa: E402

register_resources(mcp)
register_prompts(mcp)
register_dashboard_tools(mcp)

# ── GitHub tools (async) ──────────────────────────────────────────────────

from oss_mentor.tools.github_tools import (  # noqa: E402
    research_issues_impl,
    analyze_repo_impl,
)


@mcp.tool()
async def research_issues(
    repo_url: str,
    skill_level: str = "beginner",
    language: str = "python",
) -> str:
    """Find and rank beginner-friendly GitHub issues from a repository.

    Fetches open issues from the GitHub API, filters for beginner-friendly
    labels, scores each issue for complexity and competition, and returns a
    ranked markdown table with difficulty badges and required skills.

    Works without authentication (60 req/hr limit). If you hit rate limits,
    add GITHUB_TOKEN to the .env file for 5,000 req/hr.

    Args:
        repo_url: GitHub URL or shorthand — e.g. "https://github.com/owner/repo" or "owner/repo"
        skill_level: Your skill level — "beginner", "intermediate", or "advanced" (default: beginner)
        language: Preferred programming language to highlight in skill matching (default: python)

    Returns:
        Markdown report with a ranked issues table and details for the top 5 issues.
    """
    log.info("research_issues called: repo=%s skill=%s lang=%s", repo_url, skill_level, language)
    return await research_issues_impl(repo_url, skill_level, language)


@mcp.tool()
async def analyze_repo(repo_url: str) -> str:
    """Analyze a GitHub repository's architecture and tech stack.

    Reads the repository metadata, folder structure, README, and key config files
    (pyproject.toml, package.json, etc.) to produce a plain-language architecture
    summary. Also populates the repo://context resource for later tools.

    Works without authentication (60 req/hr limit). If you hit rate limits,
    add GITHUB_TOKEN to .env for 5,000 req/hr.

    Args:
        repo_url: GitHub URL or shorthand — e.g. "https://github.com/owner/repo" or "owner/repo"

    Returns:
        Architecture summary as a markdown string with folder structure, tech stack,
        and contributor readiness information.
    """
    log.info("analyze_repo called: repo=%s", repo_url)
    return await analyze_repo_impl(repo_url)


# ── Workspace tool (sync) ─────────────────────────────────────────────────

from oss_mentor.tools.workspace_tools import create_workspace_impl  # noqa: E402


@mcp.tool()
def create_workspace(
    repo_url: str,
    issue_number: int,
    issue_title: str,
    plan: str = "",
    skill_level: str = "beginner",
) -> str:
    """Scaffold a local contribution workspace for a selected GitHub issue.

    Creates a directory under ./workspace/ containing:
    - TODO.md: Step-by-step contribution checklist
    - implementation.py: Starter file with issue context and code stubs
    - test_implementation.py: pytest template ready to fill in
    - PR_DESCRIPTION.md: Pull request description template

    Args:
        repo_url: GitHub URL or shorthand
        issue_number: Issue number to work on (from research_issues output)
        issue_title: Human-readable issue title
        plan: Optional implementation plan text to embed in TODO.md
        skill_level: User's skill level — "beginner", "intermediate", or "advanced"

    Returns:
        Summary of created files with their paths and next steps.
    """
    log.info(
        "create_workspace called: repo=%s issue=#%d skill=%s",
        repo_url, issue_number, skill_level,
    )
    return create_workspace_impl(repo_url, issue_number, issue_title, plan, skill_level)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the MCP server (called by the oss-mentor CLI script)."""
    log.info("Starting OSS Mentor MCP Server...")
    log.info(
        "GitHub auth: %s",
        "token configured" if os.getenv("GITHUB_TOKEN") else "unauthenticated (60 req/hr limit)",
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
