#!/usr/bin/env python3
import argparse
import hashlib
import html
import json
import re
from pathlib import Path

HEADING = re.compile(r"^\s*((?:INT|EXT|EST|INT\./EXT|I/E)(?:\.|\s).+?)(?:\s+#([^#]+)#)?\s*$", re.I)
SEVERITY = {"removed": 1, "added": 2, "rewritten": 3, "dialogue-only": 4}


def parse_fountain(text):
    scenes, current, unnumbered = {}, None, 0
    for line_no, line in enumerate(text.splitlines(), 1):
        match = HEADING.match(line)
        if match:
            heading = match.group(1).strip()
            scene_id = match.group(2)
            if not scene_id:
                unnumbered += 1; scene_id = f"UNNUMBERED-{unnumbered}"
            if scene_id in scenes:
                raise ValueError(f"duplicate scene ID {scene_id} on line {line_no}")
            current = {"id": scene_id, "heading": heading, "line": line_no, "body": []}
            scenes[scene_id] = current
        elif current is not None:
            current["body"].append(line.rstrip())
    for scene in scenes.values():
        body = "\n".join(scene.pop("body")).strip()
        scene["content_hash"] = hashlib.sha256(body.encode()).hexdigest()
        scene["content"] = body
    return scenes


def compare(old, new, manifest):
    linked = manifest.get("scenes", {})
    impacts = []
    for scene_id in sorted(old.keys() | new.keys(), key=str):
        if scene_id not in old:
            kind, details = "added", ["new scene"]
        elif scene_id not in new:
            kind, details = "removed", ["scene removed"]
        else:
            heading_diff = old[scene_id]["heading"] != new[scene_id]["heading"]
            content_diff = old[scene_id]["content_hash"] != new[scene_id]["content_hash"]

            if not heading_diff and not content_diff:
                continue

            details = []
            if heading_diff:
                details.append("heading changed")
            if content_diff:
                details.append("scene content changed")

            # Severity-aware kind assignment: content change takes priority
            kind = "rewritten" if content_diff else "dialogue-only"
        source = new.get(scene_id, old.get(scene_id))
        impacts.append({"scene_id": scene_id, "kind": kind, "heading": source["heading"],
                        "details": details, "downstream": linked.get(scene_id, {})})
    # Sort impacts by severity (lower number = higher priority)
    impacts.sort(key=lambda x: SEVERITY.get(x["kind"], 999))
    orphaned = sorted(set(linked) - set(old) - set(new))
    return {"impacts": impacts, "manifest_scene_ids_not_in_either_draft": orphaned}


def render(report, old_name, new_name):
    # Sort impacts by severity (lower number = higher priority)
    sorted_impacts = sorted(report["impacts"], key=lambda x: SEVERITY.get(x["kind"], 999))

    cards = []
    for item in sorted_impacts:
        downstream = item["downstream"]
        links = []
        for field in ("scheduled_date", "takes", "subtitle_segments", "timeline_segments"):
            if field in downstream and downstream[field] not in (None, "", []):
                value = downstream[field]
                if isinstance(value, list): value = ", ".join(map(str, value))
                links.append(f"<li><b>{html.escape(field.replace('_', ' ').title())}:</b> {html.escape(str(value))}</li>")
        cards.append(f"<section class='{item['kind']}'><h2>Scene {html.escape(item['scene_id'])}: {html.escape(item['heading'])}</h2>"
                     f"<p><b>{item['kind'].title()}:</b> {html.escape('; '.join(item['details']))}</p>"
                     f"<h3>Downstream review</h3><ul>{''.join(links) or '<li>No linked artifacts in manifest</li>'}</ul></section>")
    orphan = ", ".join(report["manifest_scene_ids_not_in_either_draft"])
    return f"""<!doctype html><meta charset="utf-8"><title>ScriptImpact</title>
<style>body{{font:16px system-ui;max-width:900px;margin:2rem auto}}section{{border-left:6px solid #777;padding:.2rem 1rem;margin:1rem 0}}.added{{border-color:#16833a}}.removed{{border-color:#b42318}}.rewritten{{border-color:#c47b00}}.dialogue-only{{border-color:#8b7e9f}}</style>
<h1>Script revision impact</h1><p><b>Compared:</b> {html.escape(old_name)} → {html.escape(new_name)}</p>
<p><b>Affected scenes:</b> {len(report['impacts'])}</p>{''.join(cards) or '<p>No scene changes detected.</p>'}
<p><b>Manifest IDs absent from both drafts:</b> {html.escape(orphan or 'None')}</p>"""


def main():
    parser = argparse.ArgumentParser(description="Trace Fountain revisions into production artifacts")
    parser.add_argument("old_draft"); parser.add_argument("new_draft"); parser.add_argument("manifest")
    parser.add_argument("--out", default="impact.html"); parser.add_argument("--json")
    args = parser.parse_args()
    old_path, new_path = Path(args.old_draft), Path(args.new_draft)
    old = parse_fountain(old_path.read_text()); new = parse_fountain(new_path.read_text())
    manifest = json.loads(Path(args.manifest).read_text())
    report = compare(old, new, manifest)
    Path(args.out).write_text(render(report, old_path.name, new_path.name))
    if args.json: Path(args.json).write_text(json.dumps(report, indent=2) + "\n")
    print(f"wrote {args.out}: {len(report['impacts'])} affected scene(s)")


if __name__ == "__main__":
    main()
