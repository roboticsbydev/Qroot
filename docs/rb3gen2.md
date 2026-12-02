# Running Qroot on the Qualcomm RB3 Gen 2 (instead of the Pi Zero 2 W)

Branch `main` (the Pi Zero version is on `pi-zero`). The RB3 Gen 2 (QCS6490) takes the Pi Zero's place as the robot computer: it runs
the same 50 Hz walk (upstream policy loop, `robot/qroot_walk.py`), talks to the servos through the
same Pico bridge, and pairs with the same PS4 pad. Only the Raspberry Pi specific parts change.

## What changes and what doesn't

| Part | Pi Zero 2 W | RB3 Gen 2 |
|---|---|---|
| Walk loop, policy, Wi-Fi link, PS4 mapping | `qroot_walk.py` | **same** |
| Servo bus | Pico on the Pi's only USB data port | **Pico on a USB-A port**, same firmware, same `/dev/ttyACM0` (stable name `/dev/qroot-servo`) |
| Servo IO | `robot/feetech_io.py` | **same** (rustypot not needed) |
| IMU | MPU9250 board on the Pi's I2C (3.3 V) | **the RB3's own ICM-42688** through Qualcomm's sensor hub (`robot/imu_qsh.py`, `"backend": "qsh"`). No IMU board, no wiring. An MPU board over I2C still works as a fallback (`tools/imu_check.py`) |
| Foot switches | none fitted: `--feet none` is the default on both boards | same (`gpiod` available if switches are ever added) |
| Launch | `robot/qroot.sh` | **same** `robot/qroot.sh` (detects the board) |
| Voice | (none) | **`brain/voice.py`**: jero-speech events -> skills -> link; ElevenLabs voice, Piper offline fallback |
| Camera | (none) | RealSense D455 on the head (USB-C): `brain/eyes.py` dashboard + head-follow |
| Eyes, antennas, projector | upstream, Pi GPIO | disabled (stand-ins raise if enabled) |
| OS | Raspberry Pi OS | **Ubuntu** (aarch64) |
| Setup | `robot/setup_pi.sh` | **`robot/setup_rb3.sh`** |
| Power | 5 V from a buck converter | **12 V straight from the 3S pack** (no buck) |

`qroot_walk.py` detects the board (`/proc/device-tree/model`): on anything that isn't a Raspberry
Pi it installs the board shims, and requires `--imu mpu6050`. Force it with `--board other`.

## Wiring

> **Check the RB3 Gen 2 hardware docs before connecting anything to its expansion headers.**
> 96Boards-style low-speed connectors run their GPIO and I2C at **1.8 V**. A 3.3 V breakout (such as the old MPU9250 fallback)
> has 3.3 V pull-ups on SDA/SCL: wired straight on, it would push 3.3 V into 1.8 V pins.

| Signal | Connect | Notes |
|---|---|---|
| Servo bus | Pico USB → RB3 **USB-A** | Pico powered by USB; its GND also to the servo supply GND (star point at the battery −) |
| IMU | nothing to wire: the RB3's onboard ICM-42688 (the board is the IMU mount: rigid, flat, square to the robot) | fallback only: an MPU board needs a 1.8 V ↔ 3.3 V level shifter on the RB3's I2C |
| Foot switches | not fitted | the policy reads both feet as "not touching" (sim: walks, weaker push recovery; retrain with contacts zeroed after the event) |
| RealSense | head, USB-C cable through the 4 neck/head joints with slack | ~90 g on the head; route the cable so it can't drag on the head servos |
| Power | 3S pack → RB3 DC input (12 V) | **check the RB3's input voltage range**: a full 3S pack is 12.6 V |
| PS4 pad | Bluetooth (onboard) | same pairing as on the Pi |

## Setup (on the RB3, Ubuntu)

```bash
git clone -b rb3gen2 https://github.com/roboticsbydev/Qroot ~/Qroot
~/Qroot/robot/setup_rb3.sh          # packages, Python env, runtime @376de65, policy, key, Bluetooth, udev
# log out and back in (new groups: dialout, i2c, input)
```

It installs the runtime with `--no-deps` (its dependency list pulls Pi-only Adafruit GPIO and
pypot) plus only what the walk uses: numpy, onnxruntime, scipy, pygame, smbus2, and optionally
rustypot and gpiod.
The walk's Python environment is `~/.virtualenvs/qroot-runtime` (`~/.bashrc` activates it).

