#!/bin/bash
# Dev-server launcher.
#
# Node is a user install in ~/.local/node; npm's `env node` shebang needs it on PATH.
#
# Port check uses -sTCP:LISTEN deliberately. Plain `lsof -ti:3000` also returns
# CLIENTS with an open connection — a browser tab counts — so killing everything it
# returns would kill the user's browser, not a stale server.
set -euo pipefail
export PATH="$HOME/.local/node/bin:$PATH"
cd "$(dirname "$0")"

listening=$(lsof -ti:3000 -sTCP:LISTEN 2>/dev/null || true)
if [ -n "$listening" ]; then
  echo "a server is already listening on :3000 (pid $(echo "$listening" | tr '\n' ' '))"
  echo "stopping it so exactly one dev server runs..."
  echo "$listening" | xargs kill -9 2>/dev/null || true
  sleep 2
fi

exec npm run dev
