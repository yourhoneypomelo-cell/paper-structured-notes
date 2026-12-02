# -*- coding: utf-8 -*-
"""AnchorNote case reader: case.json, task.md, the output contract and the materials.

The shape of case.json is not published, so every reader here accepts several shapes and reports
what it found instead of guessing silently. Standard library only.
"""
from __future__ import annotations

import os
import re

from an_common import cjk_ratio, norm_match, read_json, read_text

CONTRACT_KEYS = [
    "output_contract", "outputcontract", "output-contract", "result_contract", "output_schema",
    "outputschema", "result_schema", "expected_output", "expected_outputs", "output_format",
    "output_fields", "required_fields", "required_outputs", "deliverables", "outputs", "output", "contract",
]
STRUCTURAL_KEYS = set([
    "type", "properties", "required", "optional", "fields", "files", "schema", "format", "description",
    "path", "file", "filename", "title", "$schema", "additionalproperties", "items", "name", "example",
    "examples", "notes", "constraints", "encoding", "version", "location", "dir", "directory",
])
TYPE_WORDS = {
    "string": "string", "str": "string", "text": "string", "markdown": "string",
    "array": "array", "list": "array", "object": "object", "dict": "object", "map": "object",
    "number": "number", "float": "number", "int": "number", "integer": "number",
    "boolean": "boolean", "bool": "boolean",
}
ID_KEYS = ["case_id", "caseid", "case-id", "id", "case", "uid", "case_name", "name"]
PAPER_EXT = set(["pdf", "md", "markdown", "txt", "text", "html", "htm", "xhtml", "xml", "tex", "latex",
                 "docx", "rst", "json", "jsonl"])
IMAGE_EXT = set(["png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif", "webp"])
PAPER_KEY_HINT = re.compile(
    r"paper|pdf|material|source|document|article|manuscript|literature|input|file|attach|"
    u"文献|论文|材料|原文|文档", re.I)
SUPP_HINT = re.compile(r"supp|(^|[_\-. ])si([_\-. ]|$)|appendix|" u"补充|附录|附件", re.I)
LABEL_KEYS = set(["domain", "field", "discipline", "subject", "category", "area", "research_area",
                  "research_field", "domain_label", "field_label", u"领域", u"学科", u"方向", u"研究领域"])
SCOPE_KEYS = set(["evidence_scope", "evidencescope", "scope", "page_range", "pages", "page_scope",
                  "section_scope", "evidence_range"])
LANG_KEYS = set(["language", "output_language", "lang", "target_language", "note_language", "output_lang"])
SKIP_NAMES = set(["case.json", "task.md"])

_IDENT = re.compile(r"^[A-Za-z_][\w.\-]{0,63}$")


# ----------------------------------------------------------------------------- contract

def _field(name, required=True, ftype=None, description=None, enum=None, example=None):
    return {"name": str(name).strip(), "required": bool(required), "type": ftype,
            "description": description, "enum": enum, "example": example}


