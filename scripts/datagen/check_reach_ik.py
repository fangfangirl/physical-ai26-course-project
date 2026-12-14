"""Offline multi-start IK: is the near-base reach failure a mechanical limit of the Franka, or of our diff IK?

Run from the repo root: .venv-sim/bin/python scripts/datagen/check_reach_ik.py [--validate-only | --from-csv]
No simulator. Two answers per target: kinematics only, and with the link collision meshes kept out of the rear
wall and the table. Not checked: self-collision, box/blocks, fingers, path feasibility.
Writes outputs/analysis/ik_reach_check.csv and docs/report_screenshots/ik_reach_check.png.
"""

import csv
import math
import os
import sys
import zlib
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

PI = math.pi
# Franka Panda modified DH (a_{i-1}, alpha_{i-1}, d_i) and joint limits, from the official FCI documentation.
DH = ((0, 0, 0.333), (0, -PI / 2, 0), (0, PI / 2, 0.316), (0.0825, PI / 2, 0),
      (-0.0825, -PI / 2, 0.384), (0, PI / 2, 0), (0.088, PI / 2, 0))
LO = np.array([-2.8973, -1.7628, -2.8973, -3.0718, -2.8973, -0.0175, -2.8973])
HI = np.array([2.8973, 1.7628, 2.8973, -0.0698, 2.8973, 3.7525, 2.8973])
FLANGE = 0.107  # joint7 frame -> flange = panda_hand origin; panda_hand is turned -45 deg about its z
BASE_POS = np.array([3.3, 0.35, 0.28])  # env cfg robot.init_state.pos
BASE_YAW = PI / 2  # env cfg rot (0.707, 0, 0, 0.707)

TABLE_TOP, TABLE_XY, TABLE_R = 0.364, np.array([3.3, 1.1]), 0.612
# Scene USD: wall behind the base, front face y 0.150 (z < 0.75) to 0.160. The recorded arm stops at 0.153-0.155.
WALL_Y = 0.155
# Franka link collision meshes shipped with Isaac Sim's URDF importer (link frames = DH frames).
MESH_DIR = os.path.expanduser("~/.local/share/ov/data/exts/v2/isaacsim.asset.importer.urdf-2.4.31+107.3.3.lx64.r.cp311/"
                              "data/urdf/robots/franka_description/meshes/collision")
GRASP_Z = TABLE_TOP + 0.115
BLOCKS = ("blue", "red", "green")
XY_OFFSET = {"blue": (-0.036, 0.0), "red": (0.0105, 0.0), "green": (-0.006, 0.0155)}


def quat_yaw(w, x, y, z):
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


# task yaw per block: default object yaw + per-object offset, without the +-0.15 rad episode jitter
YAW = {"blue": quat_yaw(0.707, 0, 0, 0.707) + PI / 2,
       "red": quat_yaw(0.26788, -0.2733, 0.65215, 0.65441),
       "green": quat_yaw(0.707, 0, 0, 0.707) + math.radians(18.5)}
JITTER = 0.15
XS = (3.25, 3.30, 3.40, 3.50, 3.60)
YS = tuple(round(0.45 + 0.01 * i, 2) for i in range(31))
RUNS = "outputs/懸停加長測試/run{}.npz"
OUT_CSV = "outputs/analysis/ik_reach_check.csv"
OUT_PNG = "docs/report_screenshots/ik_reach_check.png"
POS_TOL, ANG_TOL = 1e-3, 0.5


