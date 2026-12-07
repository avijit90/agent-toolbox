#!/usr/bin/env node
/**
 * Seeded property/fuzz tests for the lgtm decision engine.
 *
 * Covers malformed payloads, unsupported rule syntax, path/glob edges, deny
 * precedence, determinism, audit logging, and the normalized output contract.
 * No live harness is involved.
 */

'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const HERE = path.dirname(fs.realpathSync(__filename));
const EVALUATE = path.join(HERE, 'evaluate.js');
const { evaluate, parseRule, pathMatches } = require('./evaluate.js');

let passed = 0;
let failed = 0;
const failures = [];

function check(label, condition, detail = '') {
  if (condition) {
    passed++;
  } else {
    failed++;
    failures.push(`${label}${detail ? ` — ${detail}` : ''}`);
  }
}

function runCli(input, env = {}) {
  const result = spawnSync(process.execPath, [EVALUATE], {
    input: typeof input === 'string' ? input : JSON.stringify(input),
    env: { ...process.env, LGTM_LOG_FILE: '', ...env },
    encoding: 'utf-8',
    timeout: 10000,
  });
  return result;
}

function cliDecision(input, env) {
  const result = runCli(input, env);
  check(`cli exit zero for ${JSON.stringify(input).slice(0, 60)}`, result.status === 0, `status ${result.status}`);
  let parsed;
  try {
    parsed = JSON.parse(result.stdout);
  } catch (e) {
    check('cli emitted one JSON object', false, `raw=${JSON.stringify(result.stdout).slice(0, 120)}`);
    return { decision: 'ERROR', reason: String(e) };
  }
  check(
    'cli output shape is normalized',
    ['allow', 'deny', 'defer'].includes(parsed.decision) && typeof parsed.reason === 'string' && parsed.reason.length > 0,
    JSON.stringify(parsed),
  );
  return parsed;
}

// ---------------------------------------------------------------- malformed input
const MALFORMED = [
  ['empty stdin', ''],
  ['not JSON', '{not-json'],
  ['JSON null', 'null'],
  ['JSON array', '[]'],
  ['missing denyRules', { tool: { name: 'Bash', input: {} } }],
  ['non-string tool name', { tool: { name: 1, input: {} }, denyRules: [] }],
  ['empty tool name', { tool: { name: '', input: {} }, denyRules: [] }],
  ['array tool input', { tool: { name: 'Bash', input: [] }, denyRules: [] }],
  ['null tool', { tool: null, denyRules: [] }],
  ['denyRules not an array', { tool: { name: 'Bash', input: {} }, denyRules: 'Bash(curl:*)' }],
  ['denyRules contains non-string', { tool: { name: 'Bash', input: {} }, denyRules: [1] }],
  ['denyRules contains null', { tool: { name: 'Bash', input: {} }, denyRules: [null] }],
];
for (const [label, input] of MALFORMED) {
  const out = cliDecision(input);
  check(`malformed ${label} defers`, out.decision === 'defer', `got ${out.decision}`);
}

// ---------------------------------------------------------------- rule parsing
const PARSED = [
  ['Bash', 'Bash', null],
  ['Bash(git push)', 'Bash', 'git push'],
  ['Bash(git push:*)', 'Bash', 'git push:*'],
  ['Bash()', 'Bash', ''],
  ['Read(**/.env)', 'Read', '**/.env'],
  ['mcp__github', 'mcp__github', null],
  ['mcp__github__create_issue', 'mcp__github__create_issue', null],
  ['Read(a)b(c)', 'Read', 'a)b(c'],
  ['Bash(a)(b)', 'Bash', 'a)(b'],
];
for (const [rule, tool, arg] of PARSED) {
  const parsed = parseRule(rule);
  check(`parseRule ${rule}`, parsed && parsed.tool === tool && parsed.arg === arg, JSON.stringify(parsed));
}
for (const bad of ['', '   ', 'Bash(', 'web fetch', 'Bash(a)b', '(a)']) {
  check(`parseRule rejects ${JSON.stringify(bad)}`, parseRule(bad) === null, JSON.stringify(parseRule(bad)));
}

// ---------------------------------------------------------------- path glob edges
const PATHS = [
  ['.env', '**/.env', true],
  ['config/.env', '**/.env', true],
  ['a/b/.env', '**/.env', true],
  ['env', '**/.env', false],
  ['x.env', '**/.env', false],
  ['secrets/api-key.txt', 'secrets/**', true],
  ['secrets', 'secrets/**', true],
  ['secretsx/api-key.txt', 'secrets/**', false],
  ['src/main.py', '*.py', true],
  ['src/main.js', '*.py', false],
  ['f1.txt', 'f[0-9].txt', true],
  ['fa.txt', 'f[0-9].txt', false],
  ['a+b.txt', 'a+b.txt', true],
  ['x[.txt', 'x[.txt', true],
  ['docs/readme.md', 'docs/**', true],
  ['other/readme.md', 'docs/**', false],
  ['readme.md', '**/readme.md', true],
  ['a/b/readme.md', '**/readme.md', true],
  ['notes/2024/plan.md', '**/plan.md', true],
];
for (const [value, pattern, expected] of PATHS) {
  check(`pathMatches ${value} ~ ${pattern}`, pathMatches(value, pattern) === expected, `expected ${expected}`);
}

