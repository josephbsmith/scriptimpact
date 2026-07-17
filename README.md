# ScriptImpact

ScriptImpact compares two Fountain screenplay drafts and answers the downstream production
question: which scheduled scenes, recorded takes, subtitle segments, or timeline segments does this
revision touch?

Use Fountain scene numbers (`#12#`) as stable scene IDs, then describe existing downstream work in a
small JSON manifest:

```json
{
  "scenes": {
    "12": {
      "scheduled_date": "2026-08-04",
      "takes": ["12A-1", "12A-2"],
      "subtitle_segments": ["SUB-88"],
      "timeline_segments": ["V1 01:03:14:02"]
    }
  }
}
```

```sh
python3 scriptimpact.py draft-1.fountain draft-2.fountain manifest.json --out impact.html --json impact.json
```

The report distinguishes added, removed, retitled, and content-changed scenes and lists the linked
artifacts requiring review. It does not edit a screenplay or timeline. Unnumbered scenes receive a
position-based ID and are reported, but numbered scenes are necessary for reliable alignment.

Run `python3 test_scriptimpact.py` for the focused check.
