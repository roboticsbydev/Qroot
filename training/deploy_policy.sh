#!/usr/bin/env bash
# Copy a trained policy to the robot, keeping the previous one as a rollback.
#   training/deploy_policy.sh runs/<run>/<ckpt>.onnx <user>@<robot-ip> # <robot-ip>: hostname -I on the robot
set -euo pipefail
ONNX="${1:?usage: deploy_policy.sh <policy.onnx> <user@host>}"
HOST="${2:?usage: deploy_policy.sh <policy.onnx> <user@host>}"
NAME="qroot_$(date +%Y%m%d_%H%M%S).onnx"
scp "$ONNX" "$HOST:~/$NAME"
# shellcheck disable=SC2029  # $NAME is meant to expand locally
ssh "$HOST" "cd ~ && { [ -e qroot_policy.onnx ] && cp -P qroot_policy.onnx qroot_policy.prev.onnx || true; } && ln -sfn $NAME qroot_policy.onnx && ls -l qroot_policy*.onnx"
echo "On the robot: ~/Qroot/robot/qroot.sh   (the walk loads ~/qroot_policy.onnx; check its 'policy=' log line)"
# shellcheck disable=SC2029
if ssh "$HOST" "test -e ~/qroot_policy.prev.onnx"; then
  echo "Rollback:     ssh $HOST 'ln -sfn \$(readlink ~/qroot_policy.prev.onnx) ~/qroot_policy.onnx'"
else
  echo "Rollback:     first deploy, no previous policy: ssh $HOST 'rm ~/qroot_policy.onnx' falls back to ~/BEST_WALK_ONNX_2.onnx"
fi
