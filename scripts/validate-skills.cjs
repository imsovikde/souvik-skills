#!/usr/bin/env node

const { execFileSync } = require("node:child_process");
const fs = require("fs");
const path = require("path");

const rootDir = path.resolve(__dirname, "..");
const skillsDir = path.join(rootDir, "skills");
const readmePath = path.join(rootDir, "README.md");
const packageJsonPath = path.join(rootDir, "package.json");
const marketplacePath = path.join(rootDir, ".claude-plugin", "marketplace.json");
const rootPluginManifestPath = path.join(rootDir, ".claude-plugin", "plugin.json");
const codexManifestPath = path.join(rootDir, "codex-plugin.json");
const lockFilePath = path.join(rootDir, "skill-versions.lock.json");
const syncScriptPath = path.join(rootDir, "scripts", "sync-skill-versions.mjs");
const repositorySource = "imsovikde/souvik-skills";
const namePattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const semverPattern = /^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$/;
const ignoredWalkDirs = new Set(["__pycache__", ".pytest_cache", "node_modules", ".git"]);
const scanTextExts = new Set([
  ".md",
  ".txt",
  ".html",
  ".css",
  ".js",
  ".cjs",
  ".mjs",
  ".ts",
  ".py",
  ".sh",
  ".yaml",
  ".yml",
  ".json",
  ".csv"
]);

function fail(message) {
  console.error(`ERROR: ${message}`);
  process.exitCode = 1;
}

function readFile(filePath) {
  return fs.readFileSync(filePath, "utf8");
}

function parseFrontmatter(markdown) {
  const match = markdown.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/);
  if (!match) {
    return null;
  }

  const fields = {};
  for (const line of match[1].split(/\r?\n/)) {
    const separator = line.indexOf(":");
    if (separator === -1) {
      continue;
    }
    const key = line.slice(0, separator).trim();
    const value = line.slice(separator + 1).trim().replace(/^"|"$/g, "");
    fields[key] = value;
  }
  return fields;
}

function findContextFiles(dir) {
  const matches = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (ignoredWalkDirs.has(entry.name)) {
        continue;
      }
      matches.push(...findContextFiles(fullPath));
    } else if (entry.name.toLowerCase() === "context.md") {
      matches.push(fullPath);
    }
  }
  return matches;
}

function walkSkillFiles(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (ignoredWalkDirs.has(entry.name)) continue;
      walkSkillFiles(path.join(dir, entry.name), out);
    } else if (entry.isFile()) {
      out.push(path.join(dir, entry.name));
    }
  }
  return out;
}

// Built from fragments so this validator does not trigger on its own rules.
const bannedPersonalTerms = [
  { label: "personal nickname", regex: new RegExp("\\bro" + "hit\\b", "i") },
  { label: "personal school name", regex: new RegExp("gole\\s*" + "market|kendriya\\s*" + "vidyalaya", "i") },
  { label: "personal blueprint filename", regex: new RegExp("11_bp_" + "hy", "i") },
  { label: "personal website domain", regex: new RegExp("imsovik" + "de\\.me", "i") },
  { label: "personal WP handle", regex: new RegExp("'im" + "sovik:", "i") },
  { label: "local Windows user path", regex: new RegExp("[A-Za-z]:[/\\\\]Users[/\\\\](?!(?:example|user|<))[A-Za-z0-9._-]+", "i") },
  { label: "local Linux/Unix user path", regex: new RegExp("/(?:home|Users)/(?!(?:runner|user|example|<))[A-Za-z0-9._-]+/", "i") }
];

function isTestOrAuditScript(relPosix) {
  const base = path.posix.basename(relPosix);
  return /^test_/.test(base) || /^audit[-_]/.test(base) || base === "preflight.cjs";
}

