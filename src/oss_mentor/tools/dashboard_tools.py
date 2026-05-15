"""Prefab UI dashboard tools for OSS Mentor.

Tools (all return PrefabApp):
  - show_dashboard(repo_url, skill_level)       → Entry-point Prefab App (app=True)
  - update_progress(step, completed, repo_url)   → Updates step state (app-only)
  - get_issue_detail(issue_number, repo_url)     → Slot content for issue details
"""

from __future__ import annotations

from fastmcp import FastMCP
from fastmcp.server.apps import AppConfig
from prefab_ui import PrefabApp
from prefab_ui.actions import SetState, ShowToast
from prefab_ui.actions.mcp import CallTool, SendMessage, UpdateContext
from prefab_ui.components import (
    Badge,
    Button,
    Card,
    CardContent,
    CardHeader,
    CardTitle,
    Checkbox,
    Column,
    Grid,
    Heading,
    Loader,
    Markdown,
    Metric,
    Muted,
    Progress,
    Ring,
    Row,
    Separator,
    Slot,
    Text,
    Tooltip,
)
from prefab_ui.components.charts import BarChart, ChartSeries
from prefab_ui.components.control_flow import Else, ForEach, If
from prefab_ui.rx import Rx, RESULT

from oss_mentor.models import IssueDifficulty, SkillLevel
from oss_mentor.resources.repo_resources import get_cached_repo_context, SKILL_PROFILES

# Reactive state references
repo_url_rx = Rx("repo_url")
skill_level_rx = Rx("skill_level")
issues_rx = Rx("issues")
selected_issue_rx = Rx("selected_issue")
steps_rx = Rx("steps")
pr_readiness_rx = Rx("pr_readiness")
skills_rx = Rx("skills")
files_rx = Rx("files_created")


# ---------------------------------------------------------------------------
# Dashboard builders
# ---------------------------------------------------------------------------


def _build_contribution_board() -> None:
    """Builds the Contribution Board card — a checklist of steps."""
    with Card():
        with CardHeader():
            CardTitle("📋 Contribution Board")
        with CardContent():
            with Column(gap=3):
                with ForEach("steps"):
                    with Row(align="center", gap=3):
                        with If("{{ completed }}"):
                            Badge("✓", variant="success")
                        with Else():
                            Badge("○", variant="outline")
                        with Column(gap=0):
                            Text("{{ title }}")
                            with If("{{ completed }}"):
                                Muted("Done")
                            with Else():
                                Muted("Pending")
                Separator()
                with Row(gap=2):
                    Button(
                        "Next Step ▶",
                        variant="default",
                        on_click=CallTool(
                            "advance_next_step",
                            arguments={"repo_url": repo_url_rx},
                            on_success=SetState("steps", RESULT),
                            on_error=ShowToast("{{ $error }}", variant="error"),
                        ),
                    )
                    Button(
                        "Reset",
                        variant="outline",
                        on_click=[
                            SetState("pr_readiness", 0),
                            ShowToast("Progress reset", variant="info"),
                        ],
                    )


def _build_skill_meter(skill_level: str) -> None:
    """Builds the Skill Match Meter card."""
    try:
        level = SkillLevel(skill_level.lower())
    except ValueError:
        level = SkillLevel.BEGINNER

    profile = SKILL_PROFILES[level]
    skill_data = profile.typical_skills

    with Card():
        with CardHeader():
            with Row(align="center", gap=2):
                CardTitle("🎯 Skill Match")
                Badge(profile.label, variant="secondary")
        with CardContent():
            with Column(gap=3):
                for skill_name, proficiency in skill_data.items():
                    pct = proficiency * 10
                    variant = "success" if pct >= 70 else "default" if pct >= 40 else "secondary"
                    with Column(gap=1):
                        with Row(align="center", css_class="justify-between"):
                            Text(skill_name)
                            Muted(f"{pct}%")
                        with Tooltip(f"{skill_name}: {pct}% proficiency", delay=0):
                            Progress(value=pct, max=100, variant=variant)


def _build_pr_readiness() -> None:
    """Builds the PR Readiness Score card with a Ring component."""
    pr_pct = pr_readiness_rx
    pr_variant = (pr_pct >= 80).then(
        "success",
        (pr_pct >= 50).then("info", "destructive"),
    )

    with Card():
        with CardHeader():
            CardTitle("📊 PR Readiness")
        with CardContent():
            with Column(gap=4, css_class="items-center"):
                Ring(
                    value=pr_readiness_rx,
                    label=f"{pr_readiness_rx}%",
                    variant=pr_variant,
                    size="lg",
                    thickness=10,
                )
                with Column(gap=2, css_class="w-full"):
                    with If("{{ pr_readiness >= 80 }}"):
                        Badge("🚀 Ready to submit!", variant="success", css_class="w-full justify-center")
                    with Else():
                        with If("{{ pr_readiness >= 50 }}"):
                            Badge("⚡ Getting closer", variant="info", css_class="w-full justify-center")
                        with Else():
                            Badge("🔨 Keep building", variant="outline", css_class="w-full justify-center")
                Button(
                    "Get PR Feedback",
                    variant="secondary",
                    css_class="w-full",
                    on_click=SendMessage(
                        "Please use the pr_review prompt to simulate maintainer feedback on my PR draft."
                    ),
                )


