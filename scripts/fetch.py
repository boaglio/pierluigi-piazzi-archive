#!/usr/bin/env python3
"""Fetch YouTube data for the Pierluigi Piazzi archive (needs yt-dlp and network).

  python3 scripts/fetch.py search    # find new videos -> data/candidates.tsv (to review)
  python3 scripts/fetch.py refresh   # re-read metadata, views and likes of every ID in
                                     # data/include.txt -> data/videos.tsv
"""
import csv
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
QUERIES = ["Pierluigi Piazzi", "Prof. Pier Piazzi", "Professor Pier palestra inteligência"]
RESULTS_PER_QUERY = 150
FIELDS = "id,upload_date,duration,channel,title,view_count,like_count,description"


def read_ids(name):
    ids = []
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return ids
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            ids.append(line)
    return ids


def ytdlp(args):
    cmd = ["yt-dlp", "--no-update", "--skip-download", "--ignore-errors",
           "--extractor-args", "youtube:lang=pt"] + args
    out = subprocess.run(cmd, capture_output=True, text=True)
    for line in out.stderr.splitlines():
        if line.startswith("ERROR"):
            print(line, file=sys.stderr)
    return out.stdout


def video_info(ids):
    urls = [f"https://www.youtube.com/watch?v={i}" for i in ids]
    out = ytdlp(["--print", "%(.{" + FIELDS + "})j"] + urls)
    return {d["id"]: d for d in map(json.loads, filter(None, out.splitlines()))}


def search():
    found = []
    for q in QUERIES:
        out = ytdlp(["--flat-playlist", "--print", "id", f"ytsearch{RESULTS_PER_QUERY}:{q}"])
        found += [l.strip() for l in out.splitlines() if l.strip()]
    known = set(read_ids("include.txt")) | set(read_ids("exclude.txt"))
    new = [i for i in dict.fromkeys(found) if i not in known]
    info = video_info(new) if new else {}
    path = os.path.join(DATA, "candidates.tsv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["id", "upload_date", "duration", "channel", "title", "description"])
        for i in new:
            d = info.get(i)
            if not d:
                w.writerow([i, "", "", "", "UNAVAILABLE", ""])
                continue
            desc = " ".join((d.get("description") or "").split())[:300]
            w.writerow([i, d.get("upload_date"), d.get("duration"), d.get("channel"),
                        d.get("title"), desc])
    print(f"{len(new)} new candidate(s) written to data/candidates.tsv")


def refresh():
    ids = read_ids("include.txt")
    info = video_info(ids)
    path = os.path.join(DATA, "videos.tsv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["id", "upload_date", "duration_sec", "channel", "title", "views", "likes"])
        for i in ids:
            d = info.get(i)
            if not d:
                print(f"WARNING: {i} is unavailable; skipped (consider moving it to exclude.txt)",
                      file=sys.stderr)
                continue
            w.writerow([i, d.get("upload_date") or "", d.get("duration") or "",
                        " ".join((d.get("channel") or "").split()),
                        " ".join((d.get("title") or "").split()),
                        d.get("view_count") if d.get("view_count") is not None else "",
                        d.get("like_count") if d.get("like_count") is not None else ""])
    with open(os.path.join(DATA, "updated.txt"), "w") as f:
        f.write(datetime.date.today().isoformat() + "\n")
    print(f"{len(info)}/{len(ids)} videos written to data/videos.tsv")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"search": search, "refresh": refresh}.get(cmd, lambda: sys.exit(__doc__))()
