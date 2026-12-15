"""助教原版示範程式（upstream/main，原版起始範圍、讀正確座標）的成功率。
用法: python scripts/measure_original_teacher.py --rounds 4 --num_envs 10 --device cuda:0 --enable_cameras
teacher_sm.py / teacher_cfg.py 由 git show upstream/main:... 放在 outputs/original_teacher/。"""
import argparse, sys, importlib.util, json
from isaaclab.app import AppLauncher
ap = argparse.ArgumentParser(); ap.add_argument("--rounds", type=int, default=4); ap.add_argument("--num_envs", type=int, default=10)
AppLauncher.add_app_launcher_args(ap); args = ap.parse_args()
app = AppLauncher(vars(args)).app
import gymnasium as gym, torch
import simulator.tasks  # noqa
D = "outputs/original_teacher"
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m
cfgm = load("simulator.tasks.toy_blocks_collection.teacher_cfg", f"{D}/teacher_cfg.py")
smm = load("simulator.datagen.state_machine.teacher_sm", f"{D}/teacher_sm.py")
cls = [v for k, v in vars(cfgm).items() if k.endswith("EnvCfg") and isinstance(v, type) and v.__module__ == cfgm.__name__][0]
cfg = cls(); cfg.scene.num_envs = args.num_envs; cfg.sim.device = args.device; cfg.seed = 42
cfg.use_teleop_device("keyboard"); cfg.recorders = None
cfg.terminations.time_out = None; cfg.terminations.success = None
env = gym.make("HCIS-ToyBlocksCollection-SingleArm-v0", cfg=cfg).unwrapped
if hasattr(env, "initialize"): env.initialize()
sm = smm.ToyBlocksCollectionStateMachine(); sm.setup(env)
names = smm._OBJECT_NAMES
def pos(n): return (env.scene[n].data.root_pos_w - env.scene.env_origins).clone()
eps = []
with torch.inference_mode():
    for r in range(args.rounds):
        env.reset(); sm.reset()
        start, lifted, push = {}, {}, {}
        while app.is_running() and not sm.is_episode_done:
            ev, k = sm._event, sm._step_count; phase = ev % smm._PHASES_PER_OBJECT; n = names[sm._current_object_idx]
            if phase == 1 and k == 0: start[n] = pos(n)        # 下降前的積木位置
            sm.pre_step(env); env.step(sm.get_action(env))
            if k == sm._events_dt[ev] - 1:
                if phase == 2: push[n] = (pos(n) - start[n])[:, :2].norm(dim=1) * 100
                if phase == 3: lifted[n] = (pos(n)[:, 2] - start[n][:, 2]) > 0.05
            sm.advance()
        box = pos(smm._STORAGE_BOX_NAME)
        for n in names:                                      # 任務評分條件 toys_in_box
            d = pos(n) - box
            lifted[n + "_in"] = ((d[:, 0] > -0.0932) & (d[:, 0] < 0.0959) & (d[:, 1] > -0.1425) & (d[:, 1] < 0.1332) & (d[:, 2] > 0) & (d[:, 2] < 0.11))
        for i in range(args.num_envs):
            eps.append({n: dict(start_xy=start[n][i, :2].tolist(), lifted=bool(lifted[n][i]), in_box=bool(lifted[n + "_in"][i]),
                                push_cm=float(push[n][i])) for n in names})
        json.dump(eps, open(f"{D}/result.json", "w"), indent=1)
        N = len(eps)
        print(f"RESULT episodes={N} all3={sum(all(e[n]['in_box'] for n in names) for e in eps)} " +
              " ".join(f"{n}:lift={sum(e[n]['lifted'] for e in eps)},box={sum(e[n]['in_box'] for e in eps)},push={sorted(e[n]['push_cm'] for e in eps)[N//2]:.1f}" for n in names), flush=True)
env.close(); app.close()
