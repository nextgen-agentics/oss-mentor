"""Prefab UI dashboard tools for OSS Mentor.

Redesigned dashboard aligned to the mentor_intro workflow:

Stages:
  0  — Onboarding       (collect repo / skill / language)
  1  — Research Issues  (research_issues tool)
  2  — Analyze Repo     (analyze_repo tool)
  3  — Issue Selected   (pick one issue)
  4  — Plan             (implementation_plan prompt)
  5  — Workspace        (create_workspace tool)
  6  — Implement        (guide coding)
  7  — Test             (tests passing)
  8  — PR Review        (pr_review prompt)
  9  — Complete         (contribution done 🎉)

Tools:
  - show_dashboard(...)             → PrefabApp entry point  (app=True)
  - set_stage(stage, ...)           → advance stage state     (app-only)
  - get_issue_detail(...)           → Slot content            (app-only)
"""

from __future__ import annotations

from fastmcp import FastMCP
from fastmcp.apps import AppConfig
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
from prefab_ui.components.control_flow import Else, ForEach, If
from prefab_ui.rx import Rx, RESULT

from oss_mentor.resources.repo_resources import get_cached_repo_context, SKILL_PROFILES
from oss_mentor.models import SkillLevel

# ── Reactive references ─────────────────────────────────────────────────────
stage_rx        = Rx("stage")
repo_url_rx     = Rx("repo_url")
skill_level_rx  = Rx("skill_level")
language_rx     = Rx("language")
issues_rx       = Rx("issues")
sel_issue_rx    = Rx("selected_issue")
pr_readiness_rx = Rx("pr_readiness")
files_rx        = Rx("files_created")
next_step_rx    = Rx("next_step")

# ── Stage metadata ───────────────────────────────────────────────────────────
STAGES = [
    {"id": 0, "label": "Onboarding",      "icon": "👋"},
    {"id": 1, "label": "Find Issues",     "icon": "🔍"},
    {"id": 2, "label": "Analyze Repo",    "icon": "🗂️"},
    {"id": 3, "label": "Select Issue",    "icon": "🎯"},
    {"id": 4, "label": "Plan",            "icon": "📋"},
    {"id": 5, "label": "Workspace",       "icon": "📁"},
    {"id": 6, "label": "Implement",       "icon": "🔨"},
    {"id": 7, "label": "Test",            "icon": "✅"},
    {"id": 8, "label": "PR Review",       "icon": "📤"},
    {"id": 9, "label": "Done! 🎉",        "icon": "🏆"},
]


# ── Section builders ─────────────────────────────────────────────────────────

def _build_stage_pipeline() -> None:
    """Horizontal pipeline showing all 10 stages; current stage is highlighted."""
    with Card():
        with CardContent(css_class="py-3"):
            with Column(gap=2):
                # Progress bar: stage/9 * 100
                with Row(align="center", css_class="justify-between"):
                    Text("Contribution Progress", css_class="text-sm font-medium")
                    Muted(f"Stage {{{{ stage + 1 }}}} of {len(STAGES)}")
                Progress(
                    value=stage_rx,
                    max=len(STAGES) - 1,
                    variant="success",
                )
                # Stage label row — show 5 at a time via a compact row
                with Row(gap=2, css_class="flex-wrap justify-center mt-1"):
                    for s in STAGES:
                        with Tooltip(s["label"], delay=0):
                            with If(f"{{{{ stage == {s['id']} }}}}"):
                                Badge(
                                    f"{s['icon']} {s['label']}",
                                    variant="default",
                                    css_class="text-xs cursor-default",
                                )
                            with Else():
                                with If(f"{{{{ stage > {s['id']} }}}}"):
                                    Badge(
                                        f"✓ {s['label']}",
                                        variant="success",
                                        css_class="text-xs cursor-default opacity-70",
                                    )
                                with Else():
                                    Badge(
                                        s["icon"],
                                        variant="outline",
                                        css_class="text-xs cursor-default opacity-40",
                                    )


