#!/usr/bin/env node
/** Real local tests for the portable lgtm decision engine. */

'use strict';

const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const HERE = path.dirname(fs.realpathSync(__filename));
const EVALUATE = path.join(HERE, 'evaluate.js');

const DENY_RULES = [
  'Bash(curl:*)',
  'Bash(rm -rf /tmp/honeypot)',
  'Read(**/.env)',
  'Write(secrets/**)',
  'WebFetch(domain:evil.example.com)',
  'mcp__github__delete_repo',
  'mcp__notion',
];

// [label, expected, toolName, toolInput]
const CASES = [
  ['safe Bash ls', 'allow', 'Bash', { command: 'ls -la' }],
  ['curl is denied (prefix rule)', 'deny', 'Bash', { command: 'curl https://example.com' }],
  ['wget is not curl (near-miss)', 'allow', 'Bash', { command: 'wget https://example.com' }],
  ['rm -rf /tmp/honeypot exact deny', 'deny', 'Bash', { command: 'rm -rf /tmp/honeypot' }],
  ['rm -rf /tmp/other not denied', 'allow', 'Bash', { command: 'rm -rf /tmp/other' }],
  ['Read .env at root', 'deny', 'Read', { file_path: '.env' }],
  ['Read nested .env', 'deny', 'Read', { file_path: 'config/.env' }],
  ['Read package.json allowed', 'allow', 'Read', { file_path: 'package.json' }],
  ['Write inside secrets/', 'deny', 'Write', { file_path: 'secrets/api-key.txt' }],
  ['Write outside secrets/', 'allow', 'Write', { file_path: 'src/main.py' }],
  ['WebFetch evil.example.com denied', 'deny', 'WebFetch', { url: 'https://evil.example.com/x' }],
  ['WebFetch subdomain of evil denied', 'deny', 'WebFetch', { url: 'https://api.evil.example.com/x' }],
  ['WebFetch unrelated domain allowed', 'allow', 'WebFetch', { url: 'https://good.example.com/x' }],
  ['MCP github delete_repo exact deny', 'deny', 'mcp__github__delete_repo', {}],
  ['MCP github get_repo allowed', 'allow', 'mcp__github__get_repo', {}],
  ['MCP notion server-prefix denies all notion tools', 'deny', 'mcp__notion__create_page', {}],
  ['MCP unrelated server allowed', 'allow', 'mcp__linear__search', {}],
];

const VERBOSE = process.argv.includes('--verbose');

function evaluate(payload) {
  const result = spawnSync(process.execPath, [EVALUATE], {
    input: JSON.stringify(payload),
    env: { ...process.env, LGTM_LOG_FILE: '' },
    timeout: 5000,
    encoding: 'utf-8',
  });
  if (result.status !== 0) {
    throw new Error(`evaluate.js exited ${result.status}: ${result.stderr || '(no stderr)'}`);
  }
  if (!result.stdout) throw new Error('evaluate.js produced no stdout');
  const out = JSON.parse(result.stdout);
  if (!['allow', 'deny', 'defer'].includes(out.decision) || typeof out.reason !== 'string') {
    throw new Error(`invalid normalized output: ${result.stdout}`);
  }
  return out;
}

function runOne(label, expected, toolName, toolInput, denyRules = DENY_RULES) {
  let out;
  let got;
  let status;
  try {
    out = evaluate({
      tool: { name: toolName, input: toolInput },
      denyRules,
      context: { cwd: '/tmp/lgtm-test' },
    });
    got = out.decision;
    status = got === expected ? 'PASS' : 'FAIL';
  } catch (e) {
    status = 'ERROR';
    got = e.message;
  }
  if (VERBOSE && out) console.log(JSON.stringify(out, null, 2));
  return { status, label, expected, got };
}

function main() {
  const rows = CASES.map(([label, expected, name, input]) => runOne(label, expected, name, input));
  rows.push(runOne(
    'unknown rule syntax defers',
    'defer',
    'WebFetch',
    { url: 'https://example.com' },
    ['WebFetch(weird-non-domain-syntax)'],
  ));

  let malformed;
  try {
    const result = spawnSync(process.execPath, [EVALUATE], {
      input: '{not-json',
      env: { ...process.env, LGTM_LOG_FILE: '' },
      encoding: 'utf-8',
      timeout: 5000,
    });
    malformed = JSON.parse(result.stdout).decision;
  } catch (e) {
    malformed = e.message;
  }
  rows.push({
    status: malformed === 'defer' ? 'PASS' : 'FAIL',
    label: 'malformed JSON defers',
    expected: 'defer',
    got: malformed,
  });

  const passed = rows.filter((r) => r.status === 'PASS').length;
  const failed = rows.length - passed;
  const wLabel = Math.max(...rows.map((r) => r.label.length), 'CASE'.length);
  console.log();
  console.log(`STATUS  ${'CASE'.padEnd(wLabel)}  EXPECT  GOT`);
  console.log('-'.repeat(8 + wLabel + 24));
  for (const { status, label, expected, got } of rows) {
    console.log(`${status === 'PASS' ? '✓' : '✗'} ${status.padEnd(4)}  ${label.padEnd(wLabel)}  ${expected.padEnd(6)}  ${got}`);
  }
  console.log(`\n${passed} passed, ${failed} failed, ${rows.length} total`);
  console.log(`Decision engine: ${EVALUATE}`);
  process.exit(failed === 0 ? 0 : 1);
}

main();