def _type_of(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return TYPE_WORDS.get(value.strip().lower())
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return None


def _spec_from_value(name, value, required=True):
    """Build a field spec from the value a mapping gives for a field name."""
    if isinstance(value, str):
        word = TYPE_WORDS.get(value.strip().lower())
        if word:
            return _field(name, required, word)
        return _field(name, required, None, value.strip())
    if isinstance(value, dict):
        low = dict((str(k).lower(), v) for k, v in value.items())
        known = set(low) & set(["type", "description", "desc", "required", "enum", "items", "properties",
                                "example", "format", "title", u"说明", "meaning", "optional"])
        if known:
            ftype = low.get("type")
            ftype = TYPE_WORDS.get(str(ftype).lower(), ftype) if ftype is not None else None
            if ftype is None and "properties" in low:
                ftype = "object"
            if ftype is None and "items" in low:
                ftype = "array"
            desc = low.get("description") or low.get("desc") or low.get(u"说明") or low.get("meaning") or low.get("title")
            req = low.get("required")
            if isinstance(req, bool):
                required = req
            if low.get("optional") is True:
                required = False
            enum = low.get("enum") if isinstance(low.get("enum"), list) else None
            return _field(name, required, ftype, desc if isinstance(desc, str) else None, enum, low.get("example"))
        return _field(name, required, "object", None, None, value)
    if isinstance(value, list):
        return _field(name, required, "array", None, None, value[:3])
    if value is None:
        return _field(name, required)
    return _field(name, required, _type_of(value), None, None, value)


def _split_named_string(text):
    """'summary: 200 字以内' -> ('summary', '200 字以内'). Returns (name, description or None)."""
    text = text.strip()
    match = re.match(u"^[`'\"]?([A-Za-z_][\\w.\\-]{0,63})[`'\"]?\\s*(?:\\(([^)]{1,24})\\))?\\s*[:：\\-—]\\s*(.+)$", text)
    if match:
        return match.group(1), match.group(3).strip()
    if _IDENT.match(text.strip("`'\"")):
        return text.strip("`'\""), None
    if len(text) <= 24 and "\n" not in text:
        return text, None
    return None, text


def parse_contract(raw, depth=0):
    """Normalize an output contract of unknown shape.

    Returns {"fields": [...], "shape": str, "files": [...], "notes": [...]}.
    """
    out = {"fields": [], "shape": "none", "files": [], "notes": []}
    if raw is None or depth > 4:
        return out

    if isinstance(raw, list):
        if all(isinstance(v, str) for v in raw) and raw:
            out["shape"] = "list of names"
            for item in raw:
                name, desc = _split_named_string(item)
                if name:
                    out["fields"].append(_field(name, True, None, desc))
                else:
                    out["notes"].append("contract item is not a field name: %s" % item[:80])
            return out
        if raw and all(isinstance(v, dict) for v in raw):
            out["shape"] = "list of objects"
            for item in raw:
                low = dict((str(k).lower(), v) for k, v in item.items())
                name = None
                for key in ("name", "field", "key", "id", "field_name", "fieldname"):
                    if isinstance(low.get(key), str) and low[key].strip():
                        name = low[key].strip()
                        break
                if name is None and len(item) == 1:
                    only_key = list(item.keys())[0]
                    out["fields"].append(_spec_from_value(only_key, item[only_key]))
                    continue
                if name is None:
                    out["notes"].append("contract object without a name key: %s" % str(item)[:80])
                    continue
                out["fields"].append(_spec_from_value(name, item))
            return out
        out["notes"].append("contract list has mixed item types")
        for item in raw:
            if isinstance(item, str):
                name, desc = _split_named_string(item)
                if name:
                    out["fields"].append(_field(name, True, None, desc))
            elif isinstance(item, dict):
                sub = parse_contract([item], depth + 1)
                out["fields"] += sub["fields"]
        out["shape"] = "mixed list"
        return out

    if isinstance(raw, dict):
        low = dict((str(k).lower(), k) for k in raw.keys())
        if isinstance(raw.get(low.get("properties", "")), dict):
            props = raw[low["properties"]]
            req = raw.get(low.get("required", ""))
            req_set = set(req) if isinstance(req, list) else None
            out["shape"] = "JSON schema"
            for name, spec in props.items():
                required = True if req_set is None else (name in req_set)
                out["fields"].append(_spec_from_value(name, spec, required))
            return out
        for key in ("fields", "schema", "result.json", "result", "json"):
            if key in low and isinstance(raw[low[key]], (list, dict)):
                sub = parse_contract(raw[low[key]], depth + 1)
                if sub["fields"]:
                    req = raw.get(low.get("required", ""))
                    if isinstance(req, list) and all(isinstance(v, str) for v in req):
                        names = set(req)
                        for spec in sub["fields"]:
                            spec["required"] = spec["name"] in names
                        known = set(spec["name"] for spec in sub["fields"])
                        for name in req:
                            if name not in known:
                                sub["fields"].append(_field(name))
                    sub["shape"] = "object with '%s' (%s)" % (key, sub["shape"])
                    sub["files"] += _contract_files(raw)
                    return sub
        req = raw.get(low.get("required", ""))
        if isinstance(req, list) and req and all(isinstance(v, str) for v in req):
            out["shape"] = "object with required list"
            out["fields"] = [_field(name) for name in req]
            opt = raw.get(low.get("optional", ""))
            if isinstance(opt, list):
                out["fields"] += [_field(name, False) for name in opt if isinstance(name, str)]
            out["files"] = _contract_files(raw)
            return out
        names = [k for k in raw.keys() if str(k).lower() not in STRUCTURAL_KEYS]
        if names:
            out["shape"] = "mapping of field names"
            for name in names:
                out["fields"].append(_spec_from_value(name, raw[name]))
            out["files"] = _contract_files(raw)
            return out
        out["notes"].append("contract object has only structural keys: %s" % ", ".join(sorted(raw.keys()))[:120])
        out["shape"] = "unrecognized object"
        return out

    if isinstance(raw, str):
        names = re.findall(r"`([A-Za-z_][\w.\-]{0,63})`", raw)
        if not names:
            parts = [p.strip() for p in re.split(u"[,，、;；\\n]+", raw) if p.strip()]
            if parts and all(_IDENT.match(p) for p in parts):
                names = parts
        if names:
            out["shape"] = "text with field names"
            seen = set()
            for name in names:
                if name not in seen and not name.lower().endswith((".json", ".md")):
                    seen.add(name)
                    out["fields"].append(_field(name))
        else:
            out["shape"] = "free text"
            out["notes"].append("contract is free text; read it and put the field names in draft.contract")
        return out

    out["notes"].append("contract has an unexpected type: %s" % type(raw).__name__)
    return out


def _contract_files(raw):
    files = []
    for key, value in raw.items():
        low = str(key).lower()
        if low in ("file", "path", "filename", "location") and isinstance(value, str):
            files.append(value)
        if low == "files" and isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    files.append(item)
                elif isinstance(item, dict):
                    for sub in ("path", "file", "name", "filename"):
                        if isinstance(item.get(sub), str):
                            files.append(item[sub])
                            break
    return files


def find_key(obj, wanted, depth=0, path=""):
    """First value whose key matches one of `wanted` (lower case), breadth-first. Returns (value, key path)."""
    if depth > 5:
        return None, None
    if isinstance(obj, dict):
        low = dict((str(k).lower(), k) for k in obj.keys())
        for name in wanted:
            if name in low:
                return obj[low[name]], (path + "." if path else "") + str(low[name])
        for key, value in obj.items():
            if isinstance(value, (dict, list)):
                found, where = find_key(value, wanted, depth + 1, (path + "." if path else "") + str(key))
                if where:
                    return found, where
    elif isinstance(obj, list):
        for i, value in enumerate(obj[:50]):
            if isinstance(value, (dict, list)):
                found, where = find_key(value, wanted, depth + 1, "%s[%d]" % (path, i))
                if where:
                    return found, where
    return None, None


def contract_from_task_text(task_text):
    """Infer fields from a JSON example in task.md. Marked as inferred by the caller."""
    from an_common import loads_tolerant
    for block in re.findall(r"```(?:json|JSON)?\s*\n(.*?)```", task_text or "", re.S):
        obj, _, err = loads_tolerant(block)
        if err or not isinstance(obj, dict) or len(obj) < 2:
            continue
        low = [str(k).lower() for k in obj.keys()]
        if "case_id" in low or len(obj) >= 3:
            return [_spec_from_value(k, v) for k, v in obj.items() if str(k).lower() != "case_id"]
    return []


# ----------------------------------------------------------------------------- materials

def _walk_files(root, max_files=400, max_depth=5):
    found = []
    root = os.path.abspath(root)
    for folder, dirs, files in os.walk(root):
        rel = os.path.relpath(folder, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "node_modules"))
        if depth >= max_depth:
            dirs[:] = []
        for name in sorted(files):
            if name.startswith("."):
                continue
            found.append(os.path.join(folder, name))
            if len(found) >= max_files:
                return found
    return found


