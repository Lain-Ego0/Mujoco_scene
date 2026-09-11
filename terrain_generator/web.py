"""FastAPI service for the ArenaX browser editor."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .terrain.models import ArenaScene, SUPPORTED_ELEMENT_TYPES
from .terrain.presets import playground_scene
from .terrain.scene import export_scene

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = PROJECT_ROOT / "webui"
ELEMENT_LABELS = {
    "platform": "高台", "trench": "鸿沟", "stairs": "台阶", "hollow_stairs": "镂空台阶",
    "ramp": "斜坡", "stepping_stones": "梅花桩", "triangle": "三角障碍",
    "tire_ring": "轮胎圈", "slalom_poles": "绕杆", "sandpit": "沙坑", "high_wall": "高墙",
}
DEFAULT_PARAMS: dict[str, dict[str, Any]] = {
    "platform": {"length": 2.0, "width": 2.0, "height": 0.8},
    "trench": {"length": 2.4, "width": 2.4, "gap": 0.3, "height": 0.3, "top_width": 0.3, "bottom_width": 1.05},
    "stairs": {"length": 3.0, "width": 2.0, "height": 0.8, "steps": 8},
    "hollow_stairs": {"length": 3.2, "width": 2.4, "height": 0.8, "steps": 8, "thickness": 0.05},
    "ramp": {"length": 3.0, "width": 2.0, "height": 0.8, "thickness": 0.16},
    "stepping_stones": {"rows": 4, "cols": 6, "spacing_x": 0.45, "spacing_y": 0.6, "size": 0.2, "height": 0.3},
    "triangle": {"count": 4, "length": 0.9, "width": 1.0, "height": 0.8, "angle": 30.0, "gap": 0.28, "stagger": 0.8, "pair_yaw": 90.0, "group_spacing": 1.3, "pair_spacing": 1.18},
    "tire_ring": {"count": 3, "spacing": 0.85, "major_radius": 0.27, "minor_radius": 0.10, "upright": False},
    "slalom_poles": {"count": 6, "spacing": 0.8, "radius": 0.07, "height": 1.2, "zigzag": 0.32},
    "sandpit": {"length": 2.4, "width": 2.0, "depth": 0.06, "surface_height": 0.06, "roughness": 0.018, "surface_grid": 13, "potholes": 7, "gravel_count": 18, "gravel_size": 0.035, "border": 0.12},
    "high_wall": {"length": 2.4, "thickness": 0.22, "height": 0.3},
}


def _new_scene(base_scene: str | Path | None = None) -> ArenaScene:
    return ArenaScene.from_dict({
        "name": "edited_arena", "base_scene": str(base_scene) if base_scene else None,
        "terrain": {"kind": "flat", "rows": 192, "cols": 320, "length": 20.0, "width": 12.0, "height": 0.05},
        "elements": [],
    })


def create_app(output_dir: str | Path = "generated/editor",
               base_scene: str | Path | None = None, language: str = "zh") -> FastAPI:
    output_root = Path(output_dir).expanduser().resolve()
    app = FastAPI(title="ArenaX Robotics Web UI")
    app.mount("/static", StaticFiles(directory=WEB_ROOT), name="static")

    @app.get("/", response_class=FileResponse)
    def index() -> Path:
        return WEB_ROOT / "index.html"

    @app.get("/api/bootstrap")
    def bootstrap() -> dict[str, Any]:
        return {"scene": _new_scene(base_scene).to_dict(), "labels": ELEMENT_LABELS,
                "element_types": list(SUPPORTED_ELEMENT_TYPES), "defaults": DEFAULT_PARAMS,
                "language": language}

    @app.get("/api/preset")
    def preset() -> dict[str, Any]:
        scene = playground_scene()
        scene.base_scene = str(base_scene) if base_scene else None
        return scene.to_dict()

    @app.post("/api/export")
    def export(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            scene = ArenaScene.from_dict(payload)
            stamp = datetime.now().strftime("output_%Y%m%d_%H%M%S")
            target = output_root / stamp
            suffix = 1
            while target.exists():
                suffix += 1
                target = output_root / f"{stamp}_{suffix}"
            paths = export_scene(scene, target)
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"scene": scene.to_dict(), "output": str(target),
                "files": {key: str(value) for key, value in paths.items()}}

    return app


def launch_webui(output_dir: str | Path = "generated/editor",
                 base_scene: str | Path | None = None, language: str = "zh",
                 host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn
    print(f"ArenaX Web UI: http://{host}:{port}")
    uvicorn.run(create_app(output_dir, base_scene, language), host=host, port=port)