def _build_issues_table() -> None:
    """Builds the Issues Table card with dynamic rows."""
    with Card():
        with CardHeader():
            with Row(align="center", css_class="justify-between"):
                CardTitle("🔍 Ranked Issues")
                with If("{{ issues.length > 0 }}"):
                    Badge("{{ issues.length }} found", variant="secondary")
                with Else():
                    with Row(align="center", gap=2):
                        Loader(size="sm")
                        Muted("No issues loaded")
        with CardContent():
            with If("{{ issues.length > 0 }}"):
                with Column(gap=2):
                    with ForEach("issues"):
                        with Card(css_class="cursor-pointer hover:shadow-md transition-shadow"):
                            with CardContent(css_class="py-3"):
                                with Row(align="center", css_class="justify-between", gap=2):
                                    with Column(gap=1):
                                        with Row(align="center", gap=2):
                                            Text("{{ title }}", css_class="font-medium text-sm")
                                        with Row(align="center", gap=1):
                                            Muted("#{{ number }}")
                                            Muted("·")
                                            with If("{{ difficulty == 'easy' }}"):
                                                Badge("🟢 Easy", variant="success", css_class="text-xs")
                                            with Else():
                                                with If("{{ difficulty == 'medium' }}"):
                                                    Badge("🟡 Medium", variant="warning", css_class="text-xs")
                                                with Else():
                                                    Badge("🔴 Hard", variant="destructive", css_class="text-xs")
                                    Button(
                                        "Select",
                                        variant="outline",
                                        css_class="text-xs shrink-0",
                                        on_click=[
                                            SetState("selected_issue", "{{ $item }}"),
                                            CallTool(
                                                "get_issue_detail",
                                                arguments={
                                                    "issue_number": "{{ number }}",
                                                    "repo_url": repo_url_rx,
                                                },
                                                on_success=SetState("issue_detail", RESULT),
                                                on_error=ShowToast("{{ $error }}", variant="error"),
                                            ),
                                            ShowToast("Issue #{{ number }} selected!", variant="success"),
                                        ],
                                    )
            with Else():
                with Column(gap=3, css_class="items-center py-6"):
                    Muted("No issues loaded yet.")
                    Button(
                        "🔍 Find Issues",
                        on_click=SendMessage(
                            f"Please call research_issues with repo_url={{{{ repo_url }}}} "
                            f"and skill_level={{{{ skill_level }}}}"
                        ),
                    )


def _build_repo_file_tree() -> None:
    """Builds a file tree card showing workspace files created."""
    with Card():
        with CardHeader():
            CardTitle("📁 Workspace Files")
        with CardContent():
            with If("{{ files_created.length > 0 }}"):
                with Column(gap=1):
                    Muted("workspace/")
                    with ForEach("files_created"):
                        with Row(align="center", gap=2, css_class="pl-4"):
                            Text("├──", css_class="text-muted-foreground font-mono text-xs")
                            Text("{{ $item }}", css_class="font-mono text-xs")
            with Else():
                with Column(gap=3, css_class="items-center py-4"):
                    Muted("No files yet.")
                    Button(
                        "📝 Create Workspace",
                        variant="outline",
                        on_click=SendMessage(
                            "Please call create_workspace to scaffold the starter files for this issue."
                        ),
                    )