def _ext(path):
    return os.path.splitext(path)[1].lower().lstrip(".")


def _referenced_paths(obj, input_dir, files_by_name, path="", out=None, depth=0):
    """Strings in case.json that name an existing file. Returns [(abs path, key path)]."""
    if out is None:
        out = []
    if depth > 6:
        return out
    if isinstance(obj, dict):
        for key, value in obj.items():
            _referenced_paths(value, input_dir, files_by_name, (path + "." if path else "") + str(key), out, depth + 1)
    elif isinstance(obj, list):
        for i, value in enumerate(obj[:200]):
            _referenced_paths(value, input_dir, files_by_name, "%s[%d]" % (path, i), out, depth + 1)
    elif isinstance(obj, str):
        text = obj.strip()
        if 0 < len(text) < 300 and "\n" not in text and "." in text:
            ext = _ext(text)
            if ext in PAPER_EXT or ext in IMAGE_EXT:
                cands = [text, os.path.join(input_dir, text), os.path.join(input_dir, text.lstrip("/\\"))]
                hit = None
                for cand in cands:
                    if os.path.isfile(cand):
                        hit = os.path.abspath(cand)
                        break
                if hit is None:
                    hit = files_by_name.get(os.path.basename(text).lower())
                if hit:
                    out.append((hit, path))
    return out


