"""Continue stopped coordinated collection in fresh shards up to a cumulative attempt budget."""

import argparse
from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "collection_control",
    ROOT / "packages/simulator/src/simulator/utils/collection_control.py",
)
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)
from launch_overnight import write_manifest


def alive(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(") ")[-1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--attempts_per_gpu", type=int, default=500)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    manifest = json.loads((run / "manifest.json").read_text())
    old_workers = manifest["workers"]
    monitor_pid = int((run / "monitor.pid").read_text())
    if any(alive(w["pid"]) for w in old_workers) or alive(monitor_pid):
        raise RuntimeError(
            "Previous workers/monitor still running; use STOP and wait for their service to finish"
        )
    part = manifest.get("part", 1) + 1
    plan = []
    for worker in old_workers:
        remaining = control.remaining_attempts(
            run / "coverage.db", worker["worker"], args.attempts_per_gpu
        )
        if remaining == 0:
            continue
        dataset = worker["dataset"] + f"_part{part}"
        if (ROOT / "datasets" / dataset).exists():
            raise FileExistsError(dataset)
        command = worker["command"].copy()
        if "--stop_at" in command:
            i = command.index("--stop_at")
            del command[i : i + 2]
        for flag, value in [
            ("--num_demos", str(remaining)),
            ("--lerobot_dataset_repo_id", dataset),
            ("--seed", str(2400 + worker["gpu"] + part * 10000)),
        ]:
            command[command.index(flag) + 1] = value
        plan.append((worker, remaining, dataset, command))
    if not plan:
        print("All workers already reached their attempt budget")
        return
    (run / f"manifest_part{part - 1}.json").write_text(json.dumps(manifest, indent=2))
    manifest["previous_workers"] = manifest.get("previous_workers", []) + old_workers
    manifest.update(
        deadline=None, attempts_per_gpu=args.attempts_per_gpu, part=part, workers=[]
    )
    manifest.pop("finished", None)
    (run / "STOP").unlink(missing_ok=True)
    children = []
    for previous, remaining, dataset, command in plan:
        log = run / f"{previous['worker']}_part{part}.log"
        with log.open("wb") as stream:
            proc = subprocess.Popen(
                command,
                cwd=ROOT,
                env=dict(os.environ, COLLECT_GPU=str(previous["gpu"])),
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        children.append(proc)
        manifest["workers"].append(
            dict(
                worker=previous["worker"],
                gpu=previous["gpu"],
                pid=proc.pid,
                dataset=dataset,
                command=command,
                log=str(log),
                attempts_this_part=remaining,
                completed_before=args.attempts_per_gpu - remaining,
            )
        )
        (run / f"{previous['worker']}.pid").write_text(str(proc.pid) + "\n")
        write_manifest(run, manifest)
        time.sleep(2)
        if proc.poll() is not None:
            (run / "STOP").touch()
            raise RuntimeError(f"Worker failed to start; see {log}")
    with (run / f"monitor_part{part}.log").open("wb") as stream:
        monitor = subprocess.Popen(
            [
                sys.executable,
                str(ROOT / "scripts/datagen/collection_status.py"),
                str(run),
                "--watch",
                "60",
            ],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    (run / "monitor.pid").write_text(str(monitor.pid) + "\n")
    print(
        f"Continuing to {args.attempts_per_gpu} total attempts per GPU, no deadline",
        flush=True,
    )
    codes = [proc.wait() for proc in children]
    for worker, code in zip(manifest["workers"], codes):
        worker["exit_code"] = code
    manifest["finished"] = datetime.now().astimezone().isoformat()
    write_manifest(run, manifest)
    monitor.wait(timeout=90)
    if any(codes):
        raise SystemExit("A collection worker failed; inspect its log")


if __name__ == "__main__":
    main()
