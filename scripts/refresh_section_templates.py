"""Refresh data/contract/templates/platform/_all.json from a stored vocabulary snapshot. No network, no MCP call.

The file's 161.0.0 and 168.3.0 refreshes were made by session scripts that were not kept; this is the same comparison
as a script (first run: contract 187.1.0, 2026-11-30, which found the custom template `liquidity-pools`).

It reads the `templates` block list_strategy_vocabulary serves in every category of ONE snapshot
(data/contract/vocabulary/<stamp>/, written by scripts/snapshot_vocabulary.py), requires the block to be the same in
every category that answered, then:

  * platform templates  compared with the stored ones key by key (sectionKey, title, columns; the served `kind` is
                        not stored). A difference is recorded under `_refreshed.moved` and the stored template replaced;
  * custom templates    `customTemplateSummaries` replaced by the served summaries (kind, templateKey, title,
                        description, columnCount). Their columns are not in the vocabulary: get_strategy_section_template
                        serves them and this script does not call it.

    python -m scripts.refresh_section_templates <stamp> <contractVersion>      e.g. 20261130T1456Z 187.1.0
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOCAB = ROOT / "data" / "contract" / "vocabulary"
OUT = ROOT / "data" / "contract" / "templates" / "platform" / "_all.json"


def served_templates(snapshot: Path) -> tuple[list[dict], list[str], list[str]]:
    """-> (the templates block, the categories that served it, the categories refused)."""
    blocks, refused = {}, []
    for path in sorted(snapshot.glob("*.json")):
        if path.name.startswith("_"):
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and isinstance(doc.get("templates"), list):
            blocks[path.stem] = doc["templates"]
        else:
            refused.append(f"{path.stem} {doc.get('code') if isinstance(doc, dict) else '?'}")
    if not blocks:
        sys.exit(f"{snapshot}: no category serves a templates block")
    first = next(iter(blocks.values()))
    differ = [name for name, block in blocks.items() if block != first]
    if differ:
        sys.exit(f"the templates block differs across categories: {differ}; nothing written")
    return first, sorted(blocks), refused


def refresh(stored: dict, served: list[dict], *, at: str, contract: str, how: str) -> dict:
    """The refreshed document (pure: tests call it on fixtures)."""
    platform = [{k: v for k, v in t.items() if k != "kind"} for t in served if t.get("kind") == "platform"]
    custom = [t for t in served if t.get("kind") == "custom"]
    other = sorted({str(t.get("kind")) for t in served} - {"platform", "custom"})
    if other:
        sys.exit(f"a template kind this script does not store: {other}; nothing written")
    old = {t["sectionKey"]: t for t in stored["templates"]}
    new = {t["sectionKey"]: t for t in platform}
    moved = [f"platform template added: {k}" for k in new if k not in old]
    moved += [f"platform template removed: {k}" for k in old if k not in new]
    moved += [f"platform template changed: {k}" for k in new if k in old and new[k] != old[k]]
    old_custom = {t["templateKey"]: t for t in stored.get("customTemplateSummaries", [])}
    new_custom = {t["templateKey"]: t for t in custom}
    moved += [f"custom template added: {k} ({new_custom[k]['columnCount']} columns)" for k in new_custom
              if k not in old_custom]
    moved += [f"custom template removed: {k}" for k in old_custom if k not in new_custom]
    moved += [f"custom template summary changed: {k}" for k in new_custom
              if k in old_custom and new_custom[k] != old_custom[k]]
    out = dict(stored)
    # an unchanged template keeps its stored object (keys sorted, as the file has held them); a new or changed one is
    # stored the same way
    out["templates"] = [old[t["sectionKey"]] if old.get(t["sectionKey"]) == t
                        else json.loads(json.dumps(t, sort_keys=True)) for t in platform]
    out["customTemplateSummaries"] = [dict(sorted(t.items())) for t in custom]
    out["_refreshed"] = {"at": at, "contractVersion": contract, "how": how,
                         "moved": moved or [f"nothing: the {len(platform)} platform templates and the {len(custom)} "
                                            f"custom summaries are as stored"],
                         "previous": stored.get("_refreshed")}
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.exit(__doc__)
    stamp, contract = argv
    snapshot = VOCAB / stamp
    served, answered, refused = served_templates(snapshot)
    at = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[9:11]}:{stamp[11:13]}Z"
    how = (f"the `templates` block list_strategy_vocabulary serves (identical across the {len(answered)} categories "
           f"read{'; refused: ' + ', '.join(refused) if refused else ''}), data/contract/vocabulary/{stamp}/, compared "
           f"key by key with the stored templates (scripts/refresh_section_templates.py)")
    stored = json.loads(OUT.read_text(encoding="utf-8"))
    out = refresh(stored, served, at=at, contract=contract, how=how)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(out['templates'])} platform, "
          f"{len(out['customTemplateSummaries'])} custom; moved {out['_refreshed']['moved']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
