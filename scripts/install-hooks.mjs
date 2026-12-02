#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const silent = process.argv.includes("--silent");

function main() {
  const gitDir = path.join(rootDir, ".git");
  const hooksDir = path.join(rootDir, ".githooks");

  if (!fs.existsSync(gitDir) || !fs.existsSync(hooksDir)) {
    return;
  }

  try {
    execFileSync("git", ["config", "core.hooksPath", ".githooks"], {
      cwd: rootDir,
      stdio: "ignore"
    });
    const preCommit = path.join(hooksDir, "pre-commit");
    if (fs.existsSync(preCommit)) {
      try {
        fs.chmodSync(preCommit, 0o755);
      } catch {
        // Windows NTFS ignores POSIX executable mode bits cleanly.
      }
    }
    if (!silent) {
      console.log("Installed git hooks path: .githooks");
    }
  } catch (error) {
    if (!silent) {
      console.error(`Failed to install git hooks: ${error.message}`);
      process.exitCode = 1;
    }
  }
}

main();
