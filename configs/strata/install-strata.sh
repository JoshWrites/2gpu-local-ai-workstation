#!/bin/sh
# Installs the Strata run configs and user unit. No sudo. Expects Strata Terminal
# 0.1.85 and the prepared IQ4_XS files under /var/lib/ai-models/strata.
set -eu
here="$(dirname "$(readlink -f "$0")")"
cp "$here/strata-400k.json" "$here/strata-1m.json" /var/lib/ai-models/strata/
mkdir -p "$HOME/.config/systemd/user"
cp "$here/strata@.service" "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
