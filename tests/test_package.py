# SPDX-License-Identifier: LicenseRef-MITNC-1.0
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_package import (  # noqa: E402
    validate_api_graph,
    validate_canvas,
    validate_markdown_links,
    validate_package,
    validate_public_text,
)


class PackageValidatorTests(unittest.TestCase):
    def test_published_package_passes(self):
        report = validate_package(ROOT)
        self.assertEqual(report["status"], "PASS", report["errors"])
        self.assertEqual(report["checks"]["graph_files"], 7)
        self.assertEqual(report["checks"]["hashes"], 7)
        self.assertEqual(report["checks"]["audio_evidence_files"], 4)
        self.assertEqual(report["checks"]["model_downloads"], 0)
        self.assertEqual(report["checks"]["generation_requests"], 0)

    def test_api_missing_reference_node_fails_closed(self):
        relative = "api/02_声音克隆_API.json"
        graph = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        graph = copy.deepcopy(graph)
        graph["2"]["inputs"]["reference_audio"] = ["404", 0]
        errors = validate_api_graph(relative, graph)
        self.assertTrue(any("missing node 404" in error for error in errors))

    def test_api_enabled_model_download_is_rejected(self):
        relative = "api/01_声音设计_API.json"
        graph = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        graph = copy.deepcopy(graph)
        graph["1"]["inputs"]["download_if_missing"] = True
        errors = validate_api_graph(relative, graph)
        self.assertTrue(any("enables model download" in error for error in errors))

    def test_three_mode_canvas_requires_muted_clone_and_direction(self):
        relative = "workflows/00_三合一_默认声音设计.json"
        canvas = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        canvas = copy.deepcopy(canvas)
        next(
            node
            for node in canvas["nodes"]
            if node["type"] == "BreezeTTS2VoiceClone"
        )["mode"] = 0
        errors = validate_canvas(relative, canvas)
        self.assertTrue(any("VoiceClone must be muted" in error for error in errors))

    def test_missing_markdown_target_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("[missing](docs/missing.md)", encoding="utf-8")
            errors: list[str] = []
            self.assertEqual(validate_markdown_links(root, errors), 1)
            self.assertTrue(any("missing local link" in error for error in errors))

    def test_external_markdown_target_is_not_treated_as_local(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text(
                "[upstream](https://example.com/project)", encoding="utf-8"
            )
            errors: list[str] = []
            self.assertEqual(validate_markdown_links(root, errors), 0)
            self.assertEqual(errors, [])

    def test_private_absolute_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.md").write_text(
                "local evidence: " + "C:" + r"\Users\Example\private\record.json",
                encoding="utf-8",
            )
            errors: list[str] = []
            validate_public_text(root, errors)
            self.assertTrue(any("private absolute path" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
