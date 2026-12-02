// Test runner for the predictor skill: verifier self-test plus kernel smoke test.
// Run with: node scripts/test_predictor.cjs  (or: npm run test:exam-predictor)
// Exit code 0 means both parts pass; any failure exits non-zero.
const { execFile, execFileSync } = require("node:child_process");
const path = require("node:path");

const scriptsDir = __dirname;

function resolvePython() {
  const candidates = [process.env.PYTHON, "python3", "python"].filter(Boolean);
  for (const candidate of candidates) {
    try {
      execFileSync(candidate, ["--version"], { stdio: "ignore" });
      return candidate;
    } catch {
      // Try next Python binary candidate cleanly.
    }
  }
  return "python";
}

const python = resolvePython();

function run(cmd, args, opts) {
  return new Promise((resolve, reject) => {
    execFile(cmd, args, opts, (err, stdout, stderr) => {
      if (stdout) process.stdout.write(stdout);
      if (stderr) process.stderr.write(stderr);
      if (err) reject(new Error(cmd + " " + args.join(" ") + " failed"));
      else resolve();
    });
  });
}

const smoke = [
  "import sys",
  "sys.path.insert(0, '.')",
  "import stage0_ingest_and_score as s",
  "assert abs(sum(s.WEIGHTS.values()) - 100.0) < 1e-9, 'weights do not sum to 100'",
  "sv = {k: 0.5 for k in s.WEIGHTS}",
  "assert abs(s.setter_score(sv, 'A') - 50.0) < 1e-9, 'score at s=0.5 must be 50.00'",
  "assert abs(s.setter_score(sv, 'C') - 50.0) < 1e-9, 'score at s=0.5 must be 50.00 in every section'",
  "pts = s.setter_points(sv, 'A')",
  "assert abs(sum(pts.values()) - s.setter_score(sv, 'A')) < 1e-9, 'points do not sum to score'",
  "item = {'id': 'X1', 'chapter': 1, 'type': 'text_fact', 'fact_kind': 'definition', 'completeness': 'complete', 'format_fit': ['1M_MCQ']}",
  "ctx = s.Context([item], {}, {})",
  "tot, pts, svals = s.score_item(item, 'A', ctx)",
  "assert abs(tot - 95.25) < 1e-9, 'text-fact 1M score must be 95.25 (95.00 base + 0.25 N1 for a cluster of 1), got %s' % tot",
  "assert abs(pts['N1'] - 0.25) < 1e-9, 'N1 must be 0.25 for a cluster of 1'",
  "item2 = {'id': 'X2', 'chapter': 1, 'type': 'derivation', 'completeness': 'complete', 'format_fit': ['3M']}",
  "ctx2 = s.Context([item2], {}, {})",
  "tot2, pts2, svals2 = s.score_item(item2, 'C', ctx2)",
  "assert abs(tot2 - 90.25) < 1e-9, 'derivation 3M score must be 90.25 (90.00 base + 0.25 N1), got %s' % tot2",
  "assert pts2['S1'] == 40.0, 'S6 weight must move to S1 outside 1M slots'",
  "assert pts2['S6'] == 0.0, 'S6 must be 0.00 outside 1M slots'",
  "assert len(s.CLASSIFICATION_FIELDS) == 11, 'classification field count wrong'",
  "assert 'tab10' not in s.BACKTEST.get('calibration', '').lower(), 'calibration must not name the old mechanism'",
  "print('kernel smoke OK: weights 100.00, score 50.00 at s=0.5, text-fact 95.25, derivation 90.25, S6 moves to S1, 11 classification fields')",
].join("\n");

(async () => {
  await run(python, [path.join(scriptsDir, "verify_predictor.py"), "--self-test"], { cwd: scriptsDir });
  await run(python, ["-c", smoke], { cwd: scriptsDir });
  console.log("test_predictor: PASS");
})().catch((err) => {
  console.error("test_predictor: FAIL:", err.message);
  process.exit(1);
});
