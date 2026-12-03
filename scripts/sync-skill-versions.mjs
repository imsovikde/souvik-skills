#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const skillsDir = path.join(rootDir, "skills");
const lockPath = path.join(rootDir, "skill-versions.lock.json");
const packageJsonPath = path.join(rootDir, "package.json");
const marketplacePath = path.join(rootDir, ".claude-plugin", "marketplace.json");
const codexPath = path.join(rootDir, "codex-plugin.json");

const IGNORED_DIRS = new Set([".git", "node_modules", "__pycache__", ".pytest_cache"]);
const IGNORED_FILES = new Set([".DS_Store", "Thumbs.db", "CHANGELOG.md", "SKILL_MANIFEST.json"]);
const IGNORED_EXTS = new Set([".pyc", ".pyo"]);
const TEXT_EXTS = new Set([
  ".md",
  ".txt",
  ".json",
  ".yaml",
  ".yml",
  ".js",
  ".cjs",
  ".mjs",
  ".ts",
  ".py",
  ".sh",
  ".html",
  ".css",
  ".svg",
  ".csv",
  ".musicxml",
  ".toml"
]);

const SEMVER_RE = /^(\d+)\.(\d+)\.(\d+)$/;

function compareCodepoints(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function parseSemver(version) {
  const match = String(version || "").trim().match(SEMVER_RE);
  if (!match) return null;
  return {
    major: Number(match[1]),
    minor: Number(match[2]),
    patch: Number(match[3])
  };
}

export function compareSemver(a, b) {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa || !pb) return String(a).localeCompare(String(b));
  if (pa.major !== pb.major) return pa.major - pb.major;
  if (pa.minor !== pb.minor) return pa.minor - pb.minor;
  return pa.patch - pb.patch;
}

export function bumpSemver(version, level = "patch") {
  const parsed = parseSemver(version);
  if (!parsed) {
    throw new Error(`Invalid SemVer "${version}". Expected X.Y.Z.`);
  }
  if (level === "major") return `${parsed.major + 1}.0.0`;
  if (level === "minor") return `${parsed.major}.${parsed.minor + 1}.0`;
  if (level === "patch") return `${parsed.major}.${parsed.minor}.${parsed.patch + 1}`;
  if (parseSemver(level)) return level;
  throw new Error(`Invalid bump level "${level}". Expected patch, minor, major, or X.Y.Z.`);
}

function canonicalizeJson(value) {
  if (Array.isArray(value)) {
    return value.map(canonicalizeJson);
  }
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value).sort(compareCodepoints)) {
      out[key] = canonicalizeJson(value[key]);
    }
    return out;
  }
  return value;
}

function walkSkillFiles(dir, rootSkillDir, collected = []) {
  const entries = fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => compareCodepoints(a.name, b.name));
  for (const entry of entries) {
    if (entry.isDirectory()) {
      if (IGNORED_DIRS.has(entry.name)) continue;
      walkSkillFiles(path.join(dir, entry.name), rootSkillDir, collected);
    } else if (entry.isFile()) {
      const ext = path.extname(entry.name).toLowerCase();
      if (IGNORED_FILES.has(entry.name) || IGNORED_EXTS.has(ext)) continue;
      const fullPath = path.join(dir, entry.name);
      const relPath = path.relative(rootSkillDir, fullPath).split(path.sep).join("/");
      collected.push({ fullPath, relPath, ext });
    }
  }
  return collected;
}