// ---------------------------------------------------------------- deny precedence
check(
  'matching rule wins over later unparseable rule',
  evaluate('Bash', { command: 'curl https://example.com' }, ['Bash(curl:*)', 'Bash((']).decision === 'deny',
);
check(
  'unparseable rule alone defers',
  evaluate('Read', { file_path: 'a.txt' }, ['Read(']).decision === 'defer',
);
check(
  'malformed rule after a non-match still defers',
  evaluate('Bash', { command: 'ls' }, ['Bash(rm:*)', 'Bash((']).decision === 'defer',
);
check(
  'empty rule list allows',
  evaluate('Bash', { command: 'ls' }, []).decision === 'allow',
);
check(
  'mcp server prefix does not match sibling prefix',
  evaluate('mcp__github_extra__x', {}, ['mcp__github']).decision === 'allow',
);
check(
  'mcp server prefix matches qualified tool',
  evaluate('mcp__github__x', {}, ['mcp__github']).decision === 'deny',
);

// ---------------------------------------------------------------- seeded properties
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rand = mulberry32(0x5eed1234);
function pick(values) {
  return values[Math.floor(rand() * values.length)];
}

const TOOLS = ['Bash', 'Read', 'Write', 'Edit', 'Glob', 'WebFetch', 'mcp__github__create_issue', 'mcp__notion__page', 'MysteryTool'];
const RULES = [
  'Bash(curl:*)', 'Bash(git push)', 'Bash', 'Read(**/.env)', 'Read(*.py)', 'Write(secrets/**)',
  'WebFetch(domain:evil.example.com)', 'mcp__github', 'mcp__github__create_issue', 'MysteryTool',
  'Bash((', 'Not a rule', 'WebFetch(nonsense)', 'Read(', 'mcp__',
];
const INPUTS = [
  { command: 'curl https://example.com' },
  { command: 'git push' },
  { command: 'ls -la' },
  { file_path: '.env' },
  { file_path: 'src/app.py' },
  { path: 'secrets/key' },
  { notebook_path: 'a/b/.env' },
  { url: 'https://evil.example.com/path' },
  { url: 'https://good.example.com/path' },
  {},
];

const seen = { allow: 0, deny: 0, defer: 0 };
for (let i = 0; i < 400; i++) {
  const toolName = pick(TOOLS);
  const input = pick(INPUTS);
  const rules = Array.from({ length: Math.floor(rand() * 4) }, () => pick(RULES));
  const first = evaluate(toolName, input, rules);
  const second = evaluate(toolName, input, rules);
  check(`property ${i} decision is valid`, ['allow', 'deny', 'defer'].includes(first.decision), JSON.stringify(first));
  check(`property ${i} reason is a string`, typeof first.reason === 'string' && first.reason.length > 0);
  check(`property ${i} is deterministic`, first.decision === second.decision);
  check(`property ${i} empty rules allow`, rules.length > 0 || first.decision === 'allow');
  seen[first.decision]++;
}
check('properties exercised all three decisions', seen.allow > 0 && seen.deny > 0 && seen.defer > 0, JSON.stringify(seen));

// ---------------------------------------------------------------- audit logging
const logDir = fs.mkdtempSync(path.join(os.tmpdir(), 'lgtm-fuzz-'));
const logFile = path.join(logDir, 'lgtm.jsonl');
const longCommand = 'echo ' + 'x'.repeat(400);
const logged = cliDecision(
  { tool: { name: 'Bash', input: { command: longCommand } }, denyRules: [], context: { cwd: '/tmp/fuzz' } },
  { LGTM_LOG_FILE: logFile },
);
check('logged decision is allow', logged.decision === 'allow', JSON.stringify(logged));
try {
  const entry = JSON.parse(fs.readFileSync(logFile, 'utf-8').trim());
  check('log entry has tool/decision/cwd', entry.tool === 'Bash' && entry.decision === 'allow' && entry.cwd === '/tmp/fuzz');
  check('log entry truncates long inputs', entry.input.command.length < longCommand.length && /\(\d+ chars\)/.test(entry.input.command));
} catch (e) {
  check('log file is valid JSONL', false, String(e));
}
const unwritable = cliDecision(
  { tool: { name: 'Bash', input: { command: 'ls' } }, denyRules: [], context: { cwd: '/tmp/fuzz' } },
  { LGTM_LOG_FILE: logDir },
);
check('logging failure never changes the decision', unwritable.decision === 'allow', JSON.stringify(unwritable));
fs.rmSync(logDir, { recursive: true, force: true });

// ---------------------------------------------------------------- report
console.log();
for (const failure of failures) console.log(`✗ FAIL  ${failure}`);
console.log(`property/fuzz checks: ${passed} passed, ${failed} failed`);
process.exit(failed === 0 ? 0 : 1);
