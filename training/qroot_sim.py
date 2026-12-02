#!/usr/bin/env python3
"""Run upstream Open_Duck_Playground with Qroot's servo profile (training/servo_model.py).

Upstream loads its robot XML from an in-memory assets dict; this swaps in the rewritten XML
and the matching joint speed limit, then runs the upstream entry point unchanged.

    python training/qroot_sim.py check                         # print the model the sim will use
    python training/qroot_sim.py train --task flat_terrain_backlash --num_timesteps 50000000 ...
    python training/qroot_sim.py view -o policy.onnx           # upstream MuJoCo viewer
    python training/qroot_sim.py gate -o policy.onnx [--push]  # headless 60 s walk test (gate 1)

Profile: --servo sts3235 (default) or sts3215 (upstream, for A/B), or env QROOT_SERVO.
Runs from upstream/Open_Duck_Playground (its scripts use relative paths); this script cds there.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from contextlib import ExitStack
from pathlib import Path
from queue import SimpleQueue

HERE = Path(__file__).resolve().parent
PG = HERE.parent / "upstream" / "Open_Duck_Playground"
SCENE = "playground/open_duck_mini_v2/xmls/scene_flat_terrain_backlash.xml"
REFERENCE = "playground/open_duck_mini_v2/data/polynomial_coefficients.pkl"

sys.path.insert(0, str(HERE))
import servo_model

# Gate 1 command schedule: (seconds, [vx, vy, wz]), limits as in upstream joystick.py.
SCHEDULE = [
    (5, [0.0, 0.0, 0.0]),
    (12, [0.15, 0.0, 0.0]),
    (8, [-0.15, 0.0, 0.0]),
    (8, [0.0, 0.2, 0.0]),
    (8, [0.0, -0.2, 0.0]),
    (7, [0.0, 0.0, 1.0]),
    (7, [0.0, 0.0, -1.0]),
    (5, [0.0, 0.0, 0.0]),
]
FALL_UPRIGHT = 0.5  # trunk z-axis . world z below this (tilt > 60 deg) counts as a fall


def install(
    profile: servo_model.ServoProfile,
    payload_kg: float = 0.0,
    payload_at=(0.0, 0.0, 0.0),
    payload_body=servo_model.TRUNK,
    payloads=(),
    visuals=None,
) -> None:
    """Patch upstream modules in place so every model they load uses ``profile`` (+ payload)."""
    os.chdir(PG)
    sys.path.insert(0, str(PG))
    from playground.open_duck_mini_v2 import base, joystick

    upstream_get_assets = base.get_assets
    changes = list(payloads)
    if payload_kg:
        changes.insert(0, servo_model.Payload(payload_body, payload_kg, tuple(payload_at)))

    def get_assets():
        assets = upstream_get_assets()
        for name in servo_model.ROBOT_XMLS:
            xml = servo_model.apply(assets[name].decode(), profile)
            if changes:
                xml = servo_model.add_payloads(xml, changes)
            if visuals:
                xml = add_visuals(xml, visuals)
            assets[name] = xml.encode()
        return assets

    base.get_assets = get_assets  # base.py and mujoco_infer_base.py look it up at call time

    vmax = servo_model.max_motor_velocity(profile)
    upstream_default_config = joystick.default_config

    def default_config():
        cfg = upstream_default_config()
        cfg.max_motor_velocity = vmax
        return cfg

    joystick.default_config = default_config
    # Joystick(config=default_config()) was evaluated at import: patch that instance too.
    for default in joystick.Joystick.__init__.__defaults__:
        if hasattr(default, "max_motor_velocity"):
            default.max_motor_velocity = vmax


def zero_foot_contacts() -> None:
    """Qroot has no foot switches: the robot always feeds [0, 0] as the two contact inputs
    (robot/board_shims.py NoFeetContacts). Feed the policy the same in training and in the gate/viewer.
    Rewards and termination still use the true sim contacts. Call after install()."""
    from playground.open_duck_mini_v2 import joystick, mujoco_infer_base

    if getattr(joystick.Joystick._get_obs, "_qroot_zero_contacts", False):
        return
    upstream_get_obs = joystick.Joystick._get_obs

    def _get_obs(self, data, info, contact):
        return upstream_get_obs(self, data, info, joystick.jp.zeros_like(contact))

    _get_obs._qroot_zero_contacts = True
    joystick.Joystick._get_obs = _get_obs
    mujoco_infer_base.MJInferBase.get_feet_contacts = lambda self, data: (False, False)


def add_visuals(xml: str, spec: dict) -> str:
    """Add massless, non-colliding local-frame boxes for a visible packaging comparison."""
    import numpy as np

    root = ET.fromstring(xml)
    trunk = root.find(f".//body[@name='{servo_model.TRUNK}']")
    if spec.get("transparent_trunk"):
        for geom in trunk.findall("geom"):
            if geom.get("class") == "visual":
                geom.set("rgba", "0.6 0.65 0.7 0.15")
    for box in spec.get("boxes", []):
        body = root.find(f".//body[@name='{box['body']}']")
        if body is None:
            raise ValueError(f"unknown visual body {box['body']!r}")
        pos, size, rgba = (np.asarray(box[k], dtype=float) for k in ("pos", "size", "rgba"))
        if pos.shape != (3,) or size.shape != (3,) or rgba.shape != (4,):
            raise ValueError("visual position/size must have 3 values; rgba must have 4")
        if not all(np.isfinite(x).all() for x in (pos, size, rgba)) or np.any(size <= 0):
            raise ValueError("visual values must be finite; dimensions must be positive")
        ET.SubElement(
            body,
            "geom",
            name=box["name"],
            type="box",
            pos=servo_model._fmt(pos),
            size=servo_model._fmt(size / 2),
            rgba=servo_model._fmt(rgba),
            mass="0",
            contype="0",
            conaffinity="0",
            group="1",
        )
    return ET.tostring(root, encoding="unicode")


def apply_gate_push(data, address, magnitude, heading):
    """Match the existing training/gate kick: SET world planar velocity, do not add force."""
    import numpy as np

    data.qvel[address : address + 2] = magnitude * np.array([np.cos(heading), np.sin(heading)])


def cmd_check(profile, _args) -> int:
    import mujoco
    import numpy as np
    from playground.open_duck_mini_v2 import base, joystick

    print(servo_model.describe(profile))
    for scene in ("scene_flat_terrain.xml", "scene_flat_terrain_backlash.xml"):
        text = (PG / "playground/open_duck_mini_v2/xmls" / scene).read_text()
        m = mujoco.MjModel.from_xml_string(text, assets=base.get_assets())
        dofs = [m.jnt_dofadr[m.actuator_trnid[i, 0]] for i in range(m.nu)]
        print(
            f"  {scene:34s} kp={sorted(set(np.round(m.actuator_gainprm[:, 0], 3)))} "
            f"force={sorted(set(np.round(m.actuator_forcerange[:, 1], 3)))} "
            f"armature={sorted(set(np.round(m.dof_armature[dofs], 4)))} mass={m.body_mass.sum():.3f} kg"
        )
    print(f"  joystick max_motor_velocity={joystick.default_config().max_motor_velocity:.3f} rad/s")
    return 0


def cmd_train(_profile, args) -> int:
    from playground.open_duck_mini_v2 import runner

    sys.argv = ["runner.py", *args.rest]
    runner.main()
    return 0


def _infer(profile, onnx: str):
    from playground.open_duck_mini_v2.mujoco_infer import MjInfer

    sim = MjInfer(SCENE, REFERENCE, onnx, standing=False)
    sim.max_motor_velocity = servo_model.max_motor_velocity(profile)
    return sim


def cmd_view(profile, args) -> int:
    _infer(profile, args.onnx).run()
    return 0


def cmd_gate(profile, args) -> int:
    with ExitStack() as stack:
        return _run_gate(profile, args, stack)


def _run_gate(profile, args, stack) -> int:
    import mujoco
    import numpy as np
    from playground.open_duck_mini_v2 import mujoco_infer

    sim = _infer(profile, args.onnx)
    m, d = sim.model, sim.data
    trunk = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, servo_model.TRUNK)
    ctrl_dt = sim.sim_dt * sim.decimation
    period = sim.PRM.nb_steps_in_period
    rng = np.random.default_rng(args.seed)
    push_every = round(args.push_interval / ctrl_dt)
    if push_every < 1:
        raise ValueError("push interval must be at least one policy control step")
    events = SimpleQueue()
    viewer = None
    if args.viewer:
        import mujoco.viewer

        viewer = stack.enter_context(mujoco.viewer.launch_passive(m, d, key_callback=events.put))
        viewer.cam.distance = 1.0
        print("Viewer: P = seeded random kick; I/K = world +/-X; J/L = world +/-Y; Space = pause.", flush=True)
        print("Directional keys act only with --manual-push. Close the window to abort.", flush=True)
    paused = False

    t_end = np.cumsum([s for s, _ in SCHEDULE])
    n_ctrl = round(float(t_end[-1]) / ctrl_dt)
    seg_v = {i: [] for i in range(len(SCHEDULE))}
    min_upright, pushes = 1.0, 0
    torque_use = []  # |actuator force| / force limit, per control step
    limit = m.actuator_forcerange[:, 1]
    failed = False
    for k in range(n_ctrl):
        tick = time.monotonic()
        heading = None
        while True:
            while not events.empty():
                key = events.get()
                if key == 32:
                    paused = not paused
                elif args.manual_push and not paused:
                    if key == 80:
                        heading = rng.uniform(0, 2 * np.pi)
                    elif key in (73, 75, 74, 76):
                        heading = {73: 0.0, 75: np.pi, 74: np.pi / 2, 76: -np.pi / 2}[key]
            if viewer and not viewer.is_running():
                print("ABORTED: viewer closed before the sequence finished")
                return 2
            if not paused:
                break
            viewer.sync()
            time.sleep(0.01)
            tick = time.monotonic()
        t = k * ctrl_dt
        seg = int(np.searchsorted(t_end, t, side="right"))
        sim.commands[:3] = SCHEDULE[seg][1]
        if args.push and k > 0 and k % push_every == 0:
            heading = rng.uniform(0, 2 * np.pi)
        if heading is not None:
            apply_gate_push(d, sim._floating_base_qvel_addr, args.push_mag, heading)
            pushes += 1
            print(
                f"PUSH t={t:.2f}s set world vx/vy, heading={np.degrees(heading):.1f} deg, speed={args.push_mag:.3f} m/s",
                flush=True,
            )

        sim.imitation_i = (sim.imitation_i + sim.phase_frequency_factor) % period
        a = sim.imitation_i / period * 2 * np.pi
        sim.imitation_phase = np.array([np.cos(a), np.sin(a)])
        action = sim.policy.infer(sim.get_obs(d, sim.commands))
        sim.last_last_last_action = sim.last_last_action.copy()
        sim.last_last_action = sim.last_action.copy()
        sim.last_action = action.copy()
        targets = sim.default_actuator + action * sim.action_scale
        if mujoco_infer.USE_MOTOR_SPEED_LIMITS:
            step = sim.max_motor_velocity * ctrl_dt
            targets = np.clip(targets, sim.prev_motor_targets - step, sim.prev_motor_targets + step)
            sim.prev_motor_targets = targets.copy()
        sim.motor_targets = targets
        d.ctrl = targets.copy()
        for _ in range(sim.decimation):
            mujoco.mj_step(m, d)
        if viewer:
            viewer.sync()
            time.sleep(max(0, ctrl_dt - (time.monotonic() - tick)))

        torque_use.append(np.abs(d.actuator_force) / limit)
        upright = d.xmat[trunk].reshape(3, 3)[2, 2]
        min_upright = min(min_upright, upright)
        if upright < FALL_UPRIGHT:
            print(f"FAIL: fell at t={t:.1f}s (segment {seg}, cmd {SCHEDULE[seg][1]})")
            failed = True
            break
        # body-frame planar velocity + yaw rate, for command tracking
        rot = d.xmat[trunk].reshape(3, 3)
        v = rot.T @ d.cvel[trunk][3:]  # cvel is [ang, lin] in world orientation at the body com
        w = rot.T @ d.cvel[trunk][:3]
        seg_v[seg].append([v[0], v[1], w[2]])

    print(
        f"{profile.name}: {'fell' if failed else 'no fall'} over {(k + 1) * ctrl_dt:.2f} s "
        f"({pushes} pushes of {args.push_mag} m/s), min upright {min_upright:.2f}"
    )
    print("  segment  cmd [vx vy wz]          mean [vx vy wz]")
    for i, (_, c) in enumerate(SCHEDULE):
        if not seg_v[i]:
            continue
        mean = np.mean(seg_v[i][len(seg_v[i]) // 3 :], axis=0)  # skip the transient
        print(f"  {i:7d}  {c!s:24s} [{mean[0]:+.3f} {mean[1]:+.3f} {mean[2]:+.3f}]")
    use = np.array(torque_use)
    p95 = np.percentile(use, 95, axis=0)
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
    top = np.argsort(p95)[::-1][:4]
    print(
        "  torque use (p95 / max of limit): " + ", ".join(f"{names[i]} {p95[i]:.0%}/{use[:, i].max():.0%}" for i in top)
    )
    print("FAIL" if failed else "PASS")
    if viewer:
        print("Sequence finished. Close the viewer to return to the terminal.", flush=True)
        while viewer.is_running():
            viewer.sync()
            time.sleep(0.02)
    return int(failed)


def _env_var(name: str, default: str | None = None) -> str | None:
    """QROOT_<name> from the environment; the old JERO_<name> still works."""
    return os.environ.get(f"QROOT_{name}", os.environ.get(f"JERO_{name}", default))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--servo", choices=sorted(servo_model.PROFILES), default=_env_var("SERVO", "sts3235"))
    p.add_argument(
        "--foot-contacts",
        choices=("zero", "real"),
        default=_env_var("FOOT_CONTACTS", "zero"),
        help="policy input: 'zero' = no foot switches, as on Qroot (default); 'real' = upstream sim contacts",
    )
    p.add_argument("--payload-kg", type=float, default=0.0, help="extra rigid mass on the trunk (kg)")
    p.add_argument(
        "--payload-at",
        type=float,
        nargs=3,
        default=(0.0, 0.0, 0.0),
        metavar=("X", "Y", "Z"),
        help="payload offset from the body's centre of mass, metres, trunk axes (x forward, y left, z up)",
    )
    p.add_argument("--payload-body", default=servo_model.TRUNK, help="e.g. trunk_assembly (default), head_assembly")
    p.add_argument(
        "--payload",
        nargs=5,
        action="append",
        default=[],
        metavar=("BODY", "KG", "X", "Y", "Z"),
        help="repeat for simultaneous signed mass changes; offsets from pre-payload CoM in trunk axes",
    )
    p.add_argument("--payload-file", type=Path, help="JSON list of body, kg, offset and optional size (metres)")
    p.add_argument("--visuals-file", type=Path, help="Massless local-frame box overlays for visual comparison")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    t = sub.add_parser("train", help="upstream runner.py; remaining args are passed through")
    t.add_argument("rest", nargs=argparse.REMAINDER)
    v = sub.add_parser("view")
    v.add_argument("-o", "--onnx", required=True)
    g = sub.add_parser("gate")
    g.add_argument("-o", "--onnx", required=True)
    g.add_argument("--push", action="store_true", help="kick the base like training does")
    g.add_argument("--push-mag", type=float, default=0.5, help="m/s (training samples 0.1-1.0)")
    g.add_argument("--push-interval", type=float, default=6.0, help="s")
    g.add_argument("--seed", type=int, default=0)
    g.add_argument("--viewer", action="store_true", help="show the gate in real time")
    g.add_argument("--manual-push", action="store_true", help="use P/I/J/K/L in the viewer for kicks")
    args = p.parse_args()
    try:
        payloads = [servo_model.Payload(row[0], float(row[1]), tuple(map(float, row[2:]))) for row in args.payload]
        if args.payload_file:
            payloads.extend(servo_model.Payload(**row) for row in json.loads(args.payload_file.read_text()))
        visuals = json.loads(args.visuals_file.read_text()) if args.visuals_file else None
    except (ValueError, TypeError, OSError) as exc:
        p.error(f"invalid payload: {exc}")
    if args.cmd == "gate" and (args.push_interval <= 0 or args.push_mag < 0):
        p.error("push interval must be positive and magnitude nonnegative")
    if args.cmd == "gate" and args.manual_push and (not args.viewer or args.push):
        p.error("--manual-push requires --viewer and cannot be combined with automatic --push")

    profile = servo_model.PROFILES[args.servo]
    if getattr(args, "onnx", None):
        args.onnx = str(Path(args.onnx).resolve())  # before install() changes directory
    print(f"servo profile: {servo_model.describe(profile)}", file=sys.stderr)
    if args.payload_kg:
        print(
            f"payload: {args.payload_kg * 1000:.0f} g on {args.payload_body}, {list(args.payload_at)} m from its CoM",
            file=sys.stderr,
        )
    for payload in payloads:
        print(f"payload: {payload}", file=sys.stderr)
    install(profile, args.payload_kg, args.payload_at, args.payload_body, payloads, visuals)
    if args.foot_contacts == "zero":
        zero_foot_contacts()
        print("foot contacts: zeroed in the policy observation (no foot switches)", file=sys.stderr)
    return {"check": cmd_check, "train": cmd_train, "view": cmd_view, "gate": cmd_gate}[args.cmd](profile, args)


if __name__ == "__main__":
    sys.exit(main())
