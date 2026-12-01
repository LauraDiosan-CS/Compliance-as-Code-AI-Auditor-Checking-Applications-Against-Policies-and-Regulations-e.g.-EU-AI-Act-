"""Read-only, path-safe view of the audited application. Every tool reads files through it."""

from __future__ import annotations

import fnmatch
import hashlib
import re
from pathlib import Path

from ..models import AppInventory

TEXT_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".htm", ".css", ".md", ".rst", ".txt", ".tf", ".tfvars",
    ".hcl", ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".conf", ".env", ".sh", ".ps1", ".sql",
    ".rego", ".java", ".go", ".rb", ".php", ".cs", ".kt", ".xml", ".properties", ".j2", ".tpl", ".csv",
}
TEXT_NAMES = {"Dockerfile", "Makefile", "Procfile", "CODEOWNERS", ".env.example", ".dockerignore"}
IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", ".terraform", "dist", "build",
    ".pytest_cache", ".mypy_cache", ".idea", ".vscode",
}
K8S_RE = re.compile(r"^apiVersion:\s*\S+", re.M)
K8S_KIND_RE = re.compile(r"^kind:\s*\S+", re.M)


class Workspace:
    def __init__(self, root: str | Path, *, max_file_bytes: int = 500_000):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise FileNotFoundError(f"application directory not found: {root}")
        self.max_file_bytes = max_file_bytes
        self._lines: dict[str, list[str]] = {}
        self.files = self._scan()
        self._lower = {f.lower(): f for f in self.files}
        self._kinds = {f: self._classify(f) for f in self.files}

    def _scan(self) -> list[str]:
        files = []
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root)
            if any(part in IGNORED_DIRS for part in rel.parts[:-1]):
                continue
            name = path.name
            if path.suffix.lower() not in TEXT_SUFFIXES and name not in TEXT_NAMES and not name.startswith("Dockerfile"):
                continue
            try:
                self.resolve(rel.as_posix())  # a symlink or junction leading outside the app is not part of it
            except (OSError, ValueError):
                continue
            if path.stat().st_size > self.max_file_bytes:
                continue
            files.append(rel.as_posix())
        # Sorting the strings (not Path objects, which compare case-insensitively on Windows) gives the same order
        # on every operating system, so audits are reproducible between a laptop and CI.
        return sorted(files)

    @property
    def name(self) -> str:
        return self.root.name

    def normalize(self, rel: str | None) -> str | None:
        """Map a path written by a model or a rule to a file of the workspace, or None."""
        if not rel:
            return None
        rel = rel.strip().strip("`'\"").replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        rel = rel.lstrip("/")
        prefix = self.root.name + "/"
        if rel.startswith(prefix) and rel not in self._lower.values():
            rel = rel[len(prefix):]
        return self._lower.get(rel.lower())

    def resolve(self, rel: str) -> Path:
        path = (self.root / rel).resolve()
        if path != self.root and self.root not in path.parents:
            raise ValueError(f"path escapes the application root: {rel}")
        return path

    def lines(self, rel: str) -> list[str]:
        key = self.normalize(rel)
        if key is None:
            raise FileNotFoundError(rel)
        if key not in self._lines:
            text = self.resolve(key).read_text(encoding="utf-8", errors="replace")
            self._lines[key] = text.splitlines()
        return self._lines[key]

    def text(self, rel: str) -> str:
        return "\n".join(self.lines(rel))

    def kind(self, rel: str) -> str:
        key = self.normalize(rel)
        return self._kinds.get(key, "other") if key else "other"

    def files_of_kind(self, *kinds: str) -> list[str]:
        return [f for f in self.files if self._kinds[f] in kinds]

    def _classify(self, rel: str) -> str:
        name = rel.rsplit("/", 1)[-1]
        suffix = Path(name).suffix.lower()
        lowered = "/" + rel.lower()
        if suffix in (".tf", ".tfvars", ".hcl"):
            return "terraform"
        if name.startswith("Dockerfile"):
            return "docker"
        if suffix in (".yaml", ".yml"):
            head = "\n".join(self.lines(rel)[:200])
            if K8S_RE.search(head) and K8S_KIND_RE.search(head):
                return "kubernetes"
            if "/.github/workflows/" in lowered:
                return "ci"
            return "config"
        if suffix in (".json", ".toml", ".ini", ".cfg", ".conf", ".env", ".properties") or name.startswith("requirements"):
            return "config"
        if suffix in (".md", ".rst", ".txt"):
            if "/adr/" in lowered or re.match(r"(?i)adr[-_]?\d+", name):
                return "adr"
            return "docs"
        if suffix == ".py":
            return "python"
        if suffix in (".js", ".jsx", ".ts", ".tsx"):
            return "javascript"
        if suffix in (".html", ".htm", ".j2", ".tpl"):
            return "template"
        return "other"

    def match(self, patterns: list[str] | str | None) -> list[str]:
        """Files matching glob patterns; a pattern ending in '/' selects a whole directory."""
        if not patterns:
            return list(self.files)
        if isinstance(patterns, str):
            patterns = [patterns]
        selected = []
        for f in self.files:
            low = f.lower()
            for pattern in patterns:
                p = pattern.strip().replace("\\", "/").lower()
                while p.startswith("./"):
                    p = p[2:]
                p = p.lstrip("/")
                if not p:
                    selected.append(f)
                    break
                if p.endswith("/"):
                    if low.startswith(p):
                        selected.append(f)
                        break
                elif fnmatch.fnmatch(low, p) or fnmatch.fnmatch(low.rsplit("/", 1)[-1], p) or low == p:
                    selected.append(f)
                    break
                elif "**/" in p and fnmatch.fnmatch(low, p.replace("**/", "")):
                    selected.append(f)
                    break
                elif "/" not in p and "*" not in p and low.startswith(p + "/"):
                    selected.append(f)
                    break
        return selected

    def fingerprint(self) -> str:
        digest = hashlib.sha256()
        for f in self.files:
            digest.update(f.encode())
            digest.update(b"\0")
            digest.update(self.resolve(f).read_bytes())
            digest.update(b"\0")
        return digest.hexdigest()

    def inventory(self) -> AppInventory:
        by_kind: dict[str, list[str]] = {}
        for f in self.files:
            by_kind.setdefault(self._kinds[f], []).append(f)
        return AppInventory(
            root=str(self.root), name=self.name, files=list(self.files), by_kind=by_kind,
            fingerprint=self.fingerprint(),
        )

    def directories(self) -> list[str]:
        dirs = set()
        for f in self.files:
            parts = f.split("/")[:-1]
            for i in range(1, len(parts) + 1):
                dirs.add("/".join(parts[:i]) + "/")
        return sorted(dirs)
