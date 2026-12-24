# build-an-ai-agent

The smallest useful AI agent, in 48 lines of Python: one model, two read-only tools and a step limit.

It goes with the video [How to Build an AI Agent: The 6 Pieces, Explained](https://www.youtube.com/watch?v=UjUPODTPR_0).

## Run it

You need Python 3.10+, macOS or Linux, and an [Anthropic API key](https://platform.claude.com/).

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python agent.py
```

It looks at the machine you run it on and tries to explain why the disk is full. Change the task on the last line of `agent.py` to ask something else.

The tools only read, but they can look at any folder your user can. Folder names, file names and sizes are sent to the API.

## What's in it

| Piece | Where |
|---|---|
| Model call | `client.messages.create(...)` in `run()` |
| Tools | `disk_usage` and `list_files`, described to the model in `SPECS` |
| Loop | `for _ in range(MAX_STEPS)` in `run()` |
| Memory | short-term only: the `messages` list, with tool results cut at 4,000 characters |
| Guardrails | read-only tools and a 20-step limit |
| Tests | `test_agent.py` |

The video also covers long-term notes, asking a person before a delete, and testing on real tasks. Those are left out here to keep the code small.

## Test it

```bash
pip install -r requirements-dev.txt
pytest
```

The tests run offline and need no API key. The model's replies are scripted, so they check the loop, the tools and the message format. They don't check how well a live model does the job.

## License

Apache-2.0
