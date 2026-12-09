"""Launch three independent host simulators sharing coverage reservations."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def write_manifest(run, manifest):
    temporary = run / "manifest.json.tmp"
    temporary.write_text(json.dumps(manifest, indent=2))
    temporary.replace(run / "manifest.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stop_at", help="Optional timezone-aware ISO timestamp")
    parser.add_argument("--num_demos", type=int, default=500, help="Attempts per GPU")
    parser.add_argument("--gpus", nargs="+", type=int, default=[1, 2, 3])
    parser.add_argument(
        "--run_name",
        default="toyblocks_wide_" + datetime.now().strftime("%Y%m%d_%H%M%S"),
    )
    args = parser.parse_args()
    if args.stop_at:
        deadline = datetime.fromisoformat(args.stop_at)
        if deadline.tzinfo is None or deadline.timestamp() <= time.time():
            parser.error("--stop_at must be a future timezone-aware timestamp")
    if args.num_demos <= 0:
        parser.error("--num_demos must be positive")
    if len(args.gpus) != len(set(args.gpus)):
        parser.error("GPU indices must be unique")
    if Path(args.run_name).name != args.run_name:
        parser.error("run_name must be a simple directory name")
    run = ROOT / "outputs" / "collection" / args.run_name
    run.mkdir(parents=True, exist_ok=False)
    manifest = dict(
        deadline=args.stop_at,
        attempts_per_gpu=args.num_demos,
        created=datetime.now().astimezone().isoformat(),
        target_per_cell=10,
        grid=[10, 10],
        min_free_gib=40,
        workers=[],
    )
    manifest["git_commit"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    (run / "source.patch").write_bytes(
        subprocess.check_output(["git", "diff"], cwd=ROOT)
    )
    # Preserve the actual collection implementation, including uncommitted helpers.
    sources = run / "sources"
    for relative in (
        "scripts/datagen/generate.py",
        "scripts/datagen/run_collection_worker.sh",
        "scripts/datagen/launch_overnight.py",
        "scripts/datagen/collection_status.py",
        "packages/simulator/src/simulator/utils/balanced_sampling.py",
        "packages/simulator/src/simulator/utils/collection_control.py",
        "packages/simulator/src/simulator/utils/domain_randomization.py",
        "packages/simulator/src/simulator/datagen/state_machine/toy_blocks_collection.py",
        "packages/simulator/src/simulator/tasks/toy_blocks_collection/toy_blocks_collection_env_cfg.py",
    ):
        destination = sources / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    children = []
    for gpu in args.gpus:
        worker = f"gpu{gpu}"
        dataset = f"fangfang777/{args.run_name}_{worker}"
        if (ROOT / "datasets" / dataset).exists():
            raise FileExistsError(dataset)
        command = [
            "bash",
            str(ROOT / "scripts/datagen/run_collection_worker.sh"),
            "--task",
            "HCIS-ToyBlocksCollection-SingleArm-v0",
            "--num_demos",
            str(args.num_demos),
            "--num_envs",
            "1",
            "--seed",
            str(2400 + gpu),
            "--device",
            "cuda:0",
            "--enable_cameras",
            "--headless",
            "--record",
            "--use_lerobot_recorder",
            "--lerobot_dataset_repo_id",
            dataset,
            "--balance",
            "--balance_grid",
            "10",
            "--balance_target",
            "10",
            "--balance_db",
            str(run / "coverage.db"),
            "--worker_id",
            worker,
            "--stop_file",
            str(run / "STOP"),
            "--min_free_gb",
            "40",
        ]
        if args.stop_at:
            command.extend(["--stop_at", args.stop_at])
        log = run / f"{worker}.log"
        with log.open("wb") as stream:
            proc = subprocess.Popen(
                command,
                cwd=ROOT,
                env=dict(os.environ, COLLECT_GPU=str(gpu)),
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        children.append(proc)
        (run / f"{worker}.pid").write_text(str(proc.pid) + "\n")
        manifest["workers"].append(
            dict(
                worker=worker,
                gpu=gpu,
                pid=proc.pid,
                dataset=dataset,
                log=str(log),
                command=command,
            )
        )
        write_manifest(run, manifest)
        # Let the child enter its independent session before the launcher exits.
        time.sleep(2)
        if proc.poll() is not None:
            (run / "STOP").touch()
            raise RuntimeError(
                f"{worker} failed to start; see {log}. Other workers will finish their episode."
            )
    with (run / "monitor.log").open("wb") as stream:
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
    time.sleep(1)
    print(run, flush=True)
    print("Stop gracefully: touch " + str(run / "STOP"), flush=True)
    # Keep the systemd service alive while its workers run.
    exit_codes = [proc.wait() for proc in children]
    for worker, code in zip(manifest["workers"], exit_codes):
        worker["exit_code"] = code
    manifest["finished"] = datetime.now().astimezone().isoformat()
    write_manifest(run, manifest)
    monitor.wait(timeout=90)
    if any(exit_codes):
        raise SystemExit(
            "One or more collection workers failed; inspect logs and manifest.json"
        )


if __name__ == "__main__":
    main()
