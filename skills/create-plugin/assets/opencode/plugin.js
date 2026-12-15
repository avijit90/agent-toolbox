// Managed by create-plugin (scripts/host_packaging.py). Rerun its `sync` command instead of editing this file.
//
// OpenCode 2.x plugin. Registers, from files in this package only:
//   - every top-level skills/<name>/SKILL.md as a native skill,
//   - the agents in .opencode/agents,
//   - the slash commands in .opencode/commands.
//
// It does not inject prompts into sessions, read credentials or use the
// network. Hosts without the 2.x skill/agent/command plugin domains get an
// inert plugin. Keep non-default exports out of this file: older hosts treat
// every named export as a plugin function.

import { collectAgents, collectCommands, collectSkills } from "../lib/components.js";

const PLUGIN_ID = __PLUGIN_ID__;

const supports = (ctx) =>
  ["skill", "agent", "command"].every((domain) => typeof ctx?.[domain]?.transform === "function");

// A rejected payload throws inside the host callback and can disable the whole
// plugin, so contain failures per component.
const each = (label, items, apply) => {
  for (const item of items) {
    try {
      apply(item);
    } catch (err) {
      console.error(`[${PLUGIN_ID}] ${label} "${item.id ?? item.name}" rejected by host, skipping:`, err);
    }
  }
};

async function setup(ctx) {
  if (!supports(ctx)) return;

  const skills = collectSkills();
  await ctx.skill.transform((draft) => each("skill", skills, (skill) => draft.add(skill)));

  const agents = collectAgents();
  await ctx.agent.transform((draft) =>
    each("agent", agents, (agent) =>
      draft.update(agent.id, (info) => {
        info.name = agent.id;
        if (agent.description) info.description = agent.description;
        info.mode = agent.mode;
        info.system = agent.system;
      }),
    ),
  );

  const commands = collectCommands();
  await ctx.command.transform((draft) =>
    each("command", commands, (command) =>
      draft.add({
        name: command.name,
        ...(command.description ? { description: command.description } : {}),
        ...(command.agent ? { agent: command.agent } : {}),
        template: command.template,
      }),
    ),
  );
}

export default { id: PLUGIN_ID, setup };