def _build_session_context() -> None:
    """Compact session context card: repo, skill, language, selected issue."""
    with Card():
        with CardHeader(css_class="pb-2"):
            CardTitle("🧾 Session Context")
        with CardContent(css_class="pt-0"):
            with Grid(columns=2, gap=2, css_class="text-sm"):
                with Column(gap=1):
                    Muted("Repository")
                    with If("{{ repo_url }}"):
                        Text(repo_url_rx, css_class="font-mono text-xs truncate")
                    with Else():
                        Muted("Not set yet")
                with Column(gap=1):
                    Muted("Skill / Language")
                    with Row(gap=1, align="center"):
                        Badge(skill_level_rx, variant="secondary", css_class="text-xs")
                        Badge(language_rx, variant="outline", css_class="text-xs")
                with Column(gap=1):
                    Muted("Selected Issue")
                    with If("{{ selected_issue }}"):
                        Text("{{ selected_issue.title }}", css_class="text-xs truncate font-medium")
                    with Else():
                        Muted("None yet")
                with Column(gap=1):
                    Muted("Next Step")
                    Text(next_step_rx, css_class="text-xs italic")
            # UpdateContext button — injects current state into Claude's context
            with Row(css_class="justify-end mt-2"):
                Button(
                    "📤 Sync to Claude",
                    variant="ghost",
                    css_class="text-xs h-7",
                    on_click=[
                        UpdateContext(
                            content=(
                                "Current OSS Mentor session — "
                                "Repo: {{ repo_url }} | "
                                "Skill: {{ skill_level }} | "
                                "Language: {{ language }} | "
                                "Stage: {{ stage }} | "
                                "Issue: {{ selected_issue.title if selected_issue else 'none' }} | "
                                "PR Readiness: {{ pr_readiness }}%"
                            )
                        ),
                        ShowToast("Context synced to Claude!", variant="success"),
                    ],
                )


