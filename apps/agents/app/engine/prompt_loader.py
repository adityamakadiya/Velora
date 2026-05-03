"""Prompt Loader — loads and assembles prompts from versioned .md files.

WHY FILES INSTEAD OF HARDCODED STRINGS?
1. Version control — git tracks every prompt change
2. Non-engineers can edit prompts (no Python needed)
3. A/B testing — swap prompt versions without code changes
4. Audit trail — know exactly which prompt version produced which output
5. Separation of concerns — prompt quality ≠ code quality

HOW IT WORKS:
1. Load the agent's system prompt (identity + rules)
2. Load the task-specific prompt (blog_post, social_post, etc.)
3. Load shared rules (quality + safety)
4. Inject company-specific variables (name, voice, goals, etc.)
5. Assemble into a final prompt ready for the LLM

This is what transforms Claude from a general model into
a specialized expert for EACH company.
"""

import os
from pathlib import Path
from functools import lru_cache

# Base directory for all prompts
PROMPTS_DIR = Path(__file__).parent.parent.parent / "prompts"


@lru_cache(maxsize=50)
def _load_file(filepath: str) -> str:
    """Load a prompt file with caching."""
    path = Path(filepath)
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def load_prompt(agent_type: str, prompt_name: str) -> str:
    """Load a specific prompt file.

    Example: load_prompt("marketing", "blog_post")
    → loads prompts/marketing/blog_post.md
    """
    filepath = PROMPTS_DIR / agent_type / f"{prompt_name}.md"
    return _load_file(str(filepath))


def load_shared_rules() -> str:
    """Load shared quality + safety rules."""
    quality = _load_file(str(PROMPTS_DIR / "shared" / "quality.md"))
    safety = _load_file(str(PROMPTS_DIR / "shared" / "safety.md"))

    parts = []
    if quality:
        parts.append(quality)
    if safety:
        parts.append(safety)
    return "\n\n".join(parts)


def assemble_system_prompt(
    agent_type: str,
    context: dict,
) -> str:
    """Assemble the complete system prompt for an agent.

    Combines:
    1. Agent system identity (prompts/{agent_type}/system.md)
    2. Shared quality + safety rules
    3. Company-specific variables injected

    Returns a ready-to-use system prompt string.
    """
    # Load agent identity
    system = load_prompt(agent_type, "system")

    # Load shared rules
    shared = load_shared_rules()

    # Combine
    full_system = f"{system}\n\n{shared}" if system else shared

    # Inject context variables
    # Use safe substitution — missing keys stay as {key} instead of crashing
    for key, value in context.items():
        placeholder = "{" + key + "}"
        if isinstance(value, (list, dict)):
            import json
            value = json.dumps(value)
        full_system = full_system.replace(placeholder, str(value))

    return full_system


def assemble_task_prompt(
    agent_type: str,
    task_type: str,
    context: dict,
    input_data: dict,
) -> tuple[str, str]:
    """Assemble both system and user prompts for a specific task.

    Returns (system_prompt, user_prompt) tuple.

    The system prompt = agent identity + rules + shared rules
    The user prompt = task-specific template with variables filled in
    """
    # System prompt
    system = assemble_system_prompt(agent_type, context)

    # Task prompt
    task_template = load_prompt(agent_type, task_type)

    if not task_template:
        # Fallback: simple task instruction
        user = f"Task: {task_type}\nInput: {input_data}"
    else:
        # Inject context + input variables
        user = task_template
        all_vars = {**context, **input_data}
        for key, value in all_vars.items():
            placeholder = "{" + key + "}"
            if isinstance(value, (list, dict)):
                import json
                value = json.dumps(value)
            user = user.replace(placeholder, str(value))

    return system, user


def list_available_prompts() -> dict[str, list[str]]:
    """List all available prompt files by agent type."""
    result = {}

    if not PROMPTS_DIR.exists():
        return result

    for agent_dir in PROMPTS_DIR.iterdir():
        if agent_dir.is_dir() and agent_dir.name != "shared":
            prompts = [
                f.stem for f in agent_dir.glob("*.md")
                if f.stem != "system"
            ]
            if prompts:
                result[agent_dir.name] = prompts

    return result


def get_prompt_version(agent_type: str, prompt_name: str) -> str:
    """Extract version from prompt file header.

    Looks for "# ... Prompt — vX.Y" pattern in the first line.
    """
    content = load_prompt(agent_type, prompt_name)
    if not content:
        return "unknown"

    first_line = content.split("\n")[0]
    if "— v" in first_line:
        return first_line.split("— v")[1].strip()
    return "1.0"
