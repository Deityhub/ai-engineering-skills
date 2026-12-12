#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for analyze-architecture.py
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "analyze-architecture.py"


def write_file(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)


class TestAnalyzeArchitecture:
    """Tests for the architecture analyzer script."""

    def test_script_exists(self):
        assert SCRIPT.exists(), f"Script not found at {SCRIPT}"

    def test_script_runs_help(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0

    def test_analyze_simple_python_project(self, temp_dir):
        """Test analyzing a simple Python project structure."""
        # Create a layered architecture
        write_file(temp_dir / "domain" / "user" / "entity.py", """
class User:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name
""")
        write_file(temp_dir / "domain" / "user" / "repository.py", """
from abc import ABC, abstractmethod

class UserRepository(ABC):
    @abstractmethod
    def find_by_id(self, id: str) -> 'User':
        pass
""")
        write_file(temp_dir / "application" / "user_service.py", """
from domain.user.repository import UserRepository
from domain.user.entity import User

class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    def get_user(self, id: str) -> User:
        return self.repo.find_by_id(id)
""")
        write_file(temp_dir / "adapters" / "db" / "postgres.py", """
from domain.user.repository import UserRepository
from domain.user.entity import User

class PostgresUserRepository(UserRepository):
    def find_by_id(self, id: str) -> User:
        # implementation
        return User(id, "test")
""")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert "modules" in data
        assert isinstance(data["modules"], dict)
        assert isinstance(data["violations"], list)

        # File-level records preserve each nested package source file.
        assert len(data["files"]) >= 4
        assert "domain/user" in data["modules"]

        # Should have NO cycles in this clean architecture
        assert not any(v["type"] in {"cycle", "boundary"} for v in data["violations"])

    def test_detects_circular_dependency(self, temp_dir):
        """Test detection of circular dependencies."""
        (temp_dir / "a.py").write_text("import b\n")
        (temp_dir / "b.py").write_text("import a\n")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        # Should detect at least one cycle
        assert any(v["type"] == "cycle" for v in data["violations"])

    def test_go_import_graph_preserves_nested_file_edges(self, temp_dir):
        """Go imports should resolve to nested source files, not just top-level directories."""
        write_file(temp_dir / "domain" / "user" / "entity.go", """
package user

import (
    "adapters/db/postgres"
)
""")
        write_file(temp_dir / "adapters" / "db" / "postgres.go", """
package db

import "domain/user/entity"
""")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["file_dependencies"]["domain/user/entity"] == ["adapters/db/postgres"]
        assert data["file_dependencies"]["adapters/db/postgres"] == ["domain/user/entity"]
        assert "domain/user" in data["modules"]
        assert "adapters/db" in data["modules"]
        assert data["metrics"]["cycles_detected"] == 1

    def test_module_boundary_eval_metrics_and_diagram(self, temp_dir):
        """The documented boundary fixture should match the analyzer's report contract."""
        files = {
            "domain/user/entity.go": (
                'package user\nimport _ "adapters/db/postgres"\n'
                'import _ "domain/user/entity"\n'
            ),
            "domain/user/repository.go": "package user\n",
            "application/user/service.go": 'package user\nimport _ "adapters/http/handler"\n',
            "adapters/http/handler.go": "package http\n",
            "adapters/db/postgres.go": 'package db\nimport _ "adapters/http/handler"\n',
            "shared/logger.go": "package shared\n",
        }
        for file_path, contents in files.items():
            write_file(temp_dir / file_path, contents)
        diagram = temp_dir / "architecture.mmd"
        layers = (
            '{"domain":["shared"],"application":["domain","shared"],'
            '"adapters":["domain","application","shared"],"shared":[]}'
        )

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--layers", layers,
             "--format", "json", "--diagram", str(diagram)],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["metrics"]["cycles_detected"] == 1
        assert data["metrics"]["layer_violations"] == 3
        assert data["metrics"]["cross_adapter_coupling"] == 1
        assert data["metrics"]["instability_index"] == {
            "adapters": 0.25,
            "application": 1.0,
            "domain": 1.0,
            "shared": 0,
        }
        assert data["metrics"]["distance_from_main_sequence"] == {
            "adapters": 0.53,
            "application": 0.0,
            "domain": 0.0,
            "shared": 0.71,
        }
        output = diagram.read_text()
        assert all(
            subgraph in output
            for subgraph in ("subgraph Domain", "subgraph Application", "subgraph Adapters", "subgraph Shared")
        )
        assert all(
            edge in output
            for edge in (
                "Domain --> Adapters",
                "Application --> Adapters",
                "adapters_db --> adapters_http",
            )
        )

    def test_detects_layer_violation(self, temp_dir):
        """Test detection of layer violations (domain -> adapters)."""
        write_file(temp_dir / "domain" / "entity.py", """
import adapters.db.postgres  # VIOLATION: domain imports adapter

class User:
    pass
""")
        write_file(temp_dir / "adapters" / "db" / "postgres.py", """
class PostgresRepo:
    pass
""")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir),
             "--layers", '{"domain":["shared"],"adapters":["domain","shared"]}', "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        # Should detect layer violation
        violations = [v for v in data["violations"] if v["type"] == "boundary"]
        assert violations
        assert "domain" in violations[0]["module"].lower()

    def test_mermaid_output(self, temp_dir):
        """Test Mermaid diagram generation."""
        write_file(temp_dir / "domain" / "entity.py", "class User: pass\n")
        write_file(temp_dir / "application" / "service.py", "from domain.entity import User\n")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--diagram", str(temp_dir / "architecture.mmd")],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        output = (temp_dir / "architecture.mmd").read_text()
        assert "flowchart" in output or "graph" in output
        assert "Domain" in output
        assert "Application" in output
        assert "-->" in output  # dependency arrows

    def test_coupling_metrics(self, temp_dir):
        """Test coupling metrics calculation."""
        # Create modules with known coupling
        write_file(temp_dir / "shared" / "utils.py", "def helper(): pass\n")
        write_file(temp_dir / "domain" / "a.py", "from shared.utils import helper\n")
        write_file(temp_dir / "domain" / "b.py", "from shared.utils import helper\n")
        write_file(temp_dir / "application" / "service.py", "from domain.a import A\nfrom domain.b import B\n")

        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(temp_dir), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=60,
        )

        assert result.returncode == 0
        data = json.loads(result.stdout)
        modules = data["modules"]

        # shared should have high afferent coupling (Ca)
        shared_metrics = modules.get("shared", {}).get("complexity", {}).get("_coupling", {})
        assert shared_metrics.get("afferent", 0) >= 2  # depended on by domain.a and domain.b

        # domain should have efferent coupling to shared
        domain_metrics = modules.get("domain", {}).get("complexity", {}).get("_coupling", {})
        assert domain_metrics.get("efferent", 0) >= 1
        assert len(data["file_dependencies"]["domain/a"]) == 1
        assert len(data["file_dependencies"]["domain/b"]) == 1