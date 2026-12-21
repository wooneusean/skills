#!/usr/bin/env bash
# Runs one second-opinion request read-only against a workspace and records the result.
#
# usage: run-opinion.sh <provider> <model> <effort|-> <workspace> <prompt-file> <out-dir> <name>
#   provider  codex | agy | claude
#   model     the provider's model id (`agy models`, `codex --help`, `claude --help`)
#   effort    the provider's reasoning-effort level, or - for the model's default
#
# Writes into <out-dir>:
#   <name>.md         the final answer
#   <name>.log        the CLI's stderr and transcript
#   <name>.exit       exit code, wall seconds, and whether the workspace changed
#   <name>.usage.txt  tokens and tool calls, when the provider records them
#   <name>.jsonl      agy only: the raw event stream
# Environment: OPINION_TIMEOUT (default 45m) bounds the run.
set -uo pipefail

if [ $# -ne 7 ]; then
  sed -n '4,8p' "$0" >&2
  exit 2
fi
provider=$1 model=$2 effort=$3 ws=$4 prompt=$5 out=$6 name=$7
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
timeout_spec=${OPINION_TIMEOUT:-45m}
mkdir -p "$out"
[ -f "$prompt" ] || { echo "no prompt file: $prompt" >&2; exit 2; }
[ -d "$ws" ] || { echo "no workspace: $ws" >&2; exit 2; }

# timeout(1) when the system has it (gtimeout from Homebrew coreutils otherwise).
if command -v timeout >/dev/null 2>&1; then timeout_cmd=(timeout "$timeout_spec")
elif command -v gtimeout >/dev/null 2>&1; then timeout_cmd=(gtimeout "$timeout_spec")
else timeout_cmd=(); fi

# Checksums of every workspace file outside .git, before and after the run.
snapshot() { (cd "$ws" && find . -type f -not -path './.git/*' -not -path '*/.git/*' -print0 | sort -z | xargs -0 shasum 2>/dev/null); }
before=$(mktemp); after=$(mktemp)
snapshot > "$before"
start=$(date +%s)

case "$provider" in
  codex)
    # Every MCP server configured for Codex is switched off for this run.
    mcp_off=()
    if [ -f "$HOME/.codex/config.toml" ]; then
      while read -r srv; do
        mcp_off+=(-c "mcp_servers.${srv}.enabled=false")
      done < <(grep -oE '^\[mcp_servers\.[A-Za-z0-9_-]+\]' "$HOME/.codex/config.toml" | sed -E 's/^\[mcp_servers\.(.*)\]$/\1/')
    fi
    effort_args=()
    [ "$effort" != "-" ] && effort_args=(-c "model_reasoning_effort=\"$effort\"")
    ${timeout_cmd[@]+"${timeout_cmd[@]}"} codex exec -m "$model" ${effort_args[@]+"${effort_args[@]}"} -s read-only --skip-git-repo-check \
      -C "$ws" ${mcp_off[@]+"${mcp_off[@]}"} -o "$out/$name.md" "$(cat "$prompt")" </dev/null >"$out/$name.log" 2>&1
    rc=$?
    python3 "$here/codex-usage.py" "$out/$name.log" > "$out/$name.usage.txt" 2>&1
    ;;
  agy)
    # Print mode cannot ask for approval: a tool call no allow rule covers ends the run
    # with no output. Tool writes, URL fetches and MCP are denied, which returns an
    # error to the model and lets the run go on. File reads are allowed everywhere,
    # since agy asks before reading some paths (a worktree's .git file among them).
    # Shell commands are allowed, because agy lists and searches files only through
    # the shell. They are not contained: on Linux with agy 1.6.1 a command reaches the
    # network and writes anywhere the user can, with or without --sandbox. The
    # checksum comparison below catches writes inside the workspace, and the audit
    # lists every shell tool call. git runs with no global config, because the agy 1.5
    # sandbox cannot read files that a global git config includes.
    settings='{"enableTerminalSandbox":true,"permissions":{"allow":["read_file(*)","command(*)"],"deny":["write_file(*)","edit_file(*)","execute_url(*)","mcp(*)"]}}'
    effort_args=()
    [ "$effort" != "-" ] && effort_args=(--effort "$effort")
    (cd "$ws" && GIT_CONFIG_GLOBAL=/dev/null ${timeout_cmd[@]+"${timeout_cmd[@]}"} agy -p "$(cat "$prompt")" --sandbox --model "$model" \
      ${effort_args[@]+"${effort_args[@]}"} --settings "$settings" --output-format stream-json --print-timeout 0 \
      </dev/null >"$out/$name.jsonl" 2>"$out/$name.log")
    rc=$?
    python3 "$here/agy-stream.py" "$out/$name.jsonl" "$ws" "$out/$name.md" > "$out/$name.usage.txt" 2>&1
    ;;
  claude)
    # Plan mode is read-only; no MCP servers are loaded and the session is not saved.
    effort_args=()
    [ "$effort" != "-" ] && effort_args=(--effort "$effort")
    (cd "$ws" && ${timeout_cmd[@]+"${timeout_cmd[@]}"} claude -p --model "$model" ${effort_args[@]+"${effort_args[@]}"} --permission-mode plan \
      --strict-mcp-config --no-session-persistence "$(cat "$prompt")" </dev/null >"$out/$name.md" 2>"$out/$name.log")
    rc=$?
    echo "claude -p records no usage summary here; read it from the session's own usage display." > "$out/$name.usage.txt"
    ;;
  *)
    echo "unknown provider: $provider (codex | agy | claude)" >&2
    exit 2
    ;;
esac

secs=$(( $(date +%s) - start ))
snapshot > "$after"
if cmp -s "$before" "$after"; then
  changed="workspace unchanged"
else
  changed="WORKSPACE CHANGED: $(diff "$before" "$after" | grep -c '^[<>]') checksum lines differ"
fi
rm -f "$before" "$after"
echo "exit=$rc seconds=$secs $changed" > "$out/$name.exit"
cat "$out/$name.exit"