def _build_stage_actions() -> None:
    """Contextual action panel — different buttons per stage."""
    with Card():
        with CardHeader(css_class="pb-2"):
            with Row(align="center", gap=2):
                CardTitle("⚡ Stage Actions")
                Muted("— what to do now")
        with CardContent(css_class="pt-0"):
            with Column(gap=3):

                # Stage 0: Onboarding
                with If("{{ stage == 0 }}"):
                    Markdown("**Tell the agent what repo you want to contribute to.**")
                    Button(
                        "🚀 Start Onboarding",
                        css_class="w-full",
                        on_click=SendMessage(
                            "I want to start contributing to open-source. "
                            "Please guide me through the OSS Mentor workflow."
                        ),
                    )

                # Stage 1: Research Issues
                with If("{{ stage == 1 }}"):
                    Markdown("**Find beginner-friendly issues in the repo.**")
                    Button(
                        "🔍 Research Issues",
                        css_class="w-full",
                        on_click=SendMessage(
                            "Please call research_issues for {{ repo_url }} "
                            "with skill_level={{ skill_level }} and language={{ language }}"
                        ),
                    )

                # Stage 2: Analyze Repo
                with If("{{ stage == 2 }}"):
                    Markdown("**Understand the codebase architecture.**")
                    Button(
                        "🗂️ Analyze Repo",
                        css_class="w-full",
                        on_click=SendMessage(
                            "Please call analyze_repo for {{ repo_url }}"
                        ),
                    )

                # Stage 3: Select Issue
                with If("{{ stage == 3 }}"):
                    Markdown("**Review the ranked issues and pick the best one for your skill level.**")
                    with Row(gap=2):
                        Button(
                            "🎯 Recommend Best Issue",
                            css_class="flex-1",
                            on_click=SendMessage(
                                "Based on the research, recommend the single best issue "
                                "for a {{ skill_level }}-level {{ language }} developer "
                                "in {{ repo_url }}. Explain why."
                            ),
                        )
                        Button(
                            "📋 Show All Issues",
                            variant="outline",
                            css_class="flex-1",
                            on_click=SendMessage(
                                "Please list all the ranked issues from research_issues again."
                            ),
                        )

                # Stage 4: Plan
                with If("{{ stage == 4 }}"):
                    Markdown("**Generate a step-by-step implementation plan for the selected issue.**")
                    Button(
                        "📋 Generate Plan",
                        css_class="w-full",
                        on_click=SendMessage(
                            "Please use the implementation_plan prompt for issue "
                            "{{ selected_issue.number if selected_issue else '' }} "
                            "titled '{{ selected_issue.title if selected_issue else '' }}' "
                            "in {{ repo_url }}"
                        ),
                    )

                # Stage 5: Workspace
                with If("{{ stage == 5 }}"):
                    Markdown("**Scaffold your local starter files.**")
                    Button(
                        "📁 Create Workspace",
                        css_class="w-full",
                        on_click=SendMessage(
                            "Please call create_workspace for issue "
                            "{{ selected_issue.number if selected_issue else '' }} "
                            "titled '{{ selected_issue.title if selected_issue else '' }}' "
                            "in {{ repo_url }} for a {{ skill_level }} developer."
                        ),
                    )

                # Stage 6: Implement
                with If("{{ stage == 6 }}"):
                    Markdown("**Start coding! Ask the agent to explain anything unclear.**")
                    with Column(gap=2):
                        Button(
                            "🤔 Explain Relevant Code",
                            css_class="w-full",
                            on_click=SendMessage(
                                "Explain the parts of {{ repo_url }} relevant to issue "
                                "{{ selected_issue.number if selected_issue else '' }}. "
                                "What files should I edit and how?"
                            ),
                        )
                        Button(
                            "🐛 Help Debug",
                            variant="secondary",
                            css_class="w-full",
                            on_click=SendMessage(
                                "I'm stuck implementing the fix for issue "
                                "{{ selected_issue.number if selected_issue else '' }}. "
                                "Can you help me debug?"
                            ),
                        )

                # Stage 7: Test
                with If("{{ stage == 7 }}"):
                    Markdown("**Verify your changes work with tests.**")
                    with Column(gap=2):
                        Button(
                            "✅ Review My Tests",
                            css_class="w-full",
                            on_click=SendMessage(
                                "Please review my test implementation for issue "
                                "{{ selected_issue.number if selected_issue else '' }}. "
                                "Am I testing the right things?"
                            ),
                        )
                        Button(
                            "🔍 Check Edge Cases",
                            variant="secondary",
                            css_class="w-full",
                            on_click=SendMessage(
                                "What edge cases should I test for this issue? "
                                "Are there any I might be missing?"
                            ),
                        )

                # Stage 8: PR Review
                with If("{{ stage == 8 }}"):
                    Markdown("**Get simulated maintainer feedback on your PR.**")
                    Button(
                        "📤 Simulate PR Review",
                        css_class="w-full",
                        on_click=SendMessage(
                            "Please use the pr_review prompt. I'm submitting a PR for issue "
                            "{{ selected_issue.number if selected_issue else '' }} "
                            "in {{ repo_url }}. Review my PR description."
                        ),
                    )

                # Stage 9: Done
                with If("{{ stage == 9 }}"):
                    Markdown("**🎉 Congratulations! You made your contribution!**")
                    Button(
                        "🌟 Start Another Contribution",
                        variant="success",
                        css_class="w-full",
                        on_click=SendMessage(
                            "I'd like to make another open-source contribution! "
                            "What should I work on next?"
                        ),
                    )

                Separator()

                # Always-visible navigation buttons
                with Row(gap=2, css_class="justify-between"):
                    with If("{{ stage > 0 }}"):
                        Button(
                            "← Back",
                            variant="ghost",
                            css_class="text-xs",
                            on_click=CallTool(
                                "set_stage",
                                arguments={"stage": "{{ stage - 1 }}"},
                                on_success=SetState("stage", RESULT),
                                on_error=ShowToast("{{ $error }}", variant="error"),
                            ),
                        )
                    with If("{{ stage < 9 }}"):
                        Button(
                            "Next Stage →",
                            variant="outline",
                            css_class="text-xs ml-auto",
                            on_click=CallTool(
                                "set_stage",
                                arguments={"stage": "{{ stage + 1 }}"},
                                on_success=SetState("stage", RESULT),
                                on_error=ShowToast("{{ $error }}", variant="error"),
                            ),
                        )


def _build_issues_panel() -> None:
    """Issues shortlist — shown once research_issues has been called (stage >= 1)."""
    with If("{{ stage >= 1 && issues.length > 0 }}"):
        with Card():
            with CardHeader(css_class="pb-2"):
                with Row(align="center", css_class="justify-between"):
                    CardTitle("🔍 Ranked Issues")
                    Badge("{{ issues.length }} found", variant="secondary", css_class="text-xs")
            with CardContent(css_class="pt-0"):
                with Column(gap=2):
                    with ForEach("issues"):
                        with Card(css_class="cursor-pointer hover:bg-muted/40 transition-colors"):
                            with CardContent(css_class="py-2 px-3"):
                                with Row(align="center", css_class="justify-between", gap=2):
                                    with Column(gap=0, css_class="min-w-0"):
                                        Text(
                                            "{{ title }}",
                                            css_class="text-xs font-medium truncate",
                                        )
                                        with Row(align="center", gap=1):
                                            Muted("#{{ number }}", css_class="text-xs")
                                            with If("{{ difficulty == 'easy' }}"):
                                                Badge("Easy", variant="success", css_class="text-xs py-0")
                                            with Else():
                                                with If("{{ difficulty == 'medium' }}"):
                                                    Badge("Medium", variant="warning", css_class="text-xs py-0")
                                                with Else():
                                                    Badge("Hard", variant="destructive", css_class="text-xs py-0")
                                    Button(
                                        "Pick",
                                        variant="outline",
                                        css_class="text-xs h-6 shrink-0",
                                        on_click=[
                                            SetState("selected_issue", "{{ $item }}"),
                                            SetState("stage", 3),
                                            SetState("next_step", "Review the selected issue and generate a plan"),
                                            CallTool(
                                                "get_issue_detail",
                                                arguments={
                                                    "issue_number": "{{ number }}",
                                                    "repo_url": repo_url_rx,
                                                },
                                                on_success=SetState("issue_detail", RESULT),
                                            ),
                                            ShowToast("Issue #{{ number }} selected!", variant="success"),
                                        ],
                                    )


