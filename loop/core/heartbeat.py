"""Heartbeat runner for periodic agent execution."""

import asyncio
import re
from dataclasses import dataclass, field
from datetime import datetime, time
from enum import Enum
from typing import Any, Callable, Optional

from loop.core.config import HeartbeatConfig


class HeartbeatState(Enum):
    """Heartbeat runner state."""
    STOPPED = "stopped"
    RUNNING = "running"


@dataclass
class HeartbeatResult:
    """Result of a heartbeat execution."""
    is_ok: bool
    response_text: str
    delivered_text: str
    timestamp: datetime = field(default_factory=datetime.now)
    skipped_reason: Optional[str] = None


class HeartbeatRunner:
    """Manages periodic heartbeat execution."""

    def __init__(
        self,
        config: HeartbeatConfig,
        workspace_dir: str,
        on_start: Optional[Callable[[], None]] = None,
        on_complete: Optional[Callable[[HeartbeatResult], None]] = None,
        on_text: Optional[Callable[[str], None]] = None,
        on_tool_use: Optional[Callable[[str, dict], None]] = None,
    ):
        """Initialize HeartbeatRunner.

        Args:
            config: Heartbeat configuration
            workspace_dir: Working directory for the agent
            on_start: Callback when heartbeat starts
            on_complete: Callback when heartbeat completes
            on_text: Callback for streaming text
            on_tool_use: Callback for tool usage
        """
        self.config = config
        self.workspace_dir = workspace_dir
        self.on_start = on_start
        self.on_complete = on_complete
        self.on_text = on_text
        self.on_tool_use = on_tool_use

        self._state = HeartbeatState.STOPPED
        self._task: Optional[asyncio.Task] = None
        self._client: Optional[Any] = None
        self._last_run: Optional[datetime] = None
        self._last_result: Optional[HeartbeatResult] = None
        self._run_count = 0

    def _parse_interval(self, interval_str: str) -> int:
        """Parse interval string to seconds.

        Supports formats: "30m", "1h", "90s", "1h30m"
        """
        total_seconds = 0

        # Match hours
        hours_match = re.search(r'(\d+)h', interval_str)
        if hours_match:
            total_seconds += int(hours_match.group(1)) * 3600

        # Match minutes
        minutes_match = re.search(r'(\d+)m', interval_str)
        if minutes_match:
            total_seconds += int(minutes_match.group(1)) * 60

        # Match seconds
        seconds_match = re.search(r'(\d+)s', interval_str)
        if seconds_match:
            total_seconds += int(seconds_match.group(1))

        # Default to minutes if just a number
        if total_seconds == 0:
            try:
                total_seconds = int(interval_str) * 60
            except ValueError:
                total_seconds = 1800  # Default 30 minutes

        return max(total_seconds, 60)  # Minimum 1 minute

    def _parse_time(self, time_str: str) -> time:
        """Parse time string (HH:MM) to time object."""
        parts = time_str.split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0

        # Handle 24:00 as end of day
        if hour == 24:
            hour = 23
            minute = 59

        return time(hour=hour, minute=minute)

    def is_within_active_hours(self) -> bool:
        """Check if current time is within active hours."""
        now = datetime.now()
        current_time = now.time()

        start_time = self._parse_time(self.config.active_hours_start)
        end_time = self._parse_time(self.config.active_hours_end)

        # Handle overnight range (e.g., 22:00 - 06:00)
        if start_time <= end_time:
            return start_time <= current_time <= end_time
        else:
            return current_time >= start_time or current_time <= end_time

    def _filter_heartbeat_ok_response(self, response: str) -> tuple[bool, str]:
        """Filter HEARTBEAT_OK response.

        Returns:
            Tuple of (is_ok, delivered_text)
            - is_ok: True if response contains HEARTBEAT_OK and extra text is within limit
            - delivered_text: Text to display (empty if OK and within limit)
        """
        if "HEARTBEAT_OK" not in response:
            return False, response

        # Find text after HEARTBEAT_OK
        idx = response.find("HEARTBEAT_OK")
        after_ok = response[idx + len("HEARTBEAT_OK"):].strip()

        # Check if extra text is within limit
        if len(after_ok) <= self.config.ack_max_chars:
            return True, ""

        # Too much text, show the full response
        return True, response

    async def _run_heartbeat(self, client: Any) -> HeartbeatResult:
        """Execute a single heartbeat.

        Args:
            client: LoopClient instance

        Returns:
            HeartbeatResult with execution details
        """
        # Check active hours
        if not self.is_within_active_hours():
            return HeartbeatResult(
                is_ok=True,
                response_text="",
                delivered_text="",
                skipped_reason="Outside active hours"
            )

        if self.on_start:
            self.on_start()

        response_text = ""

        try:
            async for event_type, data in client.query(self.config.prompt):
                if event_type == "text":
                    if self.on_text:
                        self.on_text(data)
                    response_text += data
                elif event_type == "tool_use":
                    if self.on_tool_use:
                        self.on_tool_use(data["name"], data["input"])
        except Exception as e:
            return HeartbeatResult(
                is_ok=False,
                response_text=str(e),
                delivered_text=f"Error: {e}",
            )

        is_ok, delivered_text = self._filter_heartbeat_ok_response(response_text)

        result = HeartbeatResult(
            is_ok=is_ok,
            response_text=response_text,
            delivered_text=delivered_text,
        )

        self._last_run = datetime.now()
        self._last_result = result
        self._run_count += 1

        if self.on_complete:
            self.on_complete(result)

        return result

    async def _background_loop(self, client: Any):
        """Background loop for periodic execution."""
        interval = self._parse_interval(self.config.every)

        while self._state == HeartbeatState.RUNNING:
            try:
                await self._run_heartbeat(client)
            except asyncio.CancelledError:
                break
            except Exception:
                pass  # Continue on errors

            try:
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break

    async def start(self, client: Any):
        """Start background heartbeat task.

        Args:
            client: LoopClient instance
        """
        if not self.config.enabled:
            return

        if self._state == HeartbeatState.RUNNING:
            return

        self._client = client
        self._state = HeartbeatState.RUNNING
        self._task = asyncio.create_task(self._background_loop(client))

    async def stop(self):
        """Stop background heartbeat task."""
        self._state = HeartbeatState.STOPPED

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def trigger_now(self, client: Any) -> HeartbeatResult:
        """Trigger heartbeat immediately.

        Args:
            client: LoopClient instance

        Returns:
            HeartbeatResult with execution details
        """
        return await self._run_heartbeat(client)

    def get_status(self) -> dict:
        """Get current heartbeat status.

        Returns:
            Dictionary with status information
        """
        return {
            "state": self._state.value,
            "enabled": self.config.enabled,
            "interval": self.config.every,
            "active_hours": f"{self.config.active_hours_start} - {self.config.active_hours_end}",
            "within_active_hours": self.is_within_active_hours(),
            "last_run": self._last_run.isoformat() if self._last_run else None,
            "last_result_ok": self._last_result.is_ok if self._last_result else None,
            "run_count": self._run_count,
        }
