"""Read shared collection coverage; --watch writes status.json/status.txt every minute."""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import shutil
import sqlite3
import time


def snapshot(run_dir):
    root = Path(run_dir)
    manifest = (
        json.loads((root / "manifest.json").read_text())
        if (root / "manifest.json").exists()
        else {}
    )
    result = {
        "updated": datetime.now().astimezone().isoformat(),
        "deadline": manifest.get("deadline"),
        "attempts_per_gpu": manifest.get("attempts_per_gpu"),
        "free_gib": round(shutil.disk_usage(root).free / 2**30, 1),
        "workers": [],
    }
    for worker in manifest.get("workers", []):
        proc = Path(f"/proc/{worker['pid']}/stat")
        try:
            alive = proc.read_text().split(") ")[-1].split()[0] != "Z"
        except FileNotFoundError:
            alive = False
        result["workers"].append(dict(worker, alive=alive))
    db_path = root / "coverage.db"
    if not db_path.exists():
        return result
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=30) as db:
        row = db.execute("SELECT value FROM metadata WHERE key='config'").fetchone()
        if row is None:
            return result
        config = json.loads(row[0])
        rows = db.execute(
            "SELECT worker,positions,status,reason,updated FROM episodes ORDER BY id"
        ).fetchall()
    for worker in result["workers"]:
        worker["outcomes"] = dict(
            Counter(r[2] for r in rows if r[0] == worker["worker"])
        )
        worker["completed_attempts"] = sum(
            worker["outcomes"].get(k, 0) for k in ("saved", "failed")
        )
    result["episodes"] = dict(Counter(r[2] for r in rows))
    result["failures"] = dict(Counter(r[3] for r in rows if r[2] == "failed"))
    result["saved_last_hour"] = sum(
        r[2] == "saved" and r[4] >= time.time() - 3600 for r in rows
    )
    result["coverage"] = {}
    for name, (x0, x1, y0, y1) in config["areas"].items():
        nx, ny = config["nx"], config["ny"]
        saved, attempts = [0] * (nx * ny), [0] * (nx * ny)
        for _, positions, status, _, _ in rows:
            x, y = json.loads(positions)[name]
            i = min(nx - 1, max(0, int((x - x0) / (x1 - x0) * nx)))
            j = min(ny - 1, max(0, int((y - y0) / (y1 - y0) * ny)))
            if status == "saved":
                saved[j * nx + i] += 1
            if status in ("saved", "failed", "awaiting_export"):
                attempts[j * nx + i] += 1
        result["coverage"][name] = dict(
            target=config["target"],
            cells=nx * ny,
            occupied=sum(v > 0 for v in saved),
            full=sum(v >= config["target"] for v in saved),
            minimum=min(saved),
            maximum=max(saved),
            saved=saved,
            attempts=attempts,
        )
    return result


def text_report(data):
    lines = [
        f"Updated: {data['updated']}",
        f"Deadline: {data.get('deadline')}",
        f"Free disk: {data['free_gib']} GiB",
        f"Episodes: {data.get('episodes', {})}",
        f"Saved in last hour: {data.get('saved_last_hour', 0)}",
    ]
    for w in data["workers"]:
        lines.append(
            f"{w['worker']}: {'running' if w['alive'] else 'stopped'} PID {w['pid']} dataset {w['dataset']}"
        )
    for w in data["workers"]:
        lines.append(
            f"{w['worker']} completed attempts: {w.get('completed_attempts', 0)}/{data.get('attempts_per_gpu')}, outcomes: {w.get('outcomes', {})}"
        )
    for name, c in data.get("coverage", {}).items():
        lines.append(
            f"{name}: occupied {c['occupied']}/{c['cells']}, >= {c['target']}: {c['full']}/{c['cells']}, min/max {c['minimum']}/{c['maximum']}"
        )
    lines.append(f"Failure outcomes (episode-level): {data.get('failures', {})}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument(
        "--watch", type=int, default=0, help="Refresh seconds; 0 prints once"
    )
    args = parser.parse_args()
    while True:
        data = snapshot(args.run_dir)
        report = text_report(data)
        print(report, flush=True)
        if args.watch:
            for name, content in [
                ("status.json", json.dumps(data, indent=2)),
                ("status.txt", report),
            ]:
                tmp = args.run_dir / (name + ".tmp")
                tmp.write_text(content)
                tmp.replace(args.run_dir / name)
        if not args.watch or (
            data["workers"] and not any(w["alive"] for w in data["workers"])
        ):
            break
        time.sleep(args.watch)


if __name__ == "__main__":
    main()
