#!/usr/bin/env bash
# Copy a trained policy to the robot, keeping the previous one as a rollback.
#   training/deploy_policy.sh runs/<run>/<ckpt>.onnx bdxv2@jero.local
set -euo pipefail
ONNX="${1:?usage: deploy_policy.sh <policy.onnx> <user@host>}"
HOST="${2:?usage: deploy_policy.sh <policy.onnx> <user@host>}"
NAME="qroot_$(date +%Y%m%d_%H%M%S).onnx"
scp "$ONNX" "$HOST:~/$NAME"
# shellcheck disable=SC2029  # $NAME is meant to expand locally
ssh "$HOST" "cd ~ && { [ -e jero_policy.onnx ] && cp -P jero_policy.onnx jero_policy.prev.onnx || true; } && ln -sfn $NAME jero_policy.onnx && ls -l jero_policy*.onnx"
echo "On the robot: ~/Qroot/robot/qroot.sh   (the walk loads ~/jero_policy.onnx; check its 'policy=' log line)"
# shellcheck disable=SC2029
if ssh "$HOST" "test -e ~/jero_policy.prev.onnx"; then
  echo "Rollback:     ssh $HOST 'ln -sfn \$(readlink ~/jero_policy.prev.onnx) ~/jero_policy.onnx'"
else
  echo "Rollback:     first deploy, no previous policy: ssh $HOST 'rm ~/jero_policy.onnx' falls back to ~/BEST_WALK_ONNX_2.onnx"
fi
