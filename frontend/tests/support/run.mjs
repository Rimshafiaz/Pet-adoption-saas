import { execFileSync, spawnSync } from "node:child_process";
import { rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../..", import.meta.url));
const out = join(root, ".test-build");
const tsc = createRequire(import.meta.url).resolve("typescript/bin/tsc");

const TEST_ENV = {
  NEXT_PUBLIC_SUPABASE_URL: "https://supabase.invalid",
  NEXT_PUBLIC_SUPABASE_ANON_KEY: "test-anon-key",
  NEXT_PUBLIC_API_URL: "http://api.invalid",
};

rmSync(out, { recursive: true, force: true });
try {
  execFileSync(process.execPath, [tsc, "-p", "tsconfig.test.json"], { cwd: root, stdio: "inherit" });
} catch {
  process.exit(1);
}
writeFileSync(join(out, "package.json"), '{ "type": "module" }\n');

const result = spawnSync(
  process.execPath,
  ["--import", "./tests/support/register.mjs", "--test", ".test-build/tests/**/*.test.js", ...process.argv.slice(2)],
  { cwd: root, stdio: "inherit", env: { ...process.env, ...TEST_ENV } },
);
process.exit(result.status ?? 1);
