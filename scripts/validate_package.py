#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Validate the public workflow package without loading models or calling ComfyUI."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote


GRAPH_FILES = (
    "workflows/00_三合一_默认声音设计.json",
    "workflows/01_声音设计.json",
    "api/01_声音设计_API.json",
    "workflows/02_声音克隆.json",
    "api/02_声音克隆_API.json",
    "workflows/03_声音导演.json",
    "api/03_声音导演_API.json",
)

API_MODES = {
    "api/01_声音设计_API.json": "BreezeTTS2VoiceDesign",
    "api/02_声音克隆_API.json": "BreezeTTS2VoiceClone",
    "api/03_声音导演_API.json": "BreezeTTS2VoiceDirection",
}

CANVAS_MODES = {
    "workflows/01_声音设计.json": {"BreezeTTS2VoiceDesign"},
    "workflows/02_声音克隆.json": {"BreezeTTS2VoiceClone"},
    "workflows/03_声音导演.json": {"BreezeTTS2VoiceDirection"},
    "workflows/00_三合一_默认声音设计.json": {
        "BreezeTTS2VoiceDesign",
        "BreezeTTS2VoiceClone",
        "BreezeTTS2VoiceDirection",
    },
}

LOCAL_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
PRIVATE_PATH_RES = (
    re.compile(r"[A-Za-z]:\\" + r"Users\\" + r"[^\\\s]+", re.IGNORECASE),
    re.compile("/" + r"Users/" + r"[^/\s]+", re.IGNORECASE),
)
SECRET_RES = (
    re.compile(r"(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}", re.IGNORECASE),
    re.compile(r"AKIA[0-9A-Z]{16}"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path, errors: list[str]) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"missing file: {path}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid JSON: {path} ({exc})")
    return None


def iter_node_references(value: Any) -> Iterable[tuple[str, int]]:
    if (
        isinstance(value, list)
        and len(value) == 2
        and isinstance(value[0], str)
        and isinstance(value[1], int)
    ):
        yield value[0], value[1]
        return
    if isinstance(value, dict):
        for child in value.values():
            yield from iter_node_references(child)
    elif isinstance(value, list):
        for child in value:
            yield from iter_node_references(child)


