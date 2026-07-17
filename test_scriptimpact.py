#!/usr/bin/env python3
import json
from pathlib import Path
from scriptimpact import compare, parse_fountain, render

# Baseline test: old/new/manifest with severity detection
old = """INT. KITCHEN - MORNING #12#

MARA pours coffee.

MARA
We're late.

EXT. STREET - DAY #13#

The car pulls away.
"""
new = """INT. KITCHEN - MORNING #12#

MARA drops the coffee pot.

MARA
We're already late.

EXT. TRAIN PLATFORM - DAY #14#

Mara runs for the train.
"""
manifest = {"scenes": {
    "12": {"scheduled_date": "2026-08-04", "takes": ["12A-1"], "subtitle_segments": ["SUB-88"]},
    "13": {"timeline_segments": ["V1 01:03:14:02"]}
}}
report = compare(parse_fountain(old), parse_fountain(new), manifest)
by_id = {item["scene_id"]: item for item in report["impacts"]}
assert by_id["12"]["kind"] == "rewritten" and by_id["12"]["downstream"]["takes"] == ["12A-1"], \
    f"Scene 12 should be rewritten, got {by_id['12']['kind']}"
assert by_id["13"]["kind"] == "removed" and by_id["13"]["downstream"]["timeline_segments"]
assert by_id["14"]["kind"] == "added"
assert "Affected scenes" in render(report, "old.fountain", "new.fountain")

# Demo test: full 12-scene scenario with severity ordering
demo_dir = Path(__file__).parent / "demo"
draft1_path = demo_dir / "draft1.fountain"
draft2_path = demo_dir / "draft2.fountain"
manifest_path = demo_dir / "manifest.json"

assert draft1_path.exists(), f"Demo file {draft1_path} not found"
assert draft2_path.exists(), f"Demo file {draft2_path} not found"
assert manifest_path.exists(), f"Manifest file {manifest_path} not found"

draft1_text = draft1_path.read_text()
draft2_text = draft2_path.read_text()
demo_manifest = json.loads(manifest_path.read_text())

old_scenes = parse_fountain(draft1_text)
new_scenes = parse_fountain(draft2_text)
demo_report = compare(old_scenes, new_scenes, demo_manifest)

# Verify expected impacts exist
impacts_by_id = {item["scene_id"]: item for item in demo_report["impacts"]}
assert "5" in impacts_by_id and impacts_by_id["5"]["kind"] == "removed", "Scene 5 should be removed"
assert "7" in impacts_by_id and impacts_by_id["7"]["kind"] == "rewritten", "Scene 7 should be rewritten"
assert "11" in impacts_by_id and impacts_by_id["11"]["kind"] == "dialogue-only", \
    f"Scene 11 should be dialogue-only, got {impacts_by_id['11']['kind']}"
assert "13" in impacts_by_id and impacts_by_id["13"]["kind"] == "added", "Scene 13 should be added"

# Verify severity ordering (removed > added > rewritten > dialogue-only)
sorted_kinds = [item["kind"] for item in demo_report["impacts"]]
removed_idx = next((i for i, k in enumerate(sorted_kinds) if k == "removed"), -1)
added_idx = next((i for i, k in enumerate(sorted_kinds) if k == "added"), -1)
rewritten_idx = next((i for i, k in enumerate(sorted_kinds) if k == "rewritten"), -1)
dialogue_idx = next((i for i, k in enumerate(sorted_kinds) if k == "dialogue-only"), -1)

if removed_idx >= 0 and added_idx >= 0:
    assert removed_idx < added_idx, "Removed should come before added"
if added_idx >= 0 and rewritten_idx >= 0:
    assert added_idx < rewritten_idx, "Added should come before rewritten"
if rewritten_idx >= 0 and dialogue_idx >= 0:
    assert rewritten_idx < dialogue_idx, "Rewritten should come before dialogue-only"

# Verify manifest linkage
assert impacts_by_id["5"]["downstream"].get("takes") == ["5A-1", "5A-2"], "Scene 5 takes mismatch"
assert impacts_by_id["7"]["downstream"].get("subtitle_segments") == ["SUB-12", "SUB-13", "SUB-14"], \
    "Scene 7 subtitles mismatch"
assert "V1 00:42:15:00" in impacts_by_id["11"]["downstream"].get("timeline_segments", []), \
    "Scene 11 timeline mismatch"
assert impacts_by_id["13"]["downstream"].get("takes") == ["13A-1"], "Scene 13 takes mismatch"

# Verify render output contains all scenes and kind labels
rendered_html = render(demo_report, "draft1.fountain", "draft2.fountain")
for scene_id in ["5", "7", "11", "13"]:
    assert f"Scene {scene_id}" in rendered_html, f"Scene {scene_id} not in rendered output"
for kind in ["removed", "added", "rewritten", "dialogue-only"]:
    assert kind in rendered_html, f"Kind '{kind}' not in rendered output"
assert "Affected scenes" in rendered_html and "> 4<" in rendered_html, \
    f"Expected 4 affected scenes in output"

print("ScriptImpact check passed")
