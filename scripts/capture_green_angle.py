"""圖 6：三個版本的示範程式，同樣三個綠色起始位置，合爪前的手腕相機畫面（事後在模擬器重跑）。
用法: python scripts/capture_green_angle.py --device cuda:0 --enable_cameras --headless
sm_22/90/185.py 放在 outputs/green_angle_same_pos/（upstream/main、dcf7add、目前版本）。"""
import argparse, sys, importlib.util, json
from isaaclab.app import AppLauncher
ap = argparse.ArgumentParser(); AppLauncher.add_app_launcher_args(ap); args = ap.parse_args()
app = AppLauncher(vars(args)).app
import gymnasium as gym, torch
from PIL import Image
import simulator.tasks  # noqa
D = "outputs/green_angle_same_pos"
POS = [(3.25, 0.95), (3.58, 0.84), (3.40, 0.72)]                        # 綠色起始 (x, y)
AWAY = {"blue_block": (3.22, 0.50), "red_block": (3.62, 0.50)}         # 另外兩顆移開
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m
cfgm = load("simulator.tasks.toy_blocks_collection.teacher_cfg", "outputs/original_teacher/teacher_cfg.py")
cls = [v for k, v in vars(cfgm).items() if k.endswith("EnvCfg") and isinstance(v, type) and v.__module__ == cfgm.__name__][0]
cfg = cls(); cfg.scene.num_envs = len(POS); cfg.sim.device = args.device; cfg.seed = 42
cfg.use_teleop_device("keyboard"); cfg.recorders = None
cfg.terminations.time_out = None; cfg.terminations.success = None
env = gym.make("HCIS-ToyBlocksCollection-SingleArm-v0", cfg=cfg).unwrapped
if hasattr(env, "initialize"): env.initialize()
def place():
    ids = torch.arange(env.num_envs, device=env.device)
    for name in ("green_block", "blue_block", "red_block"):
        obj = env.scene[name]; st = obj.data.default_root_state.clone()
        xy = torch.tensor(POS if name == "green_block" else [AWAY[name]] * len(POS), device=env.device, dtype=st.dtype)
        st[:, :3] += env.scene.env_origins; st[:, :2] = env.scene.env_origins[:, :2] + xy
        obj.write_root_pose_to_sim(st[:, :7], ids); obj.write_root_velocity_to_sim(torch.zeros_like(st[:, 7:]), ids)
def green(): return (env.scene["green_block"].data.root_pos_w - env.scene.env_origins).clone()
out = {}
with torch.inference_mode():
    for v in ("22", "90", "185"):
        smm = load(f"simulator.datagen.state_machine.sm_{v}", f"{D}/sm_{v}.py")
        smm._OBJECT_NAMES = ("green_block", "blue_block", "red_block")     # 綠色先夾，三版都從同一姿勢出發
        smm._GRIPPER_DOWN_YAW_OFFSET_RANGE = (0.0, 0.0)                    # 關掉隨機角度
        sm = smm.ToyBlocksCollectionStateMachine(); sm.setup(env); env.reset(); sm.reset(); place()
        start = None
        while app.is_running() and sm._event < 4:
            ev, k = sm._event, sm._step_count; phase = ev % smm._PHASES_PER_OBJECT
            if phase == 1 and k == 0: start = green()
            sm.pre_step(env); env.step(sm.get_action(env))
            if k == sm._events_dt[ev] - 1 and phase in (1, 2, 3):
                p = green()
                if phase == 1:
                    for i in range(len(POS)):
                        Image.fromarray(env.scene["wrist"].data.output["rgb"][i, ..., :3].cpu().numpy()).save(f"{D}/{v}_p{i}.png")
                    out[v] = dict(start_xy=start[:, :2].tolist())
                if phase == 2: out[v]["push_cm"] = ((p - start)[:, :2].norm(dim=1) * 100).tolist()
                if phase == 3: out[v]["lifted"] = ((p[:, 2] - start[:, 2]) > 0.05).tolist()
            sm.advance()
        json.dump(out, open(f"{D}/result.json", "w"), indent=1)
        print("RESULT", v, out[v], flush=True)
env.close(); app.close()