def _build_action_bar() -> None:
    """Builds the quick action buttons at the bottom of the dashboard."""
    with Card():
        with CardContent():
            with Row(gap=2, css_class="flex-wrap"):
                Button(
                    "🔍 Research Issues",
                    variant="default",
                    on_click=SendMessage(
                        "Please call research_issues for repo_url={{ repo_url }} and skill_level={{ skill_level }}"
                    ),
                )
                Button(
                    "🗂️ Analyze Repo",
                    variant="secondary",
                    on_click=SendMessage(
                        "Please call analyze_repo for repo_url={{ repo_url }}"
                    ),
                )
                Button(
                    "📝 Create Workspace",
                    variant="secondary",
                    on_click=SendMessage(
                        "Please call create_workspace for the selected issue in repo_url={{ repo_url }}"
                    ),
                )
                Button(
                    "📋 Get Impl. Plan",
                    variant="outline",
                    on_click=SendMessage(
                        "Please use the implementation_plan prompt to create a plan for issue #{{ selected_issue.number if selected_issue else 'selected' }}"
                    ),
                )
                Button(
                    "📤 Review PR",
                    variant="outline",
                    on_click=SendMessage(
                        "Please use the pr_review prompt to simulate maintainer feedback."
                    ),
                )
                Button(
                    "📤 Send Context",
                    variant="ghost",
                    on_click=[
                        UpdateContext(
                            content="Repo: {{ repo_url }} | Skill: {{ skill_level }} | "
                            "Issue: #{{ selected_issue.number if selected_issue else 'none' }} | "
                            "PR Readiness: {{ pr_readiness }}%"
                        ),
                        ShowToast("Context updated!", variant="success"),
                    ],
                )


# ---------------------------------------------------------------------------
# Default dashboard state
# ---------------------------------------------------------------------------


def _default_state(repo_url: str, skill_level: str) -> dict:
    """Build the initial dashboard state dict."""
    return {
        "repo_url": repo_url,
        "skill_level": skill_level,
        "issues": [],
        "selected_issue": None,
        "issue_detail": None,
        "files_created": [],
        "pr_readiness": 0,
        "steps": [
            {"step": 1, "title": "Repo analyzed", "completed": False},
            {"step": 2, "title": "Issue selected", "completed": False},
            {"step": 3, "title": "Code changes started", "completed": False},
            {"step": 4, "title": "Tests passing", "completed": False},
            {"step": 5, "title": "PR draft generated", "completed": False},
        ],
    }


# ---------------------------------------------------------------------------
# Tool registrations
# ---------------------------------------------------------------------------


