"""合併阻尼 10 評估的 rollout 紀錄（temporal ensemble），跑 store.py compare。
用法：.venv/bin/python scripts/coverage_compare_damp10.py   （情境跑完後重跑即可更新）"""
import collections, glob, json, os, subprocess

OUT = "outputs/coverage_damp10"
os.makedirs(OUT, exist_ok=True)
SPECS = ["my_specs/pose_12x12_min3.ttl", "my_specs/lighting_5x5_min5.ttl"]
runs = collections.defaultdict(dict)  # model -> {run name: (header, episode lines)}；同一工作重跑時取最新
bad = []
for f in sorted(glob.glob("outputs/rollout/*.jsonl")):
    try:
        lines = open(f).read().splitlines()
        rows = [json.loads(x) for x in lines]
        assert [r["type"] for r in rows].count("header") == 1 and rows[0]["type"] == "header"
    except Exception:
        bad.append(f)
        continue
    ck = rows[0]["checkpoint"]
    if "outputs/eval_damp10/" not in ck or "__te__" not in ck:
        continue
    name = ck.split("outputs/eval_damp10/")[1].split("/")[0]
    runs[name.split("__")[0]][name] = (lines[0], lines[1:])
print("損壞的紀錄檔:", len(bad))
for model in ["new_040000", "base_075000"]:
    merged = f"{OUT}/{model}.jsonl"
    body = [l for _, ls in runs[model].values() for l in ls]
    body = [json.dumps(dict(json.loads(l), episode=i)) for i, l in enumerate(body)]  # 合併後重新編號，否則工具拒收
    open(merged, "w").write("\n".join([next(iter(runs[model].values()))[0]] + body) + "\n")
    print(f"== {model}: {len(runs[model])} 個工作, {len(body)} 集")
    stores = ["toyblocks_wide_v2"] + (["toyblocks_nodwell_v3"] if model.startswith("new") else [])
    for store in stores:
        r = subprocess.run([".venv/bin/python", "scripts/store.py", "compare", "--store", f"stores/{store}", "--spec", *SPECS,
                            "--rollout-log", merged, "--format", "text", "--no-save", "--no-hints"] + ([] if store == "toyblocks_wide_v2" else ["--no-figures"]),
                           capture_output=True, text=True)
        open(f"{OUT}/{model}__vs_{store}.txt", "w").write(r.stdout + r.stderr)
        print(f"-- 參照 {store}")
        print("\n".join(l for l in r.stdout.splitlines() if "In distribution" in l or "success " in l and "distribution" in l or l.startswith("Runs")))
