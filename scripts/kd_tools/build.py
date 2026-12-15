"""Build Korea Decoded queue entries from a spec.

Usage: python3 scripts/kd_tools/build.py spec.json
spec.json: {"2026-12-22": {"term": "...", "title": "...", "labels": [...],
  "html": "path/to/draft.html",   # contains [[FIG1]] and optionally [[FIG2]]
  "figs": [{"file": "Commons file name.jpg", "width": 4032, "alt": "...",
            "caption": "...", "credit": "...", "license": "CC BY-SA 4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/"}]}}
Writes korea-decoded/queue/<date>/post.json. Then run: python3 scripts/kd_publish.py --dry-run
"""
import hashlib, json, os, sys, urllib.parse

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "korea-decoded", "queue")


def url(n, w):
    n = n.replace(" ", "_"); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    base = "https://upload.wikimedia.org/wikipedia/commons/"
    return base + (f"thumb/{h[0]}/{h[:2]}/{q}/1280px-{q}" if w > 1280 else f"{h[0]}/{h[:2]}/{q}")


def fig(f):
    lic = f'<a href="{f["license_url"]}">{f["license"]}</a>' if f.get("license_url") else f["license"]
    page = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(f["file"].replace(" ", "_"))
    return (f'<figure><img src="{url(f["file"], f["width"])}" alt="{f["alt"]}" loading="lazy" '
            f'style="max-width:100%;height:auto"><figcaption>{f["caption"]} Photo: {f["credit"]}, {lic}, '
            f'via <a href="{page}">Wikimedia Commons</a>.</figcaption></figure>')


spec = json.load(open(sys.argv[1], encoding="utf-8"))
for day, p in spec.items():
    h = open(p["html"], encoding="utf-8").read()
    figs = [fig(f) for f in p["figs"]]
    h = h.replace("[[FIG1]]", figs[0]).replace("[[FIG2]]\n", figs[1] if len(figs) > 1 else "").replace("[[FIG2]]", figs[1] if len(figs) > 1 else "")
    assert "[[" not in h, day
    os.makedirs(os.path.join(ROOT, day), exist_ok=True)
    json.dump({"term": p["term"], "title": p["title"], "labels": p["labels"], "html": h},
              open(os.path.join(ROOT, day, "post.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(day, p["term"], len(figs))
