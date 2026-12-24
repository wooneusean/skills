---
name: second-opinion
description: Gets independent second opinions on a diagnosis, decision, plan or fix from one or more other models, each given the same raw evidence and none of your conclusions, then compares their answers with yours and triages the differences. The user picks the models and their reasoning effort; the skill recommends the effort from how hard the problem is. Use this when the user asks for a second opinion, a cross-check, a sanity check, "ask Sol/Gemini/GPT/Claude", "what would another model say", or wants to compare how models do on a problem, and on your own when you are unsure of a diagnosis or about to recommend a risky fix and an independent read would change what you do. For reviewing an MR or PR diff, use fresh-eyes-review instead.
---

# Second opinion

A model that reads your conclusions tends to confirm them. A second opinion is worth having only when it comes from the evidence alone: the reviewer gets the facts you collected, never your diagnosis or your proposed fix, and reaches its own answer. Differences between its answer and yours are the point. They show where your reasoning skipped a step or where the evidence is thin.

## 1. Choose the models and effort with the user

Ask once per task, with the harness's question tool if it has one:

1. **Which models.** Any number, from any provider whose CLI is installed (Codex, agy for Gemini, Claude Code, others), or a fresh-context subagent of the current session. Several models at once cost more but show which findings are robust: a point every model reaches independently is strong; verify a point only one raises before relying on it.
2. **Which effort for each.** Recommend a level from this table and let the user override it:

| The problem | Recommended effort |
|---|---|
| A factual or config sanity check, one file or one number | low or medium |
| A diagnosis across a few logs or files, or an ops change with moderate risk | high |
| A root cause spanning several systems, a fix that runs against production, data safety, concurrency, or a case where earlier reasoning has already been wrong | the model's highest level (xhigh or max) |

- **Effort names differ in meaning between providers.** The same label buys very different amounts of reasoning, and higher effort costs time and quota. Measure it from each tool's usage record (section 5) rather than assuming two providers' "xhigh" match.
- **Check quota before high-effort runs** on a plan with a usage window (for example `agy usage`), and say what a run will cost against it.
- **Name the models and efforts** in your status to the user.

## 2. Build the evidence pack

Put everything the reviewer may read in one folder, and nothing else:

- **An observations file** (`observations.md`): what was measured, with times, sources and numbers. Write each line as an observation ("RSS rose from 13.4 GB to 14.3 GB between 17:36 and 17:43"), not an interpretation ("the leak continued").
- **The raw material:** logs, metric samples, command output, the scripts that collected them. For code questions, give a checkout pinned to the commit in question, with the evidence in a subfolder such as `_evidence/`.
- **Code locations** to read, without saying what they prove.

Keep out of the pack:

- your diagnosis, ranked hypotheses, and proposed fix;
- words that carry a conclusion: "root cause", "the leak", "the bug in X";
- other reviewers' answers, earlier rounds' answers, and any scoring rubric;
- names that suggest a test or comparison (`bench`, `eval`, `rubric`, model names). Some models behave differently when they can tell they are being tested.

Place the folder where its parent directory holds nothing else, so a stray `ls ..` shows no notes, reviews or rubric. Give each run its own copy when a provider's sandbox can write inside its workspace (section 4).

When something in the observations is your own summary of raw data, keep the raw data in the pack too. Reviewers check summaries against the raw files and catch errors in them.

## 3. Write one prompt for every model

Save it as a file and send the same file to every model:

```text
You are giving an independent diagnosis of <the problem, in one neutral
line>. Read-only: change no files, make no network calls, run nothing that
reaches another machine. Everything collected is in this folder:
`observations.md` (start here) and <the other files>. Reach your own
conclusions from the evidence. Where it is not enough, say what you would
check and how.

Answer:

1. <What is happening, and why: the mechanism, with the specific numbers
   from the files that support it.>
2. <Whether the current <config | code | plan> is right, setting by setting:
   what each does here and how it can fail.>
3. <What you would change, in order: concrete values with the reasoning from
   the data, the risk of each change, how to apply it and how to verify it.>
4. <What else to check or monitor.>
5. Anything in the evidence that may be misread or should not be trusted.

Classify each finding as (a) established by the evidence, (b) likely but
unproven, or (c) speculative.
```

- **Ask for concrete values with their reasoning.** Numbers that cap something (timeouts, memory limits, thresholds, sample sizes) are where reviewers most often go wrong, and the reasoning shows whether a number comes from the data.
- **Ask questions the evidence can answer.** For a question that depends on facts you left out, add those facts to the pack instead of hinting in the prompt.
- **For a later round,** add the new evidence to the pack and ask only about it. Leave earlier answers out.

## 4. Run each model read-only

`scripts/run-opinion.sh` runs one request and records the result:

```bash
scripts/run-opinion.sh <codex|agy|claude> <model> <effort|-> <workspace> <prompt-file> <out-dir> <name>
```

It writes the answer to `<out-dir>/<name>.md`, the transcript to `<name>.log`, token usage and tool calls to `<name>.usage.txt`, and the exit code, wall time and a workspace-integrity result to `<name>.exit`. `OPINION_TIMEOUT` (default `45m`) bounds the run.

