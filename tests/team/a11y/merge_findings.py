#!/usr/bin/env python3
"""
Merge Lighthouse and axe-core results into one issue list, counting an issue found by
both tools ONCE (Lighthouse's accessibility audits are axe rules, so the audit id equals
the axe rule id; the key is (screen, rule id)).

Inputs : tests/team/reports/a11y/<label>/axe-*.json
         tests/team/reports/lighthouse/<label>/*.report.json
Output : tests/team/reports/a11y/<label>/issues.csv and issues.md with columns
         screen, rule, tools, impact, element(s), user impact, proposed fix (fix text is
         filled in by the team from the template below).
Usage  : python tests/team/a11y/merge_findings.py before
         python tests/team/a11y/merge_findings.py --compare before after
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "tests/team/reports"
SCREEN_OF_PATH = {"add_findings": "add-finding", "edit": "edit-finding", "close": "close-finding"}

# Proposed fix + user impact for rules we expect on these screens; extend after each run.
GUIDANCE = {
    "label": ("Screen-reader users hear an unlabeled field and cannot tell what to type.",
              "Give the control a <label for> that matches its id (EasyMDE renames the textarea to id=req, "
              "breaking the label) or aria-label on the editor."),
    "landmark-one-main": ("Assistive-technology users cannot jump to the main content.",
                          "Wrap the page content block in <main>."),
    "page-has-heading-one": ("No top-level heading to orient screen-reader users.",
                             "Use an <h1> for the page title (e.g. 'Close a Finding')."),
    "heading-order": ("Skipped heading levels make the page outline confusing.",
                      "Use consecutive heading levels."),
    "color-contrast": ("Low-vision users cannot read the text.",
                       "Raise the contrast to at least 4.5:1 (3:1 for large text)."),
    "region": ("Content outside landmarks is skipped by landmark navigation.",
               "Place all content inside landmarks (header/nav/main/footer)."),
    "link-name": ("Icon-only links are announced without a purpose.",
                  "Add aria-label or visually hidden text to the link."),
    "button-name": ("Icon-only buttons are announced as 'button'.", "Add aria-label."),
    "aria-input-field-name": ("Custom editor has no accessible name.", "Add aria-label to the contenteditable editor."),
    "duplicate-id": ("Assistive technology may jump to the wrong element.", "Make ids unique."),
}


def screen_from_url(url):
    path = url.split("://", 1)[-1].split("/", 1)[-1].rstrip("/")
    last = path.split("/")[-1]
    return SCREEN_OF_PATH.get(last, "view-finding" if path.startswith("finding/") else last or "home")


def load(label):
    issues = {}
    for f in sorted((REPORTS / "a11y" / label).glob("axe-*.json")):
        screen = f.stem.removeprefix("axe-")
        for v in json.loads(f.read_text()).get("violations", []):
            key = (screen, v["id"])
            it = issues.setdefault(key, {"screen": screen, "rule": v["id"], "tools": set(), "impact": v.get("impact"),
                                         "elements": set(), "help": v.get("help", "")})
            it["tools"].add("axe")
            it["elements"] |= {" ".join(n["target"]) for n in v["nodes"]}
    for f in sorted((REPORTS / "lighthouse" / label).glob("*.report.json")):
        lhr = json.loads(f.read_text())
        screen = screen_from_url(lhr.get("finalDisplayedUrl") or lhr.get("finalUrl", ""))
        for cat in ("accessibility", "best-practices", "seo"):
            for ref in lhr["categories"].get(cat, {}).get("auditRefs", []):
                audit = lhr["audits"].get(ref["id"], {})
                if audit.get("score") in (None, 1) or audit.get("scoreDisplayMode") in ("notApplicable", "manual", "informative"):
                    continue
                key = (screen, ref["id"])
                it = issues.setdefault(key, {"screen": screen, "rule": ref["id"], "tools": set(), "impact": cat,
                                             "elements": set(), "help": audit.get("title", "")})
                it["tools"].add("lighthouse")
                for item in (audit.get("details") or {}).get("items", []):
                    node = item.get("node") or {}
                    if node.get("selector"):
                        it["elements"].add(node["selector"])
    return issues


def write(label, issues):
    out = REPORTS / "a11y" / label
    out.mkdir(parents=True, exist_ok=True)
    with (out / "issues.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["screen", "rule", "tools", "impact", "elements", "user impact", "proposed fix"])
        for it in sorted(issues.values(), key=lambda x: (x["screen"], x["rule"])):
            impact, fix = GUIDANCE.get(it["rule"], ("TODO: describe", "TODO: propose"))
            w.writerow([it["screen"], it["rule"], "+".join(sorted(it["tools"])), it["impact"],
                        "; ".join(sorted(it["elements"]))[:300], impact, fix])
    print(f"{label}: {len(issues)} distinct issues "
          f"({sum('axe' in i['tools'] and 'lighthouse' in i['tools'] for i in issues.values())} found by both tools, counted once)")


def main(argv):
    if argv[:1] == ["--compare"]:
        before, after = load(argv[1]), load(argv[2])
        fixed = sorted(set(before) - set(after))
        new = sorted(set(after) - set(before))
        print(f"before {len(before)} -> after {len(after)}; fixed {len(fixed)}; new {len(new)}")
        for k in fixed:
            print("  fixed:", *k)
        for k in new:
            print("  new:  ", *k)
        return 0
    label = argv[0] if argv else "before"
    write(label, load(label))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