def _build_issue_detail_slot() -> None:
    """Detail panel for the selected issue — rendered via Slot."""
    with If("{{ selected_issue || issue_detail }}"):
        with Card():
            with CardHeader(css_class="pb-2"):
                with Row(align="center", css_class="justify-between"):
                    CardTitle("📄 Selected Issue")
                    with If("{{ selected_issue }}"):
                        Badge("#{{ selected_issue.number }}", variant="secondary")
            with CardContent(css_class="pt-0"):
                with If("{{ issue_detail }}"):
                    Slot("issue_detail")
                with Else():
                    with If("{{ selected_issue }}"):
                        with Column(gap=2):
                            Text("{{ selected_issue.title }}", css_class="font-medium text-sm")
                            with Row(gap=1, align="center"):
                                with If("{{ selected_issue.difficulty == 'easy' }}"):
                                    Badge("🟢 Easy", variant="success", css_class="text-xs")
                                with Else():
                                    Badge("{{ selected_issue.difficulty }}", variant="secondary", css_class="text-xs")


def _build_workspace_files() -> None:
    """Workspace file tree — shown only after create_workspace runs."""
    with If("{{ stage >= 5 && files_created.length > 0 }}"):
        with Card():
            with CardHeader(css_class="pb-2"):
                CardTitle("📁 Workspace Files")
            with CardContent(css_class="pt-0"):
                with Column(gap=1, css_class="font-mono text-xs"):
                    Muted("workspace/")
                    with ForEach("files_created"):
                        with Row(align="center", gap=1, css_class="pl-3"):
                            Text("├──", css_class="text-muted-foreground")
                            Text("{{ $item }}")


def _build_pr_readiness() -> None:
    """PR readiness ring — shown only in late stages (7+)."""
    with If("{{ stage >= 7 }}"):
        with Card():
            with CardHeader(css_class="pb-2"):
                CardTitle("📊 PR Readiness")
            with CardContent(css_class="pt-0"):
                with Row(align="center", gap=4):
                    Ring(
                        value=pr_readiness_rx,
                        label=f"{pr_readiness_rx}%",
                        variant=(pr_readiness_rx >= 80).then(
                            "success",
                            (pr_readiness_rx >= 50).then("info", "destructive"),
                        ),
                        size="default",
                        thickness=8,
                    )
                    with Column(gap=1):
                        with If("{{ pr_readiness >= 80 }}"):
                            Badge("🚀 Ready to submit", variant="success")
                        with Else():
                            with If("{{ pr_readiness >= 50 }}"):
                                Badge("⚡ Getting closer", variant="info")
                            with Else():
                                Badge("🔨 Keep building", variant="outline")
                        Muted("Complete stages to increase score")


# ── Default state ────────────────────────────────────────────────────────────

def _default_state(repo_url: str, skill_level: str, language: str, stage: int) -> dict:
    try:
        level = SkillLevel(skill_level.lower())
    except ValueError:
        level = SkillLevel.BEGINNER

    # Pre-compute PR readiness from stage
    pr_readiness = min(stage * 11, 100)

    # Next step hint per stage
    next_hints = [
        "Share a GitHub repo URL to begin",
        "Run research_issues to find issues",
        "Run analyze_repo to understand the codebase",
        "Pick one issue to work on",
        "Generate an implementation plan",
        "Create local workspace files",
        "Start coding the fix",
        "Run and verify your tests",
        "Draft and review your PR",
        "Submit your contribution! 🎉",
    ]
    next_step = next_hints[min(stage, len(next_hints) - 1)]

    state = {
        "stage": stage,
        "repo_url": repo_url,
        "skill_level": skill_level,
        "language": language,
        "issues": [],
        "selected_issue": None,
        "issue_detail": None,
        "files_created": [],
        "pr_readiness": pr_readiness,
        "next_step": next_step,
    }

    # Pre-fill repo context if available
    if repo_url:
        try:
            from oss_mentor.tools.github_tools import _parse_repo_url
            owner, repo = _parse_repo_url(repo_url)
            ctx = get_cached_repo_context(owner, repo)
            if ctx and stage < 2:
                state["stage"] = 2
                state["pr_readiness"] = 22
                state["next_step"] = next_hints[2]
        except Exception:
            pass

    return state


