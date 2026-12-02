#!/usr/bin/env bash
# Set up Qroot on a Qualcomm RB3 Gen 2 running Ubuntu (aarch64), replacing the Pi Zero 2 W.
# Same robot software as the Pi; the Pi-only GPIO parts are swapped by robot/board_shims.py.
# Idempotent: re-running only fills in what is missing. See docs/rb3gen2.md.
#
#   git clone -b rb3gen2 https://github.com/roboticsbydev/Qroot ~/Qroot
#   ~/Qroot/robot/setup_rb3.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${VENV:-$HOME/.virtualenvs/qroot-runtime}"
RUNTIME="${QROOT_RUNTIME_DIR:-${JERO_RUNTIME_DIR:-$HOME/Open_Duck_Mini_Runtime}}"
RUNTIME_SHA=376de65435c93486347cd601a31aa96951799896
KEY_DIR="$HOME/.config/qroot"
KEY_FILE="$KEY_DIR/link.key"
POLICY_URL="https://raw.githubusercontent.com/apirrone/Open_Duck_Mini/b23317a485b3cec7d8417f352478778b3475173c/BEST_WALK_ONNX_2.onnx"

step() { printf '\n==> %s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }

[ "$(uname -m)" = "aarch64" ] || warn "not aarch64: this script targets the RB3 Gen 2"
command -v apt-get >/dev/null || {
  echo "no apt-get: this script needs Ubuntu on the RB3 Gen 2 (Qualcomm Linux images have no package manager)" >&2
  exit 1
}

# -- rename: a robot set up under the old name (jero) moves to the qroot names ---------------
# Idempotent: each move happens only while the old name exists and the new one doesn't.
step "Migrating old jero names to qroot (if any)"
migrated=0
was_enabled=0
note() { echo "migrated: $*"; migrated=1; }
for svc in jero-walk jero-bt-connectable; do
  if [ -f "/etc/systemd/system/$svc.service" ]; then
    if [ "$svc" = jero-walk ] && systemctl is-enabled --quiet jero-walk.service 2>/dev/null; then was_enabled=1; fi
    sudo systemctl disable --now "$svc.service" 2>/dev/null || true
    sudo rm -f "/etc/systemd/system/$svc.service"
    note "removed $svc.service (qroot-${svc#jero-}.service is installed below)"
  fi
done
if [ -e /usr/local/bin/jero-bt-setup ]; then
  sudo rm -f /usr/local/bin/jero-bt-setup
  note "removed /usr/local/bin/jero-bt-setup"
fi
if [ -e /etc/udev/rules.d/99-jero-servo.rules ]; then
  sudo rm -f /etc/udev/rules.d/99-jero-servo.rules
  note "removed /dev/jero-servo udev rule (/dev/qroot-servo is set up below)"
fi
if [ -f /etc/default/jero-walk ] && [ ! -f /etc/default/qroot-walk ]; then
  sed -e 's/JERO_/QROOT_/g' -e 's|/dev/jero-servo|/dev/qroot-servo|g' /etc/default/jero-walk |
    sudo tee /etc/default/qroot-walk >/dev/null
  note "/etc/default/jero-walk -> /etc/default/qroot-walk (JERO_* -> QROOT_*)"
fi
[ -f /etc/default/jero-walk ] && [ -f /etc/default/qroot-walk ] && sudo rm -f /etc/default/jero-walk
[ "$migrated" = 1 ] && sudo systemctl daemon-reload
for pair in ".config/jero:.config/qroot" ".cache/jero:.cache/qroot" "jero-logs:qroot-logs" "jero-photos:qroot-photos"; do
  old="$HOME/${pair%%:*}" new="$HOME/${pair##*:}"
  if [ -d "$old" ] && [ ! -e "$new" ]; then
    mkdir -p "$(dirname "$new")"
    mv "$old" "$new"
    note "~/${pair%%:*} -> ~/${pair##*:}"
  fi
done
if [ -d "$HOME/qroot-photos" ]; then
  for f in "$HOME"/qroot-photos/jero-*.jpg; do
    [ -e "$f" ] || continue
    g="$HOME/qroot-photos/qroot-${f##*/jero-}"
    [ -e "$g" ] || mv "$f" "$g"
  done
fi
for kind in "" ".prev"; do
  old="$HOME/jero_policy$kind.onnx" new="$HOME/qroot_policy$kind.onnx"
  if [ -L "$old" ] && [ ! -e "$new" ] && [ ! -L "$new" ]; then
    ln -s "$(readlink "$old")" "$new"
    rm -f "$old"
    note "~/jero_policy$kind.onnx -> ~/qroot_policy$kind.onnx (-> $(readlink "$new"))"
  fi
done
old_venv="$HOME/.virtualenvs/open-duck-mini-runtime"
if [ "$VENV" != "$old_venv" ] && [ -f "$HOME/.bashrc" ] && grep -qF "$old_venv/bin/activate" "$HOME/.bashrc"; then
  sed -i "\|$old_venv/bin/activate|d" "$HOME/.bashrc"
  note "~/.bashrc no longer activates $old_venv (it activates $VENV)"
fi
[ "$migrated" = 1 ] || echo "nothing to migrate"
[ -d "$old_venv" ] && [ "$VENV" != "$old_venv" ] &&
  echo "note: $old_venv is no longer used on the RB3 (the walk uses $VENV): delete it once the walk runs"

step "System packages"
sudo apt-get update
sudo apt-get install -y git curl python3-venv python3-dev build-essential i2c-tools bluez usbutils psmisc util-linux
# RB3 onboard IMU (ICM-42688 on the sensor hub): Qualcomm's streaming tool, allowed its wake-alarm
# timer so the walk can run it without sudo (robot/imu_qsh.py)
if apt-cache show qcom-sensors-test-apps >/dev/null 2>&1; then
  sudo apt-get install -y qcom-sensors-test-apps
  sudo setcap cap_wake_alarm+ep /usr/bin/see_workhorse
fi
for g in dialout i2c input gpio; do
  if getent group "$g" >/dev/null && ! id -nG "$USER" | tr ' ' '\n' | grep -qx "$g"; then
    sudo usermod -aG "$g" "$USER"
    echo "added $USER to group $g (log out and back in for it to apply)"
  fi
done

step "Python environment ($VENV)"
if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
[ -x "$VENV/bin/python" ] || uv venv --seed --python /usr/bin/python3 "$VENV"
grep -qF "$VENV/bin/activate" "$HOME/.bashrc" || echo "source $VENV/bin/activate" >>"$HOME/.bashrc"

step "Upstream runtime at $RUNTIME_SHA ($RUNTIME)"
[ -d "$RUNTIME/.git" ] || git clone https://github.com/apirrone/Open_Duck_Mini_Runtime "$RUNTIME"
git -C "$RUNTIME" fetch -q origin "$RUNTIME_SHA" 2>/dev/null || true
git -C "$RUNTIME" checkout -q "$RUNTIME_SHA"
# --no-deps: its list pulls Pi-only Adafruit/Blinka GPIO and pypot; install only what the walk uses.
uv pip install --python "$VENV/bin/python" -e "$RUNTIME" --no-deps
uv pip install --python "$VENV/bin/python" numpy onnxruntime scipy pygame smbus2
uv pip install --python "$VENV/bin/python" rustypot || warn "rustypot not installed: fine, the walk uses robot/feetech_io.py"
uv pip install --python "$VENV/bin/python" -e "$REPO/qroot_link"
"$VENV/bin/python" -c "import onnxruntime, numpy, pygame, qroot_link; print('ok: onnxruntime', onnxruntime.__version__, 'numpy', numpy.__version__)"

step "Link key"
if [ -f "$KEY_FILE" ]; then
  echo "exists: $KEY_FILE"
else
  mkdir -p "$KEY_DIR" && chmod 700 "$KEY_DIR"
  "$REPO/tools/gen_link_key.sh" "$KEY_FILE"
  echo "copy it to the brain/laptop as ~/.config/qroot/link.key"
fi

step "duck_config.json and the walk policy"
[ -f "$HOME/duck_config.json" ] || cp "$REPO/robot/duck_config.json" "$HOME/duck_config.json"
[ -f "$HOME/BEST_WALK_ONNX_2.onnx" ] || curl -fL --retry 3 -o "$HOME/BEST_WALK_ONNX_2.onnx" "$POLICY_URL"
ls -l "$HOME/duck_config.json" "$HOME/BEST_WALK_ONNX_2.onnx"

step "Pico bus bridge: stable name /dev/qroot-servo"
echo 'SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="000a", SYMLINK+="qroot-servo", GROUP="dialout", MODE="0660"' |
  sudo tee /etc/udev/rules.d/99-qroot-servo.rules >/dev/null
sudo udevadm control --reload-rules && sudo udevadm trigger

step "Bluetooth for the PS4 pad (reconnects with the PS button after a reboot)"
sudo sed -i 's/^#\?AutoEnable=.*/AutoEnable=true/' /etc/bluetooth/main.conf
sudo sed -i 's/^#\?ClassicBondedOnly=.*/ClassicBondedOnly=false/' /etc/bluetooth/input.conf
sudo install -m 755 "$REPO/robot/qroot-bt-setup.sh" /usr/local/bin/qroot-bt-setup
sudo install -m 644 "$REPO/robot/systemd/qroot-bt-connectable.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now qroot-bt-connectable.service || warn "bluetooth setup didn't finish: check journalctl -u qroot-bt-connectable"

step "systemd unit qroot-walk.service (installed, not enabled)"
sed -e "s|@USER@|$USER|g" -e "s|@HOME@|$HOME|g" -e "s|@REPO@|$REPO|g" -e "s|@VENV@|$VENV|g" \
  "$REPO/robot/systemd/qroot-walk.service" | sudo tee /etc/systemd/system/qroot-walk.service >/dev/null
if [ ! -f /etc/default/qroot-walk ]; then
  echo 'QROOT_WALK_ARGS="--board other --imu mpu6050 --serial-port /dev/qroot-servo"' | sudo tee /etc/default/qroot-walk >/dev/null
fi
sudo systemctl daemon-reload
if [ "$was_enabled" = 1 ]; then
  sudo systemctl enable qroot-walk.service
  echo "enabled qroot-walk.service at boot (jero-walk.service was enabled)"
fi

step "Done. Next (docs/rb3gen2.md):"
cat <<'EOF'
  1. python ~/Qroot/tools/imu_rb3.py            onboard IMU test, then --calibrate (4 poses), then tools/imu_tilt.py
  2. python ~/Qroot/tools/bus_test.py --port /dev/qroot-servo
  3. python ~/Qroot/tools/policy_dryrun.py      (policy + IMU, no servos)
  4. pair the PS4 pad (btmgmt ssp on / bluetoothctl pair, trust, connect / btmgmt ssp off)
  5. python ~/Qroot/robot/qroot_walk.py --board other --imu mpu6050 --no-link --serial-port /dev/qroot-servo
EOF
