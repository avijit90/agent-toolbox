/**
 * Agent Toolbox plugin for OpenCode 2.x.
 *
 * Registers, from files in this package only:
 *   - every top-level skills/<name>/SKILL.md as a native skill,
 *   - the workspace coordinator agents (.opencode/agents) and the style grader,
 *   - the output styles as primary agents (closest native equivalent),
 *   - the slash commands in .opencode/commands.
 *
 * It does not inject prompts into user sessions, read credentials, or use the
 * network. Only the OpenCode 2.x plugin context (setup) is supported; hosts
 * that do not provide ctx.skill/ctx.agent/ctx.command get an inert plugin.
 * Keep non-default exports out of this file: older hosts treat every named
 * export as a plugin function.
 */

import {
  collectAgents,
  collectCommands,
  collectGraderAgents,
  collectSkills,
  collectStyleAgents,
} from "../lib/components.js";

const supports = (ctx) =>
  ["skill", "agent", "command"].every((domain) => typeof ctx?.[domain]?.transform === "function");

// A rejected payload throws synchronously inside the host callback and can
// disable the whole plugin, so contain failures per component.
const each = (label, items, apply) => {
  for (const item of items) {
    try {
      apply(item);
    } catch (err) {
      console.error(`[agent-toolbox] ${label} "${item.id ?? item.name}" rejected by host, skipping:`, err);
    }
  }
};

async function setup(ctx) {
  if (!supports(ctx)) return;

  const skills = collectSkills();
  await ctx.skill.transform((draft) => each("skill", skills, (skill) => draft.add(skill)));

  const agents = [...collectAgents(), ...collectStyleAgents(), ...collectGraderAgents()];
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

export default { id: "agent-toolbox", setup };
