"""Persona management for agent identity.

Manages ghost.md (inner persona) and shell.md (outer persona) files
that define the agent's consistent identity throughout conversations.
"""

from pathlib import Path
from typing import Optional


class Persona:
    """Agent persona composed of ghost (inner) and shell (outer) aspects."""

    def __init__(
        self,
        ghost: Optional[str] = None,
        shell: Optional[str] = None,
    ):
        self.ghost = ghost  # Inner: values, thinking, decision-making
        self.shell = shell  # Outer: response style, tone, interaction

    def to_system_prompt(self) -> Optional[str]:
        """Combine ghost and shell into a system prompt.

        Returns None if both are empty, allowing SDK defaults.
        """
        parts = []

        if self.ghost:
            parts.append(f"<ghost>\n{self.ghost}\n</ghost>")

        if self.shell:
            parts.append(f"<shell>\n{self.shell}\n</shell>")

        if not parts:
            return None

        return "\n\n".join(parts)


def load_persona(persona_dir: str) -> Persona:
    """Load persona from ghost.md and shell.md files.

    Args:
        persona_dir: Directory containing ghost.md and shell.md files

    Returns:
        Persona instance with loaded content (or None for missing files)
    """
    persona_path = Path(persona_dir)

    ghost = _load_file(persona_path / "ghost.md")
    shell = _load_file(persona_path / "shell.md")

    return Persona(ghost=ghost, shell=shell)


def _load_file(path: Path) -> Optional[str]:
    """Load file content if exists, return None otherwise."""
    if path.exists() and path.is_file():
        content = path.read_text(encoding="utf-8").strip()
        return content if content else None
    return None
