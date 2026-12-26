# Skills

A curated library of AI skills — reusable prompt templates and instructions for automating common tasks with Claude Code and other AI tools.

## Skill index

| Skill | Category | What it does |
|---|---|---|
| [`definitive-docs`](dev-workflow/definitive-docs/SKILL.md) | dev-workflow | Writes and repairs docs, comments and agent instruction files so that they state what holds instead of narrating edits, without losing warnings, evidence, decisions or open questions. Ships a scanner that lists candidate wordings and says what it could not read. |
| [`docs-audit`](dev-workflow/docs-audit.md) | dev-workflow | Checks whether docs of any field are true and usable by comparing them with what they describe. Walks each task as the reader, also when it goes wrong, has the findings challenged before anything is changed, decides whether the doc or the system is wrong, and reports what was not checked. |
| [`docs-knowledge-base`](dev-workflow/docs-knowledge-base/SKILL.md) | dev-workflow | Finds, writes, and restructures docs in a nested markdown knowledge base (area folders, numbered docs, required frontmatter). Ships `build-index.py`, which generates every `INDEX.md` table from frontmatter and checks links, plus starter templates. |
| [`fresh-eyes-review`](dev-workflow/fresh-eyes-review.md) | dev-workflow | Gives every MR or PR one review from a model that didn't write it: one reviewer tier per MR (standard, or deep for complex or crucial changes), a prompt built on concrete inputs, a read-only run, triage of the findings by how likely they are in real use, and about two rounds. Works with any provider. |
| [`git-commit`](dev-workflow/git-commit.md) | dev-workflow | Generates a Conventional Commits message from staged changes and creates the commit. |
| [`handoff-doc`](dev-workflow/handoff-doc.md) | dev-workflow | Writes a `handoff.md` capturing session state so the next session resumes without repeating dead ends. |
| [`orchestrated-agent-run`](dev-workflow/orchestrated-agent-run/SKILL.md) | dev-workflow | Lands a queue of code changes with little supervision. It first asks the user which models handle which role, then groups the queue into build jobs of related items. One builder at a time commits each item and runs one internal live review per job; a pre-flight per job runs ahead, a diff reviewer reviews each item commit as it lands and sends its findings to the running builder, and a live reviewer checks each finished job while the next one builds. One fix round per job, and a minor-bug pass at the end. It picks each job's reasoning effort to fit the job. `roles.md` holds the model question and the CLI runner contract; `prompts.md` holds the prompt skeletons. |
| [`phased-implementation`](dev-workflow/phased-implementation.md) | dev-workflow | Breaks a large change into phases that each end with the repository working, tracking deferred work in a plan file. |
| [`right-sized-rules`](dev-workflow/right-sized-rules.md) | dev-workflow | Checks and sets how strict a rule should be, in docs, runbooks, policies, agent instructions, lint rules and validators of any field. Finds examples, defaults and first guesses that act as hard limits, keeps firm rules and decisions firm, and turns every change to those into a question for whoever has authority over them. |
| [`test-audit`](dev-workflow/test-audit/SKILL.md) | dev-workflow | Gates every new or changed test on the behaviour it protects, and audits existing tests for low-value, implementation-coupled or duplicate coverage and the test-only production seams they keep alive. `CAMPAIGN.md` covers pruning a whole subsystem's tests. |
| [`llm-council`](decision-making/llm-council.md) | decision-making | Runs a high-stakes decision past five AI advisors who analyze it from different angles, peer-review each other, and synthesize a verdict. |
| [`second-opinion`](decision-making/second-opinion/SKILL.md) | decision-making | Gets independent second opinions on a diagnosis, decision or fix from any number of other models, chosen by the user with an effort level recommended from the problem's difficulty. Each model gets the same raw evidence and none of your conclusions, runs read-only, and is checked for workspace changes before its answer is compared and triaged. Ships `run-opinion.sh` (Codex, agy, Claude Code) and usage readers for comparing models on speed and accuracy. |
| [`socratic-tutor`](learning/socratic-tutor.md) | learning | Tutors a topic to mastery through questions: a diagnostic places the starting level, a skill map tracks each subskill from 0 to 5, and spaced review and a final assessment confirm it. Only when asked to be taught, quizzed or drilled. |
| [`walk-me-through`](learning/walk-me-through.md) | learning | Guides a hands-on task while the user makes every edit and runs every command. Steps go in dependency order, so nothing is used before a step creates it, and each gives the location, pasteable content, what it does and what to expect. |

## What is a skill?

A skill is a markdown file containing a structured prompt or instruction set that can be invoked in an AI session to perform a well-defined task. Skills are reusable, composable, and easy to share.

A skill takes one of two layouts:

- **Flat** — `<category>/<skill-name>.md`, for a skill that is only a prompt.
- **Bundle** — `<category>/<skill-name>/SKILL.md` plus supporting files, for a skill that ships scripts or references. The whole directory is installed, so those files travel with the skill.

## Structure

```
skills/
├── decision-making/  # Multi-perspective analysis and decision frameworks
├── dev-workflow/     # General software development workflow skills
├── learning/         # Teaching, tutoring, and knowledge-building skills
└── templates/        # Authoring templates for new skills
```

## Installation

Clone the repo and run the install script to install all skills to `~/.claude/skills/`:

```bash
git clone git@github.com:wooneusean/skills.git
cd skills
chmod +x install.sh
./install.sh
```

To update after pulling new changes:

```bash
git pull
./install.sh
```

Each skill is installed as `~/.claude/skills/<skill-name>/SKILL.md`, the layout Claude Code discovers. Installing a bundle replaces any existing directory of that name, so removed supporting files do not linger.

## Using skills

Once installed, skills are available in Claude Code sessions. Trigger them by saying the phrases described in each skill's `description` frontmatter field.

## Adding a new skill

1. Choose the appropriate category directory (or create one if none fits)
2. Copy `templates/skill-template.md` as your starting point
3. Fill in the metadata and prompt body
4. Add a row to the [skill index](#skill-index)
5. Test the skill in a Claude Code session before committing

## Categories

| Directory | Purpose |
|---|---|
| `decision-making/` | Multi-perspective analysis and decision frameworks |
| `dev-workflow/` | Code review, debugging, refactoring, and general dev tasks |
| `learning/` | Teaching, tutoring, and knowledge-building skills |
| `templates/` | Boilerplate for authoring new skills |