**Upgrading a robot set up under the old name (Jero):** `cd ~/Qroot && git pull`, then run
`robot/setup_rb3.sh` again. Its first step moves the old names over and prints what it moved:
`~/.config/jero`, `~/.cache/jero`, `~/jero-logs`, `~/jero-photos` become the `qroot` ones, the deployed
policy links become `~/qroot_policy.onnx` / `~/qroot_policy.prev.onnx`, `/etc/default/jero-walk` becomes
`/etc/default/qroot-walk` (`QROOT_WALK_ARGS`), the `jero-walk` / `jero-bt-connectable` services and
the `/dev/jero-servo` udev rule are replaced by the `qroot` ones. The walk gets a fresh environment
in `~/.virtualenvs/qroot-runtime`; delete `~/.virtualenvs/open-duck-mini-runtime` once it walks. Re-plug
the Pico (or reboot) so `/dev/qroot-servo` appears, and run `robot/setup_vision.sh` again for
`~/.virtualenvs/qroot-vision` (then `rm -rf ~/.virtualenvs/jero-vision`). The old `JERO_*`
environment variables are still read; set `QROOT_*` from now on.

## Bring-up checklist

```bash
# 1. servos (power on, nothing moves)
python ~/Qroot/tools/bus_test.py --port /dev/qroot-servo
python ~/Qroot/tools/pose.py zero --port /dev/qroot-servo      # all joints to 0, check, Enter releases

# 2. IMU (RB3 onboard ICM-42688): new mounting, so calibrate both again
python ~/Qroot/tools/imu_rb3.py --install                     # once: Qualcomm's sensor tool + its permission
python ~/Qroot/tools/imu_rb3.py                               # test: rate, gravity, gyro noise (keep still)
python ~/Qroot/tools/imu_rb3.py --calibrate                   # 4 guided poses -> imu.json ("backend": "qsh")
python ~/Qroot/tools/imu_tilt.py --port /dev/qroot-servo       # standing tilt correction (after EVERY --calibrate)

# 3. policy + IMU, no servos
python ~/Qroot/tools/policy_dryrun.py --seconds 10

# 4. PS4 pad: pair once (sudo btmgmt ssp on / bluetoothctl pair, trust, connect / sudo btmgmt ssp off)
python ~/Qroot/tools/pad_test.py

# 5. walk: one command (waits for the pad, finds the Pico, raises the walk's priority, logs)
~/Qroot/robot/qroot.sh          # Cross (X) starts/pauses; in the air first
```

Foot switches wired? Put them in `~/.config/qroot/board.json`:

```json
{"feet": {"backend": "gpiod", "chip": "/dev/gpiochip4", "lines": [22, 27]}}
```

(chip and line numbers from `gpioinfo`; the ones above are placeholders), or pass
`--feet gpiod --feet-chip ... --feet-lines L,R`. Without switches the walk runs with both feet read
as "not touching", as on an unwired Pi (in sim: walks, recovers from pushes less well).

## Before trusting it on the floor

- **Mass and balance.** The RB3 with heatsink is 210-300 g where the Pi Zero was ~10 g. In sim,
  extra mass at the trunk's centre of mass is tolerated, but mass **behind or above** it costs push
  recovery the most (300 g 4 cm back or 10 cm up: 1/5 vs 4/5). Mount it low and central.
  Check in sim: `training/qroot_sim.py --payload-kg <kg> --payload-at <dx> <dy> <dz> gate -o ...`.
  Retraining with the real mass is the proper fix after the event.
- **Re-run `imu_rb3.py --calibrate` and then `imu_tilt`** after mounting (calibrating resets the tilt correction): the IMU's position and the standing pose
  can both change.
- **Not verified on hardware yet:** this branch is tested against upstream's real modules on a
  laptop (tests/test_board_shims.py: the walk script imports and builds with no Pi GPIO library),
  but not yet run on an RB3. Expect to adjust the I2C bus number, GPIO lines and group permissions.

## Voice: jero-speech + ElevenLabs

