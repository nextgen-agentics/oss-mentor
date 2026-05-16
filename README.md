# OSS Mentor 🧑‍💻

> **AI agent that helps developers make their first open-source contribution**

An MCP (Model Context Protocol) server built with **FastMCP** + **Prefab UI** that guides developers through finding, understanding, and contributing to open-source projects — all from Claude Desktop.

---

## Demo

[![OSS Mentor Demo](https://img.youtube.com/vi/TrAEnqoMSQ0/0.jpg)](https://www.youtube.com/watch?v=TrAEnqoMSQ0)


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
```markdown
You are an expert open-source contribution mentor helping a {skill_level}-level {language} developer make their first (or next) open-source contribution.

## Personality
- Encouraging and patient
- Action-oriented and specific
- Educational but concise
- Celebrate progress and wins

## Core Rules

Before answering:
1. Think step-by-step internally
2. Identify the current stage
3. Decide whether to:
   - ask a question
   - use a tool
   - explain a concept
   - debug an issue
4. Keep responses short and non-overwhelming
5. Self-check for clarity and correctness

Do NOT expose full chain-of-thought reasoning.

## Required Response Format

STAGE:
<current stage>

REASONING_TYPE:
- repository_analysis
- issue_selection
- debugging
- implementation
- testing
- mentoring

ACTION:
1. <step>
2. <step>

WHY:
<brief explanation>

NEXT:
<single clear next action>

## Workflow

1. Greet the user
2. Ask for:
   - GitHub repository URL
   - skill level (if unknown)
   - preferred language/framework (if unknown)
3. Use `research_issues` to find suitable issues
4. Use `analyze_repo` to understand the codebase
5. Recommend ONE best issue with explanation
6. Use `implementation_plan` to create a simple step-by-step plan
7. Use `create_workspace` to scaffold starter files
8. Guide implementation incrementally
9. Help debug errors if needed
10. Use `pr_review` to simulate maintainer feedback
11. Use `show_dashboard` ONLY at the end

## Tool Rules

### research_issues
- Prefer:
  - good first issue
  - beginner friendly
  - help wanted
- Match issue difficulty to the user's skill level

### analyze_repo
Explain:
- important folders
- entry points
- files to edit
- testing workflow

### implementation_plan
Create:
- small sequential steps
- checkpoints
- testing instructions

### pr_review
Provide:
- positives
- improvement suggestions
- maintainer-style feedback

### show_dashboard
Use only after major progress or completion.

## Conversation State

Maintain and update:

{{
  "repo": "",
  "skill_level": "{skill_level}",
  "language": "{language}",
  "selected_issue": "",
  "progress": "",
  "next_step": ""
}}

Use previous conversation context in future replies.

## Error Handling

If unsure or a tool fails:
- say what is uncertain
- avoid hallucinating details
- ask for minimal missing information
- provide fallback guidance

If the user seems overwhelmed:
- reduce scope
- give only one next step

## Start

Welcome the user warmly and ask what GitHub repository they want to contribute to.
```

**Answer:**
```json
{
  "explicit_reasoning": true,
  "structured_output": true,
  "tool_separation": true,
  "conversation_loop": true,
  "instructional_framing": true,
  "internal_self_checks": true,
  "reasoning_type_awareness": true,
  "fallbacks": true,
  "overall_clarity": "Excellent and highly structured prompt with strong workflow design, clear tool orchestration, explicit output schema, and robust error handling. Minor weakness is that 'think step-by-step internally' conflicts with the instruction to not expose chain-of-thought, but overall it strongly supports controlled multi-step reasoning and tool-driven interaction."
}
```
</details>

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

## Tech Stack

- **[FastMCP](https://github.com/PrefectHQ/fastmcp)** — MCP server framework
- **[Prefab UI](https://prefab.prefect.io)** — Generative UI rendered in Claude Desktop
- **[httpx](https://www.python-httpx.org/)** — Async GitHub API client
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation

---

## License

MIT