export function computeSkillDigest(skillDir) {
  const files = walkSkillFiles(skillDir, skillDir);
  files.sort((a, b) => compareCodepoints(a.relPath, b.relPath));

  const hash = crypto.createHash("sha256");
  for (const item of files) {
    let payload;
    if (item.relPath === ".claude-plugin/plugin.json" || item.relPath === "package.json") {
      try {
        const parsed = JSON.parse(fs.readFileSync(item.fullPath, "utf8"));
        if (parsed && typeof parsed === "object" && Object.prototype.hasOwnProperty.call(parsed, "version")) {
          parsed.version = "__VERSION__";
        }
        payload = Buffer.from(JSON.stringify(canonicalizeJson(parsed), null, 2) + "\n", "utf8");
      } catch {
        payload = Buffer.from(fs.readFileSync(item.fullPath, "utf8").replace(/\r\n/g, "\n"), "utf8");
      }
    } else if (TEXT_EXTS.has(item.ext)) {
      payload = Buffer.from(fs.readFileSync(item.fullPath, "utf8").replace(/\r\n/g, "\n"), "utf8");
    } else {
      payload = fs.readFileSync(item.fullPath);
    }

    hash.update(item.relPath);
    hash.update("\0");
    hash.update(String(payload.length));
    hash.update("\0");
    hash.update(payload);
    hash.update("\n");
  }

  return {
    contentSha256: hash.digest("hex"),
    fileCount: files.length
  };
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function writeJson(filePath, value) {
  const next = JSON.stringify(value, null, 2) + "\n";
  if (fs.existsSync(filePath)) {
    const prev = fs.readFileSync(filePath, "utf8").replace(/\r\n/g, "\n");
    if (prev === next) return false;
  }
  fs.writeFileSync(filePath, next, "utf8");
  return true;
}

function gitRun(args) {
  try {
    return execFileSync("git", args, { cwd: rootDir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
  } catch {
    return null;
  }
}

function readJsonFromGit(ref, relPath) {
  const posixPath = relPath.split(path.sep).join("/");
  const out = gitRun(["show", `${ref}:${posixPath}`]);
  if (!out) return null;
  try {
    return JSON.parse(out);
  } catch {
    return null;
  }
}

function inferBumpFromGitCommits(baseRef, skillName) {
  const log = gitRun(["log", "--format=%s%n%b", `${baseRef}..HEAD`, "--", `skills/${skillName}`]);
  if (!log) return "patch";
  if (/BREAKING CHANGE|[a-z]+(?:\([^)]+\))?!:/m.test(log)) return "major";
  if (/^feat(?:\([^)]+\))?:/m.test(log)) return "minor";
  return "patch";
}

function hasChangelogHeading(text, version) {
  const normalized = String(text || "").replace(/\r\n/g, "\n");
  for (const line of normalized.split("\n")) {
    const match = line.match(/^##\s+v?([^\s(]+)/);
    if (match && match[1] === version) {
      return true;
    }
  }
  return false;
}

function formatDate(date = new Date()) {
  return date.toISOString().slice(0, 10);
}

function ensureSkillChangelog(skillDir, skillName, version, note, isInitial = false) {
  const changelogPath = path.join(skillDir, "CHANGELOG.md");
  const today = formatDate();
  const bullet = note || (isInitial
    ? `Initial tracked release of \`${skillName}\` at v${version}.`
    : `Updated \`${skillName}\` content and refreshed lockfile metadata.`);

  if (!fs.existsSync(changelogPath)) {
    const content = `# Changelog (${skillName})\n\nAll notable changes to \`${skillName}\` are tracked independently here.\n\n## ${version} (${today})\n\n- ${bullet}\n`;
    fs.writeFileSync(changelogPath, content, "utf8");
    return true;
  }

  const existing = fs.readFileSync(changelogPath, "utf8").replace(/\r\n/g, "\n");
  if (hasChangelogHeading(existing, version)) {
    return false;
  }

  const newSection = `## ${version} (${today})\n\n- ${bullet}\n\n`;
  const firstHeadingIdx = existing.search(/^##\s+/m);
  let next;
  if (firstHeadingIdx !== -1) {
    next = existing.slice(0, firstHeadingIdx) + newSection + existing.slice(firstHeadingIdx);
  } else {
    next = existing.trimEnd() + "\n\n" + newSection;
  }
  fs.writeFileSync(changelogPath, next.replace(/\r\n/g, "\n"), "utf8");
  return true;
}

function getSkillNames() {
  if (!fs.existsSync(skillsDir)) return [];
  return fs
    .readdirSync(skillsDir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)
    .sort(compareCodepoints);
}

function parseArgs(argv) {
  const opts = {
    check: false,
    staged: false,
    list: false,
    json: false,
    bump: "patch",
    base: null,
    note: null,
    overrides: {}
  };

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--check") opts.check = true;
    else if (arg === "--staged") opts.staged = true;
    else if (arg === "--list") opts.list = true;
    else if (arg === "--json") opts.json = true;
    else if (arg === "--bump" && argv[i + 1]) opts.bump = argv[++i];
    else if (arg === "--base" && argv[i + 1]) opts.base = argv[++i];
    else if (arg === "--note" && argv[i + 1]) opts.note = argv[++i];
    else if (arg === "--skill" && argv[i + 1]) {
      const raw = argv[++i];
      const eq = raw.indexOf("=");
      if (eq === -1) {
        opts.overrides[raw] = opts.bump;
      } else {
        opts.overrides[raw.slice(0, eq)] = raw.slice(eq + 1);
      }
    }
  }
  return opts;
}

function checkMode(opts) {
  const skills = getSkillNames();
  const problems = [];

  if (!fs.existsSync(lockPath)) {
    problems.push("Missing skill-versions.lock.json. Run `npm run skills:sync`.");
    return problems;
  }

  const lock = readJson(lockPath);
  const lockSkills = lock.skills || {};
  const marketplace = fs.existsSync(marketplacePath) ? readJson(marketplacePath) : null;
  const codex = fs.existsSync(codexPath) ? readJson(codexPath) : null;
  const rootPkg = fs.existsSync(packageJsonPath) ? readJson(packageJsonPath) : null;

  if (rootPkg && marketplace?.metadata?.version && marketplace.metadata.version !== rootPkg.version) {
    problems.push(
      `marketplace.json metadata.version (${marketplace.metadata.version}) must match package.json version (${rootPkg.version}).`
    );
  }
  if (rootPkg && codex?.version && codex.version !== rootPkg.version) {
    problems.push(`codex-plugin.json version (${codex.version}) must match package.json version (${rootPkg.version}).`);
  }

  for (const lockName of Object.keys(lockSkills)) {
    if (!skills.includes(lockName)) {
      problems.push(`skill-versions.lock.json contains removed skill "${lockName}". Run \`npm run skills:sync\`.`);
    }
  }

  let changedVsBase = new Set();
  if (opts.base) {
    const diffOut = gitRun(["diff", "--name-only", opts.base, "--", "skills/"]);
    if (diffOut) {
      for (const rel of diffOut.split(/\r?\n/)) {
        const parts = rel.trim().split("/");
        if (parts[0] === "skills" && parts[1] && !IGNORED_FILES.has(parts[parts.length - 1])) {
          changedVsBase.add(parts[1]);
        }
      }
    }
  }

  for (const name of skills) {
    const skillDir = path.join(skillsDir, name);
    const pluginPath = path.join(skillDir, ".claude-plugin", "plugin.json");
    if (!fs.existsSync(pluginPath)) {
      problems.push(`${name}: missing .claude-plugin/plugin.json.`);
      continue;
    }

    const plugin = readJson(pluginPath);
    if (!parseSemver(plugin.version)) {
      problems.push(`${name}: plugin.json version "${plugin.version}" is not valid X.Y.Z SemVer.`);
      continue;
    }

    const digest = computeSkillDigest(skillDir);
    const entry = lockSkills[name];
    if (!entry) {
      problems.push(`${name}: missing entry in skill-versions.lock.json. Run \`npm run skills:sync\`.`);
    } else {
      if (entry.version !== plugin.version) {
        problems.push(
          `${name}: plugin.json version (${plugin.version}) != skill-versions.lock.json version (${entry.version}). Run \`npm run skills:sync\`.`
        );
      }
      if (entry.contentSha256 !== digest.contentSha256) {
        problems.push(
          `${name}: skill contents changed (sha256 drift vs skill-versions.lock.json). Run \`npm run skills:sync\` to bump & lock.`
        );
      }
    }

    const subPkgPath = path.join(skillDir, "package.json");
    if (fs.existsSync(subPkgPath)) {
      const subPkg = readJson(subPkgPath);
      if (subPkg.version !== plugin.version) {
        problems.push(`${name}: package.json version (${subPkg.version}) != plugin.json version (${plugin.version}).`);
      }
    }

    if (marketplace && Array.isArray(marketplace.plugins)) {
      const mp = marketplace.plugins.find((p) => p.name === name);
      if (!mp) {
        problems.push(`${name}: missing from .claude-plugin/marketplace.json.`);
      } else if (mp.version !== plugin.version) {
        problems.push(`${name}: marketplace.json version (${mp.version}) != plugin.json version (${plugin.version}).`);
      }
    }

    if (codex && Array.isArray(codex.skills)) {
      const ce = codex.skills.find((s) => s.name === name);
      if (!ce) {
        problems.push(`${name}: missing from codex-plugin.json.`);
      } else if (ce.version !== plugin.version) {
        problems.push(`${name}: codex-plugin.json version (${ce.version}) != plugin.json version (${plugin.version}).`);
      }
    }

    const changelogPath = path.join(skillDir, "CHANGELOG.md");
    if (!fs.existsSync(changelogPath)) {
      problems.push(`${name}: missing skills/${name}/CHANGELOG.md. Run \`npm run skills:sync\`.`);
    } else {
      const chText = fs.readFileSync(changelogPath, "utf8");
      if (!hasChangelogHeading(chText, plugin.version)) {
        problems.push(`${name}: skills/${name}/CHANGELOG.md is missing entry for v${plugin.version}.`);
      }
    }

    if (opts.base && changedVsBase.has(name)) {
      const basePlugin = readJsonFromGit(opts.base, `skills/${name}/.claude-plugin/plugin.json`);
      if (basePlugin && parseSemver(basePlugin.version) && compareSemver(plugin.version, basePlugin.version) <= 0) {
        problems.push(
          `${name}: modified relative to ${opts.base}, but version remained ${plugin.version} (base: ${basePlugin.version}).`
        );
      }
    }
  }

  return problems;
}

function syncMode(opts) {
  const skills = getSkillNames();
  const prevLock = fs.existsSync(lockPath) ? readJson(lockPath) : { schemaVersion: 1, skills: {} };
  const prevSkills = prevLock.skills || {};
  const today = formatDate();

  let stagedSkills = null;
  const touchedFiles = new Set();

  if (opts.staged) {
    const out = gitRun(["diff", "--cached", "--name-only", "--", "skills/"]) || "";
    stagedSkills = new Set();
    for (const rel of out.split(/\r?\n/)) {
      const parts = rel.trim().split("/");
      if (parts[0] === "skills" && parts[1] && !IGNORED_FILES.has(parts[parts.length - 1])) {
        stagedSkills.add(parts[1]);
      }
    }
  }

  const nextLockSkills = {};
  const versions = {};
  const descriptions = {};
  const metaMap = {};

  for (const name of skills) {
    const skillDir = path.join(skillsDir, name);
    const pluginPath = path.join(skillDir, ".claude-plugin", "plugin.json");
    if (!fs.existsSync(pluginPath)) {
      throw new Error(`Missing ${path.relative(rootDir, pluginPath)}`);
    }

    const plugin = readJson(pluginPath);
    const digest = computeSkillDigest(skillDir);
    const prev = prevSkills[name];
    const override = opts.overrides[name];

    // In --staged pre-commit mode, never mutate or bump skills that have no staged changes.
    if (stagedSkills !== null && !stagedSkills.has(name) && prev) {
      nextLockSkills[name] = prev;
      versions[name] = prev.version;
      descriptions[name] = plugin.description || "";
      metaMap[name] = plugin;
      continue;
    }

    let targetVersion = parseSemver(plugin.version) ? plugin.version : "0.1.0";
    let bumped = false;

    if (override) {
      const nextVer = parseSemver(override) ? override : bumpSemver(prev?.version || targetVersion, override);
      if (nextVer !== targetVersion) {
        targetVersion = nextVer;
        bumped = true;
      }
    } else if (!prev) {
      // Brand-new or bootstrapping lockfile. When --base is given, bump existing skills modified vs base.
      if (opts.base) {
        const diff = gitRun(["diff", "--name-only", opts.base, "--", `skills/${name}`]) || "";
        const hasRealDiff = diff
          .split(/\r?\n/)
          .map((l) => l.trim())
          .filter(Boolean)
          .some((l) => !IGNORED_FILES.has(path.basename(l)));
        if (hasRealDiff) {
          const basePlugin = readJsonFromGit(opts.base, `skills/${name}/.claude-plugin/plugin.json`);
          if (basePlugin && parseSemver(basePlugin.version) && compareSemver(targetVersion, basePlugin.version) <= 0) {
            const level = opts.bump !== "patch" ? opts.bump : inferBumpFromGitCommits(opts.base, name);
            targetVersion = bumpSemver(basePlugin.version, level);
          }
        }
      }
      bumped = true;
    } else if (prev.contentSha256 !== digest.contentSha256) {
      // Content changed relative to lockfile. Check whether plugin.json already bumped beyond lockfile.
      if (compareSemver(targetVersion, prev.version) <= 0) {
        let level = opts.bump;
        if (opts.base) {
          const basePlugin = readJsonFromGit(opts.base, `skills/${name}/.claude-plugin/plugin.json`);
          if (basePlugin && parseSemver(basePlugin.version) && compareSemver(targetVersion, basePlugin.version) > 0) {
            // Already bumped beyond base ref cleanly.
            level = null;
          } else {
            level = opts.bump !== "patch" ? opts.bump : inferBumpFromGitCommits(opts.base, name);
          }
        }
        if (level) {
          targetVersion = bumpSemver(prev.version, level);
          bumped = true;
        }
      }
    } else if (opts.base) {
      // Even if lockfile matched locally, ensure version moved ahead of --base if files differ from base
      const diff = gitRun(["diff", "--name-only", opts.base, "--", `skills/${name}`]) || "";
      const hasRealDiff = diff
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter(Boolean)
        .some((l) => !IGNORED_FILES.has(path.basename(l)));
      if (hasRealDiff) {
        const basePlugin = readJsonFromGit(opts.base, `skills/${name}/.claude-plugin/plugin.json`);
        if (basePlugin && parseSemver(basePlugin.version) && compareSemver(targetVersion, basePlugin.version) <= 0) {
          const level = opts.bump !== "patch" ? opts.bump : inferBumpFromGitCommits(opts.base, name);
          targetVersion = bumpSemver(basePlugin.version, level);
          bumped = true;
        }
      }
    }

    if (plugin.version !== targetVersion) {
      plugin.version = targetVersion;
      if (writeJson(pluginPath, plugin)) {
        touchedFiles.add(`skills/${name}/.claude-plugin/plugin.json`);
      }
    }

    const subPkgPath = path.join(skillDir, "package.json");
    if (fs.existsSync(subPkgPath)) {
      const subPkg = readJson(subPkgPath);
      if (subPkg.version !== targetVersion) {
        subPkg.version = targetVersion;
        if (writeJson(subPkgPath, subPkg)) {
          touchedFiles.add(`skills/${name}/package.json`);
        }
      }
    }

    const isInitial = !prev;
    if (ensureSkillChangelog(skillDir, name, targetVersion, opts.note, isInitial)) {
      touchedFiles.add(`skills/${name}/CHANGELOG.md`);
    }

    const unchangedEntry =
      prev && prev.version === targetVersion && prev.contentSha256 === digest.contentSha256 && prev.fileCount === digest.fileCount;

    nextLockSkills[name] = {
      version: targetVersion,
      contentSha256: digest.contentSha256,
      fileCount: digest.fileCount,
      updatedAt: unchangedEntry && prev.updatedAt ? prev.updatedAt : today
    };

    versions[name] = targetVersion;
    descriptions[name] = plugin.description || "";
    metaMap[name] = plugin;

    if (bumped) {
      const prevVerLabel = prev ? `v${prev.version}` : "new";
      console.log(`Synced ${name}: ${prevVerLabel} -> v${targetVersion} (${digest.fileCount} files)`);
    }
  }

  const nextLock = {
    schemaVersion: 1,
    skills: nextLockSkills
  };
  if (writeJson(lockPath, nextLock)) {
    touchedFiles.add("skill-versions.lock.json");
  }

  const rootPkg = fs.existsSync(packageJsonPath) ? readJson(packageJsonPath) : null;
  if (fs.existsSync(marketplacePath)) {
    const marketplace = readJson(marketplacePath);
    if (rootPkg && marketplace.metadata) {
      marketplace.metadata.version = rootPkg.version;
    }
    const existingByName = new Map((marketplace.plugins || []).map((p) => [p.name, p]));
    const updatedPlugins = [];

    for (const p of marketplace.plugins || []) {
      if (!skills.includes(p.name)) continue;
      updatedPlugins.push({
        ...p,
        source: `./skills/${p.name}`,
        description: descriptions[p.name] || p.description,
        version: versions[p.name]
      });
    }

    for (const name of skills) {
      if (existingByName.has(name)) continue;
      const pj = metaMap[name];
      updatedPlugins.push({
        name,
        source: `./skills/${name}`,
        description: descriptions[name],
        version: versions[name],
        author: pj.author || { name: "Souvik Dey", email: "imsovikde@gmail.com" },
        homepage: pj.homepage || `https://souvik-skills.vercel.app/skills/${name}`,
        repository: pj.repository || "https://github.com/imsovikde/souvik-skills",
        license: pj.license || "MIT",
        category: inferMarketplaceCategory(name),
        tags: Array.isArray(pj.keywords) ? pj.keywords : []
      });
    }

    marketplace.plugins = updatedPlugins;
    if (writeJson(marketplacePath, marketplace)) {
      touchedFiles.add(".claude-plugin/marketplace.json");
    }
  }

  if (fs.existsSync(codexPath)) {
    const codex = readJson(codexPath);
    if (rootPkg) {
      codex.version = rootPkg.version;
    }
    const existingCodexByName = new Map((codex.skills || []).map((s) => [s.name, s]));
    const updatedCodexSkills = [];

    for (const entry of codex.skills || []) {
      if (!skills.includes(entry.name)) continue;
      updatedCodexSkills.push({
        name: entry.name,
        version: versions[entry.name],
        path: `skills/${entry.name}`,
        manifest: `skills/${entry.name}/SKILL.md`,
        agent: `skills/${entry.name}/agents/openai.yaml`
      });
    }

    for (const name of skills) {
      if (existingCodexByName.has(name)) continue;
      updatedCodexSkills.push({
        name,
        version: versions[name],
        path: `skills/${name}`,
        manifest: `skills/${name}/SKILL.md`,
        agent: `skills/${name}/agents/openai.yaml`
      });
    }

    codex.skills = updatedCodexSkills;
    if (writeJson(codexPath, codex)) {
      touchedFiles.add("codex-plugin.json");
    }
  }

  if (opts.staged && touchedFiles.size > 0) {
    const stageList = Array.from(touchedFiles).filter(
      (rel) => !stagedSkills || stagedSkills.size > 0 || !rel.startsWith("skills/")
    );
    if (stageList.length > 0) {
      execFileSync("git", ["add", ...stageList], { cwd: rootDir, stdio: "inherit" });
    }
  }

  return Array.from(touchedFiles);
}

function inferMarketplaceCategory(name) {
  if (name === "pr-pilot" || name === "merge-gate" || name === "apex-bug-hunter") {
    return "Code Review & Quality Engineering";
  }
  if (name.includes("exam-predictor")) return "Exam Preparation";
  if (name.includes("rti") || name.includes("cic") || name.includes("legal")) return "Legal & Compliance";
  if (name.includes("logo")) return "Visual Identity";
  if (name.includes("pdf") || name.includes("ocr") || name.includes("presscraft")) return "Document Engineering";
  return "Agent Workflow";
}

function main() {
  const opts = parseArgs(process.argv.slice(2));

  if (opts.list || opts.json) {
    const skills = getSkillNames();
    const lock = fs.existsSync(lockPath) ? readJson(lockPath) : { skills: {} };
    const rows = skills.map((name) => {
      const pluginPath = path.join(skillsDir, name, ".claude-plugin", "plugin.json");
      const pj = fs.existsSync(pluginPath) ? readJson(pluginPath) : {};
      const lockEntry = lock.skills?.[name] || {};
      return {
        name,
        version: pj.version || lockEntry.version || "0.0.0",
        contentSha256: lockEntry.contentSha256 || null,
        fileCount: lockEntry.fileCount || null
      };
    });
    if (opts.json) {
      console.log(JSON.stringify(rows, null, 2));
    } else {
      for (const r of rows) {
        console.log(`${r.name.padEnd(36)} v${r.version}`);
      }
    }
    return;
  }

  if (opts.check) {
    const problems = checkMode(opts);
    if (problems.length > 0) {
      for (const p of problems) console.error(`ERROR: ${p}`);
      process.exit(1);
    }
    console.log("Per-skill version & hash lock check passed.");
    return;
  }

  const changed = syncMode(opts);
  if (changed.length === 0) {
    console.log("All per-skill versions and manifests are already in sync.");
  } else {
    console.log(`Updated ${changed.length} file(s): ${changed.join(", ")}`);
  }
}

const isEntry = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isEntry) {
  main();
}
