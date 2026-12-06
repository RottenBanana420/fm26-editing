"""Project paths. Everything the tools write goes under these folders."""
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(DATA, "cache")
SNAPSHOTS = os.path.join(ROOT, "snapshots")
LOGS = os.path.join(ROOT, "logs")
BACKUPS = os.path.join(ROOT, "backups")
SAVES = os.path.expanduser("~/Library/Application Support/Sports Interactive/Football Manager 26/games")
FREEZE_LIST = os.path.join(DATA, "freeze_list.json")
EDIT_LOG = os.path.join(LOGS, "edits.jsonl")

# data/ and logs/ are gitignored, so a fresh clone starts without them.
for _d in (CACHE, LOGS):
    os.makedirs(_d, exist_ok=True)


def snapshot_dir():
    """snapshots/<YYYY-MM-DD>/, created on demand."""
    d = os.path.join(SNAPSHOTS, time.strftime("%Y-%m-%d"))
    os.makedirs(d, exist_ok=True)
    return d
