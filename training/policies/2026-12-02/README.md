# Qroot walking policies, 2026-12-02

Three policies trained with the training fixes on this branch (pinned env, randomization on the right bodies, IMU delay on the policy's IMU inputs). Each was trained for 300M steps on an A100-80GB, about 1 hour per run. **v1 has the best gate results so far.**

| File | What | sha256 |
|---|---|---|
| `qroot_A_imu_delay.onnx` | **Policy A**: all fixes, IMU delay 0–2 control steps (0–40 ms) on gyro/accel | `00199b60921ea11eb36de441b7b4d5f505df542b3d4ef3907d3cf0b8384d154a` |
| `qroot_B_no_delay.onnx` | **Policy B**: all fixes, no IMU delay | `6215462210cf376beb66f4161d7bbd0bb5c5a1d428e9cef2e016719cf9f36c77` |
| `qroot_v1_no_delay_servo20.onnx` | **v1**: policy B's setup plus each servo's force limit randomized ×U(0.8, 1.2) per episode (`--servo-force-dr 0.2`) | `1b3cc905170a2bc6af3402cf1463d60a7af8f6df18d45a4fc7b24c0ff1fc05ef` |
| `A_run_info.txt`, `B_run_info.txt`, `v1_run_info.txt` | commit, task, steps, servo, payload sha256, GPU, library versions, start/finish times | |
| `payload.json` | the mass file all three were trained on (identical to `training/payloads/qroot_v2.json`, 3.150 kg) | |

Common settings: `flat_terrain_backlash`, `joystick` env, STS3235 profile, foot contacts zeroed, `--dr qroot`. The run_info files say `qroot_commit=9392435` because the fixes were applied on top of that commit, uncommitted, during training. v1's `training_lock_sha256` differs from A and B because tensorboard was added to the lock in between; the training libraries are the same versions. The code is the same as this branch's training commits, which have since been rebased onto `rb3gen2` (`jero_sim.py` is now `qroot_sim.py`).

## Gate results (handoff §4.4, 16 seeds, 60 s schedule)

| Policy | No push | 0.3 m/s pushes | +10 % masses | −10 % masses | 0.5 m/s pushes |
|---|---|---|---|---|---|
| Upstream `BEST_WALK_ONNX_2` (baseline) | PASS | 8/16 | 10/16 | 10/16 | 2/16 |
| **A**: IMU delay 0–2 steps | PASS | **16/16** | **16/16** | **16/16** | 2/16 |
| **B**: no IMU delay | PASS | 15/16 | 16/16 | 15/16 | 13/16 |
| **v1**: no IMU delay, servo force ±20 % | PASS | **16/16** | **16/16** | **16/16** | **15/16** |

These were all run in the same script, on the A100's CPU. The handoff's baseline line for the 0.3 m/s pushes says 9 of 16; that run was on a Mac. MuJoCo results can differ by a seed or so between machines.

Command tracking (policy A, no-push run): forward 0.115 of 0.15 m/s, strafe +0.156 / −0.080 of ±0.2 m/s, turn 0.84 / −0.81 of ±1 rad/s. It drifts about 0.1 rad/s in yaw while walking forward and back.

## Not tested yet

- The viewer check (needs a display): `uv run --project training python training/qroot_sim.py --payload-file training/payloads/qroot_v2.json view -o training/policies/2026-12-02/qroot_v1_no_delay_servo20.onnx`
- Anything on the real robot.
- The real IMU delay on the RB3. If it's well under 20 ms, v1 or B match the robot better; A is trained for 0–40 ms.
- Command tracking for B and v1 (only A's was measured).

## Deploy

```bash
training/deploy_policy.sh training/policies/2026-12-02/qroot_v1_no_delay_servo20.onnx <user>@<robot-ip>
```

The script keeps the previous policy as a rollback. Suggested order on the stand: v1, then B, then A, then the upstream policy for comparison.
