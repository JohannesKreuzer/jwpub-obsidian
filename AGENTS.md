# Notes for AI agents

This repository contains a skill that follows the open [Agent Skills](https://agentskills.io) standard.

- To convert a `.jwpub` file into Obsidian or Markdown notes: read `skills/jwpub-obsidian/SKILL.md` completely and follow it.
- `skills/jwpub-obsidian/` is the only source. `plugin.json`, `.claude-plugin/` and `.agents/plugins/` only hold installation metadata; keep the version number identical in both `plugin.json` files.
- Keep the instructions in `SKILL.md` tool-neutral (no tool names or fixed paths of a particular program).
- Text written into notes comes from `LABELS` in `convert.py`; add new labels for every language.
- Do not commit `.jwpub` files or content generated from them.
