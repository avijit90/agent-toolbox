// Pure discovery of the components this package registers with OpenCode.
// Reads only files inside the package: no network, no environment, no host state.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");

// Minimal frontmatter reader: top-level `key: value` pairs, quoted values and
// `>`/`|` block scalars with indented continuation lines. Not a YAML parser;
// nested maps flatten into their parent key, which is enough for the
// name/description/mode/agent fields used here.
export function parseFrontmatter(text) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!match) return { data: {}, body: text };
  const data = {};
  let last = null;
  for (const raw of match[1].split("\n")) {
    const line = raw.replace(/\r$/, "");
    const colon = line.indexOf(":");
    if (colon > 0 && !/^\s/.test(line)) {
      last = line.slice(0, colon).trim();
      const value = line.slice(colon + 1).trim();
      data[last] = /^[>|][+-]?$/.test(value) ? "" : value;
    } else if (last !== null && line.trim() !== "") {
      data[last] = `${data[last]} ${line.trim()}`.trim();
    }
  }
  for (const key of Object.keys(data)) {
    data[key] = data[key].replace(/^(["'])([\s\S]*)\1$/, "$2");
  }
  return { data, body: match[2] };
}

const readDir = (dir) => (fs.existsSync(dir) ? fs.readdirSync(dir, { withFileTypes: true }) : []);

// Every top-level skills/<name>/SKILL.md. Skills nested deeper (the vendored
// upstream copies under skills/standard-docs/upstream) are deliberately not
// advertised.
export function collectSkills(root = PACKAGE_ROOT) {
  const skillsDir = path.join(root, "skills");
  const skills = [];
  for (const entry of readDir(skillsDir).sort((a, b) => a.name.localeCompare(b.name))) {
    if (!entry.isDirectory() || entry.name.startsWith(".")) continue;
    const file = path.join(skillsDir, entry.name, "SKILL.md");
    if (!fs.existsSync(file)) continue;
    const { data, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
    skills.push({
      id: entry.name,
      name: data.name || entry.name,
      ...(data.description ? { description: data.description } : {}),
      path: file,
      content: body,
    });
  }
  return skills;
}

const markdownFiles = (dir) =>
  readDir(dir)
    .filter((e) => e.isFile() && e.name.endsWith(".md"))
    .map((e) => path.join(dir, e.name))
    .sort();

// Coordinator and grader agents authored for OpenCode in .opencode/agents/.
export function collectAgents(root = PACKAGE_ROOT) {
  return markdownFiles(path.join(root, ".opencode", "agents")).map((file) => {
    const { data, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
    return {
      id: path.basename(file, ".md"),
      description: data.description,
      mode: data.mode || "subagent",
      system: body.trim(),
      path: file,
    };
  });
}

// Output styles have no OpenCode counterpart. The closest native equivalent is
// a primary agent whose system prompt is the style body, so the existing style
// files are reused as-is rather than copied.
export function collectStyleAgents(root = PACKAGE_ROOT) {
  const dir = path.join(root, "plugins", "principal-engineer-eval", "output-styles");
  return markdownFiles(dir).map((file) => {
    const { data, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
    const id = path.basename(file, ".md");
    return {
      id,
      description: `Output-style approximation: ${data.description || data.name || id}`,
      mode: "primary",
      system: body.trim(),
      path: file,
    };
  });
}

// Judge agents shipped in the principal-engineer-eval plugin. They carry no
// Claude-specific text, so the same file is registered as an OpenCode subagent.
export function collectGraderAgents(root = PACKAGE_ROOT) {
  const dir = path.join(root, "plugins", "principal-engineer-eval", "agents");
  return markdownFiles(dir).map((file) => {
    const { data, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
    const id = path.basename(file, ".md");
    return { id, description: data.description, mode: "subagent", system: body.trim(), path: file };
  });
}

// Slash commands authored for OpenCode in .opencode/commands/.
export function collectCommands(root = PACKAGE_ROOT) {
  return markdownFiles(path.join(root, ".opencode", "commands")).map((file) => {
    const { data, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
    return {
      name: path.basename(file, ".md"),
      description: data.description,
      agent: data.agent,
      template: body.trim(),
      path: file,
    };
  });
}
