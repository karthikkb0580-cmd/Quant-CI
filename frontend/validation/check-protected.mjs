import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { resolve, dirname } from "node:path";
import { execFileSync } from "node:child_process";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const baseline = JSON.parse(readFileSync(new URL("./protected-files.json", import.meta.url), "utf8"));
const failures = [];
for (const [name, expected] of Object.entries(baseline.files)) {
  try {
    const actual = createHash("sha256").update(readFileSync(resolve(root, name))).digest("hex");
    if (actual !== expected) failures.push(`Changed: ${name}`);
  } catch {
    failures.push(`Missing: ${name}`);
  }
}
const current = execFileSync("git", ["ls-files", "--cached", "--others", "--exclude-standard", "-z"], {cwd: root, encoding: "utf8"}).split("\0").filter(Boolean);
for (const name of new Set(current)) {
  if (!name.startsWith("frontend/") && !Object.hasOwn(baseline.files, name)) failures.push(`Added outside frontend: ${name}`);
}
if (failures.length) {
  process.stderr.write(`${failures.join("\n")}\n`);
  process.exitCode = 1;
} else {
  process.stdout.write(`Verified ${Object.keys(baseline.files).length} protected non-frontend files unchanged since the frontend phase began.\n`);
}
