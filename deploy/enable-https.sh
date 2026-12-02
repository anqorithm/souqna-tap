#!/usr/bin/env bash
# Adds the site to Caddy so https://souqnatab.duckdns.org proxies to the app.
# Needs root once:  sudo bash deploy/enable-https.sh
set -euo pipefail

CADDYFILE=/etc/caddy/Caddyfile
SNIPPET="$(dirname "$0")/Caddyfile.snippet"

if ! grep -q "souqnatab.duckdns.org" "$CADDYFILE"; then
  cp "$CADDYFILE" "$CADDYFILE.bak"
  printf '\n' >> "$CADDYFILE"
  cat "$SNIPPET" >> "$CADDYFILE"
fi

# Reload only a config that parses, so a bad edit never takes other sites down.
caddy validate --config "$CADDYFILE" --adapter caddyfile >/dev/null
systemctl reload caddy
echo "Live at https://souqnatab.duckdns.org"
