"""Offline tests: no API key and no network. The model's replies are scripted."""
import json
from types import SimpleNamespace as NS

import anthropic
import httpx2
import pytest

import agent


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "debug-old.log").write_text("x" * 5000)
    return str(tmp_path)


def call(name, path, id="t1"):
    return NS(type="tool_use", id=id, name=name, input={"path": path})


class ScriptedClient:
    """Stands in for anthropic.Anthropic(). reply(n) returns the content of the nth reply."""

    def __init__(self, reply):
        self.reply, self.calls = reply, 0
        self.messages = NS(create=self.create)

    def create(self, **_):
        self.calls += 1
        return NS(content=self.reply(self.calls))


def test_stops_when_the_model_asks_for_no_tool(folder):
    script = {1: [call("disk_usage", folder)], 2: [call("list_files", folder)], 3: [NS(type="text", text="debug-old.log")]}
    client = ScriptedClient(script.get)
    assert agent.run("Why is the disk full?", client) == "debug-old.log"
    assert client.calls == 3


def test_step_limit_stops_a_model_that_never_finishes(folder):
    client = ScriptedClient(lambda n: [call("list_files", folder, f"t{n}")])
    assert agent.run("Loop forever", client) == "Stopped: hit the step limit."
    assert client.calls == agent.MAX_STEPS


def test_tools_return_real_output(folder):
    assert "debug-old.log" in agent.run_tool(call("list_files", folder))["content"]
    assert folder in agent.run_tool(call("disk_usage", folder))["content"]


def test_unknown_tool_becomes_an_error_the_model_can_read(folder):
    assert agent.run_tool(call("no_such_tool", folder))["content"].startswith("error")


def test_messages_sent_through_the_real_sdk(folder):
    """The real SDK builds the requests; only the HTTP layer is faked."""
    sent = []

    def server(request):
        sent.append(json.loads(request.content))
        if len(sent) == 1:
            content = [{"type": "tool_use", "id": "toolu_1", "name": "list_files", "input": {"path": folder}}]
        else:
            content = [{"type": "text", "text": "Old debug log."}]
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": agent.MODEL, "content": content,
            "stop_reason": "tool_use" if len(sent) == 1 else "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}})

    client = anthropic.Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(server)))
    assert agent.run("Why is the disk full?", client) == "Old debug log."
    task, request, result = sent[1]["messages"]
    assert [task["role"], request["role"], result["role"]] == ["user", "assistant", "user"]
    assert result["content"][0]["tool_use_id"] == request["content"][0]["id"] == "toolu_1"
    assert "debug-old.log" in result["content"][0]["content"]
