#!/usr/bin/env bash
# Write a random 32-byte hex key for the Qroot link. Same file goes on the robot and the brain.
#   tools/gen_link_key.sh ~/.config/qroot/link.key
set -euo pipefail
out="${1:?usage: gen_link_key.sh <output-file>}"
[ -e "$out" ] && { echo "refusing to overwrite $out" >&2; exit 1; }
mkdir -p "$(dirname "$out")"
umask 077
# write next to the target and move it into place only once it holds a key: a failed python3
# must not leave an empty key file behind (the setup scripts skip key generation if one exists)
tmp="$(mktemp "$out.XXXXXX")"
trap 'rm -f "$tmp"' EXIT
python3 -c 'import secrets; print(secrets.token_hex(32))' >"$tmp"
[ -s "$tmp" ] || { echo "key generation produced nothing" >&2; exit 1; }
mv "$tmp" "$out"
trap - EXIT
echo "wrote $out"
