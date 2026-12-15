"""助教原版示範：下降階段(phase 1)與合爪階段(phase 2) 逐步記錄 panda_hand 高度、控制器目標高度、手傾斜角。
round 0 = 原版 100 步下降；round 1 = 下降延長到 EXT 步，看是「時間到才停」還是「碰到東西停住、目標仍往下」。
用法: python scripts/probe_original_descent.py --num_envs 2 --device cuda:0 --enable_cameras --headless --ext 500"""
import argparse, sys, importlib.util, json
from isaaclab.app import AppLauncher
ap = argparse.ArgumentParser(); ap.add_argument("--num_envs", type=int, default=2); ap.add_argument("--ext", type=int, default=500)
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
names = smm._OBJECT_NAMES; P = smm._PHASES_PER_OBJECT
cap = {}
orig = sm._joint_position_franka_action
def spy(env_, target_pos_w, *a, **k):
    cap["t"] = target_pos_w.clone(); return orig(env_, target_pos_w, *a, **k)
sm._joint_position_franka_action = spy
out = []
with torch.inference_mode():
    for rnd, dur in enumerate((100, args.ext)):
        env.reset(); sm.reset()
        for o in range(len(names)): sm._events_dt[o * P + 1] = dur
        while app.is_running() and not sm.is_episode_done:
            ev, k = sm._event, sm._step_count; ph = ev % P; n = names[sm._current_object_idx]
            sm.pre_step(env); act = sm.get_action(env); env.step(act)
            if ph in (1, 2):
                r = env.scene["robot"]; hp = sm._ee_pos_w(r); q = sm._ee_quat_w(r)
                w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
                zz = 1 - 2 * (x * x + y * y)                     # 手 z 軸與世界 z 的夾角餘弦（朝下 = -1）
                tilt = torch.rad2deg(torch.acos((-zz).clamp(-1, 1)))
                blk = env.scene[n].data.root_pos_w
                for i in range(args.num_envs):
                    out.append(dict(round=rnd, obj=n, env=i, phase=ph, k=k, hand_z=float(hp[i, 2] - blk[i, 2]) * 100,
                                    target_z=float(cap["t"][i, 2] - blk[i, 2]) * 100, tilt=float(tilt[i]),
                                    hand_xy=[float(hp[i, 0] - blk[i, 0]) * 100, float(hp[i, 1] - blk[i, 1]) * 100]))
            sm.advance()
        json.dump(out, open("outputs/original_teacher/descent_probe.json", "w"))
        print("done round", rnd, flush=True)
env.close(); app.close()