def rz(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


R_BASE = rz(BASE_YAW)


def fk(q, flange=FLANGE):
    """Frames in the base frame: hand position, hand rotation, joint axes (7,3), joint origins (7,3)."""
    R, p = np.eye(3), np.zeros(3)
    z, o = np.empty((7, 3)), np.empty((7, 3))
    for i, (a, al, d) in enumerate(DH):
        ca, sa, c, s = math.cos(al), math.sin(al), math.cos(q[i]), math.sin(q[i])
        p = p + R @ np.array([a, -sa * d, ca * d])
        R = R @ np.array([[c, -s, 0], [ca * s, ca * c, -sa], [sa * s, sa * c, ca]])
        z[i], o[i] = R[:, 2], p
    return p + flange * R[:, 2], R @ rz(-PI / 4), z, o


def load_hull(name):
    """Convex hull vertices of a collision STL (ascii or binary)."""
    with open(f"{MESH_DIR}/{name}.stl", "rb") as f:
        b = f.read()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        v = np.array([ln.split()[1:4] for ln in b.decode().splitlines() if ln.strip().startswith("vertex")], float)
    else:
        rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        v = np.frombuffer(b, rec, offset=84)["v"].reshape(-1, 3).astype(float)
    return v[ConvexHull(v).vertices]


HULLS = [load_hull(f"link{i}") for i in range(1, 8)] + [load_hull("hand")]


def link_points(q):
    """World vertices of link1..7 and the hand."""
    R, p, out = np.eye(3), np.zeros(3), []
    for i, ((a, al, d), v) in enumerate(zip(DH, HULLS)):
        ca, sa, c, s = math.cos(al), math.sin(al), math.cos(q[i]), math.sin(q[i])
        p = p + R @ np.array([a, -sa * d, ca * d])
        R = R @ np.array([[c, -s, 0], [ca * s, ca * c, -sa], [sa * s, sa * c, ca]])
        out.append(v @ R.T + p)
    hand_p, hand_R, _, _ = fk(q)
    out.append(HULLS[7] @ hand_R.T + hand_p)
    return [BASE_POS + w @ R_BASE.T for w in out]


def wall_y(q):
    """Lowest world y of any link vertex; below WALL_Y = inside the rear wall."""
    return min(float(w[:, 1].min()) for w in link_points(q))


def collision_free(q):
    w = np.vstack(link_points(q)[1:])
    over = np.linalg.norm(w[:, :2] - TABLE_XY, axis=1) < TABLE_R
    return bool(w[:, 1].min() >= WALL_Y and not (w[over, 2] < TABLE_TOP).any())


def fk_world(q):
    p, R, _, _ = fk(q)
    return BASE_POS + R_BASE @ p, R_BASE @ R


# ---------------------------------------------------------------------------
# IK
# ---------------------------------------------------------------------------
W = 0.2  # weight of orientation residuals against metres


def make_target(pos_w, yaw):
    """Target in the base frame: position, hand x axis (None = yaw free), hand z = down."""
    pt = R_BASE.T @ (np.asarray(pos_w) - BASE_POS)
    xt = None if yaw is None else R_BASE.T @ np.array([math.cos(yaw), math.sin(yaw), 0.0])
    return pt, xt


DOWN = np.array([0.0, 0.0, -1.0])


def residual(q, pt, xt):
    p, R, _, _ = fk(q)
    r = [p - pt, W * (R[:, 2] - DOWN)]
    if xt is not None:
        r.append(W * (R[:, 0] - xt))
    return np.concatenate(r)


def cross_rows(a, b):
    return np.array([a[:, 1] * b[..., 2] - a[:, 2] * b[..., 1],
                     a[:, 2] * b[..., 0] - a[:, 0] * b[..., 2],
                     a[:, 0] * b[..., 1] - a[:, 1] * b[..., 0]])


def jacobian(q, pt, xt):
    p, R, z, o = fk(q)
    J = [cross_rows(z, p - o), W * cross_rows(z, R[:, 2])]
    if xt is not None:
        J.append(W * cross_rows(z, R[:, 0]))
    return np.vstack(J)


def errors(q, pt, xt):
    p, R, _, _ = fk(q)
    if xt is None:
        cos = -R[2, 2]
    else:
        Rt = np.column_stack([xt, np.cross(DOWN, xt), DOWN])
        cos = (np.trace(Rt.T @ R) - 1) / 2
    return np.linalg.norm(p - pt), math.degrees(math.acos(min(1.0, max(-1.0, cos))))


def solve(pos_w, yaw, n, seed, q0=None):
    """n random starts. Returns (solutions (k,7), smallest position error, its angle error)."""
    pt, xt = make_target(pos_w, yaw)
    rng = np.random.default_rng(seed)
    sols, best = [], (math.inf, math.inf)
    for _ in range(n):
        r = least_squares(residual, rng.uniform(LO, HI), jac=jacobian, bounds=(LO, HI), args=(pt, xt),
                          max_nfev=100, ftol=1e-10, xtol=1e-10, gtol=1e-10)
        pe, ae = errors(r.x, pt, xt)
        if pe < POS_TOL and ae < ANG_TOL:
            sols.append(r.x)
        if pe + W * math.radians(ae) < best[0] + W * math.radians(best[1]):
            best = (pe, ae)
    return np.array(sols).reshape(-1, 7), best[0], best[1]


def margin_deg(q):
    return np.degrees(np.minimum(q - LO, HI - q).min(axis=-1))


# ---------------------------------------------------------------------------
# Analytic necessary condition: |shoulder - wrist| depends on q4 only
# ---------------------------------------------------------------------------
SHOULDER = np.array([0.0, 0.0, 0.333])


def shoulder_wrist(q):
    return float(np.linalg.norm(fk(q)[3][5] - SHOULDER))  # O6 = O5


D_MIN = min(shoulder_wrist(np.array([0, 0, 0, q4, 0, 1.5, 0.0])) for q4 in np.linspace(LO[3], HI[3], 2001))


def reach_bound(pos_w, yaw):
    """Largest |shoulder - wrist| any q7 allows with this hand pose. Below D_MIN = mechanically impossible."""
    pt = R_BASE.T @ (np.asarray(pos_w) - BASE_POS)
    o7 = pt - FLANGE * DOWN
    if yaw is None:
        rel = o7 - SHOULDER
        return float(math.hypot(math.hypot(rel[0], rel[1]) + 0.088, rel[2]))
    xt = make_target(pos_w, yaw)[1]
    Rh = np.column_stack([xt, np.cross(DOWN, xt), DOWN])
    best = 0.0
    for q7 in np.linspace(LO[6], HI[6], 2001):
        c, s = math.cos(q7), math.sin(q7)
        T67 = np.array([[c, -s, 0], [0, 0, -1], [s, c, 0]])  # Rx(pi/2) Rz(q7)
        x6 = (Rh @ (T67 @ rz(-PI / 4)).T)[:, 0]
        best = max(best, float(np.linalg.norm(o7 - 0.088 * x6 - SHOULDER)))
    return best


# ---------------------------------------------------------------------------
# Validation against the recorded simulator trajectories
# ---------------------------------------------------------------------------
def validate():
    runs = [dict(np.load(RUNS.format(i))) for i in range(1, 5)]
    q = np.vstack([r["q"][:, :7] for r in runs]).astype(float)
    ee = np.vstack([r["ee"] for r in runs]).astype(float)
    assert (q >= LO - 2e-3).all() and (q <= HI + 2e-3).all(), "recorded q outside the official limits"

    pred = np.array([fk_world(x)[0] for x in q])
    err = np.linalg.norm(pred - ee, axis=1)
    print(f"[validate] {len(q)} frames, nominal base {BASE_POS} yaw 90 deg, flange {FLANGE}: "
          f"mean {err.mean()*1e3:.3f} mm, p99 {np.percentile(err, 99)*1e3:.3f} mm, max {err.max()*1e3:.3f} mm")

    # independent fit of base pose and tool offset (base x,y,z, yaw, tool x,y,z in the joint7 frame)
    frames = [fk(x, flange=0.0) for x in q[::4]]

    def res(v):
        R = rz(v[3])
        return np.concatenate([v[:3] + R @ (p + Rh @ rz(PI / 4) @ v[4:]) - e
                               for (p, Rh, _, _), e in zip(frames, ee[::4])])

    fit = least_squares(res, [3.0, 0.0, 0.0, 1.0, 0, 0, 0.05]).x
    ferr = np.linalg.norm(res(fit).reshape(-1, 3), axis=1)
    print(f"[validate] fitted base {np.round(fit[:3], 4)} yaw {math.degrees(fit[3]):.3f} deg, tool "
          f"{np.round(fit[4:], 4)}: rms {np.sqrt((ferr**2).mean())*1e3:.3f} mm, max {ferr.max()*1e3:.3f} mm")
    assert err.max() < 5e-3, "FK does not reproduce the recorded hand position; no conclusions"

    # orientation: at the end of every approach the hand is down with yaw = task yaw + jitter (|j| <= 0.15)
    block_z, used_yaw = {}, {}
    worst_tilt = worst_jit = 0.0
    for i, r in enumerate(runs, 1):
        for k, name in enumerate(BLOCKS):
            last = np.where(r["event"] == 7 * k + 1)[0][-1]
            _, R = fk_world(r["q"][last, :7].astype(float))
            yaw = math.atan2(R[1, 0], R[0, 0])
            tilt = math.degrees(math.acos(min(1.0, -R[2, 2])))
            jit = math.degrees(math.remainder(yaw - YAW[name], 2 * PI))
            worst_tilt, worst_jit = max(worst_tilt, tilt), max(worst_jit, abs(jit))
            used_yaw[i, name] = yaw
            block_z.setdefault(name, []).append(float(r[f"{name}_block"][last, 2]))
            print(f"[validate] run{i} {name:5s} approach end: tilt {tilt:.2f} deg, yaw {math.degrees(yaw):8.2f}, "
                  f"minus task yaw {jit:+.2f} deg; ee {np.round(r['ee'][last], 3)} block z {block_z[name][-1]:.4f}")
    assert worst_tilt < 3 and worst_jit < math.degrees(JITTER) + 1.5, "orientation convention mismatch"
    block_z = {k: float(np.median(v)) for k, v in block_z.items()}
    print(f"[validate] worst tilt {worst_tilt:.2f} deg, worst |yaw - task yaw| {worst_jit:.2f} deg "
          f"(jitter limit {math.degrees(JITTER):.2f}); settled block z {block_z}")

    # wall: the rest pose penetrates it and is pushed out in one step; afterwards no link ever goes past it
    lowest = min(wall_y(x) for r in runs for x in r["q"][10:, :7].astype(float))
    r0 = runs[0]["q"][:, :7].astype(float)
    print(f"[validate] rear wall: lowest link y at rest pose {wall_y(r0[0]):.4f} (frame 1: {wall_y(r0[1]):.4f}, "
          f"joint2 jumps {r0[1, 1] - r0[0, 1]:+.3f} rad in one step); lowest over all later frames {lowest:.4f}")
    assert lowest > 0.15, "link meshes do not agree with the wall position"
    # Jacobian self-check
    pt, xt = make_target((3.4, 0.7, 0.6), 1.0)
    x = (LO + HI) / 2 + 0.3
    num = np.column_stack([(residual(x + h, pt, xt) - residual(x - h, pt, xt)) / 2e-6 for h in np.eye(7) * 1e-6])
    assert np.abs(num - jacobian(x, pt, xt)).max() < 1e-6, "analytic Jacobian wrong"
    return runs, block_z, used_yaw


# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------
def cases(block_z):
    """(height, label, hand z, yaw or None)."""
    out = []
    for b in BLOCKS:
        hz = block_z[b] + 0.3
        for h, z in (("grasp", GRASP_Z), ("hover", hz)):
            out += [(h, b, z, YAW[b]), (h, f"{b}-jit", z, YAW[b] - JITTER), (h, f"{b}+jit", z, YAW[b] + JITTER)]
        out.append(("hover", f"any@{b}", hz, None))
    out.append(("grasp", "any", GRASP_Z, None))
    return out


def seed_of(*key):
    return zlib.crc32(repr(key).encode())


def run_point(job):
    h, label, z, yaw, x, y = job
    bound = reach_bound((x, y, z), yaw)
    sols, pe, ae = solve((x, y, z), yaw, 200, seed_of(h, label, x, y))
    free = [s for s in sols if collision_free(s)]
    n = 200
    if len(free) < 5 and bound >= D_MIN:  # marginal: many more starts
        more, pe2, ae2 = solve((x, y, z), yaw, 800, seed_of("more", h, label, x, y))
        sols, n = np.vstack([sols, more]), 1000
        free += [s for s in more if collision_free(s)]
        if pe2 < pe:
            pe, ae = pe2, ae2
    row = dict(height=h, case=label, z=round(z, 4), x=x, y=y, starts=n, success=len(sols), free=len(free),
               analytic_possible=int(bound >= D_MIN), best_pos_err_mm=round(pe * 1e3, 3),
               best_ang_err_deg=round(ae, 3), best_margin_deg="", free_margin_deg="", q_free="")
    if len(sols):
        row["best_margin_deg"] = round(float(margin_deg(sols).max()), 2)
    if free:
        m = margin_deg(np.array(free))
        row.update(free_margin_deg=round(float(m.max()), 2), q_free=" ".join(f"{v:.4f}" for v in free[m.argmax()]))
    return row


def min_reach_y(rows, h, label, x, key="success"):
    """Smallest y from which every grid point up to 0.75 is reachable, plus reachable points below it."""
    ok = {r["y"]: int(r[key]) > 0 for r in rows if (r["height"], r["case"], r["x"]) == (h, label, x)}
    lowest = None
    for y in reversed(YS):
        if not ok[y]:
            break
        lowest = y
    return lowest, [y for y in YS if ok[y] and (lowest is None or y < lowest)]


def convergence(pool, rows, cs):
    for key in ("success", "free"):
        jobs = []
        for h, label, z, yaw in cs:
            for x in XS:
                low, _ = min_reach_y(rows, h, label, x, key)
                if low is not None:
                    jobs += [(h, label, z, yaw, x, y, key) for y in (low, round(low - 0.01, 2)) if y in YS]
        res = pool.map(recheck, jobs, chunksize=1)
        was = {(r["height"], r["case"], r["x"], r["y"]): int(r[key]) > 0 for r in rows}
        changed = [(j, k) for j, k in zip(jobs, res) if (k > 0) != was[j[0], j[1], j[4], j[5]]]
        print(f"\n[convergence] {key}: {len(jobs)} boundary points rerun with 1000 new starts: {len(changed)} changed")
        for j, k in changed:
            print(f"  CHANGED {j[0]} {j[1]} x={j[4]} y={j[5]}: now {k}/1000")


def recheck(job):
    h, label, z, yaw, x, y, key = job
    sols = solve((x, y, z), yaw, 1000, seed_of("recheck", h, label, x, y))[0]
    return len(sols) if key == "success" else sum(collision_free(s) for s in sols)


def fmt(q):
    return "[" + " ".join(f"{v:+.3f}" for v in q) + "]"


def describe(tag, q, pos_w, yaw, q_ref=None):
    pt, xt = make_target(pos_w, yaw)
    pe, ae = errors(q, pt, xt)
    extra = "" if q_ref is None else f" |dq|max {math.degrees(np.abs(q - q_ref).max()):.0f} deg"
    print(f"    {tag:24s} q={fmt(q)} err {pe*1e3:.2f} mm {ae:.2f} deg, margin {margin_deg(q):.2f} deg, "
          f"|S-W| {shoulder_wrist(q):.4f}, lowest link y {wall_y(q):.3f}, "
          f"{'free' if collision_free(q) else 'IN WALL/TABLE'}{extra}")


def diff_ik(q, pos_w, yaw, steps=2000):
    """Kinematic replica of the state machine's step (DLS 0.01, delta clamps, joint clamp) toward a fixed target."""
    pt, xt = make_target(pos_w, yaw)
    Rt = np.column_stack([xt, np.cross(DOWN, xt), DOWN])
    for _ in range(steps):
        p, R, z, o = fk(q)
        E = Rt @ R.T
        v = np.array([E[2, 1] - E[1, 2], E[0, 2] - E[2, 0], E[1, 0] - E[0, 1]])
        sin, cos = np.linalg.norm(v) / 2, (np.trace(E) - 1) / 2
        rot = v / (2 * sin) * math.atan2(sin, cos) if sin > 1e-9 else np.zeros(3)
        dx = np.concatenate([(pt - p) * min(1, 0.018 / max(np.linalg.norm(pt - p), 1e-9)),
                             rot * min(1, 0.08 / max(np.linalg.norm(rot), 1e-9))])
        J = np.vstack([cross_rows(z, p - o), z.T])
        q = np.clip(q + J.T @ np.linalg.solve(J @ J.T + 0.01**2 * np.eye(6), dx), LO, HI)
    return q


def recorded_failures(runs, used_yaw):
    """The hover targets the controller missed, rebuilt from the recording (true jittered yaw)."""
    print(f"\n[analytic] min shoulder-wrist distance over the q4 range D_MIN = {D_MIN:.4f} m")
    for i, name in ((3, "red"), (4, "green")):
        r, k = runs[i - 1], BLOCKS.index(name)
        m = np.where(r["event"] == 7 * k)[0]
        end = m[-1]
        block = r[f"{name}_block"][end].astype(float)
        target = block + np.array([*XY_OFFSET[name], 0.3])
        yaw = used_yaw[i, name]
        q = r["q"][:, :7].astype(float)
        stuck = q[end]
        print(f"\n[recorded] run{i} {name}: block {np.round(block, 3)}, hover hand target {np.round(target, 4)}, "
              f"yaw {math.degrees(yaw):.2f} deg, best |S-W| any q7 {reach_bound(target, yaw):.4f} m")
        # these two hovers had a fixed target (no interpolation), so one replica step is comparable to one sim step
        for st in (60, 100, 240, 358):
            j = m[0] + st
            pred = diff_ik(q[j].copy(), target, yaw, steps=1) - q[j]
            print(f"    step {st:3d}: sim/replica joint step, joints 1,2 = "
                  f"{np.round((q[j + 1] - q[j])[:2] / pred[:2], 3)}, lowest link y {wall_y(q[j]):.3f}")
        describe("controller (stuck)", stuck, target, yaw)
        describe("replica from stuck", diff_ik(np.clip(stuck, LO, HI), target, yaw), target, yaw, stuck)
        sols, pe, _ = solve(target, yaw, 1000, seed_of("rec", i))
        free = np.array([s for s in sols if collision_free(s)])
        print(f"    IK: {len(sols)}/1000 starts succeed, {len(free)} of them collision-free")
        dist = np.linalg.norm(sols - stuck, axis=1)
        describe("IK nearest to stuck", sols[dist.argmin()], target, yaw, stuck)
        if not len(free):
            continue
        describe("free: nearest to stuck", free[np.linalg.norm(free - stuck, axis=1).argmin()], target, yaw, stuck)
        describe("free: largest margin", free[margin_deg(free).argmax()], target, yaw, stuck)
        # a straight line in joint space always respects the limits; does it also stay out of the wall and table?
        ok = [all(collision_free(q[m[0]] + a * (s - q[m[0]])) for a in np.linspace(0, 1, 50)) for s in free]
        print(f"    straight joint-space move from the hover start stays collision-free for {sum(ok)}/{len(ok)} "
              f"free solutions")
        for j in (0, 2, 3, 4, 6):
            v = free[:, j]
            print(f"    q{j+1} over free solutions: {v.min():+.2f} .. {v.max():+.2f}, "
                  f"|q{j+1}| min {np.abs(v).min():.2f}  (stuck {stuck[j]:+.2f})")


def replica_check(runs):
    """Replay reach_test.py (-> 0.28 above in 250 steps -> goal, 200 steps) with the replica, which has no collisions."""
    ejected = runs[0]["q"][10, :7].astype(float)  # rest pose after the simulator pushed it out of the wall
    start = fk_world(np.array([0, -PI / 4, 0, -3 * PI / 4, 0, PI / 2, PI / 4]))[0]
    v = []
    for b, x, y, sim_ok, _ in controller_rows():
        goal = np.array([x, y, GRASP_Z])
        q = ejected.copy()
        for step in range(450):
            a = min(step / 249, 1)
            q = diff_ik(q, (1 - a) * start + a * (goal + [0, 0, 0.28]) if step < 250 else goal, YAW[b], steps=1)
        pe, ae = errors(q, *make_target(goal, YAW[b]))
        v.append((pe < 0.02 and ae < 10, sim_ok))
    print(f"\n[replica vs sim reach_test] replica (no collisions) ok {sum(a for a, _ in v)}/{len(v)}, sim ok "
          f"{sum(b for _, b in v)}; both fail {v.count((False, False))}, replica ok but sim failed "
          f"{v.count((True, False))}, replica failed but sim ok {v.count((False, True))}")


def summarize(rows, cs):
    for key, title in (("success", "kinematics only"), ("free", "wall + table respected")):
        print(f"\n[min reachable y, {title}]  '-' = none up to 0.75; 0.45 = grid floor; (+n) = reachable below")
        print(f"{'height':6s} {'case':12s} {'z':>6s} " + " ".join(f"{x:>9.2f}" for x in XS))
        for h, label, z, _ in sorted(cs, key=lambda c: (c[0], c[1])):
            cells = []
            for x in XS:
                low, below = min_reach_y(rows, h, label, x, key)
                cells.append(("-" if low is None else f"{low:.2f}") + (f"(+{len(below)})" if below else ""))
            print(f"{h:6s} {label:12s} {z:6.3f} " + " ".join(f"{c:>9s}" for c in cells))

    print("\n[verdict points] x=3.40 (hand xy = the point)")
    for h, y in (("hover", 0.60), ("hover", 0.64), ("grasp", 0.55), ("grasp", 0.60)):
        print(f"  {h} (3.40, {y:.2f})")
        for r in rows:
            if (r["height"], float(r["x"]), float(r["y"])) == (h, 3.4, y):
                print(f"    {r['case']:12s} z {r['z']} IK {r['success']}/{r['starts']} (margin "
                      f"{r['best_margin_deg'] or '-'}), collision-free {r['free']} (margin "
                      f"{r['free_margin_deg'] or '-'})")


def controller_rows():
    """reach_test.csv (grasp height, task yaw without jitter), same pass rule as when it was analysed."""
    with open("outputs/早期測試/reach_test.csv") as f:
        for r in csv.DictReader(f):
            x, y = round(float(r["x"]), 2), round(float(r["y"]), 2)
            if x in XS and y in YS:
                ok = float(r["pos_err_m"]) < 0.02 and float(r["ang_err_deg"]) < 10
                yield r["yaw_of"].split("_")[0], x, y, ok, r


def compare(rows):
    ik = {(r["case"], r["x"], r["y"]): r for r in rows if r["height"] == "grasp"}
    for key in ("success", "free"):
        tab = {(a, b): 0 for a in (0, 1) for b in (0, 1)}
        for b, x, y, ok, _ in controller_rows():
            tab[int(int(ik[b, x, y][key]) > 0), int(ok)] += 1
        print(f"\n[vs reach_test.csv, grasp, IK criterion '{key}'] IK ok & ctrl ok {tab[1,1]}, IK ok & ctrl FAIL "
              f"{tab[1,0]}, IK fail & ctrl ok {tab[0,1]}, both fail {tab[0,0]}")


def figure(rows, runs):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch, Rectangle

    at = {(r["height"], r["case"], float(r["x"]), float(r["y"])): r for r in rows}
    fill = {"all": "#cde2fb", "some": "#6da7ec", "yaw": "#f0d9a8", "coll": "#d9a0c8", "none": "#8a8984"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 10.4), sharey=True)
    used = set()
    ctrl = {}
    for b, x, y, good, _ in controller_rows():
        ctrl.setdefault((x, y), []).append(good)
    for ax, h, title in ((axes[0], "grasp", "Grasp height (hand z = 0.479 m)"),
                         (axes[1], "hover", "Hover height (hand z = block z + 0.30 m)")):
        other = ["any"] if h == "grasp" else [f"any@{b}" for b in BLOCKS]
        for i, x in enumerate(XS):
            for y in YS:
                n = sum(int(at[h, b, x, y]["free"]) > 0 for b in BLOCKS)
                if n:
                    key = "all" if n == 3 else "some"
                elif any(int(at[h, c, x, y]["free"]) > 0 for c in other):
                    key = "yaw"
                else:
                    key = "coll" if any(int(at[h, c, x, y]["success"]) > 0 for c in [*BLOCKS, *other]) else "none"
                used.add(key)
                ax.add_patch(Rectangle((i - 0.45, y - 0.0046), 0.9, 0.0092, fc=fill[key], ec="none"))
        ax.set_xlim(-0.55, len(XS) - 0.45)
        ax.set_ylim(0.443, 0.757)
        ax.set_xticks(range(len(XS)), [f"{x:.2f}" for x in XS])
        ax.set_xlabel("target x (m)")
        ax.set_title(title, fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("target y (m)   (robot base at y = 0.35, rear window at y = 0.155)")
    for (x, y), v in ctrl.items():
        kw = dict(marker="o", c="#006300") if all(v) else dict(marker="X", c="#b02a2a") if not any(v) \
            else dict(marker="^", c="#0b0b0b")
        axes[0].plot(XS.index(x), y, ms=9, mec="white", ls="", **kw)
    # controller at hover height: every recorded hover end that falls in the plotted area
    for r in runs:
        for k, name in enumerate(BLOCKS):
            end = np.where(r["event"] == 7 * k)[0][-1]
            target = r[f"{name}_block"][end].astype(float) + np.array([*XY_OFFSET[name], 0.3])
            x, y = float(target[0]), float(target[1])
            if not (XS[0] - 0.03 <= x <= XS[-1] + 0.03 and YS[0] <= y <= YS[-1]):
                continue
            err = np.linalg.norm(r["ee"][end] - target)
            col = np.interp(x, XS, range(len(XS)))
            kw = dict(marker="o", c="#006300") if err < 0.02 else dict(marker="X", c="#b02a2a")
            axes[1].plot(col, y, ms=13, mec="white", ls="", **kw)
            axes[1].annotate(f"recorded: {err*100:.0f} cm short", (col, y), textcoords="offset points",
                             xytext=(0, 12), ha="center", fontsize=9,
                             bbox=dict(fc="white", ec="none", alpha=0.9, pad=1.5))
    labels = {"all": "IK collision-free: all 3 blocks (task yaw)", "some": "IK collision-free: 1-2 blocks",
              "yaw": "collision-free only if yaw is changed", "coll": "IK exists, every solution found hits wall/table",
              "none": "no IK solution (joint limits)"}
    handles = [Patch(fc=fill[k], label=v) for k, v in labels.items() if k in used]
    handles += [Line2D([], [], marker="o", ls="", c="#006300", mec="white", ms=9, label="controller: reached"),
               Line2D([], [], marker="^", ls="", c="#0b0b0b", mec="white", ms=9,
                      label="controller: reached with some yaws"),
               Line2D([], [], marker="X", ls="", c="#b02a2a", mec="white", ms=9, label="controller: failed")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=9.5)
    fig.suptitle("Multi-start IK vs. controller (no self-collision or path check)", fontsize=13)
    fig.tight_layout(rect=(0, 0.13, 1, 0.97))
    fig.savefig(OUT_PNG, dpi=130)
    print("saved", OUT_PNG)


def main():
    runs, block_z, used_yaw = validate()
    cs = cases(block_z)
    if "--validate-only" in sys.argv:
        return
    if "--from-csv" in sys.argv:  # reprint tables and redraw without repeating the sweep
        with open(OUT_CSV) as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["x"], r["y"] = float(r["x"]), float(r["y"])
        summarize(rows, cs)
        compare(rows)
        replica_check(runs)
        recorded_failures(runs, used_yaw)
        figure(rows, runs)
        return
    jobs = [(h, label, z, yaw, x, y) for h, label, z, yaw in cs for x in XS for y in YS]
    with Pool(os.cpu_count()) as pool:
        rows = []
        for r in pool.imap(run_point, jobs, chunksize=1):
            rows.append(r)
            if len(rows) % 155 == 0:
                print(f"PROGRESS {len(rows)}/{len(jobs)}", flush=True)
        with open(OUT_CSV, "w", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)
        # the certificate must never contradict a found solution
        assert all(r["analytic_possible"] for r in rows if r["success"]), "analytic bound violated by a solution"
        summarize(rows, cs)
        compare(rows)
        convergence(pool, rows, cs)
    replica_check(runs)
    recorded_failures(runs, used_yaw)
    figure(rows, runs)


if __name__ == "__main__":
    main()
