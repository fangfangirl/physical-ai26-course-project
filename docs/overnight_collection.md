# Coordinated Toy Blocks collection

This extends the existing state-machine collection. It uses three independent simulator
processes (one per physical GPU), separate fresh LeRobot datasets, and one local SQLite
coverage database. The object order remains green, blue, red; the updated green grasp
yaw offset remains 90 degrees. No existing datasets or checkpoints are overwritten.

Run on the host, from the project root. For an unattended run use a user systemd service:

```bash
systemd-run --user --unit=toyblocks-overnight \
  --property="WorkingDirectory=$PWD" \
  "$PWD/.venv/bin/python" "$PWD/scripts/datagen/launch_overnight.py" \
  --stop_at 2026-12-09T10:00:00+08:00 --gpus 1 2 3
```

Use a future deadline when repeating. The launcher prints the run directory. It contains
`manifest.json` (PIDs, datasets, commands, deadline), `gpu1.log` etc., `coverage.db`,
`status.txt`, and `status.json`. The monitor refreshes every 60 seconds. Inspect immediately:

```bash
.venv/bin/python scripts/datagen/collection_status.py outputs/collection/<run_name>
```

To finish current episodes and stop, create `outputs/collection/<run_name>/STOP`.
Workers also stop between episodes at the deadline or below 40 GiB free disk. Final export
can finish after the deadline. No automatic restart is attempted following a simulator
failure. The launcher defaults to 500 attempts per GPU. The deadline is optional; omit --stop_at for an attempt-limited run.
This is not a guarantee of 1,000 successful episodes or full coverage.

The 39 by 34 cm area is split into 10 by 10 cells **per object**; the shared target is
10 successful episodes per cell, not 10 per worker. Sampling subtracts saved and currently
reserved coverage. Reservations expire after 30 minutes if a worker never completes.
After the target is filled sampling continues uniformly until the deadline. Missing cells
can remain if the controller fails there. Spacing is best effort: try for 10 cm between object roots, then accept the last
sample if the retry budget is exhausted, as requested by the user. The shared counter uses sampled start positions; final formal verification reads
recorded initial positions, which can differ slightly after settling.

Outcomes distinguish `reserved`, `awaiting_export`, `saved`, `failed`, and `abandoned`.
An episode contributes to saved coverage only after the recorder reports an export.
A crash during export can leave `awaiting_export`; reconcile with finalized datasets
before claiming final counts. Failed outcomes record falling or which objects ended
outside the box; these do not establish the exact causal grasp failure stage.
`status.json` includes per-cell attempted and saved episode counts, with rows ordered
from low Y to high Y and columns from low X to high X. Failed episode counts cannot be
interpreted as individual-object failure rates: an episode may fail because another
object was not collected.

Keep smoke-test datasets separate. Shared collection intentionally refuses `--resume`
to avoid double counting old data. Existing datasets need an explicit reconciliation
before reuse; do not combine datasets by copying their parquet/video directories.

After finalization, inspect representative videos and run `store.py ingest` and
`store.py verify` for each dataset. `my_specs/toyblocks_area_10x10_min10.ttl` encodes
the common target; individual shards need not each reach it. Combined coverage requires
proper LeRobot v3 merging/reindexing followed by verification. Light and instruction
coverage must be checked separately. This collection does not upload to Hugging Face.

The host worker maps its selected physical GPU to CUDA index 0 (Fabric camera views
in Isaac Sim 5.1 require this), while explicitly setting `/renderer/activeGpu` to the
physical index. The launcher sets `COLLECT_GPU` per worker. Check the startup GPU table
and camera frames before a new deployment. Running inside a user systemd service keeps
the workers independent of the terminal. `systemctl --user status toyblocks-overnight`
shows service state; use the STOP file to finish episodes instead of killing the service.

## Current run: 500 attempts per GPU, no deadline

The user changed the run to **500 attempts per physical GPU**, total 1,500,
including completed attempts before the change. Successful episodes alone are saved.
After STOP and full finalization, `continue_collection.py <run_dir> --attempts_per_gpu 500`
reads completed successes and failures from the shared database, removes the deadline,
and starts fresh `_part2` dataset shards for the remaining attempts. It rejects any
unresolved reservation/export and refuses to overwrite existing shards. Original shards
and their manifests are retained. The monitor reports cumulative attempts per worker.
Low-disk protection remains enabled.
