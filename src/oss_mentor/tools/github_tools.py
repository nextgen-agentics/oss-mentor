"""GitHub API tools for OSS Mentor.

Tools:
  - research_issues(repo_url, skill_level, language) → ranked issue table + list
  - analyze_repo(repo_url)                           → architecture summary
"""

from __future__ import annotations

import os
import re
from urllib.parse import urlparse

import httpx

from oss_mentor.models import (
    GitHubIssue,
    IssueDifficulty,
    RepoContext,
    SkillLevel,
)
from oss_mentor.resources.repo_resources import SKILL_PROFILES, store_repo_context

# ---------------------------------------------------------------------------
# GitHub API helpers
# ---------------------------------------------------------------------------

GITHUB_API = "https://api.github.com"
BEGINNER_LABELS = {
    "good first issue",
    "beginner friendly",
    "beginner-friendly",
    "easy",
    "starter",
    "help wanted",
    "documentation",
    "docs",
    "bug: easy",
    "difficulty: easy",
    "level: easy",
    "hacktoberfest",
    "up for grabs",
    "low hanging fruit",
}

HARD_LABELS = {
    "breaking change",
    "complex",
    "refactor",
    "architecture",
    "performance",
    "security",
    "difficulty: hard",
    "level: hard",
}


def _get_headers() -> dict[str, str]:
    """Build GitHub API request headers. Adds auth token if available."""
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _parse_repo_url(repo_url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL or 'owner/repo' string."""
    repo_url = repo_url.strip().rstrip("/")
    # Handle short form: langchain-ai/langgraph
    if "/" in repo_url and "github.com" not in repo_url and not repo_url.startswith("http"):
        parts = repo_url.split("/")
        if len(parts) == 2:
            return parts[0], parts[1]

    # Handle full URL
    parsed = urlparse(repo_url if "://" in repo_url else f"https://{repo_url}")
    path_parts = [p for p in parsed.path.split("/") if p]
    if len(path_parts) >= 2:
        return path_parts[0], path_parts[1]

    raise ValueError(
        f"Cannot parse repo URL: {repo_url!r}. "
        "Expected format: https://github.com/owner/repo or owner/repo"
    )


def _score_issue(issue: dict, profile_labels: set[str]) -> tuple[float, IssueDifficulty]:
    """Score an issue for beginner-friendliness. Returns (score, difficulty)."""
    labels = {lbl["name"].lower() for lbl in issue.get("labels", [])}
    score = 0.0
    difficulty = IssueDifficulty.MEDIUM

    # Label bonuses
    if labels & BEGINNER_LABELS:
        score += 40
        difficulty = IssueDifficulty.EASY
    if labels & HARD_LABELS:
        score -= 30
        difficulty = IssueDifficulty.HARD

    # Matching user profile labels
    if labels & profile_labels:
        score += 20

    # Activity: fewer comments = less competition
    comments = issue.get("comments", 0)
    if comments == 0:
        score += 15
    elif comments <= 3:
        score += 8

    # Short body = likely simpler task
    body = issue.get("body") or ""
    if len(body) < 500:
        score += 5

    # Assigned issues already have someone working on them
    if issue.get("assignee"):
        score -= 25

    # Pull request attached = likely already being worked on
    if issue.get("pull_request"):
        score -= 50

    return max(score, 0), difficulty


def _extract_skills(issue: dict) -> list[str]:
    """Guess skills needed based on issue labels and title keywords."""
    labels = [lbl["name"].lower() for lbl in issue.get("labels", [])]
    title = (issue.get("title") or "").lower()
    body = (issue.get("body") or "").lower()
    text = " ".join(labels) + " " + title + " " + body[:300]

    skills = []
    skill_keywords = {
        "Python": ["python", ".py", "pyproject"],
        "JavaScript": ["javascript", "js", "node", "npm"],
        "TypeScript": ["typescript", "ts", "tsx"],
        "Markdown": ["markdown", "docs", "documentation", "readme", ".md"],
        "AsyncIO": ["async", "await", "asyncio", "aiohttp"],
        "Testing": ["test", "pytest", "unittest", "coverage", "fixture"],
        "Docker": ["docker", "dockerfile", "container"],
        "CI/CD": ["github actions", "ci", "workflow", ".yml"],
        "SQL": ["sql", "database", "migration", "orm"],
        "API": ["api", "endpoint", "rest", "graphql", "openapi"],
    }
    for skill, keywords in skill_keywords.items():
        if any(kw in text for kw in keywords):
            skills.append(skill)

    return skills[:4] if skills else ["Python"]


# ---------------------------------------------------------------------------
# Tool implementations (called from server.py via @mcp.tool decorators)
# ---------------------------------------------------------------------------


async def _fetch_issues(owner: str, repo: str, client: httpx.AsyncClient) -> list[dict]:
    """Fetch open issues from the GitHub API (handles pagination & rate limits)."""
    all_issues: list[dict] = []
    page = 1

    while len(all_issues) < 100:
        resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/issues",
            params={"state": "open", "per_page": 30, "page": page, "sort": "updated"},
            headers=_get_headers(),
        )

        if resp.status_code == 403:
            rate_limit = resp.headers.get("X-RateLimit-Remaining", "?")
            reset_ts = resp.headers.get("X-RateLimit-Reset", "?")
            raise RuntimeError(
                f"GitHub API rate limit reached (remaining: {rate_limit}, resets at: {reset_ts}). "
                "Add a GITHUB_TOKEN to your .env file to increase the limit to 5000 req/hr. "
                "See .env.example for instructions."
            )
        resp.raise_for_status()

        batch = resp.json()
        if not batch:
            break
        # GitHub returns PRs in issues endpoint — filter them out
        all_issues.extend(i for i in batch if not i.get("pull_request"))
        page += 1

    return all_issues


async def research_issues_impl(
    repo_url: str,
    skill_level: str = "beginner",
    language: str = "python",
) -> str:
    """Core implementation of the research_issues tool.

    Fetches open GitHub issues, filters and ranks them for beginner-friendliness,
    and returns a rich markdown report with a ranked table.

    Args:
        repo_url: Full GitHub URL or owner/repo shorthand
        skill_level: User skill level — beginner, intermediate, or advanced
        language: Preferred programming language or framework

    Returns:
        Markdown string with a ranked issues table and details for top 5 issues.
    """
    try:
        level = SkillLevel(skill_level.lower())
    except ValueError:
        level = SkillLevel.BEGINNER

    profile = SKILL_PROFILES[level]
    profile_labels = {lbl.lower() for lbl in profile.suggested_issue_labels}

    owner, repo = _parse_repo_url(repo_url)

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            issues_raw = await _fetch_issues(owner, repo, client)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return f"❌ Repository `{owner}/{repo}` not found. Check the URL and try again."
            raise

    if not issues_raw:
        return f"No open issues found in `{owner}/{repo}`. The repo might not accept issues, or all issues may be closed."

    # Score and sort issues
    scored: list[GitHubIssue] = []
    for raw in issues_raw:
        score, difficulty = _score_issue(raw, profile_labels)
        skills = _extract_skills(raw)
        labels = [lbl["name"] for lbl in raw.get("labels", [])]
        scored.append(
            GitHubIssue(
                number=raw["number"],
                title=raw["title"],
                url=raw["html_url"],
                labels=labels,
                difficulty=difficulty,
                skills_needed=skills,
                body=(raw.get("body") or "")[:500],
                comments=raw.get("comments", 0),
                score=score,
            )
        )

    scored.sort(key=lambda i: i.score, reverse=True)
    top = scored[:10]

    # ── Build markdown report ──────────────────────────────────────────────
    difficulty_emoji = {
        IssueDifficulty.EASY: "🟢 Easy",
        IssueDifficulty.MEDIUM: "🟡 Medium",
        IssueDifficulty.HARD: "🔴 Hard",
    }

    lines = [
        f"# 🔍 Issue Research: `{owner}/{repo}`",
        f"",
        f"**Skill level:** {profile.label}  |  **Language filter:** {language}  |  **Issues scanned:** {len(issues_raw)}",
        f"",
        f"## Top Issues for You",
        f"",
        f"| # | Issue | Difficulty | Skills Needed | Comments |",
        f"|---|-------|------------|---------------|----------|",
    ]
    for issue in top:
        diff_str = difficulty_emoji[issue.difficulty]
        skills_str = ", ".join(issue.skills_needed[:3])
        title_link = f"[#{issue.number} {issue.title[:60]}]({issue.url})"
        lines.append(
            f"| {issue.number} | {title_link} | {diff_str} | {skills_str} | {issue.comments} |"
        )

    lines += [
        "",
        "---",
        "",
        "## Top 5 Issue Details",
        "",
    ]

    for issue in top[:5]:
        diff_str = difficulty_emoji[issue.difficulty]
        labels_str = ", ".join(f"`{lbl}`" for lbl in issue.labels[:5]) if issue.labels else "_none_"
        body_preview = (issue.body[:300] + "...") if len(issue.body) > 300 else issue.body or "_No description_"
        lines += [
            f"### #{issue.number} — {issue.title}",
            f"**Link:** {issue.url}",
            f"**Difficulty:** {diff_str}  |  **Skills:** {', '.join(issue.skills_needed)}",
            f"**Labels:** {labels_str}  |  **Comments:** {issue.comments}",
            f"",
            f"> {body_preview}",
            f"",
        ]

    lines += [
        "---",
        "",
        f"💡 **Recommendation:** Start with issue #{top[0].number} — it has the highest beginner-friendliness score.",
        f"Call `analyze_repo` next to understand the codebase, then `show_dashboard` to open the contribution tracker.",
    ]

    return "\n".join(lines)


async def analyze_repo_impl(repo_url: str) -> str:
    """Core implementation of the analyze_repo tool.

    Reads the repository README, folder structure, and package config files,
    then returns a plain-language architecture summary.

    Args:
        repo_url: Full GitHub URL or owner/repo shorthand

    Returns:
        Architecture summary as a markdown string. Also populates the
        repo://context/{owner}/{repo} resource for later use.
    """
    owner, repo = _parse_repo_url(repo_url)

    async with httpx.AsyncClient(timeout=30.0) as client:
        headers = _get_headers()

        # ── 1. Repo metadata ──────────────────────────────────────────────
        try:
            meta_resp = await client.get(
                f"{GITHUB_API}/repos/{owner}/{repo}", headers=headers
            )
            if meta_resp.status_code == 403:
                raise RuntimeError(
                    "GitHub API rate limit reached. Add GITHUB_TOKEN to .env to increase limits."
                )
            meta_resp.raise_for_status()
            meta = meta_resp.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return f"❌ Repository `{owner}/{repo}` not found."
            raise

        description = meta.get("description") or ""
        language = meta.get("language") or "Unknown"
        stars = meta.get("stargazers_count", 0)
        forks = meta.get("forks_count", 0)
        topics = meta.get("topics", [])

        # ── 2. Root directory tree ────────────────────────────────────────
        tree_resp = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/HEAD",
            params={"recursive": "1"},
            headers=headers,
        )
        folder_structure: list[str] = []
        tech_stack: list[str] = []
        has_contributing = False
        has_coc = False

        if tree_resp.status_code == 200:
            tree_data = tree_resp.json().get("tree", [])
            # Top-level entries and key files
            root_entries = [
                t["path"] for t in tree_data
                if t["type"] == "tree" and "/" not in t["path"]
            ]
            folder_structure = root_entries[:20]

            all_paths = [t["path"].lower() for t in tree_data]
            has_contributing = any("contributing" in p for p in all_paths)
            has_coc = any("code_of_conduct" in p or "codeofconduct" in p for p in all_paths)

            # Detect tech stack from key files
            stack_signals = {
                "Python": ["pyproject.toml", "setup.py", "setup.cfg", "requirements.txt"],
                "Node.js": ["package.json"],
                "TypeScript": ["tsconfig.json"],
                "Docker": ["dockerfile", "docker-compose.yml"],
                "GitHub Actions": [".github/workflows"],
                "FastAPI": ["fastapi"],
                "Django": ["manage.py", "django"],
                "pytest": ["pytest.ini", "conftest.py", "tests/"],
                "Rust": ["cargo.toml"],
                "Go": ["go.mod"],
            }
            for tech, signals in stack_signals.items():
                if any(any(sig in p for p in all_paths) for sig in signals):
                    tech_stack.append(tech)

        # ── 3. README ─────────────────────────────────────────────────────
        readme_text = ""
        for readme_name in ["README.md", "README.rst", "README"]:
            readme_resp = await client.get(
                f"{GITHUB_API}/repos/{owner}/{repo}/contents/{readme_name}",
                headers={**headers, "Accept": "application/vnd.github.raw+json"},
            )
            if readme_resp.status_code == 200:
                readme_text = readme_resp.text[:3000]
                break

        # ── 4. Key config files ───────────────────────────────────────────
        config_summaries: list[str] = []
        config_files = ["pyproject.toml", "package.json", "setup.cfg", "Makefile"]
        for cfg_file in config_files:
            cfg_resp = await client.get(
                f"{GITHUB_API}/repos/{owner}/{repo}/contents/{cfg_file}",
                headers={**headers, "Accept": "application/vnd.github.raw+json"},
            )
            if cfg_resp.status_code == 200:
                config_summaries.append(f"**`{cfg_file}`** detected")

    # ── Store in resource cache ────────────────────────────────────────────
    readme_summary = readme_text[:800] if readme_text else "No README found"
    architecture_summary = _build_architecture_summary(
        owner, repo, description, language, tech_stack, folder_structure,
        has_contributing, has_coc, config_summaries, readme_summary
    )

    context = RepoContext(
        owner=owner,
        repo=repo,
        url=f"https://github.com/{owner}/{repo}",
        description=description,
        language=language,
        stars=stars,
        forks=forks,
        folder_structure=folder_structure,
        tech_stack=tech_stack,
        has_contributing_guide=has_contributing,
        has_code_of_conduct=has_coc,
        architecture_summary=architecture_summary,
    )
    store_repo_context(context)

    # ── Build markdown report ──────────────────────────────────────────────
    lines = [
        f"# 🗂️ Repo Analysis: `{owner}/{repo}`",
        "",
        f"**Description:** {description or '_No description_'}",
        f"**Primary Language:** {language}  |  ⭐ {stars:,} stars  |  🍴 {forks:,} forks",
        "",
        "## Architecture Summary",
        "",
        architecture_summary,
        "",
        "## Folder Structure (root)",
        "",
        "```",
        f"{owner}/{repo}/",
    ]
    for folder in folder_structure[:15]:
        lines.append(f"├── {folder}/")
    lines += [
        "```",
        "",
        f"## Tech Stack Detected",
        "",
    ]
    if tech_stack:
        for tech in tech_stack:
            lines.append(f"- ✅ {tech}")
    else:
        lines.append("- Could not detect stack automatically.")

    lines += [
        "",
        "## Contributor Readiness",
        "",
        f"- {'✅' if has_contributing else '⚠️'} CONTRIBUTING.md: {'Found' if has_contributing else 'Not found (check README)'}",
        f"- {'✅' if has_coc else '⚠️'} Code of Conduct: {'Found' if has_coc else 'Not found'}",
        "",
        "---",
        "",
        "💡 The repo context has been saved. Call `show_dashboard` to open the contribution tracker,",
        "or `research_issues` to find a suitable issue to work on.",
    ]

    return "\n".join(lines)


def _build_architecture_summary(
    owner: str,
    repo: str,
    description: str,
    language: str,
    tech_stack: list[str],
    folder_structure: list[str],
    has_contributing: bool,
    has_coc: bool,
    config_summaries: list[str],
    readme_summary: str,
) -> str:
    """Build a concise plain-language architecture summary."""
    tech_str = ", ".join(tech_stack) if tech_stack else language
    folders_str = ", ".join(f"`{f}/`" for f in folder_structure[:8])

    summary_parts = [
        f"This repository (`{owner}/{repo}`) is primarily a **{language}** project.",
    ]
    if tech_stack:
        summary_parts.append(f"The tech stack includes: {tech_str}.")
    if folder_structure:
        summary_parts.append(f"Key directories: {folders_str}.")
    if has_contributing:
        summary_parts.append("A `CONTRIBUTING.md` guide exists — read it before opening a PR.")
    if "pytest" in tech_stack or "pytest" in ", ".join(folder_structure).lower():
        summary_parts.append("Tests use **pytest** — run `pytest` to validate changes.")
    if "GitHub Actions" in tech_stack:
        summary_parts.append("CI is configured via GitHub Actions (`.github/workflows/`).")

    return " ".join(summary_parts)
