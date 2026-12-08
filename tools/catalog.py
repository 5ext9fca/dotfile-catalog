"""Validate and publish the software catalog."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TARGETS = set("linux.apt linux.dnf linux.pacman macos windows".split())
METHODS = set("apt apt-or-snap apt-repository brew cargo cask dnf dnf-copr docker-ce font-download homebrew manual msvc pacman pipx rustup script texlive-iso winget xcode".split())
PROVIDERS = {"brew": "homebrew", "cask": "homebrew", "pipx": "pipx", "cargo": "rust-toolchain", "rustup": "rustup"}
SYSTEM_PACKAGE_METHODS = {"cargo", "apt-repository", "docker-ce", "script", "font-download"}
LISTS = set("packages font_files components detect_files detect_dirs install_requires system_packages".split())
STRINGS = set("source_kind source_url source_repo mirror_url shell env fallback args workload font_family key_url keyring".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strings(value):
    return isinstance(value, list) and bool(value) and all(isinstance(x, str) and x for x in value) and len(set(value)) == len(value)


def validate(rule):
    allowed = set("targets methods preferred_method requires environments provides wsl_provider order".split())
    require(isinstance(rule, dict), "expected rule table")
    require(not (rule.keys() - allowed), f"unknown fields {rule.keys() - allowed}")
    targets = rule.get("targets")
    require(strings(targets) and set(targets) <= TARGETS, "invalid targets")
    for key in ("requires", "environments"):
        if key in rule:
            require(strings(rule[key]), f"invalid {key}")
    require(set(rule.get("environments", [])) <= {"native", "wsl"}, "invalid environments")
    for key in ("provides", "wsl_provider"):
        if key in rule:
            require(isinstance(rule[key], str) and rule[key], f"invalid {key}")
    methods = rule.get("methods", {})
    require(isinstance(methods, dict), "invalid methods")
    if not methods:
        require(set(rule) == {"requires", "targets"}, "expected dependency-only rule")
        return
    require(type(rule.get("order")) is int and rule["order"] >= 0, "invalid order")
    preferred = rule.get("preferred_method", next(iter(methods)) if len(methods) == 1 else None)
    require(isinstance(preferred, str) and preferred in methods and preferred != "manual", "invalid preferred_method")
    for name, fields in methods.items():
        require(name in METHODS and isinstance(fields, dict), f"invalid method {name}")
        if "system_packages" in fields:
            require(name in SYSTEM_PACKAGE_METHODS and all(t.startswith("linux.") for t in targets), f"{name}: unexpected system_packages")
        for key, value in fields.items():
            valid = strings(value) if key in LISTS else key in STRINGS and isinstance(value, str) and bool(value)
            require(valid, f"{name}.{key}: invalid field or value")
        if name == "manual":
            require(bool(fields) and fields.keys() <= {"detect_files", "detect_dirs"}, "manual requires detection paths only")


def install_environments(rule):
    return set(rule.get("environments", ["native", "wsl"]))


def available_environments(rule):
    result = install_environments(rule)
    if rule.get("wsl_provider"):
        result.add("wsl")
    return result


def check_graph(items, target):
    visited = set()

    def visit(name, path):
        chain = " -> ".join((*path, name))
        require(name not in path, f"{target}: dependency cycle {chain}")
        if name in visited:
            return
        rule = items.get(name, {}).get(target)
        require(rule is not None, f"{target}: unavailable dependency {chain}")
        available = available_environments(rule)
        installing = install_environments(rule)
        deps = [(dep, available) for dep in rule.get("requires", [])]
        for method, fields in rule.get("methods", {}).items():
            if method in PROVIDERS:
                deps.append((PROVIDERS[method], installing))
            deps.extend((dep, installing) for dep in fields.get("install_requires", []))
        for dep, needed in deps:
            visit(dep, (*path, name))
            require(needed <= available_environments(items[dep][target]), f"{target}: incompatible environments {chain} -> {dep}")
        visited.add(name)

    for name, rules in items.items():
        if target in rules:
            visit(name, ())


def catalog(directory):
    items = {}
    for file in sorted(directory.glob("*.toml")):
        try:
            require(re.fullmatch("[a-z0-9][a-z0-9-]*", file.stem) and file.stem not in {"all", "none"}, "invalid ID")
            data = tomllib.loads(file.read_text(encoding="utf-8"))
            require(set(data) == {"rules"} and isinstance(data["rules"], list) and data["rules"], "expected rules array")
            expanded = items[file.stem] = {}
            for rule in data["rules"]:
                try:
                    validate(rule)
                except ValueError as exc:
                    targets = rule.get("targets") if isinstance(rule, dict) else None
                    raise ValueError(f"{targets}: {exc}") from exc
                for target in rule.pop("targets"):
                    require(target not in expanded, f"duplicate target {target}")
                    expanded[target] = rule
        except ValueError as exc:
            raise ValueError(f"{file.name}: {exc}") from exc
    require(items, "empty catalog")
    for target in sorted(TARGETS):
        check_graph(items, target)
    return {"schema_version": 3, "software": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "build"])
    command = parser.parse_args().command
    data = catalog(ROOT / "catalog")
    if command == "build":
        dest = ROOT / "dist/catalog.json"
        dest.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
            path = Path(temp.name)
        try:
            path.write_bytes((json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode())
            path.chmod(0o644)
            os.replace(path, dest)
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
