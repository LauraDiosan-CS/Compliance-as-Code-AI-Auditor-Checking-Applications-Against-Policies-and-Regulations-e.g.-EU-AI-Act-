"""Infrastructure-as-Code model: Terraform resources, Kubernetes objects and Dockerfiles with line numbers.

The normalized structure is the `input` document for the Rego rules; the line maps let the rule engine
turn a Rego result (resource + attribute path) into a citation of the exact file line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import hcl2
import yaml
from hcl2.utils import SerializationOptions

from ..models import Citation
from .workspace import Workspace

_RESOURCE_RE = re.compile(r'^\s*resource\s+"([^"]+)"\s+"([^"]+)"')
_HEREDOC_RE = re.compile(r"<<-?\s*([A-Za-z_][A-Za-z0-9_]*)")
_ACTION_RE = re.compile(r"\{\{.*?\}\}")
_ACTIONS_ONLY_RE = re.compile(r"^\s*(\{\{.*?\}\}\s*)+$")
_NINDENT_RE = re.compile(r"\bn?indent\s+(\d+)")
# Stands for a value that only Helm can fill in (from values.yaml): the Rego rules treat it as unknown.
HELM_PLACEHOLDER = "__helm_template__"


def render_helm_placeholders(text: str) -> str:
    """Turn a Helm template into YAML without rendering it, keeping every line at its original number.

    Control actions ({{- if }}, {{- end }}, ...) become blank lines; an action that emits a block (toYaml, include
    with nindent N) becomes a placeholder mapping at that indentation; inline actions become a placeholder string.
    """
    out = []
    for line in text.splitlines():
        if _ACTIONS_ONLY_RE.match(line):
            indent = _NINDENT_RE.search(line)
            out.append(f"{' ' * int(indent.group(1))}{HELM_PLACEHOLDER}: true" if indent else "")
        else:
            out.append(_ACTION_RE.sub(HELM_PLACEHOLDER, line))
    return "\n".join(out) + "\n"


def block_end(lines: list[str], start: int) -> int:
    """Index of the line that closes the HCL block opened at or after `start` (0-based)."""
    depth, opened, in_string, block_comment, heredoc = 0, False, False, False, None
    for i in range(start, len(lines)):
        line = lines[i]
        if heredoc:
            if line.strip() == heredoc:
                heredoc = None
            continue
        j = 0
        while j < len(line):
            char = line[j]
            if block_comment:
                if line.startswith("*/", j):
                    block_comment = False
                    j += 2
                    continue
                j += 1
                continue
            if in_string:
                if char == "\\":
                    j += 2
                    continue
                if char == '"':
                    in_string = False
                j += 1
                continue
            if char == '"':
                in_string = True
            elif char == "#" or line.startswith("//", j):
                break
            elif line.startswith("/*", j):
                block_comment = True
                j += 2
                continue
            elif line.startswith("<<", j):
                match = _HEREDOC_RE.match(line, j)
                if match:
                    heredoc = match.group(1)
                    break
            elif char == "{":
                depth += 1
                opened = True
            elif char == "}":
                depth -= 1
                if opened and depth == 0:
                    return i
            j += 1
    return len(lines) - 1


def attribute_line(lines: list[str], start: int, end: int, path: list) -> int:
    """1-based line of a (possibly nested) attribute inside the block lines[start..end] (0-based, inclusive)."""
    lo, hi = start, end
    i = 0
    while i < len(path):
        segment = str(path[i])
        occurrence = 0
        if i + 1 < len(path) and isinstance(path[i + 1], int):
            occurrence = path[i + 1]
        pattern = re.compile(rf'^\s*"?{re.escape(segment)}"?\s*(=|\{{|:)')
        matches = [k for k in range(lo + 1 if i == 0 else lo, hi + 1) if pattern.match(lines[k])]
        if not matches:
            return lo + 1
        found = matches[min(occurrence, len(matches) - 1)]
        is_last = i == len(path) - 1 or (i + 1 == len(path) - 1 and isinstance(path[-1], int))
        if is_last:
            return found + 1
        if "{" in lines[found]:
            hi = block_end(lines, found)
        lo = found
        i += 2 if (i + 1 < len(path) and isinstance(path[i + 1], int)) else 1
    return lo + 1


def _clean(value):
    if isinstance(value, dict):
        return {str(k).strip('"'): _clean(v) for k, v in value.items() if not str(k).startswith("__")}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def yaml_documents(text: str) -> list[tuple[object, dict, int, int]]:
    """(data, line_map, start_line, end_line) per YAML document; line_map maps key paths to 1-based lines."""
    constructor = yaml.constructor.SafeConstructor()
    documents = []

    def build(node, path, line_map):
        line_map.setdefault(path, node.start_mark.line + 1)
        if isinstance(node, yaml.MappingNode):
            out = {}
            for key_node, value_node in node.value:
                key = constructor.construct_object(key_node)
                if isinstance(key, (dict, list)):  # e.g. an unrendered Helm `{{ ... }}` used as a key
                    key = str(key)
                child = path + (key,)
                out[key] = build(value_node, child, line_map)
                line_map[child] = key_node.start_mark.line + 1
            return out
        if isinstance(node, yaml.SequenceNode):
            return [build(item, path + (i,), line_map) for i, item in enumerate(node.value)]
        return constructor.construct_object(node)

    for node in yaml.compose_all(text, Loader=yaml.SafeLoader):
        if node is None:
            continue
        line_map: dict = {}
        data = build(node, (), line_map)
        documents.append((data, line_map, node.start_mark.line + 1, max(node.end_mark.line, node.start_mark.line + 1)))
    return documents


@dataclass
class IaCModel:
    resources: list[dict] = field(default_factory=list)
    k8s_objects: list[dict] = field(default_factory=list)
    dockerfiles: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    _k8s_lines: dict = field(default_factory=dict)

    def opa_input(self) -> dict:
        return {
            "terraform": {"resources": self.resources},
            "kubernetes": {"objects": self.k8s_objects},
            "docker": {"files": self.dockerfiles},
        }

    def locate(self, ws: Workspace, result: dict) -> Citation | None:
        """Turn a Rego result into a citation of the exact line it refers to."""
        rel = ws.normalize(result.get("file"))
        if rel is None:
            return None
        lines = ws.lines(rel)
        path = result.get("path") or []
        line = None
        if "doc_index" in result:
            line_map = self._k8s_lines.get((rel, int(result["doc_index"])), {})
            key = tuple(path)
            while key and key not in line_map:
                key = key[:-1]
            line = line_map.get(key)
        elif result.get("line"):
            line = int(result["line"])
        elif result.get("start_line"):
            start = int(result["start_line"]) - 1
            end = int(result.get("end_line") or len(lines)) - 1
            line = attribute_line(lines, start, end, path) if path else start + 1
        if line is None or not 1 <= line <= len(lines):
            return None
        return Citation(file=rel, start_line=line, end_line=line, quote=lines[line - 1].strip())


def parse_iac(ws: Workspace) -> IaCModel:
    model = IaCModel()
    options = SerializationOptions(strip_string_quotes=True, with_comments=False)
    for rel in ws.files_of_kind("terraform"):
        if not rel.endswith(".tf"):
            continue
        lines = ws.lines(rel)
        try:
            data = hcl2.loads(ws.text(rel) + "\n", serialization_options=options)
        except Exception as exc:  # malformed HCL must not stop the audit
            model.errors.append(f"{rel}: {type(exc).__name__}: {exc}")
            continue
        starts = {}
        for idx, line in enumerate(lines):
            match = _RESOURCE_RE.match(line)
            if match:
                starts[(match.group(1), match.group(2))] = idx
        for block in data.get("resource", []):
            for rtype, named in block.items():
                rtype = rtype.strip('"')
                for rname, attrs in named.items():
                    rname = rname.strip('"')
                    start = starts.get((rtype, rname), 0)
                    model.resources.append({
                        "type": rtype,
                        "name": rname,
                        "address": f"{rtype}.{rname}",
                        "file": rel,
                        "start_line": start + 1,
                        "end_line": block_end(lines, start) + 1,
                        "attributes": _clean(attrs),
                    })
    for rel in ws.files_of_kind("kubernetes"):
        text = ws.text(rel)
        templated = "{{" in text and "}}" in text
        try:
            docs = yaml_documents(render_helm_placeholders(text) if templated else text)
        except yaml.YAMLError as exc:
            model.errors.append(f"{rel}: {exc}")
            continue
        if templated:
            model.errors.append(f"{rel}: Helm template read without its values: templated settings are unknown")
        for index, (data, line_map, start, end) in enumerate(docs):
            if not isinstance(data, dict) or "kind" not in data:
                continue
            metadata = data.get("metadata") or {}
            model.k8s_objects.append({
                "kind": data.get("kind"),
                "name": metadata.get("name", ""),
                "namespace": metadata.get("namespace", "default"),
                "file": rel,
                "doc_index": index,
                "start_line": start,
                "end_line": end,
                "doc": data,
                # Blocks of a Helm template may be conditional on values that are not part of the file.
                "helm_template": templated,
            })
            model._k8s_lines[(rel, index)] = line_map
    for rel in ws.files_of_kind("docker"):
        instructions = []
        for number, line in enumerate(ws.lines(rel), 1):
            match = re.match(r"^\s*([A-Za-z]+)\s+(.*)$", line)
            if match and not line.lstrip().startswith("#"):
                instructions.append({"line": number, "instruction": match.group(1).upper(), "value": match.group(2).strip()})
        model.dockerfiles.append({"file": rel, "instructions": instructions})
    return model


def summarize_resources(model: IaCModel, ws: Workspace, path: str = "", limit: int = 25) -> list[str]:
    """One line per Terraform resource / Kubernetes object, for the investigator's parse_iac tool."""
    allowed = set(ws.match([path])) if path else None
    out = []
    for res in model.resources:
        if allowed is None or res["file"] in allowed:
            keys = ", ".join(list(res["attributes"])[:10])
            out.append(f"{res['address']} ({res['file']}:{res['start_line']}-{res['end_line']}) attributes: {keys}")
    for obj in model.k8s_objects:
        if allowed is None or obj["file"] in allowed:
            out.append(f"{obj['kind']}/{obj['name']} ({obj['file']}:{obj['start_line']}-{obj['end_line']})")
    for dockerfile in model.dockerfiles:
        if allowed is None or dockerfile["file"] in allowed:
            users = [i["value"] for i in dockerfile["instructions"] if i["instruction"] == "USER"]
            out.append(f"Dockerfile {dockerfile['file']} USER={users[-1] if users else '(not set: root)'}")
    return out[:limit]
