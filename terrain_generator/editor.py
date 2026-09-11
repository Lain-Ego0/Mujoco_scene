"""Browser-based ArenaX editor entry point."""

from __future__ import annotations

from pathlib import Path


def launch_editor(output_dir: str | Path = "generated/editor",
                  base_scene: str | Path | None = None,
                  language: str = "zh", host: str = "127.0.0.1",
                  port: int = 8765) -> None:
    """Start the local ArenaX Web UI."""
    from .web import launch_webui

    launch_webui(output_dir, base_scene, language, host, port)
