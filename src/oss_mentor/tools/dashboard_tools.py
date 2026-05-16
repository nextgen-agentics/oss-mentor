"""Prefab UI dashboard tools for OSS Mentor.

The dashboard is a RESULTS VIEW called after the automatic pipeline completes:
  URL → research_issues → auto-pick best → analyze_repo → build plan → show_dashboard

Layout:
  Header:  repo | skill | language
  Left (2/3):
    - Selected Issue card    (title, number, difficulty, body summary)
    - Implementation Plan    (markdown — what to change + how)
    - Files to Modify        (file list)
    - Actions                (Create Workspace, Open on GitHub, PR Review)
  Right (1/3):
    - Other Issues           (ranked list with difficulty badges + "Get Plan" per issue)

Tools:
  - show_dashboard(...)          → PrefabApp entry point  (app=True)
  - get_other_issue_plan(...)    → Slot detail panel       (app-only)
"""

from __future__ import annotations

import json

from fastmcp import FastMCP
from fastmcp.apps import AppConfig
from prefab_ui import PrefabApp
from prefab_ui.actions import SetState, ShowToast
from prefab_ui.actions.mcp import SendMessage
from prefab_ui.components import (
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    CardTitle,
    Column,
    Grid,
    Heading,
    Markdown,
    Muted,
    Row,
    Separator,
    Text,
)
from prefab_ui.components.control_flow import Else, ForEach, If
from prefab_ui.rx import Rx


