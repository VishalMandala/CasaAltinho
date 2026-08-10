#!/bin/bash
# Dev-server launcher.
#
# PORT: honoured if the harness sets it, otherwise 3000. `next dev` reads $PORT
# itself, so no --port flag is passed — a hardcoded flag would override the
# assigned port and defeat autoPort.
#
# Node lookup is deliberately defensive. This machine has no Homebrew and no system
# Node; the toolchain has gone missing once already mid-project. nvm is the current
# install, but the previous hardcoded ~/.local/node/bin path silently stopped
# resolving when Node was reinstalled, so each candidate is probed rather than assumed.
#
# The stale-listener check uses -sTCP:LISTEN deliberately. Plain `lsof -ti:$PORT` also
# returns CLIENTS with an open connection — a browser tab counts — so killing
# everything it returns would kill the user's browser, not a stale server.
set -euo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-3000}"
export PORT

if ! command -v node >/dev/null 2>&1; then
  if [ -s "$HOME/.nvm/nvm.sh" ]; then
    export NVM_DIR="$HOME/.nvm"
    # shellcheck disable=SC1091
    . "$NVM_DIR/nvm.sh"
  fi
fi
if ! command -v node >/dev/null 2>&1; then
  for d in "$HOME"/.nvm/versions/node/*/bin /opt/homebrew/bin /usr/local/bin \
           "$HOME/.local/node/bin"; do
    [ -x "$d/node" ] && export PATH="$d:$PATH" && break
  done
fi
if ! command -v node >/dev/null 2>&1; then
  echo "node not found. Install it, e.g.:" >&2
  echo "  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.6/install.sh | bash" >&2
  echo "  nvm install --lts" >&2
  exit 1
fi
echo "node $(node -v) at $(command -v node)"

listening=$(lsof -ti:"$PORT" -sTCP:LISTEN 2>/dev/null || true)
if [ -n "$listening" ]; then
  echo "a server is already listening on :$PORT (pid $(echo "$listening" | tr '\n' ' '))"
  echo "stopping it so exactly one dev server runs..."
  echo "$listening" | xargs kill -9 2>/dev/null || true
  sleep 2
fi

echo "starting next dev on :$PORT"
exec npm run dev