- **Run every model in parallel as background tasks** that the harness tracks, so each completion wakes you. A detached `nohup` gives no completion signal.
- **Keep `<out-dir>` outside the workspace and outside its parent folder.**
- **Codex** runs with `-s read-only`, reasoning effort set through `model_reasoning_effort`, and every MCP server from `~/.codex/config.toml` switched off.
  - **Where unprivileged user namespaces are restricted** (Ubuntu 24.04+ with `kernel.apparmor_restrict_unprivileged_userns=1`), Codex's bubblewrap sandbox fails with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`. Every shell command is then denied, and the run still exits 0 with an answer saying it could not read the folder. Check `codex sandbox linux -- true` first. When it fails, run with `-s danger-full-access` on a disposable copy of the workspace and rely on the prompt's read-only rule and the integrity check.
- **agy (Gemini)** runs in print mode with `--sandbox`, deny rules for file writes, URL fetches and MCP calls, and allow rules for file reads and shell commands.
  - **Sign-in outside a login shell:** agy reads its saved token from a file only when it detects an SSH session; otherwise it asks the desktop keyring. On a headless host with no keyring (a systemd service, cron, an agent's shell), print mode then reports "You are not logged into Antigravity" and waits for a browser sign-in, even though the same command works over SSH. Setting `SSH_CONNECTION` (for example `SSH_CONNECTION="127.0.0.1 1 127.0.0.1 22"`) makes it use the token file.
  - **Model ids:** `agy models` lists them. An id that carries an effort level (`gemini-4-neon-high`) takes `-` as the effort.
  - **Print mode cannot ask for approval.** A tool call that no allow rule covers ends the run: the answer is empty, the result event lists `denied_actions`, and the log reads `no output produced`. A call that a deny rule matches returns an error to the model instead, and the run goes on.
  - **Shell commands must be allowed (`command(*)`).** agy lists directories and searches files only through the shell; its `read_file` reads one known path. Narrower rules do not work as a read-only allow-list in agy 1.6.1: `command(grep *)` does not match `grep -rn needle .`, so the first unmatched command ends the run, and a deny on `command(*)` overrides every narrower allow.
  - **Shell commands are not contained.** On Linux with agy 1.6.1, a command reaches the network and writes anywhere the user can, home directory included, with or without `--sandbox` (measured 2026-12-21). The prompt's read-only rule is what keeps the run read-only. The integrity check catches writes inside the workspace; the audit in `<name>.usage.txt` lists every shell tool call the run made and every path outside the workspace it named.
  - **Protected paths:** agy asks before reading some paths, such as a git worktree's `.git` file, so the script allows `read_file(*)`. The shell can read those paths regardless.
  - **git:** runs with `GIT_CONFIG_GLOBAL=/dev/null`, because the agy 1.5 sandbox cannot read files that a global git config includes.
  - **Skills:** agy loads skills from `~/.agents/skills` on its own; the audit lists which.
- **Claude Code** runs `claude -p` in plan mode, with no MCP servers and no saved session. Inside a Claude Code session, a fresh-context subagent given the same prompt file and told it only reads works too.
- **Another CLI:** check its `--help` for a read-only or sandbox mode. When it has none, run it on a disposable copy of the workspace and rely on the integrity check.

## 5. Check each run before reading it

- **Exit code:** read `<name>.exit` first. A non-zero exit or a missing answer means the run failed; say so instead of reporting a partial answer. agy exits 0 with an empty `<name>.md` when print mode denied a tool call; `<name>.usage.txt` then lists `denied actions`.
- **Integrity:** `<name>.exit` reports whether any file in the workspace changed. A change means the run broke the read-only rule; report it and judge the answer with that in mind.
- **Isolation:** the agy audit lists every shell tool call the run made and every path outside the workspace it named. A command that reaches the network or writes outside the workspace breaks the read-only rule; report it with the answer. A path naming your notes, the out-dir or another review contaminates that answer.
- **Setup differences:** record anything that differs between runs: skills a CLI loaded on its own, proxies in front of a provider, different evidence. These belong in the report.

## 6. Compare and triage

Read every answer, then compare them with each other and with your own view.

- **Agreement:** a finding that several models reach independently, or that matches yours, is strong.
- **Disagreement:** settle it with a cheap check against the code, logs or live system when one exists, before choosing a side.
- **New findings:** verify a surprising claim (a commit, a file:line, a number) before relying on it. Credit it once it checks out.
- **Operational numbers:** check every proposed timeout, limit or threshold against the observed data (durations, peaks, counts) before adopting it. A value that sits below an observed healthy run turns a recommendation into an outage.
- **Your own errors:** when a reviewer shows your summary or your earlier fix was wrong, say so plainly and correct the record.

Report to the user:

- **Per model:** effort, wall time, tokens (including reasoning tokens where the tool records them) and tool calls, from `<name>.exit` and `<name>.usage.txt`.
- **Where the answers agree,** and where they differ and why.
- **What each found that the others missed.**
- **What you accept and what you skip,** with the reason for each.
- **The recommended action,** with the change it makes to your earlier plan, if any.

## 7. Comparing models (when the user asks how they compare)

- **Write the scoring rubric before reading any answer.** Base it on the ground truth when it is known (what experiments later proved), not on one model's answer. Score each item 0 (missed or wrong), 1 (partial or hedged) or 2 (correct, with evidence). Count wrong factual claims separately.
- **Keep the rubric out of every workspace** (section 2).
- **Measure speed and cost from the tools' own records:** wall time from `<name>.exit`, tokens and tool calls from `<name>.usage.txt`. For Codex, `scripts/codex-usage.py <run.log>` reads the session's rollout file; for agy, `scripts/agy-stream.py` reads the event stream.
- **Report the caveats** with the scores: one run per model, who scored it and what they already knew, and every setup difference from section 5.
