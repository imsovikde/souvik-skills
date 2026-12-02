#!/usr/bin/env node
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { bumpSemver, compareSemver, computeSkillDigest } from "./sync-skill-versions.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoSyncScript = path.join(__dirname, "sync-skill-versions.mjs");

function testSemverHelpers() {
  assert.equal(bumpSemver("0.20.1", "patch"), "0.20.2");
  assert.equal(bumpSemver("0.20.1", "minor"), "0.21.0");
  assert.equal(bumpSemver("0.20.1", "major"), "1.0.0");
  assert.ok(compareSemver("0.20.2", "0.20.1") > 0);
  assert.equal(compareSemver("0.20.1", "0.20.1"), 0);
  console.log("PASS: semver math helpers behave deterministically");
}

function testContentHashIgnoresVersionAndChangelog() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "sv-hash-"));
  try {
    fs.mkdirSync(path.join(tmp, ".claude-plugin"), { recursive: true });
    fs.writeFileSync(path.join(tmp, "SKILL.md"), "---\nname: alpha\ndescription: A sufficiently long description.\n---\n\nHello\n");
    fs.writeFileSync(
      path.join(tmp, ".claude-plugin", "plugin.json"),
      JSON.stringify({ name: "alpha", version: "0.1.0", description: "desc" }, null, 2)
    );
    const d1 = computeSkillDigest(tmp);

    // Changing only version in plugin.json or writing CHANGELOG.md must not mutate content digest.
    fs.writeFileSync(
      path.join(tmp, ".claude-plugin", "plugin.json"),
      JSON.stringify({ name: "alpha", version: "0.9.5", description: "desc" }, null, 2)
    );
    fs.writeFileSync(path.join(tmp, "CHANGELOG.md"), "## 0.9.5\n\n- updated\n");
    const d2 = computeSkillDigest(tmp);
    assert.equal(d1.contentSha256, d2.contentSha256);

    // Changing actual skill content must change content digest.
    fs.writeFileSync(path.join(tmp, "SKILL.md"), "---\nname: alpha\ndescription: A sufficiently long description.\n---\n\nChanged\n");
    const d3 = computeSkillDigest(tmp);
    assert.notEqual(d1.contentSha256, d3.contentSha256);
    console.log("PASS: skill digest excludes self-referential version and CHANGELOG.md");
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

function testIsolatedSingleSkillBumpEndToEnd() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "sv-e2e-"));
  try {
    fs.mkdirSync(path.join(tmp, "scripts"), { recursive: true });
    fs.mkdirSync(path.join(tmp, ".claude-plugin"), { recursive: true });
    fs.copyFileSync(repoSyncScript, path.join(tmp, "scripts", "sync-skill-versions.mjs"));
    fs.writeFileSync(path.join(tmp, "package.json"), JSON.stringify({ name: "pkg", version: "1.0.0" }, null, 2));
    fs.writeFileSync(
      path.join(tmp, "codex-plugin.json"),
      JSON.stringify({ name: "pkg", version: "1.0.0", skills: [] }, null, 2)
    );
    fs.writeFileSync(
      path.join(tmp, ".claude-plugin", "marketplace.json"),
      JSON.stringify({ name: "pkg", metadata: { version: "1.0.0" }, plugins: [] }, null, 2)
    );

    for (const [skill, ver] of [
      ["alpha-skill", "0.1.0"],
      ["beta-skill", "0.2.0"]
    ]) {
      const sdir = path.join(tmp, "skills", skill);
      fs.mkdirSync(path.join(sdir, ".claude-plugin"), { recursive: true });
      fs.writeFileSync(path.join(sdir, "SKILL.md"), `---\nname: ${skill}\ndescription: Valid test skill description over forty characters.\n---\n\n# ${skill}\n`);
      fs.writeFileSync(
        path.join(sdir, ".claude-plugin", "plugin.json"),
        JSON.stringify({ name: skill, version: ver, description: "Valid description" }, null, 2)
      );
    }

    // 1. Initial sync bootstraps lockfile preserving distinct starting versions
    execFileSync(process.execPath, ["scripts/sync-skill-versions.mjs"], { cwd: tmp, stdio: "pipe" });
    execFileSync(process.execPath, ["scripts/sync-skill-versions.mjs", "--check"], { cwd: tmp, stdio: "pipe" });

    // 2. Modify ONLY alpha-skill
    fs.appendFileSync(path.join(tmp, "skills", "alpha-skill", "SKILL.md"), "\nExtra instruction.\n");

    // --check must fail on drifted alpha-skill
    let failedOnDrift = false;
    try {
      execFileSync(process.execPath, ["scripts/sync-skill-versions.mjs", "--check"], { cwd: tmp, stdio: "pipe" });
    } catch {
      failedOnDrift = true;
    }
    assert.ok(failedOnDrift, "expected --check to fail when alpha-skill content drifted without bump");

    // Sync again: alpha-skill must bump 0.1.0 -> 0.1.1, beta-skill MUST stay 0.2.0
    execFileSync(process.execPath, ["scripts/sync-skill-versions.mjs"], { cwd: tmp, stdio: "pipe" });
    execFileSync(process.execPath, ["scripts/sync-skill-versions.mjs", "--check"], { cwd: tmp, stdio: "pipe" });

    const alphaMeta = JSON.parse(fs.readFileSync(path.join(tmp, "skills", "alpha-skill", ".claude-plugin", "plugin.json"), "utf8"));
    const betaMeta = JSON.parse(fs.readFileSync(path.join(tmp, "skills", "beta-skill", ".claude-plugin", "plugin.json"), "utf8"));
    const mkt = JSON.parse(fs.readFileSync(path.join(tmp, ".claude-plugin", "marketplace.json"), "utf8"));
    const cdx = JSON.parse(fs.readFileSync(path.join(tmp, "codex-plugin.json"), "utf8"));

    assert.equal(alphaMeta.version, "0.1.1");
    assert.equal(betaMeta.version, "0.2.0");
    assert.equal(mkt.plugins.find((p) => p.name === "alpha-skill").version, "0.1.1");
    assert.equal(mkt.plugins.find((p) => p.name === "beta-skill").version, "0.2.0");
    assert.equal(cdx.skills.find((s) => s.name === "alpha-skill").version, "0.1.1");
    assert.equal(cdx.skills.find((s) => s.name === "beta-skill").version, "0.2.0");
    assert.equal(mkt.metadata.version, "1.0.0");

    console.log("PASS: isolated per-skill sync bumps only modified skill and keeps siblings frozen");
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

testSemverHelpers();
testContentHashIgnoresVersionAndChangelog();
testIsolatedSingleSkillBumpEndToEnd();
console.log("All skill-versioning tests passed.");