def validate_api_graph(relative: str, graph: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(graph, dict) or not graph:
        return [f"{relative}: API graph must be a non-empty object"]

    for node_id, node in graph.items():
        if not isinstance(node_id, str) or not isinstance(node, dict):
            errors.append(f"{relative}: invalid node entry {node_id!r}")
            continue
        if not isinstance(node.get("class_type"), str) or not node["class_type"]:
            errors.append(f"{relative}: node {node_id} has no class_type")
        inputs = node.get("inputs")
        if not isinstance(inputs, dict):
            errors.append(f"{relative}: node {node_id} inputs must be an object")
            continue
        if inputs.get("download_if_missing") is not False and "download_if_missing" in inputs:
            errors.append(f"{relative}: node {node_id} enables model download")
        for source_id, output_index in iter_node_references(inputs):
            if source_id not in graph:
                errors.append(
                    f"{relative}: node {node_id} references missing node {source_id}"
                )
            if output_index < 0:
                errors.append(
                    f"{relative}: node {node_id} uses negative output index {output_index}"
                )

    expected_generator = API_MODES[relative]
    classes = {node.get("class_type") for node in graph.values() if isinstance(node, dict)}
    required = {"BreezeTTS2LoadModel", expected_generator, "SaveAudio"}
    if missing := sorted(required - classes):
        errors.append(f"{relative}: missing required classes {', '.join(missing)}")

    generator = graph.get("2", {}).get("inputs", {})
    if graph.get("2", {}).get("class_type") != expected_generator:
        errors.append(f"{relative}: node 2 must be {expected_generator}")
    if not isinstance(generator.get("text"), str) or not generator.get("text", "").strip():
        errors.append(f"{relative}: generator text must be non-empty")
    if expected_generator in {"BreezeTTS2VoiceDesign", "BreezeTTS2VoiceDirection"}:
        if not isinstance(generator.get("instruction"), str) or not generator.get(
            "instruction", ""
        ).strip():
            errors.append(f"{relative}: instruction must be non-empty")

    if expected_generator != "BreezeTTS2VoiceDesign":
        if "LoadAudio" not in classes:
            errors.append(f"{relative}: reference mode is missing LoadAudio")
        if "reference_audio" not in generator or "reference_text" not in generator:
            errors.append(f"{relative}: reference mode is missing reference inputs")

    save_inputs = graph.get("3", {}).get("inputs", {})
    if save_inputs.get("audio") != ["2", 0]:
        errors.append(f"{relative}: SaveAudio must consume node 2 output 0")
    prefix = save_inputs.get("filename_prefix")
    if not isinstance(prefix, str) or not prefix.startswith("BreezeTTS2/"):
        errors.append(f"{relative}: unsafe or missing SaveAudio filename_prefix")
    return errors


def validate_canvas(relative: str, canvas: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(canvas, dict):
        return [f"{relative}: canvas must be an object"]
    nodes = canvas.get("nodes")
    links = canvas.get("links")
    if not isinstance(nodes, list) or not isinstance(links, list):
        return [f"{relative}: canvas requires nodes and links arrays"]

    node_ids = [node.get("id") for node in nodes if isinstance(node, dict)]
    if len(node_ids) != len(nodes) or len(set(node_ids)) != len(node_ids):
        errors.append(f"{relative}: node IDs must be present and unique")
    node_id_set = set(node_ids)
    link_ids: list[int] = []
    for link in links:
        if not isinstance(link, list) or len(link) < 5:
            errors.append(f"{relative}: malformed link {link!r}")
            continue
        link_id, origin_id, _, target_id, _ = link[:5]
        link_ids.append(link_id)
        if origin_id not in node_id_set or target_id not in node_id_set:
            errors.append(f"{relative}: link {link_id} references a missing node")
    if len(set(link_ids)) != len(link_ids):
        errors.append(f"{relative}: link IDs must be unique")
    if node_ids and canvas.get("last_node_id", -1) < max(node_ids):
        errors.append(f"{relative}: last_node_id is behind the graph")
    if link_ids and canvas.get("last_link_id", -1) < max(link_ids):
        errors.append(f"{relative}: last_link_id is behind the graph")

    classes = {node.get("type") for node in nodes if isinstance(node, dict)}
    required = {"BreezeTTS2LoadModel", "SaveAudio"} | CANVAS_MODES[relative]
    if missing := sorted(required - classes):
        errors.append(f"{relative}: missing required node types {', '.join(missing)}")

    if relative.startswith("workflows/00_"):
        modes = {
            node.get("type"): node.get("mode", 0)
            for node in nodes
            if node.get("type", "").startswith("BreezeTTS2Voice")
        }
        if modes.get("BreezeTTS2VoiceDesign") != 0:
            errors.append(f"{relative}: design branch must be enabled by default")
        for node_type in ("BreezeTTS2VoiceClone", "BreezeTTS2VoiceDirection"):
            if modes.get(node_type) != 2:
                errors.append(f"{relative}: {node_type} must be muted by default")
    return errors


def validate_hash_manifest(root: Path, errors: list[str]) -> int:
    manifest_path = root / "docs" / "workflow-sha256.json"
    manifest = load_json(manifest_path, errors)
    if not isinstance(manifest, dict):
        return 0
    if set(manifest) != set(GRAPH_FILES):
        errors.append("docs/workflow-sha256.json does not list exactly the seven graphs")
    checked = 0
    for relative, expected in manifest.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"hash manifest target is missing: {relative}")
            continue
        actual = sha256_file(path)
        if actual != expected:
            errors.append(f"hash mismatch: {relative}")
        checked += 1
    return checked


def validate_markdown_links(root: Path, errors: list[str]) -> int:
    checked = 0
    for document in sorted(root.rglob("*.md")):
        if ".git" in document.parts:
            continue
        text = document.read_text(encoding="utf-8")
        for raw_target in LOCAL_LINK_RE.findall(text):
            target = raw_target.strip().strip("<>")
            if not target or target.startswith("#") or re.match(r"^[a-z]+://", target):
                continue
            target = unquote(target.split("#", 1)[0])
            if not target:
                continue
            if Path(target).is_absolute() or re.match(r"^[A-Za-z]:", target):
                errors.append(f"{document.relative_to(root)}: absolute local link {target}")
                continue
            checked += 1
            if not (document.parent / target).exists():
                errors.append(
                    f"{document.relative_to(root)}: missing local link target {target}"
                )
    return checked


def validate_public_text(root: Path, errors: list[str]) -> int:
    checked = 0
    suffixes = {".md", ".json", ".py", ".yml", ".yaml", ".txt"}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".git" in path.parts or path.suffix.lower() not in suffixes:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        checked += 1
        for pattern in PRIVATE_PATH_RES:
            if pattern.search(text):
                errors.append(f"{path.relative_to(root)}: contains a private absolute path")
        for pattern in SECRET_RES:
            if pattern.search(text):
                errors.append(f"{path.relative_to(root)}: contains a token-like secret")
    return checked


def validate_audio_evidence(root: Path, errors: list[str]) -> int:
    report = load_json(root / "docs" / "package-check.json", errors)
    if not isinstance(report, dict) or not isinstance(report.get("audio_files"), dict):
        errors.append("docs/package-check.json has no audio_files evidence")
        return 0
    checked = 0
    for filename, evidence in report["audio_files"].items():
        path = root / "examples" / filename
        if not path.is_file():
            errors.append(f"missing audio evidence: examples/{filename}")
            continue
        if path.read_bytes()[:4] != b"fLaC":
            errors.append(f"examples/{filename}: expected FLAC signature")
        if sha256_file(path) != evidence.get("sha256"):
            errors.append(f"examples/{filename}: hash differs from package evidence")
        checked += 1
    return checked


def validate_package(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    graph_count = 0
    for relative in GRAPH_FILES:
        data = load_json(root / relative, errors)
        if data is None:
            continue
        graph_count += 1
        if relative.startswith("api/"):
            errors.extend(validate_api_graph(relative, data))
        else:
            errors.extend(validate_canvas(relative, data))

    checks = {
        "graph_files": graph_count,
        "hashes": validate_hash_manifest(root, errors),
        "markdown_local_links": validate_markdown_links(root, errors),
        "public_text_files": validate_public_text(root, errors),
        "audio_evidence_files": validate_audio_evidence(root, errors),
        "model_downloads": 0,
        "generation_requests": 0,
    }
    return {"status": "PASS" if not errors else "FAIL", "checks": checks, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root (defaults to the parent of this script)",
    )
    args = parser.parse_args()
    report = validate_package(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
