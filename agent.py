"""The smallest useful agent: one model, two read-only tools, a step limit."""
import subprocess
import anthropic

MODEL = "claude-opus-5-6"
SYSTEM = "You look after our servers. Check before you change anything."
MAX_STEPS = 20


def disk_usage(path):
    return subprocess.run(["du", "-hd1", path], capture_output=True, text=True).stdout


def list_files(path):
    return subprocess.run(["ls", "-lhS", path], capture_output=True, text=True).stdout


TOOLS = {"disk_usage": disk_usage, "list_files": list_files}
PATH = {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}
SPECS = [
    {"name": "disk_usage", "description": "Show how much space each folder in a path uses.", "input_schema": PATH},
    {"name": "list_files", "description": "List the files in one folder, largest first.", "input_schema": PATH},
]


def run_tool(call):
    try:
        out = TOOLS[call.name](**call.input)
    except Exception as e:
        out = f"error: {e}"
    return {"type": "tool_result", "tool_use_id": call.id, "content": out[:4000] or "(empty)"}


def run(task, client=None):
    client = client or anthropic.Anthropic()
    messages = [{"role": "user", "content": task}]
    for _ in range(MAX_STEPS):
        reply = client.messages.create(model=MODEL, max_tokens=2000, system=SYSTEM, tools=SPECS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        calls = [b for b in reply.content if b.type == "tool_use"]
        if not calls:
            return "".join(b.text for b in reply.content if b.type == "text")
        messages.append({"role": "user", "content": [run_tool(c) for c in calls]})
    return "Stopped: hit the step limit."


if __name__ == "__main__":
    print(run("The disk is 97% full. Find out why."))
