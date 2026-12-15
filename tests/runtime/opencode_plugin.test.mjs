// Contract tests for the OpenCode plugin (.opencode/plugins/agent-toolbox.js).
//
// The only fake is the OpenCode 2.x plugin context, which is the external API
// boundary. It enforces the payload shapes observed from OpenCode 2.4.1:
//   ctx.skill.transform(fn)   fn(draft) with draft.add({id,name,description?,autoinvoke?,path,content})
//   ctx.agent.transform(fn)   fn(draft) with draft.update(id, (info) => void) and Agent.Info fields
//   ctx.command.transform(fn) fn(draft) with draft.add({name,description?,template,agent?,model?,subagent?})
// Everything else (the repository files, frontmatter parsing, discovery) is real.
// Run: node --test tests/runtime/opencode_plugin.test.mjs

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const plugin = (await import(path.join(ROOT, ".opencode/plugins/agent-toolbox.js"))).default;
const { default: rootEntry } = await import(path.join(ROOT, "index.js"));
const { parseFrontmatter } = await import(path.join(ROOT, ".opencode/lib/components.js"));

const SKILL_KEYS = new Set(["id", "name", "description", "autoinvoke", "path", "content"]);
const COMMAND_KEYS = new Set(["name", "description", "template", "agent", "model", "subagent"]);
const AGENT_MODES = new Set(["subagent", "primary", "all"]);

// Host fake. `rejectSkill` makes the host throw for one skill id, as the real
// host does when a payload fails its schema.
function fakeHost({ rejectSkill } = {}) {
  const skills = [];
  const agents = new Map();
  const commands = [];
  const ctx = {
    skill: {
      transform: async (fn) =>
        fn({
          add(info) {
            for (const key of Object.keys(info)) assert.ok(SKILL_KEYS.has(key), `unknown skill field ${key}`);
            for (const key of ["id", "name", "path", "content"]) {
              assert.equal(typeof info[key], "string", `skill ${key} must be a string`);
            }
            if (info.id === rejectSkill) throw new Error("Skill.Info schema mismatch");
            skills.push(info);
          },
          list: () => skills,
        }),
    },
    agent: {
      transform: async (fn) =>
        fn({
          update(id, mutate) {
            assert.equal(typeof mutate, "function", "agent.update takes (id, mutator)");
            const info = agents.get(id) ?? { id, name: id, mode: "primary", hidden: false };
            mutate(info);
            assert.ok(AGENT_MODES.has(info.mode), `agent ${id}: bad mode ${info.mode}`);
            for (const key of ["name", "description", "system"]) {
              if (info[key] !== undefined) assert.equal(typeof info[key], "string");
            }
            agents.set(id, info);
          },
        }),
    },
    command: {
      transform: async (fn) =>
        fn({
          add(info) {
            for (const key of Object.keys(info)) assert.ok(COMMAND_KEYS.has(key), `unknown command field ${key}`);
            assert.equal(typeof info.name, "string");
            assert.equal(typeof info.template, "string");
            commands.push(info);
          },
        }),
    },
  };
  return { ctx, skills, agents, commands };
}

async function register(options) {
  const host = fakeHost(options);
  await plugin.setup(host.ctx);
  return host;
}

// Independent oracle: top-level skill directories, found without the plugin code.
const topLevelSkillIds = fs
  .readdirSync(path.join(ROOT, "skills"), { withFileTypes: true })
  .filter((e) => e.isDirectory() && fs.existsSync(path.join(ROOT, "skills", e.name, "SKILL.md")))
  .map((e) => e.name)
  .sort();

test("plugin identity and entrypoints", () => {
  assert.equal(plugin.id, "agent-toolbox");
  assert.equal(typeof plugin.setup, "function");
  assert.equal(rootEntry, plugin, "index.js must re-export the same plugin");
  const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, "package.json"), "utf8"));
  assert.equal(pkg.type, "module");
  assert.ok(fs.existsSync(path.join(ROOT, pkg.main)), "package.json main must exist");
});

test("registers exactly the top-level skills, never the vendored upstream copies", async () => {
  const { skills } = await register();
  assert.deepEqual(skills.map((s) => s.id).sort(), topLevelSkillIds);
  assert.ok(topLevelSkillIds.length >= 20);
  for (const skill of skills) {
    assert.ok(!skill.path.includes(`${path.sep}upstream${path.sep}`), `${skill.id} came from vendored upstream`);
    assert.equal(path.dirname(path.dirname(skill.path)), path.join(ROOT, "skills"));
  }
});

test("every registered skill has a valid, host-ready payload", async () => {
  const { skills } = await register();
  for (const skill of skills) {
    assert.equal(skill.name, skill.id, "frontmatter name must match the directory");
    assert.ok(skill.description && skill.description.length > 20, `${skill.id} needs a description`);
    assert.ok(path.isAbsolute(skill.path) && fs.existsSync(skill.path));
    assert.ok(skill.content.trim().length > 0);
    assert.ok(!skill.content.startsWith("---"), `${skill.id} content must have frontmatter stripped`);
  }
});

test("skills listed in the Claude marketplace are all registered", async () => {
  const market = JSON.parse(fs.readFileSync(path.join(ROOT, ".claude-plugin/marketplace.json"), "utf8"));
  const packaged = new Set(market.plugins.flatMap((p) => p.skills ?? []).map((s) => path.basename(s)));
  const { skills } = await register();
  const ids = new Set(skills.map((s) => s.id));
  for (const id of packaged) assert.ok(ids.has(id), `${id} is in a Claude plugin but not registered`);
});

