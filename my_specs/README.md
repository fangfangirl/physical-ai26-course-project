# Toy Blocks dataset coverage experiments

Dataset: `jimmy0214/toyblocks_sm_v1` (175 saved demonstrations at the time of analysis).
These are custom diagnostic requirements, not instructor-mandated pass thresholds.

| Spec | Area / conditions | Grid | Minimum episodes |
|---|---|---|---|
| `toyblocks_collection_position_v1.ttl` | Default collection area for each block | 3 × 3 | 5 per cell |
| `toyblocks_collection_position_5x5.ttl` | Default collection area for each block | 5 × 5 (2 cm cells) | 5 per cell |
| `toyblocks_position_v1.ttl` | Public evaluation area for each block | 3 × 3 | 5 per cell |
| `toyblocks_shared_area_5x5.ttl` | X 3.15–3.60 m, Y 0.60–1.00 m | 5 × 5 | 1 per cell |
| `toyblocks_shared_area_1cm.ttl` | Same shared area | 45 × 40 (1 cm cells) | 1 per cell |
| `toyblocks_lighting_collection.ttl` | Intensity 4500–5500, temperature 5300–5900 K | 5 × 5 | 1 per cell |
| `toyblocks_references_min1.ttl` | Name and color phrases for each block | Categorical | 1 per phrase |

Position coverage counts each episode's first recorded object position, not its trajectory.
Passing a requirement does not establish policy success or balanced instruction data.

## Reproduce

From the repository root, after installing the general environment and downloading the dataset:

```bash
uv run python scripts/store.py ingest --dataset datasets/jimmy0214/toyblocks_sm_v1
uv run python scripts/store.py verify --store stores/toyblocks_sm_v1 \
  --spec my_specs/toyblocks_lighting_collection.ttl my_specs/toyblocks_references_min1.ttl
uv run python outputs/analysis/plot_coverage_1cm.py
uv run python outputs/analysis/plot_other_axes.py
```

Append the desired position spec to `--spec` to check it as well. The verification store keeps only the specs passed to the latest verification. The optional JSON export currently fails for some reference results containing Decimal values; omit `--json`.

## Plot scripts

The five Python source files in `outputs/analysis/` are intentionally tracked despite the runtime directory ignore rule. Generated images, logs, datasets, and model weights remain untracked. Plots output PNG only.

- `plot_start_ranges.py`: configured collection rectangles and their intersection.
- `plot_ranges_with_box.py`: side-by-side collection/public-evaluation rectangles with the storage box.
- `plot_separate_ranges.py`: separate images of those two configurations.
- `plot_coverage_1cm.py`: actual episode starts and 1 cm occupied cells, reading the verification store and spec.
- `plot_other_axes.py`: actual lighting samples and instruction counts from the verification store.

The first three scripts contain configuration snapshots; update them if simulation settings change. The lighting plot uses the collection ranges stated above. Chinese labels require `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc` (or edit the font path). Run scripts from the repository root. The storage-box rectangle represents its model bounding box, not its success region.