[jero-speech](https://github.com/nameissakthi25/jero-speech) does wake word / VAD -> STT -> intent and
emits events; `brain/voice.py` turns them into motion (`brain/skills.py`) over the link and speaks
through ElevenLabs, falling back to the offline Piper voice whenever the network or the key isn't there.

```bash
# once
git clone https://github.com/nameissakthi25/jero-speech ~/jero-speech     # + its setup (scripts/setup_rb3.sh)
~/jero-speech/.venv/bin/pip install -e ~/Qroot/qroot_link
sudo systemctl disable --now jero-speech        # voice.py runs the speech service itself (one mic owner)
install -m 600 /dev/null ~/.config/qroot/elevenlabs.env
nano ~/.config/qroot/elevenlabs.env              # ELEVENLABS_API_KEY=...  (optional: ELEVENLABS_VOICE_ID=...)

# each run (terminal 2, after robot/qroot.sh is up and Cross has unpaused it)
~/jero-speech/.venv/bin/python ~/Qroot/brain/voice.py --dry-run   # check: logs skills, doesn't move
~/jero-speech/.venv/bin/python ~/Qroot/brain/voice.py
```

| Intent | Skill |
|---|---|
| walk (direction, steps / duration, speed) | forward / back at 0.07-0.15 m/s, or sidestep; 3 s default, max 10 s |
| turn (direction, angle) | 0.8 rad/s for angle (default 90 deg) |
| stop, cancel, and the "stop" fast path | zero command at once |
| dance | 8 s sway + head yaw, "Let's dance!" ... "Ta-da!" |
| look (up/down/left/right) | head pose 2.5 s |
| greet / yes / no / emote / chit_chat | nod, shake, wiggle, and a spoken line |

- Canned lines are rendered once through ElevenLabs into `~/.cache/qroot/tts-elevenlabs/` (online), so
  they play instantly and offline later. Each ElevenLabs call times out after 3 s.
- Voice does nothing while the walk is paused: press Cross first.
- Check the head signs once ("look up" should look up); flip `HEAD_UP` in `brain/skills.py` if not.
- CPU: speech uses 4 threads for STT and TTS; `robot/qroot.sh` gives the walk real-time priority on the
  fastest core. Watch the walk log for `Policy control budget exceeded` with speech running.

## RealSense on the head: Qroot's eyes

Tested on the RB3: RealSense D455 on USB 3.2, aligned depth + colour 640x480 at 28.5 fps; the
dashboard at 15 fps uses about one of the 8 cores and stays off the walk's core.

```bash
~/Qroot/robot/setup_vision.sh                                        # once: pyrealsense2 wheel, OpenCV, udev rules
~/.virtualenvs/qroot-vision/bin/python ~/Qroot/brain/eyes.py          # dashboard: http://<rb3>:8080
~/.virtualenvs/qroot-vision/bin/python ~/Qroot/brain/eyes.py --fake   # no camera: moving test scene
~/.virtualenvs/qroot-vision/bin/python ~/Qroot/brain/eyes.py --follow --dry-run   # log head-follow commands
~/.virtualenvs/qroot-vision/bin/python ~/Qroot/brain/eyes.py --follow # head turns to the nearest person/object
```

The page (any browser on the same network; view-only) shows the colour image with the nearest
object boxed and its distance, the depth heatmap, a top-down radar and the bearing. `--follow` sends
head poses over the link (walk running with the link on, unpaused); the walk keeps balancing.
Camera mounted upside down: `--rotate 180`.

Mechanically: ~90 g at the face; in sim, 90 g 5 cm forward of the head's centre of mass costs a little
push recovery (8/8 -> 6/8), the head servos hold it easily (5 % of stall). The USB-C cable must have
service loops through all four neck/head joints, and go to a USB 3 port.

## Standing expressions

```bash
python ~/Qroot/brain/expressions.py curious     # look around, question chirps (~10 s)
python ~/Qroot/brain/expressions.py glitch      # malfunction, power down, reboot, happy wiggle (~11 s)
python ~/Qroot/brain/expressions.py --loop      # both, with pauses (booth stand-by)
python ~/Qroot/brain/expressions.py --export ~/sounds   # listen to the sounds anywhere
```

Head moves over the link while the walk stands at zero speed (Cross to unpause first). Sounds play
with aplay; without a working sound card the expressions run silent (the RB3's card needs the
display driver: `/etc/modprobe.d/blacklist-msm-drm.conf` blocks it on this image).

## The RB3's own IMU (in use)

The RB3 Gen 2 has a TDK ICM-42688 on the board, read through Qualcomm's sensing hub, not plain I2C.
`robot/imu_qsh.py` streams it with Qualcomm's `see_workhorse` (package `qcom-sensors-test-apps`,
installed by `robot/setup_rb3.sh`), and `robot/imu_mpu6050.Imu` uses it when `~/.config/qroot/imu.json`
says `"backend": "qsh"` (written by `tools/imu_rb3.py --calibrate`). The board itself is the IMU mount
(rigid, no foam).