test("multi-line descriptions survive frontmatter parsing", () => {
  const { data, body } = parseFrontmatter(
    '---\nname: demo\ndescription: >\n  first line\n  second line\nother: "quoted"\n---\nBody\n',
  );
  assert.equal(data.name, "demo");
  assert.equal(data.description, "first line second line");
  assert.equal(data.other, "quoted");
  assert.equal(body, "Body\n");
  assert.deepEqual(parseFrontmatter("no frontmatter"), { data: {}, body: "no frontmatter" });
});

test("agents: workspace coordinators, output styles and the grader", async () => {
  const { agents } = await register();
  assert.deepEqual(
    [...agents.keys()].sort(),
    [
      "radical-candor-v1",
      "radical-candor-v2",
      "style-grader",
      "workspace-creator",
      "workspace-explorer",
      "workspace-maintainer",
    ],
  );
  for (const id of ["workspace-creator", "workspace-explorer", "workspace-maintainer"]) {
    const agent = agents.get(id);
    assert.equal(agent.mode, "all", `${id} must be selectable as primary and callable as subagent`);
    assert.ok(agent.description.length > 40);
    assert.match(agent.system, /`workspace-lifecycle`/);
    assert.match(agent.system, /`subagent` tool/);
    assert.match(agent.system, /self-review/, `${id} must disclose the no-delegation fallback`);
    assert.doesNotMatch(agent.system, /CLAUDE_PLUGIN_ROOT|Agent tool|Claude Code/);
  }
  assert.equal(agents.get("style-grader").mode, "subagent");
  assert.equal(agents.get("radical-candor-v2").mode, "primary");
  assert.match(agents.get("radical-candor-v2").description, /approximation/i);
  const styleBody = fs
    .readFileSync(path.join(ROOT, "plugins/principal-engineer-eval/output-styles/radical-candor-v2.md"), "utf8")
    .split(/^---\r?\n[\s\S]*?\r?\n---\r?\n/m)
    .pop()
    .trim();
  assert.equal(agents.get("radical-candor-v2").system, styleBody, "style agent must reuse the style file as-is");
});

test("coordinator mode and reference files exist in workspace-lifecycle", async () => {
  const { agents } = await register();
  const modes = { "workspace-creator": "setup", "workspace-maintainer": "update", "workspace-explorer": "discover" };
  for (const [id, mode] of Object.entries(modes)) {
    const text = agents.get(id).system;
    assert.ok(text.includes(`mode \`${mode}\``), `${id} must use mode ${mode}`);
    const ref = text.match(/`(references\/[a-z-]+\.md)`/)?.[1];
    assert.ok(ref, `${id} names a lifecycle reference`);
    assert.ok(fs.existsSync(path.join(ROOT, "skills/workspace-lifecycle", ref)), `${ref} must exist`);
  }
});

test("commands target registered agents and every skill they name exists", async () => {
  const { commands, agents, skills } = await register();
  const skillIds = new Set(skills.map((s) => s.id));
  assert.deepEqual(
    commands.map((c) => c.name).sort(),
    ["eval-style", "workspace-creator", "workspace-explorer", "workspace-maintainer"],
  );
  assert.equal(new Set(commands.map((c) => c.name)).size, commands.length);
  for (const command of commands) {
    assert.ok(command.description);
    assert.match(command.template, /\$ARGUMENTS/);
    if (command.agent) assert.ok(agents.has(command.agent), `${command.name} targets unknown agent`);
    for (const [, id] of command.template.matchAll(/`([a-z][a-z0-9-]+)` skill/g)) {
      assert.ok(skillIds.has(id), `${command.name} names unknown skill ${id}`);
    }
  }
});

test("a host-rejected skill is skipped without losing the rest or the other components", async () => {
  const errors = [];
  const original = console.error;
  console.error = (...args) => errors.push(args.join(" "));
  try {
    const host = await register({ rejectSkill: "create-skill" });
    assert.equal(host.skills.length, topLevelSkillIds.length - 1);
    assert.ok(!host.skills.some((s) => s.id === "create-skill"));
    assert.ok(host.agents.size > 0 && host.commands.length > 0);
  } finally {
    console.error = original;
  }
  assert.ok(errors.some((e) => e.includes("create-skill")), "the rejection must be reported");
});

test("hosts without the 2.x domains get an inert plugin", async () => {
  for (const ctx of [undefined, {}, { skill: {}, session: {} }, { skill: { transform() {} } }]) {
    assert.equal(await plugin.setup(ctx), undefined);
  }
});

test("setup is deterministic and idempotent across runs", async () => {
  const a = await register();
  const b = await register();
  assert.deepEqual(a.skills, b.skills);
  assert.deepEqual([...a.agents.entries()], [...b.agents.entries()]);
  assert.deepEqual(a.commands, b.commands);
});

test("setup performs no network access", async () => {
  const realFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => {
    calls += 1;
    throw new Error("network is not allowed");
  };
  try {
    await register();
  } finally {
    globalThis.fetch = realFetch;
  }
  assert.equal(calls, 0);
});

test("plugin sources do not touch the network, processes, or the environment", () => {
  const files = ["index.js", ".opencode/plugins/agent-toolbox.js", ".opencode/lib/components.js"];
  const forbidden = /node:(http|https|net|dns|child_process|tls|dgram)|\bfetch\(|process\.env|XMLHttpRequest|require\(/;
  for (const file of files) {
    const source = fs.readFileSync(path.join(ROOT, file), "utf8");
    assert.doesNotMatch(source.replace(/\/\/.*|\/\*[\s\S]*?\*\//g, ""), forbidden, `${file} uses a forbidden API`);
  }
});

test("the plugin does not hook session messages (no prompt injection)", () => {
  const source = fs.readFileSync(path.join(ROOT, ".opencode/plugins/agent-toolbox.js"), "utf8");
  assert.doesNotMatch(source, /session\.hook|chat\.messages\.transform|EXTREMELY_IMPORTANT/);
});
