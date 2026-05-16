# OSS Mentor 🧑‍💻

> **AI agent that helps developers make their first open-source contribution**

An MCP (Model Context Protocol) server built with **FastMCP** + **Prefab UI** that guides developers through finding, understanding, and contributing to open-source projects — all from Claude Desktop.

---

## Demo

[![OSS Mentor Demo](https://img.youtube.com/vi/VaB4PNo3DLc/0.jpg)](https://www.youtube.com/watch?v=VaB4PNo3DLc)

---

## Prompt Review

<details>
<summary><b>Prompt Evaluation (Click to expand)</b></summary>

**Question:**
You are a Prompt Evaluation Assistant.

You will receive a prompt written by a student. Your job is to review this prompt and assess how well it supports structured, step-by-step reasoning in an LLM (e.g., for math, logic, planning, or tool use).

Evaluate the prompt on the following criteria:

1. Explicit Reasoning Instructions  
   - Does the prompt tell the model to reason step-by-step?  
   - Does it include instructions like “explain your thinking” or “think before you answer”?

2. Structured Output Format  
   - Does the prompt enforce a predictable output format (e.g., FUNCTION_CALL, JSON, numbered steps)?  
   - Is the output easy to parse or validate?

3. Separation of Reasoning and Tools  
   - Are reasoning steps clearly separated from computation or tool-use steps?  
   - Is it clear when to calculate, when to verify, when to reason?

4. Conversation Loop Support  
   - Could this prompt work in a back-and-forth (multi-turn) setting?  
   - Is there a way to update the context with results from previous steps?

5. Instructional Framing  
   - Are there examples of desired behavior or “formats” to follow?  
   - Does the prompt define exactly how responses should look?

6. Internal Self-Checks  
   - Does the prompt instruct the model to self-verify or sanity-check intermediate steps?

7. Reasoning Type Awareness  
   - Does the prompt encourage the model to tag or identify the type of reasoning used (e.g., arithmetic, logic, lookup)?

8. Error Handling or Fallbacks  
   - Does the prompt specify what to do if an answer is uncertain, a tool fails, or the model is unsure?

9. Overall Clarity and Robustness  
   - Is the prompt easy to follow?  
   - Is it likely to reduce hallucination and drift?

---

Respond with a structured review in this format:

```json
{
  "explicit_reasoning": true,
  "structured_output": true,
  "tool_separation": true,
  "conversation_loop": true,
  "instructional_framing": true,
  "internal_self_checks": false,
  "reasoning_type_awareness": false,
  "fallbacks": false,
  "overall_clarity": "Excellent structure, but could improve with self-checks and error fallbacks."
}
```

student prompt: 
````markdown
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
````

**Answer:**
```json
{
  "explicit_reasoning": true,
  "structured_output": true,
  "tool_separation": true,
  "conversation_loop": true,
  "instructional_framing": true,
  "internal_self_checks": true,
  "reasoning_type_awareness": false,
  "fallbacks": true,
  "overall_clarity": "Excellent structure with strong workflow and tool orchestration, but complexity is high and some constraints (e.g., hidden THINK loop) may introduce ambiguity or compliance brittleness."
}
```
</details>

---

## What it does

1. 🔗 **Takes a GitHub URL** and automatically starts the pipeline
2. 🔍 **Researches open issues** and ranks them by beginner-friendliness
3. 🎯 **Selects the single best issue** matching your skill level and language
4. 🗂️ **Analyzes repo structure** to understand the architecture and tech stack
5. 📝 **Generates a step-by-step implementation plan**, detailing exactly which files to change
6. 📊 **Displays a rich results dashboard** with your plan, files to edit, and alternative issues
7. 🗃️ **Scaffolds a local workspace** (on request) with starter files and test templates

---

## MCP Capabilities

### Tools
| Tool | Description |
|------|-------------|
| `research_issues` | Fetches & ranks beginner-friendly GitHub issues |
| `analyze_repo` | Reads repo structure, package config, and documentation |
| `create_workspace` | Scaffolds local TODO.md + starter files |
| `show_dashboard` | Opens the results dashboard showing the selected issue, plan, and alternatives |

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

The agent will automatically:
1. Research beginner-friendly issues
2. Pick the best one for a Python beginner
3. Analyze the codebase structure
4. Prepare an implementation plan
5. Open the Prefab **Results Dashboard** showing you exactly what to do!

From the dashboard, you can:
- Ask for plans for other ranked issues
- Create a local workspace to start coding
- Have the agent review your PR draft


---

## Tech Stack

- **[FastMCP](https://github.com/PrefectHQ/fastmcp)** — MCP server framework
- **[Prefab UI](https://prefab.prefect.io)** — Generative UI rendered in Claude Desktop
- **[httpx](https://www.python-httpx.org/)** — Async GitHub API client
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation

---

## License

MIT
