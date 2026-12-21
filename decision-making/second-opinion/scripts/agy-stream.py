#!/usr/bin/env python3
"""Summarise an `agy -p --output-format stream-json` run.

usage: agy-stream.py <run.jsonl> <workspace> <answer.md>

Writes the final answer to <answer.md> and prints: status, the actions print
mode denied, model and tool call counts, token usage, every shell tool call
the run made (a denied call included), and every tool call whose arguments
name a path outside the workspace. Paths under ~/.gemini/ (agy's own state)
and skill directories are listed separately, since agy reads them on its own.
"""
import collections
import json
import os
import re
import sys

if len(sys.argv) != 4:
    sys.exit(__doc__)
stream, workspace, answer_path = sys.argv[1], os.path.realpath(sys.argv[2]), sys.argv[3]
home = os.path.expanduser("~")
agy_own = (os.path.join(home, ".gemini") + os.sep, os.path.join(home, ".agents", "skills") + os.sep,
           os.path.join(home, ".claude", "skills") + os.sep)
path_re = re.compile(r"(?<![\w.])(/(?:Users|home|private|tmp|var|etc|opt|root)/[^\s\"'`;|&)]+)")

tools = collections.Counter()
usage = collections.Counter()
model_calls = 0
outside, own_state, commands = [], [], []
# Tools that run code in a shell, and the parameter holding the command line, script or input each one sends.
shell_tools = {"run_command": "CommandLine", "run_workflow": "Script", "send_command_input": "Input"}
result = None

def under(path, root):
    path = os.path.realpath(path)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)

for line in open(stream, errors="replace"):
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        continue
    if event.get("event") == "result":
        result = event["result"]
        continue
    step = event.get("step_update") or {}
    if step.get("state") != "DONE":
        continue
    for key, value in (step.get("usage") or {}).items():
        if isinstance(value, (int, float)):
            usage[key] += value
    if step.get("step_type") == "agent_response":
        model_calls += 1
    if step.get("step_type") == "tool":
        name = step.get("tool_name")
        tools[name] += 1
        parameters = (step.get("tool_info") or {}).get("parameters") or {}
        if name in shell_tools:
            text = " ".join(str(parameters.get(shell_tools[name], "")).split())
            commands.append(f"{name}: {text[:300]}")
        params = json.dumps(parameters)
        for path in path_re.findall(params.replace("\\n", " ")):
            if under(path, workspace):
                continue
            target = own_state if path.startswith(agy_own) else outside
            target.append(f"{name}: {path}")

if result is None:
    print("status: no result event (the run did not finish)")
else:
    with open(answer_path, "w") as f:
        f.write(result.get("response", ""))
    print(f"status: {result.get('status')}")
    denied = result.get("denied_actions") or []
    if denied:
        print(f"denied actions (the run ended without an answer): {denied}")
print(f"model calls: {model_calls}")
print(f"tool calls: {sum(tools.values())} {dict(tools)}")
print(f"tokens: {dict(usage)}")
print(f"shell tool calls: {len(commands)}")
for item in commands:
    print(f"  {item}")
print(f"paths outside the workspace: {len(outside)}")
for item in outside:
    print(f"  {item}")
if own_state:
    print(f"agy's own state and skills read: {len(own_state)}")
    for item in sorted(set(own_state)):
        print(f"  {item}")
