"""MCP Resources for OSS Mentor.

Three resources are registered:
  - skill://profiles              — static skill level definitions
  - repo://context/{owner}/{repo} — dynamic cached repo architecture
  - workspace://current           — lists files in the active workspace
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastmcp import FastMCP

from oss_mentor.models import RepoContext, SkillLevel, SkillProfile

# In-memory cache for repo contexts (populated by analyze_repo tool)
_repo_cache: dict[str, RepoContext] = {}

# Predefined skill profiles
SKILL_PROFILES: dict[SkillLevel, SkillProfile] = {
    SkillLevel.BEGINNER: SkillProfile(
        level=SkillLevel.BEGINNER,
        label="Beginner",
        description="New to open-source. Comfortable reading code but limited hands-on contribution experience.",
        suggested_issue_labels=[
            "good first issue",
            "beginner friendly",
            "easy",
            "help wanted",
            "documentation",
            "bug: easy",
            "starter",
        ],
        typical_skills={"Python": 4, "Git": 3, "Testing": 2, "AsyncIO": 1},
    ),
    SkillLevel.INTERMEDIATE: SkillProfile(
        level=SkillLevel.INTERMEDIATE,
        label="Intermediate",
        description="Has made a few contributions. Comfortable with git workflows and writing tests.",
        suggested_issue_labels=[
            "good first issue",
            "help wanted",
            "enhancement",
            "feature request",
            "medium",
        ],
        typical_skills={"Python": 6, "Git": 6, "Testing": 5, "AsyncIO": 4},
    ),
    SkillLevel.ADVANCED: SkillProfile(
        level=SkillLevel.ADVANCED,
        label="Advanced",
        description="Experienced contributor. Comfortable with architecture changes, async code, and CI systems.",
        suggested_issue_labels=[
            "help wanted",
            "enhancement",
            "refactor",
            "performance",
            "breaking change",
        ],
        typical_skills={"Python": 9, "Git": 8, "Testing": 8, "AsyncIO": 7},
    ),
}


def register_resources(mcp: FastMCP) -> None:
    """Register all MCP resources onto the given FastMCP instance."""

    @mcp.resource("skill://profiles")
    def get_skill_profiles() -> str:
        """Static skill level definitions for beginner, intermediate, and advanced contributors.

        Returns a JSON object mapping skill level to profile data including
        suggested issue labels and typical skill scores.
        """
        return json.dumps(
            {level.value: profile.model_dump() for level, profile in SKILL_PROFILES.items()},
            indent=2,
        )

    @mcp.resource("repo://context/{owner}/{repo}")
    def get_repo_context(owner: str, repo: str) -> str:
        """Cached repository architecture summary populated after analyze_repo runs.

        Args:
            owner: GitHub repository owner (username or org)
            repo: GitHub repository name

        Returns:
            JSON-serialized RepoContext if available, otherwise a message indicating
            that analyze_repo must be called first.
        """
        key = f"{owner}/{repo}"
        if key in _repo_cache:
            return _repo_cache[key].model_dump_json(indent=2)
        return json.dumps(
            {
                "error": "Repo context not yet available.",
                "hint": f"Call analyze_repo with the URL https://github.com/{key} first.",
            }
        )

    @mcp.resource("workspace://current")
    def get_workspace_files() -> str:
        """Lists all files in the current active workspace directory.

        Returns:
            JSON array of relative file paths within the workspace directory.
            Returns an empty list if no workspace has been created yet.
        """
        workspace_dir = Path(os.getenv("WORKSPACE_DIR", "./workspace"))
        if not workspace_dir.exists():
            return json.dumps(
                {
                    "files": [],
                    "message": "No workspace created yet. Call create_workspace to scaffold files.",
                    "workspace_dir": str(workspace_dir.resolve()),
                }
            )

        files = []
        for path in sorted(workspace_dir.rglob("*")):
            if path.is_file():
                files.append(str(path.relative_to(workspace_dir)))

        return json.dumps(
            {
                "files": files,
                "workspace_dir": str(workspace_dir.resolve()),
                "count": len(files),
            },
            indent=2,
        )


def store_repo_context(context: RepoContext) -> None:
    """Store a repo context in the in-memory cache (called by analyze_repo tool)."""
    key = f"{context.owner}/{context.repo}"
    _repo_cache[key] = context


def get_cached_repo_context(owner: str, repo: str) -> RepoContext | None:
    """Retrieve a cached repo context (used by dashboard and other tools)."""
    return _repo_cache.get(f"{owner}/{repo}")
