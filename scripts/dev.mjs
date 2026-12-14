// Starts the backend (port 8000) and frontend (port 3000) together.
// Stop both with Ctrl+C. Usage: npm run dev
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const shell = process.platform === "win32";

const children = [
  spawn(
    "uv",
    ["run", "uvicorn", "app.main:app", "--reload", "--port", "8000"],
    {
      cwd: join(root, "apps/backend"),
      stdio: "inherit",
      shell,
    },
  ),
  spawn("npm", ["run", "dev"], {
    cwd: join(root, "apps/frontend"),
    stdio: "inherit",
    shell,
  }),
];

console.log(
  "\nStarting Resume Matcher... open http://localhost:3000 when it says Ready.\n",
);

let stopping = false;
function stopAll(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) child.kill("SIGINT");
  process.exitCode = code;
}

for (const child of children) {
  child.on("exit", (code) => stopAll(code ?? 0));
}
process.on("SIGINT", () => stopAll(0));
process.on("SIGTERM", () => stopAll(0));