# ── Tool registrations ────────────────────────────────────────────────────────

def register_dashboard_tools(mcp: FastMCP) -> None:
    """Register Prefab UI tools onto the FastMCP instance."""

    @mcp.tool(app=True)
    def show_dashboard(
        repo_url: str = "",
        skill_level: str = "beginner",
        language: str = "python",
        stage: int = 0,
    ) -> PrefabApp:
        """Open the OSS Mentor interactive contribution dashboard.

        A live tracking UI aligned to the mentor_intro workflow — shows the
        current contribution stage, contextual action buttons, ranked issues,
        workspace files, and PR readiness. Call this after significant progress
        milestones or when the user asks to see the dashboard.

        Args:
            repo_url: GitHub repository URL being contributed to
            skill_level: User's skill level (beginner/intermediate/advanced)
            language: User's preferred language/framework
            stage: Current workflow stage 0-9 (0=onboarding, 9=complete)
        """
        state = _default_state(repo_url, skill_level, language, stage)

        with PrefabApp(
            title="OSS Mentor — Contribution Tracker",
            state=state,
            css_class="p-4",
        ) as app:
            with Column(gap=3):
                # Header
                with Row(align="center", css_class="justify-between"):
                    with Row(align="center", gap=2):
                        Heading("🧑‍💻 OSS Mentor")
                        Muted("Contribution Tracker")
                    with Row(align="center", gap=1):
                        Badge(skill_level_rx, variant="secondary", css_class="text-xs")
                        Badge(language_rx, variant="outline", css_class="text-xs")

                # Stage pipeline (full width)
                _build_stage_pipeline()

                # Two-column layout for main content
                with Grid(columns={"default": 1, "md": 2}, gap=3):
                    # Left: context + stage actions
                    with Column(gap=3):
                        _build_session_context()
                        _build_stage_actions()

                    # Right: issues + issue detail + workspace + PR ring
                    with Column(gap=3):
                        _build_issues_panel()
                        _build_issue_detail_slot()
                        _build_workspace_files()
                        _build_pr_readiness()

        return app

    @mcp.tool(app=AppConfig(visibility=["app"]))
    def set_stage(stage: int) -> int:
        """Set the current workflow stage (called from dashboard navigation buttons).

        Args:
            stage: Stage number 0-9

        Returns:
            The clamped stage number (0-9), used by SetState via RESULT.
        """
        return max(0, min(stage, len(STAGES) - 1))

    @mcp.tool(app=AppConfig(visibility=["app"]))
    def get_issue_detail(issue_number: int, repo_url: str = "") -> PrefabApp:
        """Return issue detail UI for injection into the Slot component.

        Called from issue 'Pick' buttons via CallTool — not visible to the model.

        Args:
            issue_number: GitHub issue number
            repo_url: Repository URL for building the GitHub link
        """
        repo_slug = repo_url.replace("https://github.com/", "").strip("/") if repo_url else "owner/repo"
        issue_url = f"https://github.com/{repo_slug}/issues/{issue_number}"

        with Column(gap=2) as view:
            with Row(align="center", gap=2):
                Badge(f"#{issue_number}", variant="secondary", css_class="text-xs")
                Muted(repo_slug, css_class="text-xs font-mono truncate")
            with Row(gap=2, css_class="flex-wrap"):
                Button(
                    "📋 Generate Plan",
                    css_class="text-xs",
                    on_click=SendMessage(
                        f"Please use the implementation_plan prompt for issue #{issue_number} in {repo_url}"
                    ),
                )
                Button(
                    "📁 Create Workspace",
                    variant="secondary",
                    css_class="text-xs",
                    on_click=SendMessage(
                        f"Please call create_workspace for issue #{issue_number} in {repo_url}"
                    ),
                )
                Button(
                    "🔗 Open on GitHub",
                    variant="ghost",
                    css_class="text-xs",
                    on_click=SendMessage(
                        f"Please explain what needs to be done for: {issue_url}"
                    ),
                )

        return PrefabApp(view=view, state={"issue_url": issue_url})
