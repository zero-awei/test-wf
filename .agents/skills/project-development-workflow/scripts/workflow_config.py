"""Shared config.json validation and config-to-state comparison helpers."""

from __future__ import annotations

import json
import re
from pathlib import Path


CONFIG_FILE = ".agents/project-workflow/config.json"
STATE_FILE = ".agents/project-workflow/state.json"
SHARED_FIELDS = ("project", "defaultBranch", "projectsDir", "assignments")
ALLOWED_ROLES = {"leader", "tech-lead", "product-manager"}


class ConfigError(ValueError):
    pass


def valid_branch_name(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value == value.strip()
        and not value.startswith("-")
        and ".." not in value
        and not any(ch.isspace() for ch in value)
    )


def is_reserved_workflow_branch(name: str) -> bool:
    return (
        name in {"doc", "arch"}
        or name.startswith(("doc-", "arch-", "dev-", "fun-", "fix-", "int-"))
        or re.fullmatch(r"v\d+\.\d+\.\d+", name) is not None
    )


def valid_projects_dir(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value not in {".", ".."}
        and "/" not in value
        and "\\" not in value
    )


def read_json_object(path: Path, label: str) -> dict:
    if not path.is_file():
        raise ConfigError(f"{label} not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{label} must be a JSON object: {path}")
    return data


def load_config(root: Path) -> dict:
    data = read_json_object(root / CONFIG_FILE, "config.json")
    if data.get("schemaVersion") != 1:
        raise ConfigError("config.schemaVersion must be 1")
    if not isinstance(data.get("project"), str) or not data["project"].strip():
        raise ConfigError("config.project must be a non-empty string")
    default_branch = data.get("defaultBranch")
    if not valid_branch_name(default_branch) or is_reserved_workflow_branch(default_branch):
        raise ConfigError("config.defaultBranch must be a valid self-description branch name")
    if not valid_projects_dir(data.get("projectsDir")):
        raise ConfigError("config.projectsDir must be one directory name, not a path")
    assignments = data.get("assignments")
    if not isinstance(assignments, dict):
        raise ConfigError("config.assignments must be an object")
    for key in ("docIntegrator", "devIntegrator"):
        if assignments.get(key) not in ALLOWED_ROLES:
            raise ConfigError(f"config.assignments.{key} must be leader, tech-lead, or product-manager")
    return data


def state_config_mismatches(config: dict, state: dict) -> list[str]:
    mismatches: list[str] = []
    for field in ("project", "defaultBranch", "projectsDir"):
        if state.get(field) != config.get(field):
            mismatches.append(f"{field}: state={state.get(field)!r} config={config.get(field)!r}")
    if state.get("assignments") != config.get("assignments"):
        mismatches.append(
            f"assignments: state={state.get('assignments')!r} config={config.get('assignments')!r}"
        )
    return mismatches
