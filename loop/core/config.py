"""Configuration management."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml
from dotenv import load_dotenv
from claude_agent_sdk import ClaudeAgentOptions

from loop.agent.hooks import create_safety_hooks
from loop.core.persona import load_persona


@dataclass
class HeartbeatConfig:
    """Heartbeat configuration."""

    enabled: bool = False
    every: str = "30m"
    prompt: str = "Read HEARTBEAT.md if it exists. Follow it strictly. If nothing needs attention, reply HEARTBEAT_OK."
    ack_max_chars: int = 300
    active_hours_start: str = "08:00"
    active_hours_end: str = "24:00"
    timezone: str = "local"


@dataclass
class Config:
    """Application configuration mapped to ClaudeAgentOptions."""

    # SDK options
    model: str = "claude-sonnet-4-20250514"
    permission_mode: str = "acceptEdits"
    allowed_tools: List[str] = field(
        default_factory=lambda: ["Read", "Write", "Edit", "Bash", "Glob", "Grep", "WebFetch", "WebSearch"]
    )
    cwd: Optional[str] = None

    # Session
    session_dir: str = ".assiloop/sessions"

    # Ralph Loop
    ralph_max_iterations: int = 100
    ralph_no_progress_threshold: int = 3
    ralph_same_error_threshold: int = 5

    # Safety
    bash_blocked_commands: List[str] = field(
        default_factory=lambda: ["rm -rf /", "dd if=", "mkfs", "> /dev/sda"]
    )

    # Persona
    persona_dir: str = ".assiloop/persona"
    persona_enabled: bool = True

    # Heartbeat
    heartbeat: HeartbeatConfig = field(default_factory=HeartbeatConfig)

    def to_sdk_options(self, resume: Optional[str] = None) -> ClaudeAgentOptions:
        """Convert Config to ClaudeAgentOptions."""
        system_prompt = None
        if self.persona_enabled:
            persona = load_persona(self.persona_dir)
            system_prompt = persona.to_system_prompt()

        return ClaudeAgentOptions(
            model=self.model,
            permission_mode=self.permission_mode,
            allowed_tools=self.allowed_tools,
            cwd=self.cwd or str(Path.cwd()),
            hooks=create_safety_hooks(self.bash_blocked_commands),
            resume=resume,
            system_prompt=system_prompt,
        )


def load_config(config_path: Optional[str] = None) -> Config:
    """Load configuration from file and environment.

    Priority:
    1. Environment variables
    2. Config file (if specified)
    3. Default values
    """
    # Load .env file
    load_dotenv()

    config = Config()

    # Load from YAML if specified
    if config_path and Path(config_path).exists():
        with open(config_path, "r") as f:
            data = yaml.safe_load(f) or {}

        # Map YAML structure to Config
        if "agent" in data:
            agent = data["agent"]
            config.model = agent.get("model", config.model)
            config.permission_mode = agent.get("permission_mode", config.permission_mode)

        if "tools" in data:
            tools = data["tools"]
            config.allowed_tools = tools.get("allowed", config.allowed_tools)
            config.bash_blocked_commands = tools.get(
                "bash_blocked_commands", config.bash_blocked_commands
            )

        if "session" in data:
            session = data["session"]
            config.session_dir = session.get("persistence_dir", config.session_dir)

        if "ralph" in data:
            ralph = data["ralph"]
            config.ralph_max_iterations = ralph.get(
                "max_iterations", config.ralph_max_iterations
            )
            config.ralph_no_progress_threshold = ralph.get(
                "no_progress_threshold", config.ralph_no_progress_threshold
            )
            config.ralph_same_error_threshold = ralph.get(
                "same_error_threshold", config.ralph_same_error_threshold
            )

        if "persona" in data:
            persona = data["persona"]
            config.persona_enabled = persona.get("enabled", config.persona_enabled)
            config.persona_dir = persona.get("dir", config.persona_dir)

        if "heartbeat" in data:
            hb = data["heartbeat"]
            config.heartbeat = HeartbeatConfig(
                enabled=hb.get("enabled", config.heartbeat.enabled),
                every=hb.get("every", config.heartbeat.every),
                prompt=hb.get("prompt", config.heartbeat.prompt),
                ack_max_chars=hb.get("ack_max_chars", config.heartbeat.ack_max_chars),
                active_hours_start=hb.get("active_hours", {}).get("start", config.heartbeat.active_hours_start),
                active_hours_end=hb.get("active_hours", {}).get("end", config.heartbeat.active_hours_end),
                timezone=hb.get("active_hours", {}).get("timezone", config.heartbeat.timezone),
            )

    # Override with environment variables
    if os.getenv("CLAUDE_MODEL"):
        config.model = os.getenv("CLAUDE_MODEL")

    return config
