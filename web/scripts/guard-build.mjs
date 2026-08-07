/**
 * Refuses to build while a dev server is listening.
 *
 * `next build` and `next dev` share .next. Building against a live dev server leaves
 * it serving stale or missing chunks, which surfaces in the browser as
 * `__webpack_modules__[moduleId] is not a function` — an error that looks like a code
 * bug and is not. Failing loudly here is cheaper than debugging that.
 *
 * Matches LISTEN sockets only. Plain `lsof -ti:3000` also lists clients holding an
 * open connection (an open browser tab), which would make this refuse to build for
 * no reason.
 */
import { execSync } from "node:child_process";

let pids = "";
try {
  pids = execSync("lsof -ti:3000 -sTCP:LISTEN 2>/dev/null || true", {
    encoding: "utf8",
  }).trim();
} catch {
  process.exit(0); // lsof unavailable (CI containers) — nothing to guard
}

if (pids) {
  console.error(
    [
      "",
      `  Refusing to build: a dev server is listening on :3000 (pid ${pids.split("\n").join(", ")}).`,
      "  next build and next dev share .next; building now would leave the dev",
      "  server serving stale chunks.",
      "",
      "  Stop it first:  lsof -ti:3000 -sTCP:LISTEN | xargs kill",
      "",
    ].join("\n"),
  );
  process.exit(1);
}