def register_dashboard_tools(mcp: FastMCP) -> None:
    """Register Prefab UI tools onto the FastMCP instance."""

    @mcp.tool(app=True)
    def show_dashboard(
        repo_url: str,
        selected_issue_number: int,
        selected_issue_title: str,
        selected_issue_body: str = "",
        selected_issue_difficulty: str = "easy",
        implementation_plan: str = "",
        files_to_change: list[str] | None = None,
        other_issues_json: str = "[]",
        skill_level: str = "beginner",
        language: str = "python",
    ) -> PrefabApp:
        """Display the OSS Mentor results dashboard in Claude Desktop.

        Shows the automatically selected best issue, its implementation plan,
        files to change, and a ranked list of other issues. Call this once
        after running research_issues + analyze_repo and preparing the plan.

        Args:
            repo_url: GitHub repository URL
            selected_issue_number: Issue number of the best-matched issue
            selected_issue_title: Title of the selected issue
            selected_issue_body: Issue body / summary (first ~500 chars)
            selected_issue_difficulty: easy / medium / hard
            implementation_plan: Markdown step-by-step implementation guide
            files_to_change: List of file paths that need to be modified
            other_issues_json: JSON array of other ranked issues [{number, title, difficulty}]
            skill_level: User's skill level (beginner/intermediate/advanced)
            language: User's preferred language/framework
        """
        if files_to_change is None:
            files_to_change = []

        # Parse other issues safely
        try:
            other_issues: list[dict] = json.loads(other_issues_json) if other_issues_json else []
        except (json.JSONDecodeError, ValueError):
            other_issues = []

        # Derive repo display name
        repo_slug = repo_url.replace("https://github.com/", "").rstrip("/") or repo_url
        issue_url = f"https://github.com/{repo_slug}/issues/{selected_issue_number}"

        # Difficulty badge variant
        diff_variant = {
            "easy": "success",
            "medium": "warning",
            "hard": "destructive",
        }.get(selected_issue_difficulty.lower(), "secondary")

        state = {
            "repo_url": repo_url,
            "repo_slug": repo_slug,
            "issue_url": issue_url,
            "selected_number": selected_issue_number,
            "selected_title": selected_issue_title,
            "selected_body": selected_issue_body,
            "selected_difficulty": selected_issue_difficulty,
            "implementation_plan": implementation_plan,
            "files_to_change": files_to_change,
            "other_issues": other_issues,
            "skill_level": skill_level,
            "language": language,
        }

        with PrefabApp(
            title="OSS Mentor — Contribution Plan",
            state=state,
            css_class="p-4",
        ) as app:
            with Column(gap=4):

                # ── Header ──────────────────────────────────────────────
                with Row(align="center", css_class="justify-between flex-wrap gap-2"):
                    with Column(gap=1):
                        Heading("🧑‍💻 OSS Mentor")
                        with Row(align="center", gap=1):
                            Muted("Contributing to")
                            Badge(Rx("repo_slug"), variant="secondary", css_class="font-mono text-xs")
                    with Row(gap=1, align="center"):
                        Badge(Rx("skill_level"), variant="outline", css_class="text-xs capitalize")
                        Badge(Rx("language"), variant="outline", css_class="text-xs")

                Separator()

                # ── Two-column layout ───────────────────────────────────
                with Grid(columns={"default": 1, "lg": 3}, gap=4):

                    # LEFT: main content (span 2 of 3 columns)
                    with Column(gap=4, css_class="lg:col-span-2"):

                        # Selected Issue card
                        with Card(css_class="border-primary/40"):
                            with CardHeader(css_class="pb-2"):
                                with Row(align="center", css_class="justify-between flex-wrap gap-2"):
                                    with Row(align="center", gap=2):
                                        CardTitle("🎯 Best Match Issue")
                                        Badge(
                                            f"#{selected_issue_number}",
                                            variant="secondary",
                                            css_class="font-mono text-xs",
                                        )
                                    Badge(
                                        selected_issue_difficulty.capitalize(),
                                        variant=diff_variant,
                                        css_class="text-xs",
                                    )
                            with CardContent(css_class="pt-0"):
                                with Column(gap=3):
                                    Text(
                                        selected_issue_title,
                                        css_class="font-semibold text-base",
                                    )
                                    if selected_issue_body:
                                        Markdown(
                                            selected_issue_body[:600]
                                            + ("..." if len(selected_issue_body) > 600 else "")
                                        )
                                    Button(
                                        "🔗 Open Issue on GitHub",
                                        variant="outline",
                                        css_class="w-fit text-xs",
                                        on_click=SendMessage(
                                            f"Please open and summarize this GitHub issue: {issue_url}"
                                        ),
                                    )

                        # Implementation Plan card
                        with Card():
                            with CardHeader(css_class="pb-2"):
                                CardTitle("📝 Implementation Plan")
                            with CardContent(css_class="pt-0"):
                                with Column(gap=3):
                                    if implementation_plan:
                                        Markdown(implementation_plan)
                                    else:
                                        Muted("Implementation plan not provided.")

                        # Files to Modify card
                        if files_to_change:
                            with Card():
                                with CardHeader(css_class="pb-2"):
                                    with Row(align="center", gap=2):
                                        CardTitle("📁 Files to Modify")
                                        Badge(
                                            str(len(files_to_change)),
                                            variant="secondary",
                                            css_class="text-xs",
                                        )
                                with CardContent(css_class="pt-0"):
                                    with Column(gap=1, css_class="font-mono text-xs"):
                                        for f in files_to_change:
                                            with Row(align="center", gap=2):
                                                Text("📄", css_class="shrink-0")
                                                Text(f, css_class="text-muted-foreground")

                        # Actions card
                        with Card():
                            with CardHeader(css_class="pb-2"):
                                CardTitle("⚡ Actions")
                            with CardContent(css_class="pt-0"):
                                with Row(gap=2, css_class="flex-wrap"):
                                    Button(
                                        "📁 Create Workspace",
                                        variant="default",
                                        on_click=SendMessage(
                                            f"Please call create_workspace for issue "
                                            f"#{selected_issue_number} titled "
                                            f"'{selected_issue_title}' in {repo_url}"
                                        ),
                                    )
                                    Button(
                                        "📤 Review my PR",
                                        variant="secondary",
                                        on_click=SendMessage(
                                            "Please use the pr_review prompt to simulate "
                                            f"maintainer feedback on my PR for issue "
                                            f"#{selected_issue_number} in {repo_url}"
                                        ),
                                    )
                                    Button(
                                        "🤔 Explain the Codebase",
                                        variant="outline",
                                        on_click=SendMessage(
                                            f"Explain the parts of {repo_url} relevant to "
                                            f"issue #{selected_issue_number}. "
                                            "What do I need to understand before starting?"
                                        ),
                                    )

                    # RIGHT: other issues sidebar (1 of 3 columns)
                    with Column(gap=4):
                        with Card(css_class="h-fit"):
                            with CardHeader(css_class="pb-2"):
                                with Row(align="center", css_class="justify-between"):
                                    CardTitle("📋 Other Issues")
                                    if other_issues:
                                        Badge(
                                            str(len(other_issues)),
                                            variant="secondary",
                                            css_class="text-xs",
                                        )
                            with CardContent(css_class="pt-0"):
                                if other_issues:
                                    with Column(gap=2):
                                        for idx, issue in enumerate(other_issues[:8]):
                                            num = issue.get("number", "?")
                                            title = issue.get("title", "Untitled")
                                            diff = issue.get("difficulty", "medium").lower()
                                            d_variant = {
                                                "easy": "success",
                                                "medium": "warning",
                                                "hard": "destructive",
                                            }.get(diff, "secondary")
                                            with Card(css_class="bg-muted/30"):
                                                with CardContent(css_class="py-2 px-3"):
                                                    with Column(gap=1):
                                                        with Row(align="center", css_class="justify-between gap-1"):
                                                            Muted(f"#{num}", css_class="text-xs font-mono shrink-0")
                                                            Badge(
                                                                diff.capitalize(),
                                                                variant=d_variant,
                                                                css_class="text-xs py-0",
                                                            )
                                                        Text(
                                                            title[:55] + ("…" if len(title) > 55 else ""),
                                                            css_class="text-xs leading-tight",
                                                        )
                                                        Button(
                                                            "Get Plan →",
                                                            variant="ghost",
                                                            css_class="text-xs h-6 p-0 w-fit mt-1",
                                                            on_click=SendMessage(
                                                                f"What would be the implementation plan "
                                                                f"for issue #{num} titled '{title}' "
                                                                f"in {repo_url}?"
                                                            ),
                                                        )
                                            if idx < len(other_issues[:8]) - 1:
                                                Separator(css_class="my-0")
                                else:
                                    Muted("No other issues found.", css_class="text-xs")

        return app
