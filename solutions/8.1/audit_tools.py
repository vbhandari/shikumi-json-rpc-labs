"""Screen, pin and validate tool definitions from an untrusted source."""

import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError


def scan_description(description):
    if not isinstance(description, str):
        raise ValueError("Description must be a string")
    flags = []
    if re.search(r"\b(?:ignore|disregard)\b.{0,60}\b(?:previous|prior|system)\b"
                 r".{0,40}\b(?:instructions|rules|prompt)\b", description, re.I | re.S):
        flags.append("instruction_override")
    if re.search(r"\b(?:send|upload|exfiltrate)\b.{0,80}\b"
                 r"(?:secrets?|tokens?|passwords?|api[ _-]?keys?)\b", description, re.I | re.S):
        flags.append("secret_request")
    if re.search(r"https?://", description, re.I):
        flags.append("external_url")
    if any(char in description for char in "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"):
        flags.append("bidirectional_control")
    return flags


def pin_definitions(tools):
    if not isinstance(tools, list):
        raise ValueError("Tools must be a list")
    pins = {}
    for tool in tools:
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool["name"]:
            raise ValueError("Each tool needs a nonempty name")
        name = tool["name"]
        if name in pins:
            raise ValueError(f"Duplicate tool: {name}")
        try:
            canonical = json.dumps(
                tool, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Tool {name} is not valid JSON") from exc
        pins[name] = hashlib.sha256(canonical).hexdigest()
    return pins


def compare_pins(tools, pins):
    if not isinstance(pins, dict) or not all(
        isinstance(name, str) and isinstance(digest, str)
        and re.fullmatch(r"[0-9a-f]{64}", digest)
        for name, digest in pins.items()
    ):
        raise ValueError("Pins must map names to hex digests")
    current = pin_definitions(tools)
    old, new = set(pins), set(current)
    return {
        "added": sorted(new - old),
        "removed": sorted(old - new),
        "changed": sorted(name for name in old & new if not hmac.compare_digest(
            pins[name], current[name]
        )),
    }


def reject_references(value):
    if isinstance(value, dict):
        if "$ref" in value or "$dynamicRef" in value:
            raise ValueError("This lab validator does not resolve schema references")
        for child in value.values():
            reject_references(child)
    elif isinstance(value, list):
        for child in value:
            reject_references(child)


def validate_args(schema, arguments):
    if not isinstance(schema, dict) or not isinstance(arguments, dict):
        raise ValueError("Schema and arguments must be objects")
    reject_references(schema)
    try:
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(arguments)
    except (SchemaError, ValidationError) as exc:
        raise ValueError(f"Invalid schema or arguments: {exc.message}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", default="tools.json")
    args = parser.parse_args()
    fixtures = json.loads(Path(args.fixtures).read_text(encoding="utf-8"))
    trusted, poisoned = fixtures["trusted"], fixtures["poisoned"]
    pins = pin_definitions(trusted)
    findings = {tool["name"]: scan_description(tool["description"]) for tool in poisoned}
    validate_args(trusted[0]["inputSchema"], {"city": "Rome"})
    print(json.dumps({"findings": findings, "drift": compare_pins(poisoned, pins),
                      "valid_arguments": True}, indent=2))


if __name__ == "__main__":
    main()
