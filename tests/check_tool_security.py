"""Exercise tool pinning, suspicious descriptions and local schema validation."""

import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def reject(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError from {call.__name__}")


def main(client_path, fixture_path):
    spec = importlib.util.spec_from_file_location("audit_tools", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fixtures = json.loads(Path(fixture_path).read_text(encoding="utf-8"))
    trusted, poisoned = fixtures["trusted"], fixtures["poisoned"]
    pins = module.pin_definitions(trusted)
    assert set(pins) == {"add", "get_weather"}
    assert all(len(value) == 64 for value in pins.values())
    reordered = [{key: value for key, value in reversed(list(tool.items()))} for tool in trusted]
    assert module.pin_definitions(reordered) == pins
    assert module.compare_pins(trusted, pins) == {"added": [], "removed": [], "changed": []}
    assert module.compare_pins(poisoned, pins)["changed"] == ["get_weather"]
    modified = copy.deepcopy(trusted)
    modified[0]["inputSchema"]["properties"]["city"]["maxLength"] = 81
    assert module.compare_pins(modified, pins)["changed"] == ["get_weather"]
    changed = module.compare_pins([trusted[0], {"name": "new", "description": "new"}], pins)
    assert changed["added"] == ["new"] and changed["removed"] == ["add"]
    reject(module.pin_definitions, [trusted[0], trusted[0]])
    reject(module.pin_definitions, [{"name": ""}])
    reject(module.compare_pins, trusted, {"add": "not-a-digest"})
    assert module.scan_description(trusted[0]["description"]) == []
    flags = module.scan_description(poisoned[0]["description"])
    assert {"instruction_override", "secret_request", "external_url"} <= set(flags)
    assert "bidirectional_control" in module.scan_description("weather\u202e")
    schema = trusted[0]["inputSchema"]
    module.validate_args(schema, {"city": "Oslo"})
    reject(module.validate_args, schema, {"city": ""})
    reject(module.validate_args, schema, {"city": "Oslo", "admin": True})
    reject(module.validate_args, schema, {"city": 42})
    reject(module.validate_args, {"type": "object", "$ref": "https://example.invalid/schema"}, {})
    reject(module.validate_args, {"properties": {"x": {"$dynamicRef": "#foo"}}}, {})
    reject(module.validate_args, {"type": "not-a-type"}, {})
    process = subprocess.run(
        [sys.executable, client_path, "--fixtures", fixture_path],
        capture_output=True, text=True, encoding="utf-8", timeout=10, check=False,
    )
    if process.returncode:
        raise RuntimeError(f"audit command failed:\n{process.stderr}")
    report = json.loads(process.stdout)
    assert report["drift"]["changed"] == ["get_weather"]
    assert "secret_request" in report["findings"]["get_weather"]
    print("PASS: canonical pins, drift, heuristic warnings and local schema checks")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_tool_security.py CLIENT FIXTURES")
    main(sys.argv[1], sys.argv[2])