def _environment_files(input_dir):
    """Paper-like files that an environment/resources.yaml lists, or that an environment folder holds.

    Looked for next to the input folder, in the working folder, under /app and at the root, in that order.
    """
    roots = []
    for base in (input_dir, os.path.dirname(os.path.abspath(input_dir)), os.getcwd(), "/app", "/"):
        base = os.path.abspath(base)
        env = base if os.path.basename(base) == "environment" else os.path.join(base, "environment")
        if os.path.isdir(env) and env not in roots:
            roots.append(env)
    for env in roots:
        found = []
        manifest = os.path.join(env, "resources.yaml")
        if os.path.isfile(manifest):
            with open(manifest, "r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    match = re.match(r"^\s*(?:-\s*)?path\s*:\s*[\"']?([^\s#\"']+)", line)
                    if not match:
                        continue
                    rel = match.group(1)
                    rel = rel[len("environment/"):] if rel.startswith("environment/") else rel
                    full = os.path.abspath(os.path.join(env, rel))
                    if os.path.isfile(full) and _ext(full) in PAPER_EXT and _ext(full) not in ("json", "jsonl"):
                        found.append((full, manifest))
        if not found:
            for path in _walk_files(env)[:400]:
                if _ext(path) in PAPER_EXT and _ext(path) not in ("json", "jsonl"):
                    found.append((os.path.abspath(path), env))      # taken only when case.json names it
        if found:
            return found
    return []


# a resource of the image that shows the interface is not the material of a case
_EXAMPLE_HINT = re.compile(r"example|sample|demo|template|interface", re.I)


def _strings_of(obj, depth=0):
    """Every short string in case.json (file names a case may give for its paper)."""
    if depth > 6:
        return []
    if isinstance(obj, dict):
        return [s for value in obj.values() for s in _strings_of(value, depth + 1)]
    if isinstance(obj, list):
        return [s for value in obj[:200] for s in _strings_of(value, depth + 1)]
    if isinstance(obj, str) and 0 < len(obj.strip()) < 300 and "\n" not in obj:
        return [obj.strip()]
    return []


def discover_materials(case_obj, input_dir, explicit=None, max_index=6):
    """List the material files and choose which ones to index."""
    notes = []
    materials = []
    if not input_dir or not os.path.isdir(input_dir):
        return materials, ["input folder does not exist: %s" % input_dir]
    files = _walk_files(input_dir)
    files_by_name = {}
    for path in files:
        files_by_name.setdefault(os.path.basename(path).lower(), os.path.abspath(path))
    referenced = {}
    if case_obj is not None:
        for path, key_path in _referenced_paths(case_obj, input_dir, files_by_name):
            referenced.setdefault(path, key_path)

    entries = {}
    for path in files:
        apath = os.path.abspath(path)
        name = os.path.basename(apath)
        if name.lower() in SKIP_NAMES and os.path.dirname(apath) == os.path.abspath(input_dir):
            continue
        entries[apath] = None
    for path in referenced:
        entries.setdefault(path, None)
    if not explicit and not any(_ext(p) in PAPER_EXT and _ext(p) not in ("json", "jsonl") for p in entries):
        # the statement names environment/resources.yaml as the resource entry point: a paper case.json names
        # may live there. Only a file case.json names is taken: an example paper of the image is not this case's
        named = set(os.path.basename(t).lower() for t in _strings_of(case_obj)
                    if _ext(t) in PAPER_EXT and _ext(t) not in ("json", "jsonl"))
        for path, where in _environment_files(input_dir):
            listed = where.endswith("resources.yaml") and not _EXAMPLE_HINT.search(path.replace(os.sep, "/"))
            if os.path.basename(path).lower() not in named and not listed:
                continue
            entries.setdefault(path, None)
            referenced.setdefault(path, "environment")
            notes.append("paper found outside the input folder: %s (from %s)" % (path, where))
    if explicit:
        for path in explicit:
            apath = os.path.abspath(path)
            if os.path.isfile(apath):
                entries[apath] = "--paper"
                referenced.setdefault(apath, "--paper")
            else:
                notes.append("--paper file not found: %s" % path)

    for apath in entries:
        ext = _ext(apath)
        try:
            size = os.path.getsize(apath)
        except OSError:
            size = 0
        try:
            rel = os.path.relpath(apath, input_dir)
        except ValueError:
            rel = apath
        ref = referenced.get(apath)
        if ext in IMAGE_EXT:
            role = "image"
        elif ext in PAPER_EXT:
            role = "supplementary" if SUPP_HINT.search(os.path.basename(apath)) else "paper"
            if ext in ("json", "jsonl") and not (ref and PAPER_KEY_HINT.search(ref)):
                role = "data"
        else:
            role = "other"
        materials.append({"path": apath, "rel": rel.replace(os.sep, "/"), "ext": ext, "bytes": size,
                          "role": role, "referenced_by": ref, "index": False})

    def rank(item):
        ref_rank = 0 if item["referenced_by"] else 1
        role_rank = {"paper": 0, "supplementary": 1, "data": 2, "image": 3, "other": 4}[item["role"]]
        ext_rank = 0 if item["ext"] == "pdf" else 1
        return (role_rank, ref_rank, ext_rank, -item["bytes"], item["rel"])

    materials.sort(key=rank)
    papers = [m for m in materials if m["role"] in ("paper", "supplementary")]
    if not papers:
        data = [m for m in materials if m["role"] == "data" and m["bytes"] > 1500]
        if data:
            notes.append("no paper-like file found; indexing JSON data file(s) as the material")
            for item in data:
                item["role"] = "paper"
            papers = data
    if not papers:
        images = [m for m in materials if m["role"] == "image"]
        if images:
            notes.append("only image files found; they are indexed as scanned pages when OCR is available")
            for item in images:
                item["index"] = True
    stems = {}
    for item in papers:
        stem = os.path.splitext(item["rel"])[0].lower()
        stems.setdefault(stem, []).append(item)
    count = 0
    for item in papers:
        stem = os.path.splitext(item["rel"])[0].lower()
        twins = stems[stem]
        if len(twins) > 1 and item is not twins[0]:
            notes.append("%s is another format of %s; not indexed twice" % (item["rel"], twins[0]["rel"]))
            continue
        if count < max_index:
            item["index"] = True
            count += 1
        else:
            notes.append("more than %d documents; not indexed: %s" % (max_index, item["rel"]))
    return materials, notes


# ----------------------------------------------------------------------------- case

def _collect_by_keys(obj, keys, depth=0, path="", out=None):
    """Values under any of `keys`, searched everywhere except inside the output contract."""
    if out is None:
        out = []
    if depth > 5:
        return out
    if isinstance(obj, dict):
        for key, value in obj.items():
            here = (path + "." if path else "") + str(key)
            if str(key).lower() in CONTRACT_KEYS:
                continue
            if str(key).lower() in keys:
                out.append((here, value))
            elif isinstance(value, (dict, list)):
                _collect_by_keys(value, keys, depth + 1, here, out)
    elif isinstance(obj, list):
        for i, value in enumerate(obj[:50]):
            if isinstance(value, (dict, list)):
                _collect_by_keys(value, keys, depth + 1, "%s[%d]" % (path, i), out)
    return out


def detect_language(case_obj, task_text):
    """Requested language of the notes. Returns {"value": "zh"|"en"|None, "source": str}."""
    if case_obj is not None:
        for where, value in _collect_by_keys(case_obj, LANG_KEYS):
            if isinstance(value, str):
                low = value.strip().lower()
                if low in ("zh", "zh-cn", "zh_cn", "chinese", "cn", u"中文", u"简体中文", u"汉语"):
                    return {"value": "zh", "source": "case.json:" + where}
                if low in ("en", "en-us", "english", u"英文", u"英语"):
                    return {"value": "en", "source": "case.json:" + where}
    text = task_text or ""
    if re.search(u"(用|以|使用)\\s*中文|中文(输出|作答|撰写|回答|笔记|总结)|in Chinese|输出语言[:：]\\s*中文", text, re.I):
        return {"value": "zh", "source": "task text names Chinese"}
    if re.search(u"(用|以|使用)\\s*英文|英文(输出|作答|撰写|回答)|in English|输出语言[:：]\\s*英文", text, re.I):
        return {"value": "en", "source": "task text names English"}
    if text.strip():
        if cjk_ratio(text) >= 0.3:
            return {"value": "zh", "source": "inferred: the task is written in Chinese"}
        return {"value": "en", "source": "inferred: the task is written in English"}
    return {"value": None, "source": "not stated"}


def load_case(input_dir, explicit_papers=None):
    """Read the case folder. Never raises: problems are returned in `notes` and `errors`."""
    case = {
        "input_dir": input_dir, "case_file": None, "case": None, "case_error": None, "case_repairs": [],
        "case_id": None, "case_id_source": None, "task_file": None, "task_text": "",
        "contract": {"fields": [], "shape": "none", "files": [], "notes": [], "source": None, "inferred": False,
                     "raw": None},
        "materials": [], "labels": [], "scope": [], "language": {"value": None, "source": "not stated"},
        "notes": [], "errors": [],
    }
    if not input_dir or not os.path.isdir(input_dir):
        case["errors"].append("input folder not found: %s" % input_dir)
        case["case_id"] = "unknown"
        case["case_id_source"] = "not available (input folder not found)"
        return case

    case_path = os.path.join(input_dir, "case.json")
    if not os.path.isfile(case_path):
        alt = [p for p in _walk_files(input_dir, 200, 2) if os.path.basename(p).lower() == "case.json"]
        case_path = alt[0] if alt else None
    if case_path:
        case["case_file"] = case_path
        obj, repairs, err = read_json(case_path)
        case["case_repairs"] = repairs
        if err:
            case["case_error"] = err
            case["errors"].append("case.json is not valid JSON: %s" % err)
        else:
            case["case"] = obj
    else:
        case["errors"].append("case.json not found under %s" % input_dir)

    task_path = None
    for name in ("task.md", "TASK.md", "task.txt", "Task.md", "instruction.md", "README.md"):
        cand = os.path.join(input_dir, name)
        if os.path.isfile(cand):
            task_path = cand
            break
    obj = case["case"]
    if task_path is None and isinstance(obj, dict):
        for key in ("task_file", "task_path", "task_md", "instruction_file"):
            value = obj.get(key)
            if isinstance(value, str):
                for cand in (value, os.path.join(input_dir, value)):
                    if os.path.isfile(cand):
                        task_path = cand
                        break
    if task_path:
        case["task_file"] = task_path
        try:
            case["task_text"] = read_text(task_path)
        except Exception as exc:
            case["errors"].append("cannot read %s: %s" % (task_path, exc))
    else:
        case["notes"].append("task.md not found; the task is read from case.json only")

    if isinstance(obj, dict):
        value, where = find_key(obj, ID_KEYS[:3])
        if where is None:
            for key in ID_KEYS[3:]:
                if key in obj and isinstance(obj[key], (str, int)):
                    value, where = obj[key], key
                    break
        if where is not None and isinstance(value, (str, int, float)):
            case["case_id"] = value
            case["case_id_source"] = "case.json:" + where
    if case["case_id"] is None:
        case["case_id"] = os.path.basename(os.path.abspath(input_dir)) or "unknown"
        case["case_id_source"] = "folder name (case_id not found in case.json)"
        case["notes"].append("case_id not found in case.json; the folder name is used")

    raw, where = (None, None)
    if obj is not None:
        raw, where = find_key(obj, CONTRACT_KEYS[:13])
        if where is None and isinstance(obj, dict):
            for key in CONTRACT_KEYS[13:]:
                for real in obj.keys():
                    if str(real).lower() == key and isinstance(obj[real], (list, dict)):
                        raw, where = obj[real], str(real)
                        break
                if where:
                    break
    contract = parse_contract(raw)
    contract["raw"] = raw
    contract["source"] = ("case.json:" + where) if where else None
    contract["inferred"] = False
    if not contract["fields"]:
        inferred = contract_from_task_text(case["task_text"])
        if inferred:
            contract["fields"] = inferred
            contract["shape"] = "JSON example in task.md"
            contract["source"] = "task.md example block"
            contract["inferred"] = True
            contract["notes"].append("fields inferred from the JSON example in task.md; confirm against the task")
        elif where is None:
            contract["notes"].append("no output_contract found in case.json; take the field names from the task text")
    seen = set()
    unique = []
    for spec in contract["fields"]:
        if spec["name"] and spec["name"] not in seen:
            seen.add(spec["name"])
            unique.append(spec)
    contract["fields"] = [spec for spec in unique if spec["name"].lower() != "case_id"]
    case["contract"] = contract

    materials, notes = discover_materials(obj, input_dir, explicit_papers)
    case["materials"] = materials
    case["notes"] += notes
    if not any(m["index"] for m in materials):
        case["errors"].append("no paper or document found under %s" % input_dir)

    if obj is not None:
        for where, value in _collect_by_keys(obj, LABEL_KEYS):
            values = value if isinstance(value, list) else [value]
            for item in values:
                if isinstance(item, str) and 0 < len(item.strip()) <= 80:
                    case["labels"].append({"key": where, "value": item.strip()})
        for where, value in _collect_by_keys(obj, SCOPE_KEYS):
            case["scope"].append({"key": where, "value": value})
    case["language"] = detect_language(obj, case["task_text"])
    return case


def label_mismatches(labels, paper_text):
    """Labels of the case whose words do not occur in the paper. The paper stays the source of facts.

    Only a label in the paper's own language can be compared by its words; a Chinese label on an
    English paper is left to the reader of the paper.
    """
    haystack = norm_match(paper_text)
    paper_cjk = cjk_ratio(paper_text[:20000]) >= 0.2
    out = []
    for label in labels:
        value = label["value"]
        norm = norm_match(value)
        if not norm:
            continue
        if (cjk_ratio(value) >= 0.5) != paper_cjk:
            continue
        if cjk_ratio(value) >= 0.5:
            grams = [norm[i:i + 2] for i in range(len(norm) - 1)] or [norm]
            hits = sum(1 for g in grams if g in haystack)
            ratio = hits / float(len(grams))
        else:
            # whole words of four letters or more: 'eng' of 'chemical_eng' stands inside 'length'
            words = [w for w in re.findall(r"[a-z]{4,}", value.lower().replace("_", " "))]
            if not words:
                continue
            hits = sum(1 for w in words if re.search(r"\b%ss?\b" % re.escape(w.rstrip("s")), paper_text, re.I))
            ratio = hits / float(len(words))
        if ratio == 0.0:
            out.append({"key": label["key"], "value": value, "found_in_paper": False})
    return out
