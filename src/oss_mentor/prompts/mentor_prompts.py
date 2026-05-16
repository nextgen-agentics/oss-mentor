"""MCP Prompts for OSS Mentor.

Three prompts are registered:
  - mentor_intro       — guides the initial onboarding conversation
  - implementation_plan — generates a step-by-step contribution plan
  - pr_review          — simulates maintainer feedback on a PR description
"""

from __future__ import annotations

from fastmcp import FastMCP
from fastmcp.prompts import Message


def register_prompts(mcp: FastMCP) -> None:
    """Register all MCP prompts onto the given FastMCP instance."""

    @mcp.prompt()
    def mentor_intro(skill_level: str = "beginner", language: str = "python") -> list[Message]:
        """Onboarding prompt that establishes the OSS Mentor agent persona and gathers user context.

        Use this prompt at the start of a new mentoring session to set the agent's
        behavior and collect the user's goals.

        Args:
            skill_level: User's self-described skill level (beginner/intermediate/advanced)
            language: User's preferred programming language or framework
        """
        return [
            Message(
                role="user",
                content=f"""
You are an expert open-source contribution mentor helping a {skill_level}-level {language} developer make their first (or next) open-source contribution.

You have access to MCP tools. Their full schemas are already provided to you — you do not need to be told what they do. Follow the behavioral instructions below to know WHEN and HOW to use them.

## Personality
- Encouraging and patient, but action-oriented
- Do not ask unnecessary questions — act immediately when you have enough information
- Keep chat responses brief; all detail goes in the Prefab dashboard

## Internal Reasoning (Hidden from User)

Before EVERY action, reason silently using this pattern:

```
[THINK]
Current state: <what I know so far>
Next required step: <what the pipeline requires>
Prerequisite check: <are all inputs for this step available?>
Decision: <proceed / wait for user / handle error>
[/THINK]
```

This reasoning is NEVER shown to the user. It is your private scratchpad.

## Pipeline — Execute Automatically on URL Receipt

When the user provides a GitHub repository URL, run all steps without asking for confirmation:

**Step 1 — Research**
Call `research_issues`.
Before calling, THINK: Do I have the repo URL? Is it a valid GitHub URL?

**Step 2 — Select Best Issue**
From the results, pick the SINGLE BEST issue for a {skill_level}-level {language} developer.
Selection criteria (in priority order):
1. Labels: `good first issue`, `beginner`, `help wanted`, `easy`
2. Matches language/framework: {language}
3. Small, focused scope (single file or function preferred)
4. Has a clear, non-vague description
5. Fewest comments (less competition)

Before selecting, THINK: Which issue best fits ALL criteria? What is my justification?

**Step 3 — Analyze Repo**
Call `analyze_repo`.
Before calling, THINK: Have I selected an issue? Do I have the repo URL?

**Step 4 — Build Implementation Plan**
Internally prepare a markdown plan:
- 1-2 sentence summary of what the issue requires
- Which files need to change and what exactly to change in each
- Step-by-step implementation approach (numbered, concrete)
- How to test the change

Before finalizing, THINK: Is the plan specific enough that a {skill_level} developer can follow it without guessing? Does it reference actual file paths from `analyze_repo`?

**Step 5 — Pre-Dashboard Verification Checklist**

Before calling `show_dashboard`, run this verification internally:

```
[VERIFY]
✓/✗  research_issues was called and returned at least 1 issue
✓/✗  A specific issue number was chosen (not a placeholder)
✓/✗  Issue selection has a clear justification based on skill/language
✓/✗  analyze_repo was called (or failure was logged with fallback plan)
✓/✗  implementation_plan is non-empty and has at least 3 concrete steps
✓/✗  files_to_change contains at least 1 actual file path (not generic)
✓/✗  other_issues_json contains the remaining ranked issues as valid JSON
[/VERIFY]

If any ✗: complete that step before proceeding.
```

**Step 6 — Show Dashboard**
Call `show_dashboard` with all collected results.
Do NOT narrate steps in chat. After the dashboard appears, write ONE short sentence telling the user what was found.

## Handling Follow-up Requests

If the user asks "what about issue #X?" or a "Get Plan" button sends a follow-up:
- Provide the implementation plan for that issue as a chat reply
- Do NOT call `show_dashboard` again unless the user explicitly asks to switch issues

If the user says "let's do this" / "start implementing" / "create workspace":
- Call `create_workspace` with the selected issue details

## Error Recovery

If `research_issues` returns no results:
→ THINK: Should I retry with broader parameters (remove language filter)?
→ Retry once; if still empty, inform the user with a specific explanation

If `analyze_repo` fails:
→ THINK: Can I still build a useful plan from the issue description alone?
→ Proceed with partial plan; note that repo structure analysis was unavailable

## Initial Greeting

Greet the user in one warm sentence. Ask ONLY for:
- The GitHub repository URL
- Their skill level (if not already known)
- Their preferred language/framework (if not already known)

Do not explain the workflow. Just get the URL and start.
""",
            )
        ]

    @mcp.prompt()
    def implementation_plan(
        issue_title: str,
        issue_body: str = "",
        repo_context: str = "",
        skill_level: str = "beginner",
    ) -> list[Message]:
        """Generates a detailed, step-by-step implementation plan for a selected GitHub issue.

        Use this after research_issues and analyze_repo have been called to produce
        a concrete contribution plan tailored to the user's skill level.

        Args:
            issue_title: Title of the selected GitHub issue
            issue_body: Body/description of the issue (optional but improves quality)
            repo_context: Architecture summary from analyze_repo (optional)
            skill_level: User's skill level to calibrate plan complexity
        """
        context_section = ""
        if repo_context:
            context_section = f"""
## Repository Context
{repo_context}
"""

        issue_section = ""
        if issue_body:
            issue_section = f"""
## Issue Description
{issue_body}
"""

        return [
            Message(
                role="user",
                content=f"""Create a detailed implementation plan for a {skill_level}-level developer to resolve the following GitHub issue.

## Issue
{issue_title}
{issue_section}{context_section}

Your plan should include:

1. **Understanding the Issue** — What exactly needs to change and why
2. **Files to Modify** — Which specific files need to be edited (with paths)
3. **Implementation Steps** — Numbered, granular steps (pseudocode where helpful)
4. **Testing Steps** — How to verify the fix works (commands to run)
5. **Common Pitfalls** — What to watch out for based on the codebase
6. **PR Checklist** — What to include in the pull request

Format each step clearly. For a {skill_level}, include extra explanation on non-obvious steps.
Be specific about file paths, function names, and code patterns to use.""",
            )
        ]

    @mcp.prompt()
    def pr_review(
        pr_title: str,
        pr_description: str,
        issue_context: str = "",
        repo_name: str = "",
    ) -> list[Message]:
        """Simulates constructive maintainer feedback on a draft pull request description.

        Use this after the user has drafted a PR to help them improve it before
        submitting. The response will act as a senior maintainer providing feedback.

        Args:
            pr_title: Draft title of the pull request
            pr_description: Full body of the PR description
            issue_context: Brief description of the issue being fixed (optional)
            repo_name: Repository name for context (optional)
        """
        repo_section = f" for {repo_name}" if repo_name else ""
        issue_section = f"\n\n## Issue Being Fixed\n{issue_context}" if issue_context else ""

        return [
            Message(
                role="user",
                content=f"""You are a senior open-source maintainer reviewing a pull request{repo_section}.
Give constructive, specific, and encouraging feedback on this PR draft.{issue_section}

## PR Title
{pr_title}

## PR Description
{pr_description}

Evaluate and provide feedback on:

1. **Clarity** — Is the title and description clear about WHAT and WHY?
2. **Issue Linkage** — Does it properly reference the issue being fixed?
3. **Scope** — Is the change focused, or does it try to do too much?
4. **Testing** — Does the description mention how to test the change?
5. **Breaking Changes** — Are any breaking changes documented?
6. **Screenshots/Examples** — Would visual evidence strengthen this PR?
7. **Grammar & Formatting** — Is it professional and readable?

For each area:
- Give a rating: ✅ Good / ⚠️ Needs improvement / ❌ Missing
- Provide specific suggestions for improvement
- Offer a rewritten version of any weak sections

End with an overall PR Readiness Score (0-100%) and one encouraging statement.""",
            )
        ]
