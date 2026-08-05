#!/usr/bin/env node
/**
 * Freebuff preview launcher.
 *
 * - Ensures the built frontend exists (dist/).
 * - Ensures the Python virtualenv with backend deps exists (lazily).
 * - Runs uvicorn bound to 0.0.0.0 on the injected PORT.
 *
 * The backend serves both /api and the static frontend, so a single process
 * is the whole preview.
 */
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";

const ROOT = process.cwd();
const PORT = process.env.PORT || "8000";
const PY = path.join(ROOT, ".venv", "bin", "python");

function run(cmd, args, label) {
  console.log(`[preview] ${label}…`);
  const res = spawnSync(cmd, args, { cwd: ROOT, stdio: "inherit" });
  if (res.status !== 0) {
    console.error(`[preview] ${label} failed (exit ${res.status})`);
    process.exit(res.status ?? 1);
  }
}

// 1. Frontend must exist before we serve it.
if (!existsSync(path.join(ROOT, "dist", "index.html"))) {
  run("npm", ["run", "build"], "building frontend");
}

// 2. Python backend deps (created once, reused afterwards).
if (!existsSync(PY)) {
  run("python3", ["-m", "venv", ".venv"], "creating Python virtualenv");
  run(PY, ["-m", "pip", "install", "--upgrade", "pip"], "upgrading pip");
  run(PY, ["-m", "pip", "install", "-r", "requirements.txt"], "installing Python deps");
}

// 3. Serve.
const uvicorn = spawn(
  PY,
  ["-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", PORT],
  { cwd: ROOT, stdio: "inherit" }
);

for (const sig of ["SIGINT", "SIGTERM"]) {
  process.on(sig, () => uvicorn.kill(sig));
}
uvicorn.on("exit", (code) => process.exit(code ?? 0));