function validateSkillPiiHygiene(skillName) {
  const skillDir = path.join(skillsDir, skillName);
  const files = walkSkillFiles(skillDir);

  for (const file of files) {
    const ext = path.extname(file).toLowerCase();
    if (!scanTextExts.has(ext)) continue;

    const relPosix = path.relative(rootDir, file).split(path.sep).join("/");
    if (isTestOrAuditScript(relPosix)) {
      // Allow test assertions/regex detectors, still block explicit school/nickname strings.
      const text = readFile(file);
      for (const check of bannedPersonalTerms.slice(0, 5)) {
        if (check.regex.test(text)) {
          fail(`${relPosix}: contains disallowed ${check.label}. Sanitize before publishing.`);
        }
      }
      continue;
    }

    const text = readFile(file);
    for (const check of bannedPersonalTerms) {
      if (check.regex.test(text)) {
        fail(`${relPosix}: contains disallowed ${check.label}. Sanitize before publishing.`);
      }
    }

    // Outside manifest metadata and repo-governance skills, block personal identity copy in templates/examples.
    const isManifest = relPosix.endsWith("/.claude-plugin/plugin.json") || relPosix.endsWith("/package.json") || relPosix.endsWith("/CHANGELOG.md");
    const isRepoGovernance = skillName === "skill-ship" || skillName === "delink-github" || skillName === "claude-md-init";
    if (!isManifest && !isRepoGovernance) {
      const personRegex = new RegExp("\\bSou" + "vik\\s+Dey\\b", "i");
      const personalEmailRegex = new RegExp("imso" + "vikde@gmail\\.com", "i");
      if (personRegex.test(text)) {
        fail(`${relPosix}: contains author personal name outside package/plugin metadata. Use generic sample data.`);
      }
      if (personalEmailRegex.test(text)) {
        fail(`${relPosix}: contains personal email outside package/plugin metadata. Use generic sample data.`);
      }
    }
  }
}

function validateSkill(skillName) {
  const skillDir = path.join(skillsDir, skillName);
  const skillMd = path.join(skillDir, "SKILL.md");
  const openaiYaml = path.join(skillDir, "agents", "openai.yaml");

  if (!namePattern.test(skillName) || skillName.length > 63) {
    fail(`${skillName}: folder name must be lowercase hyphen-case and under 64 characters.`);
  }

  if (!fs.existsSync(skillMd)) {
    fail(`${skillName}: missing SKILL.md.`);
    return;
  }

  const frontmatter = parseFrontmatter(readFile(skillMd));
  if (!frontmatter) {
    fail(`${skillName}: SKILL.md must start with YAML frontmatter.`);
    return;
  }

  const keys = Object.keys(frontmatter).sort();
  const allowed = ["description", "name"];
  if (keys.join(",") !== allowed.join(",")) {
    fail(`${skillName}: SKILL.md frontmatter must contain only name and description.`);
  }

  if (frontmatter.name !== skillName) {
    fail(`${skillName}: frontmatter name must match folder name.`);
  }

  if (!frontmatter.description || frontmatter.description.length < 40) {
    fail(`${skillName}: description must clearly explain when to use the skill.`);
  }

  if (!fs.existsSync(openaiYaml)) {
    fail(`${skillName}: missing agents/openai.yaml.`);
    return;
  }

  const yaml = readFile(openaiYaml);
  for (const field of ["display_name", "short_description", "default_prompt"]) {
    if (!yaml.includes(`${field}:`)) {
      fail(`${skillName}: agents/openai.yaml missing interface.${field}.`);
    }
  }

  if (!yaml.includes(`$${skillName}`)) {
    fail(`${skillName}: default_prompt must mention $${skillName}.`);
  }

  validateSkillPiiHygiene(skillName);
}

function validateReadmeInstallMatrix(skills) {
  if (!fs.existsSync(readmePath)) {
    fail("Missing README.md.");
    return;
  }

  const readme = readFile(readmePath);
  for (const skillName of skills) {
    if (!readme.includes(`\`${skillName}\``)) {
      fail(`${skillName}: README.md must include a catalog entry for this skill.`);
    }

    if (!readme.includes(`npx -y skills add ${repositorySource} --skill ${skillName} --agent <agent>`)) {
      fail(`${skillName}: README.md must include the project-only cross-agent install command.`);
    }

    if (!readme.includes(`npx -y skills add ${repositorySource} --skill ${skillName} --agent <agent> -g`)) {
      fail(`${skillName}: README.md must include the global cross-agent install command.`);
    }

    if (!readme.includes(`npx -y skills use ${repositorySource}@${skillName} | <agent-cli>`)) {
      fail(`${skillName}: README.md must include the try-once cross-agent command.`);
    }

    if (!readme.includes(`$${skillName}`)) {
      fail(`${skillName}: README.md must include an example prompt that mentions $${skillName}.`);
    }
  }
}

