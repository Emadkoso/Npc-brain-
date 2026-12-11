"""Environment and runtime Tool Registry for SENTIENCE SDK."""

from __future__ import annotations

import importlib
import platform
import shutil
import sys
from typing import Dict


class ToolRegistry:
    """Detects available runtimes, test tools, and game engine bridges without guessing."""

    @staticmethod
    def inspect_environment() -> Dict[str, object]:
        python_ok = sys.version_info >= (3, 9)
        tools: Dict[str, object] = {
            "python_version": platform.python_version(),
            "python_3_9_plus": python_ok,
            "headless_runtime": True,
            "unity_editor_available": shutil.which("Unity") is not None or shutil.which("unity-editor") is not None,
            "godot_available": shutil.which("godot") is not None or shutil.which("godot4") is not None,
            "dotnet_available": shutil.which("dotnet") is not None,
        }
        for mod in ("pytest", "numpy", "scipy", "matplotlib"):
            try:
                m = importlib.import_module(mod)
                tools[f"dev_{mod}"] = getattr(m, "__version__", "installed")
            except ImportError:
                tools[f"dev_{mod}"] = None
        return tools
