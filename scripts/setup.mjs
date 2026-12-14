// One-time setup: installs backend + frontend dependencies and creates
// apps/backend/.env from the example if it does not exist yet.
// Usage: npm run setup
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const isWindows = process.platform === "win32";

function run(cmd, args, cwd) {
  console.log(`\n> ${cmd} ${args.join(" ")}  (in ${cwd})`);
  const result = spawnSync(cmd, args, {
    cwd,
    stdio: "inherit",
    shell: isWindows,
  });
  if (result.error || result.status !== 0) {
    console.error(
      `\nSetup stopped: "${cmd}" failed. Is it installed? See HOW-ANN-RUNS-THIS.md.`,
    );
    process.exit(1);
  }
}

run("uv", ["sync"], join(root, "apps/backend"));
run("npm", ["install"], join(root, "apps/frontend"));

const env = join(root, "apps/backend/.env");
if (!existsSync(env)) {
  copyFileSync(join(root, "apps/backend/.env.example"), env);
  console.log(
    "\nCreated apps/backend/.env (only needed for the AI tailoring features).",
  );
}
console.log(
  "\nSetup done. Next: npm run score  (or npm run dev for the full app)",
);
