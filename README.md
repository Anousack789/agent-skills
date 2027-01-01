# agent-skills

A collection of reusable AI agent skills structured for [`npx skills`](https://skills.sh) / `skills.sh`.

## Available Skills

| Skill | Description |
| :--- | :--- |
| [`ship-swarm`](skills/ship-swarm/SKILL.md) | **Plan → Configure → Parallel Execute → Integrate & Two-Stage Review.** On Antigravity, Claude Code and Codex, workers default to the next available model tier below Main unless you specify a model. Main handles the work if no lower tier can be confirmed. |

## Installation

Replace `<owner>` with your GitHub username or organization.

### Install all skills (global)

```bash
npx skills add <owner>/agent-skills -g
```

### Install a specific skill (global)

```bash
npx skills add <owner>/agent-skills@ship-swarm -g
```

> Omit `-g` if you want to install skills into the current project only.

## Repository Structure

```text
agent-skills/
├── skills/
│   └── ship-swarm/
│       └── SKILL.md
├── .gitignore
├── LICENSE
└── README.md
```

## Adding a New Skill

1. Create a new directory under `skills/<skill-name>/` using lowercase kebab-case naming (e.g., `skills/my-skill/`).
2. Add a `SKILL.md` file inside that directory with valid YAML frontmatter:

   ```markdown
   ---
   name: my-skill
   description: >-
     Concise description of what this skill does and when an agent should use it.
   ---

   # My Skill

   Detailed instructions for the agent...
   ```

3. *(Optional)* Add supporting subdirectories such as `references/`, `scripts/`, or `assets/` inside `skills/<skill-name>/` if the skill needs them.
4. Add the new skill to the **Available Skills** table in this `README.md`.

## License

[MIT](LICENSE)
