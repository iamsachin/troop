"""PyInstaller build script for Troop backend sidecar.

Builds the FastAPI backend into a standalone directory (--onedir) with all
required hidden imports for uvicorn. Output is placed in src-tauri/binaries/
with the correct target triple suffix for Tauri sidecar resolution.

WARNING: Uses --onedir, NOT --onefile. --onefile creates a dual-process
bootloader that Tauri cannot kill cleanly (orphan process issue).
"""

import os
import shutil
import subprocess
import sys


def get_target_triple() -> str:
    """Get the Rust-style target triple for the current platform."""
    result = subprocess.run(
        ["rustc", "--print", "host-tuple"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def build():
    triple = get_target_triple()
    print(f"Building for target: {triple}")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    dist_path = os.path.join(script_dir, "..", "src-tauri", "binaries")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--name",
        "backend",
        "--distpath",
        dist_path,
        # All uvicorn hidden imports (Pitfall 2 from research)
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols",
        "--hidden-import", "uvicorn.protocols.http",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websockets",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "uvicorn.lifespan",
        "--hidden-import", "uvicorn.lifespan.on",
        # Additional hidden imports for full stack
        "--hidden-import", "httpx",
        "--hidden-import", "aiosqlite",
        os.path.join(script_dir, "main.py"),
    ]

    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=script_dir)

    # Rename output directory to include target triple for Tauri sidecar naming
    src = os.path.join(dist_path, "backend")
    dst = os.path.join(dist_path, f"backend-{triple}")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    if os.path.exists(src):
        shutil.move(src, dst)
        print(f"Renamed output: {dst}")
    else:
        print(f"WARNING: Expected output not found at {src}")


if __name__ == "__main__":
    build()