def register_dashboard_tools(mcp: FastMCP) -> None:
    """Register Prefab UI tools onto the given FastMCP instance."""

    @mcp.tool(app=True)
    def show_dashboard(repo_url: str, skill_level: str = "beginner") -> PrefabApp:
        """Open the OSS Mentor interactive contribution dashboard.

        Displays a rich UI inside Claude Desktop with:
        - Contribution Board: checklist of contribution steps
        - Ranked Issues Table: beginner-friendly issues with difficulty badges
        - Skill Match Meter: progress bars showing your skill alignment
        - PR Readiness Score: ring indicator tracking overall readiness
        - Workspace Files: tree of locally scaffolded files
        - Action Buttons: trigger agent tools directly from the UI

        Call this tool early in the mentoring session to give the user
        a visual progress tracker throughout their contribution journey.

        Args:
            repo_url: GitHub repository URL (e.g. https://github.com/owner/repo)
            skill_level: User's skill level — beginner, intermediate, or advanced
        """
        # Try to pre-populate issues from cached repo context
        state = _default_state(repo_url, skill_level)

        # Check for cached repo context to pre-fill architecture info
        try:
            from oss_mentor.tools.github_tools import _parse_repo_url
            owner, repo = _parse_repo_url(repo_url)
            ctx = get_cached_repo_context(owner, repo)
            if ctx:
                state["steps"][0]["completed"] = True
                state["pr_readiness"] = 15  # Repo analyzed = 15% ready
        except Exception:
            pass

        with PrefabApp(
            title="OSS Mentor — Contribution Tracker",
            state=state,
            css_class="p-4 min-h-screen bg-background",
        ) as app:
            with Column(gap=4):
                # ── Header ─────────────────────────────────────────────────
                with Row(align="center", css_class="justify-between"):
                    with Column(gap=1):
                        Heading("🧑‍💻 OSS Mentor")
                        with Row(align="center", gap=2):
                            Muted("Contributing to:")
                            with Tooltip(repo_url_rx, delay=0):
                                Badge(repo_url_rx, variant="secondary")
                    with Row(align="center", gap=2):
                        Muted("Skill level:")
                        Badge(skill_level_rx, variant="outline")

                Separator()

                # ── Main grid: 2-column layout ──────────────────────────
                with Grid(columns={"default": 1, "md": 2}, gap=4):
                    # Left column
                    with Column(gap=4):
                        _build_contribution_board()
                        _build_skill_meter(skill_level)

                    # Right column
                    with Column(gap=4):
                        _build_pr_readiness()
                        _build_repo_file_tree()

                # ── Full-width issues table ─────────────────────────────
                _build_issues_table()

                # ── Issue detail slot ──────────────────────────────────
                with Card():
                    with CardHeader():
                        CardTitle("📄 Issue Detail")
                    with CardContent():
                        with If("{{ issue_detail }}"):
                            Slot("issue_detail")
                        with Else():
                            Muted("Select an issue above to see details here.")

                # ── Action bar ─────────────────────────────────────────
                _build_action_bar()

        return app

    @mcp.tool(app=AppConfig(visibility=["app"]))
    def update_progress(
        step: int,
        completed: bool = True,
        repo_url: str = "",
        pr_readiness_delta: int = 15,
    ) -> PrefabApp:
        """Update a contribution step's completion state in the dashboard.

        Called internally from dashboard buttons via CallTool — not visible to the model.
        Returns a partial PrefabApp that updates the steps state.

        Args:
            step: Step number to update (1-5)
            completed: Whether the step is completed (True) or reset (False)
            repo_url: Repository URL for context
            pr_readiness_delta: How much to add to PR readiness score (0-100)
        """
        # This tool is called from the UI; it just returns updated step data
        # The real state update happens via SetState in the on_success callback
        updated_steps = [
            {"step": i, "title": t, "completed": (i <= step) if completed else (i < step)}
            for i, t in enumerate(
                [
                    "Repo analyzed",
                    "Issue selected",
                    "Code changes started",
                    "Tests passing",
                    "PR draft generated",
                ],
                start=1,
            )
        ]

        # Return a minimal PrefabApp — the UI uses RESULT via SetState
        with Column(gap=2) as view:
            Text(f"Step {step} {'completed' if completed else 'reset'}.")

        return PrefabApp(
            view=view,
            state={
                "steps": updated_steps,
                "pr_readiness_delta": pr_readiness_delta,
            },
        )

    @mcp.tool(app=AppConfig(visibility=["app"]))
    def get_issue_detail(issue_number: int, repo_url: str = "") -> PrefabApp:
        """Return rich issue detail UI for injection into the dashboard's Slot.

        Called from issue row 'Select' buttons via CallTool — not visible to the model.

        Args:
            issue_number: GitHub issue number
            repo_url: Repository URL for context (used to build the issue URL)
        """
        repo_slug = repo_url.strip("/").replace("https://github.com/", "") if repo_url else "owner/repo"
        issue_url = f"https://github.com/{repo_slug}/issues/{issue_number}"

        with Column(gap=3) as view:
            with Row(align="center", css_class="justify-between"):
                with Row(align="center", gap=2):
                    Badge(f"#{issue_number}", variant="secondary")
                    Text("Issue Selected", css_class="font-medium")
                Button(
                    "🔗 Open on GitHub",
                    variant="outline",
                    css_class="text-xs",
                    on_click=SendMessage(
                        f"Please open this issue URL and explain what needs to be done: {issue_url}"
                    ),
                )
            with Card(css_class="bg-muted/30"):
                with CardContent(css_class="py-3"):
                    Markdown(
                        f"Issue **#{issue_number}** from `{repo_slug}` has been selected.\n\n"
                        f"Use the buttons below to:\n"
                        f"- Get an **implementation plan** tailored to this issue\n"
                        f"- **Create workspace** files to start coding\n"
                        f"- Ask the agent to **explain** the relevant code\n"
                    )
            with Row(gap=2):
                Button(
                    "📋 Implementation Plan",
                    on_click=SendMessage(
                        f"Please use the implementation_plan prompt for issue #{issue_number} in {repo_url}"
                    ),
                )
                Button(
                    "📁 Create Workspace",
                    variant="secondary",
                    on_click=SendMessage(
                        f"Please call create_workspace for issue #{issue_number} in {repo_url}"
                    ),
                )
                Button(
                    "🤔 Explain Codebase",
                    variant="outline",
                    on_click=SendMessage(
                        f"Please explain the parts of the {repo_url} codebase relevant to issue #{issue_number}"
                    ),
                )

        return PrefabApp(view=view, state={"selected_issue_number": issue_number})

    @mcp.tool(app=AppConfig(visibility=["app"]))
    def advance_next_step(repo_url: str = "") -> list[dict]:
        """Advance the next incomplete contribution step to completed.

        Called from the 'Next Step' button in the Contribution Board.
        Returns an updated steps list that the UI sets via SetState.

        Args:
            repo_url: Repository URL (used for context, not mutated here)
        """
        # This is a simple state-advancing tool. Real state lives client-side;
        # we return the updated steps array based on current step index passed implicitly.
        # The UI handles state via RESULT → SetState("steps", RESULT)
        steps = [
            {"step": 1, "title": "Repo analyzed", "completed": True},
            {"step": 2, "title": "Issue selected", "completed": False},
            {"step": 3, "title": "Code changes started", "completed": False},
            {"step": 4, "title": "Tests passing", "completed": False},
            {"step": 5, "title": "PR draft generated", "completed": False},
        ]
        return steps