function readJson(filePath, label) {
  if (!fs.existsSync(filePath)) {
    fail(`Missing ${label} (${path.relative(rootDir, filePath)}).`);
    return null;
  }
  try {
    return JSON.parse(readFile(filePath));
  } catch (error) {
    fail(`${label} is not valid JSON: ${error.message}`);
    return null;
  }
}

function validateMarketplaceManifests(skills) {
  const pkg = readJson(packageJsonPath, "package.json");
  const marketplace = readJson(marketplacePath, "Claude Code marketplace manifest");
  const codexManifest = readJson(codexManifestPath, "Codex plugin manifest");
  const lockFile = readJson(lockFilePath, "skill-versions.lock.json");
  const rootVersion = pkg ? pkg.version : null;

  if (fs.existsSync(rootPluginManifestPath)) {
    fail(
      "Remove .claude-plugin/plugin.json: the repository root is not a plugin directory (it holds the " +
        "Next.js site, docs, and tooling). Every marketplace entry must source a real plugin folder " +
        "under skills/, each carrying its own .claude-plugin/plugin.json."
    );
  }

  if (marketplace) {
    const pluginEntries = Array.isArray(marketplace.plugins) ? marketplace.plugins : [];

    for (const entry of pluginEntries) {
      if (entry.source === "./") {
        fail(
          `marketplace.json entry "${entry.name}" sources the repository root ("./"). The root is not a ` +
            "plugin directory; point every entry at its own skills/<skill-name> folder."
        );
      }
    }

    for (const skillName of skills) {
      const entry = pluginEntries.find((plugin) => plugin.name === skillName);
      if (!entry) {
        fail(`marketplace.json missing a plugin entry for skill "${skillName}".`);
        continue;
      }
      if (entry.source !== `./skills/${skillName}`) {
        fail(`marketplace.json entry "${skillName}" must set "source": "./skills/${skillName}" (its own folder, not a shared root) so it never shares a source with another entry.`);
      }

      const skillPluginPath = path.join(skillsDir, skillName, ".claude-plugin", "plugin.json");
      const skillPlugin = readJson(skillPluginPath, `${skillName} plugin manifest`);
      if (skillPlugin) {
        if (skillPlugin.name !== skillName) {
          fail(`skills/${skillName}/.claude-plugin/plugin.json name "${skillPlugin.name}" must equal "${skillName}".`);
        }
        if (!skillPlugin.version || !semverPattern.test(skillPlugin.version)) {
          fail(`skills/${skillName}/.claude-plugin/plugin.json version "${skillPlugin.version}" must be valid SemVer (X.Y.Z).`);
        }
        if (entry.version !== skillPlugin.version) {
          fail(`marketplace.json entry "${skillName}" version ${entry.version} must match skills/${skillName}/.claude-plugin/plugin.json version ${skillPlugin.version}.`);
        }
        if (entry.description && skillPlugin.description !== entry.description) {
          fail(`skills/${skillName}/.claude-plugin/plugin.json description must match the marketplace.json entry description.`);
        }

        if (lockFile && lockFile.skills) {
          const lockEntry = lockFile.skills[skillName];
          if (!lockEntry) {
            fail(`skill-versions.lock.json missing entry for "${skillName}". Run \`npm run skills:sync\`.`);
          } else if (lockEntry.version !== skillPlugin.version) {
            fail(`skill-versions.lock.json version (${lockEntry.version}) for "${skillName}" must match plugin.json (${skillPlugin.version}).`);
          }
        }
      }
    }

    for (const entry of pluginEntries) {
      if (!skills.includes(entry.name)) {
        fail(`marketplace.json entry "${entry.name}" does not correspond to a skill folder.`);
      }
    }

    if (rootVersion && marketplace.metadata && marketplace.metadata.version && marketplace.metadata.version !== rootVersion) {
      fail(`marketplace.json metadata.version ${marketplace.metadata.version} must match root package.json version ${rootVersion}.`);
    }

    const releaseCfgPath = path.join(rootDir, "release-please-config.json");
    if (fs.existsSync(releaseCfgPath)) {
      const releaseCfg = readJson(releaseCfgPath, "release-please-config.json");
      const extraFiles = releaseCfg && releaseCfg.packages && releaseCfg.packages["."] && Array.isArray(releaseCfg.packages["."]["extra-files"])
        ? releaseCfg.packages["."]["extra-files"]
        : [];
      const hasMeta = extraFiles.some((e) => e && e.path === ".claude-plugin/marketplace.json" && e.jsonpath === "$.metadata.version");
      const hasCodexRoot = extraFiles.some((e) => e && e.path === "codex-plugin.json" && e.jsonpath === "$.version");
      if (!hasMeta) {
        fail("release-please-config.json missing extra-files entry for .claude-plugin/marketplace.json ($.metadata.version).");
      }
      if (!hasCodexRoot) {
        fail("release-please-config.json missing extra-files entry for codex-plugin.json ($.version).");
      }
      const coupledSkillExtra = extraFiles.find((e) => e && typeof e.path === "string" && e.path.startsWith("skills/"));
      if (coupledSkillExtra) {
        fail(
          `release-please-config.json must not couple "${coupledSkillExtra.path}" to root package releases; ` +
            "individual skills are versioned independently via plugin.json and skill-versions.lock.json."
        );
      }
    }
  }

  if (codexManifest) {
    if (rootVersion && codexManifest.version !== rootVersion) {
      fail(`codex-plugin.json version ${codexManifest.version} must match root package.json version ${rootVersion}.`);
    }
    const codexSkillEntries = Array.isArray(codexManifest.skills) ? codexManifest.skills : [];
    const codexSkills = codexSkillEntries.map((skill) => (typeof skill === "string" ? skill : skill.name));
    for (const skillName of skills) {
      const entry = codexSkillEntries.find((s) => (typeof s === "string" ? s === skillName : s.name === skillName));
      if (!entry) {
        fail(`codex-plugin.json missing skill "${skillName}".`);
        continue;
      }
      const skillPluginPath = path.join(skillsDir, skillName, ".claude-plugin", "plugin.json");
      if (typeof entry === "object" && fs.existsSync(skillPluginPath)) {
        const sp = readJson(skillPluginPath, `${skillName} plugin manifest`);
        if (sp && entry.version !== sp.version) {
          fail(`codex-plugin.json skill "${skillName}" version (${entry.version}) must match plugin.json version (${sp.version}).`);
        }
      }
    }
    for (const skillName of codexSkills) {
      if (!skills.includes(skillName)) {
        fail(`codex-plugin.json lists "${skillName}", which is not a skill folder.`);
      }
    }
  }

  if (fs.existsSync(syncScriptPath)) {
    try {
      execFileSync(process.execPath, [syncScriptPath, "--check"], { cwd: rootDir, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
    } catch (error) {
      const stderr = String(error.stderr || error.stdout || error.message).trim();
      for (const line of stderr.split(/\r?\n/)) {
        if (line.trim()) {
          fail(line.replace(/^ERROR:\s*/, ""));
        }
      }
    }
  }
}

if (!fs.existsSync(skillsDir)) {
  fail("Missing skills directory.");
} else {
  const skills = fs
    .readdirSync(skillsDir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)
    .sort();

  if (skills.length === 0) {
    fail("No skills found.");
  }

  for (const skill of skills) {
    validateSkill(skill);
  }

  validateReadmeInstallMatrix(skills);
  validateMarketplaceManifests(skills);
}

const contextFiles = findContextFiles(rootDir);
for (const filePath of contextFiles) {
  fail(`Remove context.md file: ${path.relative(rootDir, filePath)}`);
}

if (!process.exitCode) {
  console.log("Skill validation passed.");
}
