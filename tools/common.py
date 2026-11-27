"""Small, dependency-free helpers for explicit ROM inputs and external outputs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM_BASE = 0x08000000
MAX_ROM_SIZE = 0x02000000


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def integer(value: object, label: str = "integer") -> int:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be an integer, not a boolean")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 0)
        except ValueError:
            pass
    raise ValueError(f"Invalid {label}: {value!r}")


def external_output(path: Path, inputs: tuple[Path, ...] = ()) -> Path:
    """Reserve a fresh output directory without changing existing files."""
    path = path.expanduser().resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("Outputs must be outside the source project")
    for source in inputs:
        source = source.expanduser().resolve()
        if source == path or path in source.parents:
            raise ValueError("Output directory must not contain an input")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.mkdir(exist_ok=False)
    return path


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, ensure_ascii=False)
        stream.write("\n")


def pin(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(data), "sha256": sha256(data)}
