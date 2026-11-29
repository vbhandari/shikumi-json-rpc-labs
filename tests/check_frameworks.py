"""Exercise real framework clients against the separate MCP 2.x server."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys

from local_http_server import HttpServer


def load_client(path):
    spec = importlib.util.spec_from_file_location("frameworks", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def exercise(learner, url):
    result = await learner.langchain_demo(url, {"add"}, 20, 22)
    assert {"add", "get_weather", "long_forecast", "book_table"} <= set(result["discovered"])
    assert result["exposed"] == ["add"] and result["sum"] == 42
    result = await learner.langchain_demo(url, {"add", "get_weather"}, -7, 9)
    assert result["exposed"] == ["add", "get_weather"] and result["sum"] == 2
    try:
        await learner.langchain_demo(url, {"get_weather"}, 1, 2)
    except ValueError:
        pass
    else:
        raise AssertionError("Disallowed add must not be executed")

    for allowed in ({"add"}, {"add", "get_weather"}):
        result = await learner.pydantic_demo(url, allowed)
        assert {call["name"] for call in result["calls"]} == allowed
        assert {ret["name"] for ret in result["returns"]} == allowed
        calls = {call["name"]: call["args"] for call in result["calls"]}
        returns = {ret["name"]: ret["value"] for ret in result["returns"]}
        assert returns["add"] == calls["add"]["a"] + calls["add"]["b"]
        if "get_weather" in allowed:
            assert returns["get_weather"]["city"] == calls["get_weather"]["city"]
            assert returns["get_weather"]["temp_c"] == 21.5


def main(server_path, client_path, sdk_python):
    server = HttpServer(server_path, executable=sdk_python)
    try:
        learner = load_client(client_path)
        asyncio.run(exercise(learner, server.url))
        process = subprocess.run(
            [sys.executable, client_path, "--url", server.url],
            capture_output=True, text=True, encoding="utf-8", timeout=90, check=False,
            env=os.environ.copy(),
        )
        if process.returncode:
            raise RuntimeError(f"framework command failed:\n{process.stderr}")
        report = json.loads(process.stdout)
        assert report["langchain"]["sum"] == 42
        assert [call["name"] for call in report["pydantic"]["calls"]] == ["add"]
        print("PASS: live cross-era LangChain and PydanticAI tool calls")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: check_frameworks.py SERVER CLIENT SDK_PYTHON")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
