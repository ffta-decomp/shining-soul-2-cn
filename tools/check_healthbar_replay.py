#!/usr/bin/env python3
"""Check captured initial-slime gameplay, OAM and rendered health-bar pixels.

This checker reads runtime artifacts; it does not import the patch, generated
tiles, renderer implementation, or build profile. Expected HP changes describe
the fixed cold-input replay, not a simulated health-bar calculation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys

from common import ROOT, pin, sha256, write_json


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def pinned_bytes(record: dict) -> bytes:
    path = Path(record["path"])
    data = path.read_bytes()
    require(sha256(data) == record["sha256"], f"Artifact hash mismatch: {path}")
    return data


def read_report(directory: Path, cold: bool) -> dict:
    record = json.loads((directory / "report.json").read_text())
    require(record.get("returncode") == 0 and record.get("status") == "captured", "Replay did not finish successfully")
    if cold:
        require(record.get("input_state") is None, "Combat acceptance requires a cold route")
    pinned_bytes(record["rom"])
    pinned_bytes(record["route"])
    return record


def ppm(data: bytes) -> tuple[int, int, bytes]:
    """Read binary RGB P6 without swallowing a whitespace-valued first pixel."""
    cursor = 0
    fields = []
    while len(fields) < 4:
        while cursor < len(data) and data[cursor] in b" \t\r\n":
            cursor += 1
        if cursor < len(data) and data[cursor] == ord("#"):
            end = data.find(b"\n", cursor)
            require(end >= 0, "Unterminated PPM comment")
            cursor = end + 1
            continue
        start = cursor
        while cursor < len(data) and data[cursor] not in b" \t\r\n":
            cursor += 1
        require(cursor > start, "Truncated PPM header")
        fields.append(data[start:cursor])
    require(fields[0] == b"P6" and fields[3] == b"255", "Expected 8-bit RGB P6 image")
    require(cursor < len(data) and data[cursor] in b" \t\r\n", "Missing PPM raster separator")
    cursor += 2 if data[cursor:cursor + 2] == b"\r\n" else 1
    width, height = int(fields[1]), int(fields[2])
    raster = data[cursor:]
    require(width > 0 and height > 0 and len(raster) == width * height * 3, "PPM raster size mismatch")
    return width, height, raster


def snapshot(report: dict, name: str) -> dict:
    captures = report["captures"][name]
    raw = {suffix: pinned_bytes(captures[suffix]) for suffix in (".iwram", ".ewram", ".oam")}
    require(len(raw[".iwram"]) == 0x8000 and len(raw[".ewram"]) == 0x40000 and len(raw[".oam"]) == 0x400,
            f"Incomplete RAM/OAM dump at {name}")
    # Probe keeps the original PPM next to the report-pinned PNG/OAM captures.
    # The original report may omit its hash; record and bind it independently.
    raster_path = Path(captures[".oam"]["path"]).with_suffix(".ppm")
    width, height, raster = ppm(raster_path.read_bytes())
    require((width, height) == (240, 160), f"Unexpected native frame dimensions at {name}")
    iwram, ewram = raw[".iwram"], raw[".ewram"]
    pool = struct.unpack_from("<I", iwram, 0x57b4)[0]
    mask = struct.unpack_from("<I", iwram, 0x57bc)[0]
    require(pool % 4 == 0 and 0x02000000 <= pool <= 0x02040000 - 5 * 0x454, "Enemy pool pointer exceeds EWRAM")
    actors = []
    for slot in range(5):
        if mask & (1 << slot):
            offset = pool - 0x02000000 + slot * 0x454
            actors.append({"slot": slot, "address": pool + slot * 0x454,
                           "current": struct.unpack_from("<h", ewram, offset + 0x5c)[0],
                           "maximum": struct.unpack_from("<h", ewram, offset + 0x1d6)[0],
                           "state": struct.unpack_from("<H", ewram, offset + 0xc)[0]})
    objects = []
    for index in range(128):
        attr0, attr1, attr2, _ = struct.unpack_from("<4H", raw[".oam"], index * 8)
        x, y = attr1 & 511, attr0 & 255
        if (attr0 & 0xff00) == 0x4000 and attr1 >> 14 == 1 and attr2 >> 12 == 8 and x <= 208 and y <= 152:
            objects.append({"index": index, "x": x, "y": y, "tile": attr2 & 1023})
    result = {"name": name, "actors": actors, "enemy_mask": mask,
              "scene_flags": struct.unpack_from("<I", iwram, 0x3518)[0], "bars": objects,
              "raster": raster, "raster_pin": pin(raster_path)}
    if ".objpal" in captures:
        palette = pinned_bytes(captures[".objpal"])
        require(len(palette) == 512, "OBJ palette dump is incomplete")
        color = struct.unpack_from("<H", palette, (8 * 16 + 3) * 2)[0]
        channels = [(color >> shift) & 31 for shift in (0, 5, 10)]
        result["fill_palette_word"] = color
        result["fill_rgb"] = tuple((channel << 3) | (channel >> 2) for channel in channels)
    return result


def rendered_fill(frame: dict, expected_width: int) -> dict:
    require(len(frame["bars"]) == 1, f"Expected one hardware OAM health bar at {frame['name']}")
    bar = frame["bars"][0]
    color = bytes(frame["fill_rgb"])
    rows = []
    for y in range(bar["y"], bar["y"] + 8):
        xs = [x for x in range(bar["x"], bar["x"] + 32)
              if frame["raster"][(y * 240 + x) * 3:(y * 240 + x) * 3 + 3] == color]
        if xs:
            require(xs == list(range(xs[0], xs[0] + expected_width)),
                    f"Rendered fill is not a contiguous {expected_width}-pixel span at {frame['name']} row {y}")
            rows.append({"y": y, "x": xs[0], "width": len(xs)})
    require(len(rows) == 3, f"Expected three visible fill rows at {frame['name']}")
    require([row["y"] for row in rows] == list(range(rows[0]["y"], rows[0]["y"] + 3)) and
            len({row["x"] for row in rows}) == 1, "Fill rows are misaligned")
    return {"oam": bar, "fill_rgb": list(frame["fill_rgb"]), "palette_word": frame["fill_palette_word"], "rows": rows}


def ignored_soul_hud_pixel(x: int, y: int, allow_soul_hud: bool) -> bool:
    return allow_soul_hud and 128 <= x < 176 and 0 <= y < 8


def compare_combat(baseline: dict, candidate: dict, allow_soul_hud: bool = False) -> list[dict]:
    require(baseline["route"]["sha256"] == candidate["route"]["sha256"], "Cold routes differ")
    require(baseline["frames"] == candidate["frames"], "Cold route frame counts differ")
    results = []
    for name, hp, width in (("enemy-full", 60, 24), ("enemy-hit-1", 50, 20), ("enemy-hit-2", 40, 16)):
        old, new = snapshot(baseline, name), snapshot(candidate, name)
        require(len(old["actors"]) == len(new["actors"]) == 1, f"Expected one active initial slime at {name}")
        left, right = old["actors"][0], new["actors"][0]
        require((left["current"], left["maximum"]) == (hp, 60) == (right["current"], right["maximum"]),
                f"Native combat HP changed at {name}")
        require(not old["bars"], f"Baseline already contains a matching health-bar OAM object at {name}")
        visible = rendered_fill(new, width)
        bar = visible["oam"]
        differences = []
        hud_differences = 0
        for pixel in range(240 * 160):
            if old["raster"][pixel * 3:pixel * 3 + 3] != new["raster"][pixel * 3:pixel * 3 + 3]:
                y, x = divmod(pixel, 240)
                if ignored_soul_hud_pixel(x, y, allow_soul_hud):
                    hud_differences += 1
                    continue
                require(bar["x"] <= x < bar["x"] + 32 and bar["y"] <= y < bar["y"] + 8,
                        f"Unrelated frame pixels changed at {name}: ({x},{y})")
                differences.append((x, y))
        require(bool(differences), f"No rendered change at {name}")
        results.append({"name": name, "native_hp": hp, "native_maximum": 60, "native_hp_matches_baseline": True,
                        "visible": visible, "changed_pixels": len(differences), "all_unmasked_changes_within_bar_object": True,
                        "permitted_soul_hud_changed_pixels": hud_differences,
                        "baseline_raster": old["raster_pin"], "candidate_raster": new["raster_pin"]})
    return results


def check_menus(report: dict, candidate_rom_sha: str, baseline: dict | None, allow_soul_hud: bool = False) -> list[dict]:
    require(report["rom"]["sha256"] == candidate_rom_sha, "Menu replay uses a different candidate ROM")
    if baseline:
        require(report["route"]["sha256"] == baseline["route"]["sha256"], "Menu routes differ")
    result = []
    for name in ("action-ring", "status-menu", "menu-resume", "enemy-dead"):
        frame = snapshot(report, name)
        if name == "status-menu":
            require(frame["scene_flags"] & 0x2c != 0, "Status snapshot does not hide the world")
            require(not frame["bars"], "Health bar remains in status menu")
        elif name == "enemy-dead":
            require(len(frame["actors"]) == 1 and frame["actors"][0]["current"] == 0, "Death snapshot has no zero-HP enemy")
            require(not frame["bars"], "Health bar remains after enemy death")
        else:
            require(frame["scene_flags"] & 0x2c == 0, "Field/action-ring snapshot unexpectedly hides the world")
            require(len(frame["actors"]) == 1 and frame["actors"][0]["current"] == 40, "Menu flow changed native enemy HP")
            if name == "menu-resume":
                rendered_fill(frame, 16)
            else:
                # The native action ring has foreground objects that can cover
                # part of the world. Require the bar OAM to remain allocated;
                # unoccluded pixel-width acceptance belongs to field snapshots.
                require(len(frame["bars"]) == 1, "Action ring removed the field health-bar object")
        row = {"name": name, "scene_flags": frame["scene_flags"], "actors": frame["actors"],
               "bar_count": len(frame["bars"]), "raster": frame["raster_pin"]}
        if name == "action-ring":
            bar = frame["bars"][0]
            color = bytes(frame["fill_rgb"])
            visible = sum(frame["raster"][(y * 240 + x) * 3:(y * 240 + x) * 3 + 3] == color
                          for y in range(bar["y"], bar["y"] + 8)
                          for x in range(bar["x"], bar["x"] + 32))
            row["visible_fill_pixels"] = visible
            row["unoccluded_field_fill_pixels"] = 48
            row["native_action_ring_occludes_fill"] = visible < 48
        if baseline:
            old = snapshot(baseline, name)
            require([(a["current"], a["maximum"]) for a in old["actors"]] ==
                    [(a["current"], a["maximum"]) for a in frame["actors"]], f"Menu-flow native HP diverged at {name}")
            if name in ("status-menu", "enemy-dead"):
                changed = [pixel for pixel in range(240 * 160)
                           if old["raster"][pixel*3:pixel*3+3] != frame["raster"][pixel*3:pixel*3+3]]
                require(all(ignored_soul_hud_pixel(pixel % 240, pixel // 240, allow_soul_hud)
                            for pixel in changed), f"Hidden/dead frame differs outside permitted HUD at {name}")
                row["pixels_identical_to_baseline"] = not changed
                row["permitted_soul_hud_changed_pixels"] = len(changed)
        result.append(row)
    return result


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--candidate-dir", type=Path, required=True)
    parser.add_argument("--menu-dir", type=Path)
    parser.add_argument("--menu-baseline-dir", type=Path)
    parser.add_argument("--allow-soul-hud-removal", action="store_true",
                        help="Permit only intentional Soul HUD changes in x128..175,y0..7; HP/SP x0..127 stays checked")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output.expanduser().resolve()
    require(ROOT not in output.parents and output != ROOT, "Acceptance output must be outside the source project")
    require(not output.exists(), "Acceptance output already exists")
    require(not args.menu_baseline_dir or args.menu_dir, "Menu baseline requires --menu-dir")
    result = {"schema": "ss2-healthbar-runtime-acceptance-v1", "passed": False,
              "checker": pin(Path(__file__)), "scope": "Cold initial-slime route and optional native menu/death flow; no hardware or battery reload claim"}
    try:
        baseline = read_report(args.baseline_dir, cold=True)
        candidate = read_report(args.candidate_dir, cold=True)
        result.update(baseline_rom=baseline["rom"], candidate_rom=candidate["rom"],
                      baseline_report=pin(args.baseline_dir / "report.json"), candidate_report=pin(args.candidate_dir / "report.json"))
        result["permitted_soul_hud_rect"] = [128, 0, 176, 8] if args.allow_soul_hud_removal else None
        result["combat"] = compare_combat(baseline, candidate, args.allow_soul_hud_removal)
        if args.menu_dir:
            menu = read_report(args.menu_dir, cold=False)
            menu_baseline = read_report(args.menu_baseline_dir, cold=False) if args.menu_baseline_dir else None
            result["menus"] = check_menus(menu, candidate["rom"]["sha256"], menu_baseline, args.allow_soul_hud_removal)
            result["menu_report"] = pin(args.menu_dir / "report.json")
            if args.menu_baseline_dir:
                result["menu_baseline_report"] = pin(args.menu_baseline_dir / "report.json")
        result["passed"] = True
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        result["error"] = str(error)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, result)
    if not result["passed"]:
        raise ValueError(result["error"])
    print(json.dumps({"passed": True, "output": str(output), "candidate_sha256": result["candidate_rom"]["sha256"]}))
    return result


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
