"""Shared Pydantic models for OSS Mentor."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SkillLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class IssueDifficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class GitHubIssue(BaseModel):
    number: int
    title: str
    url: str
    labels: list[str] = Field(default_factory=list)
    difficulty: IssueDifficulty = IssueDifficulty.EASY
    skills_needed: list[str] = Field(default_factory=list)
    body: str = ""
    comments: int = 0
    score: float = 0.0  # Beginner-friendliness ranking score (higher = better)


class RepoContext(BaseModel):
    owner: str
    repo: str
    url: str
    description: str = ""
    language: Optional[str] = None
    stars: int = 0
    forks: int = 0
    folder_structure: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    has_contributing_guide: bool = False
    has_code_of_conduct: bool = False
    architecture_summary: str = ""


class ContributionStep(BaseModel):
    step: int
    title: str
    description: str
    completed: bool = False


class WorkspaceState(BaseModel):
    repo_url: str = ""
    owner: str = ""
    repo: str = ""
    skill_level: SkillLevel = SkillLevel.BEGINNER
    language: str = "python"
    selected_issue: Optional[GitHubIssue] = None
    repo_context: Optional[RepoContext] = None
    steps: list[ContributionStep] = Field(
        default_factory=lambda: [
            ContributionStep(step=1, title="Repo analyzed", description=""),
            ContributionStep(step=2, title="Issue selected", description=""),
            ContributionStep(step=3, title="Code changes started", description=""),
            ContributionStep(step=4, title="Tests passing", description=""),
            ContributionStep(step=5, title="PR draft generated", description=""),
        ]
    )
    workspace_dir: str = "./workspace"
    files_created: list[str] = Field(default_factory=list)
    pr_readiness: int = 0  # 0-100


class SkillProfile(BaseModel):
    level: SkillLevel
    label: str
    description: str
    suggested_issue_labels: list[str]
    typical_skills: dict[str, int]  # skill_name -> proficiency 0-10
