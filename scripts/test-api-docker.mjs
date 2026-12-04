// Runs the API checks in Linux containers against a throwaway PostgreSQL.
// Usage: node scripts/test-api-docker.mjs [command...]   (default: the full check set)
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PYTHON_IMAGE = process.env.API_TEST_PYTHON_IMAGE ?? "python:3.13-slim";
const POSTGRES_IMAGE = process.env.API_TEST_POSTGRES_IMAGE ?? "postgres:17";
const name = `vtu-api-test-${process.pid}`;
const network = `${name}-net`;
const database = `${name}-pg`;

const docker = (args, stdio = "inherit") => spawnSync("docker", args, { stdio }).status;

const defaultChecks = [
  "uv run --locked pytest -q -p no:cacheprovider",
  "uv run --locked ruff check --no-cache .",
  "uv run --locked ruff format --no-cache --check app tests",
  "uv run --locked mypy --cache-dir /tmp/mypy app",
].join(" && ");
const command = process.argv.slice(2).join(" ") || defaultChecks;

let status = 1;
try {
  if (docker(["network", "create", network], "ignore") !== 0) {
    throw new Error("Could not create a Docker network. Is Docker running?");
  }
  const started = docker(
    [
      "run", "-d", "--name", database, "--network", network,
      "--tmpfs", "/var/lib/postgresql/data",
      "-e", "POSTGRES_USER=vtu",
      "-e", "POSTGRES_PASSWORD=local-dev-only",
      "-e", "POSTGRES_DB=vtu_test",
      POSTGRES_IMAGE,
    ],
    "ignore",
  );
  if (started !== 0) throw new Error("Could not start PostgreSQL.");

  // Probe over TCP: the image's temporary init server listens only on the unix socket.
  let ready = false;
  for (let attempt = 0; attempt < 60 && !ready; attempt += 1) {
    ready = docker(["exec", database, "pg_isready", "-h", "127.0.0.1", "-U", "vtu"], "ignore") === 0;
    if (!ready) await delay(1000);
  }
  if (!ready) throw new Error("PostgreSQL did not become ready.");

  status = docker([
    "run", "--rm", "--network", network,
    "-v", `${root}:/repo`,
    "-v", "vtu-api-test-cache:/cache",
    "-w", "/repo/apps/api",
    "-e", "UV_CACHE_DIR=/cache/uv",
    "-e", "UV_PROJECT_ENVIRONMENT=/cache/venv",
    "-e", "UV_LINK_MODE=copy",
    "-e", "PYTHONDONTWRITEBYTECODE=1",
    "-e", `TEST_DATABASE_URL=postgresql+asyncpg://vtu:local-dev-only@${database}:5432/vtu_test`,
    PYTHON_IMAGE, "sh", "-c",
    `pip install -q --root-user-action=ignore uv==0.12.17 && uv sync -q --locked --all-groups && ${command}`,
  ]);
} catch (error) {
  console.error(error.message);
} finally {
  docker(["rm", "-f", database], "ignore");
  docker(["network", "rm", network], "ignore");
}
process.exit(status ?? 1);
