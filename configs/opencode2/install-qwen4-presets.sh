#!/bin/sh
# Run with sudo. Puts the Qwen4 presets from qwen4-preset.ini into the live router
# config, replacing any earlier [qwen4*] sections, then restarts the router if it runs.
set -eu
ini=/etc/workstation/llama-router.ini
new="$(dirname "$(readlink -f "$0")")/qwen4-preset.ini"
grep -q '^\[qwen4-fast\]' "$new"
cp -a "$ini" "$ini.bak.$(date +%Y%m%d-%H%M%S)"
tmp=$(mktemp)
awk '/^\[/ { skip = /^\[qwen4/ } !skip' "$ini" > "$tmp"
printf '\n' >> "$tmp"
cat "$new" >> "$tmp"
cat "$tmp" > "$ini"   # keeps the file's owner and mode
rm -f "$tmp"
systemctl try-restart llama-primary-router.service
grep '^\[' "$ini"
