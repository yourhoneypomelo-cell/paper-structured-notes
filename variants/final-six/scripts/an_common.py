# -*- coding: utf-8 -*-
"""AnchorNote shared helpers: paths, tolerant file reading, text normalization, size estimates.

Standard library only. Compatible with Python 3.8+.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
import unicodedata

VERSION = "1.6.0-six"
# The name in the frontmatter of SKILL.md. The contest installs the Skill in a folder called weekly-skill,
# and the Agent Skills specification asks the name to match the folder (docs/specification: 'Must match
# the parent directory name'). The product is AnchorNote; its repository is paper-structured-notes.
SKILL_NAME = "weekly-skill"
PRODUCT = "AnchorNote"

DEFAULT_INPUT = "/input"
DEFAULT_WORK = "/app/work"
DEFAULT_OUT = "/app/output"
STATE_DIR = "an"  # work/<STATE_DIR>/ holds the index, the draft and the reports
POINTER_NAME = "anchornote_last.json"

# One tool result must stay under two limits of DeepSeek Harness 0.2.2: the inline limit of 12500
# estimated tokens, priced at 4 characters per token (50000 characters), and the 64000-byte cap on
# command output, which keeps only the tail. Chinese text reaches the byte cap first.
# The budgets below leave a margin, because the evaluator's harness may be configured more tightly.
SHOW_CHAR_BUDGET = 30000
SHOW_BYTE_BUDGET = 48000
PRINT_CHAR_CAP = 38000
PRINT_BYTE_CAP = 54000


# ----------------------------------------------------------------------------- console

def utf8_len(text):
    """Length of text in UTF-8 bytes."""
    return len(text.encode("utf-8", errors="replace"))


def setup_console():
    """Make stdout and stderr UTF-8 so Chinese text prints on any platform."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


class Printer(object):
    """Collects output and prints it once, capped, so a tool result is never cut in the middle."""

    def __init__(self, cap=PRINT_CHAR_CAP, byte_cap=PRINT_BYTE_CAP):
        self.cap = cap
        self.byte_cap = byte_cap
        self.parts = []
        self.size = 0
        self.bytes = 0
        self.dropped = 0

    def add(self, text=""):
        text = str(text)
        nbytes = utf8_len(text) + 1
        if self.size + len(text) + 1 > self.cap or self.bytes + nbytes > self.byte_cap:
            self.dropped += 1
            return False
        self.parts.append(text)
        self.size += len(text) + 1
        self.bytes += nbytes
        return True

    def flush(self):
        out = "\n".join(self.parts)
        if self.dropped:
            out += "\n[output capped: %d more lines not shown; narrow the command]" % self.dropped
        sys.stdout.write(out + "\n")
        sys.stdout.flush()


# ----------------------------------------------------------------------------- time

def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


class Budget(object):
    """Soft wall-clock budget for one command."""

    def __init__(self, seconds):
        self.start = time.time()
        self.seconds = float(seconds)

    def elapsed(self):
        return time.time() - self.start

    def left(self):
        return self.seconds - self.elapsed()

    def expired(self):
        return self.left() <= 0


# ----------------------------------------------------------------------------- files

def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def decode_text(data):
    """Decode bytes as text. Returns (text, encoding). Never raises."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "utf-8-sig"
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        try:
            return data.decode("utf-16"), "utf-16"
        except Exception:
            pass
    for enc in ("utf-8", "gb18030", "big5"):
        try:
            return data.decode(enc), enc
        except Exception:
            continue
    return data.decode("latin-1", errors="replace"), "latin-1"


def read_text(path):
    text, _ = decode_text(read_bytes(path))
    return text.replace("\r\n", "\n").replace("\r", "\n")


def write_text(path, text):
    """Atomic UTF-8 write with LF line endings."""
    folder = os.path.dirname(os.path.abspath(path))
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    tmp = path + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)


_NUMBER_LIST = re.compile(r"\[\s*\n\s*(-?\d+(?:\.\d+)?(?:,\s*\n\s*-?\d+(?:\.\d+)?)*)\s*\n\s*\]")


def dumps_pretty(obj):
    """Indented JSON in which lists of numbers stay on one line, so evidence tables stay readable."""
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    return _NUMBER_LIST.sub(lambda m: "[" + re.sub(r"\s*\n\s*", " ", m.group(1)) + "]", text)


def write_json(path, obj):
    write_text(path, dumps_pretty(obj) + "\n")


_VALUE_START = re.compile(r'\s*(?:"|\{|\[|-?\d|true\b|false\b|null\b)')


def _clean_json(text, fix_quotes=False):
    """Remove comments and trailing commas outside strings; optionally escape quotes inside strings.

    A quote inside a string is taken as the end of the string only when what follows can follow a
    string in JSON: a colon, a closing bracket, the end of the text, or a comma and then a new value.
    Returns (text, set of repair names).
    """
    out = []
    done = set()
    i = 0
    n = len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            if ch == '"':
                closing = True
                if fix_quotes:
                    rest = text[i + 1:]
                    tail = rest.lstrip()
                    if not tail or tail[0] in ":}]":
                        closing = True
                    elif tail[0] == ",":
                        closing = bool(_VALUE_START.match(tail[1:])) or tail[1:].lstrip()[:1] in ("}", "]")
                    else:
                        closing = False
                if closing:
                    in_str = False
                    out.append(ch)
                else:
                    out.append('\\"')
                    done.add("escaped quotes inside a string")
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and text[i + 1:i + 2] == "/":
            while i < n and text[i] != "\n":
                i += 1
            done.add("removed // comments")
            continue
        if ch == "/" and text[i + 1:i + 2] == "*":
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
            done.add("removed /* */ comments")
            continue
        if ch == ",":
            j = i + 1
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] in "}]":
                done.add("removed trailing commas")
                i += 1
                continue
        out.append(ch)
        i += 1
    return "".join(out), done


def loads_tolerant(text):
    """Parse JSON, repairing the mistakes a model or an editor commonly leaves.

    Returns (object, repairs, error). `repairs` lists what was changed. `error` is None on success,
    otherwise a message with line and column.
    """
    repairs = []
    if text.startswith("\ufeff"):
        text = text[1:]
        repairs.append("removed BOM")
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z]*\s*", "", stripped)
        stripped = re.sub(r"\s*```\s*$", "", stripped)
        repairs.append("removed code fence")
    last_error = None
    attempts = [(stripped, set())]
    cleaned, done = _clean_json(stripped)
    if cleaned != stripped:
        attempts.append((cleaned, done))
    for cand, extra in attempts:
        try:
            # strict=False accepts raw line breaks and tabs inside strings
            twice = []
            obj = json.loads(cand, strict=False, object_pairs_hook=_keep_duplicates(twice))
            return obj, repairs + sorted(extra) + twice, None
        except ValueError as exc:
            last_error = exc
    quoted, done = _clean_json(stripped, fix_quotes=True)
    if "escaped quotes inside a string" in done:
        try:
            twice = []
            obj = json.loads(quoted, strict=False, object_pairs_hook=_keep_duplicates(twice))
            return obj, repairs + sorted(done) + twice, None
        except ValueError:
            pass
    msg = str(last_error)
    line = getattr(last_error, "lineno", None)
    if line:
        lines = stripped.split("\n")
        if 0 < line <= len(lines):
            col = getattr(last_error, "colno", 1)
            excerpt = lines[line - 1]
            lo = max(0, col - 60)
            msg += " | near: " + excerpt[lo:col + 60].strip()
    return None, repairs, msg


def _keep_duplicates(report):
    """A hook for json.loads that does not lose what stands under a key written twice.

    JSON keeps the last value of a repeated key without a word, so a section with two "points"
    lists lost the first. Two lists are joined, two objects merged; otherwise the last value stays
    and `report` says that the earlier one was dropped.
    """
    def hook(pairs):
        obj = {}
        for key, value in pairs:
            if key not in obj:
                obj[key] = value
            elif isinstance(obj[key], list) and isinstance(value, list):
                obj[key] = obj[key] + value
                report.append(u'merged the two lists under the duplicate key "%s"' % key)
            elif isinstance(obj[key], dict) and isinstance(value, dict):
                obj[key].update(value)
                report.append(u'merged the two objects under the duplicate key "%s"' % key)
            else:
                obj[key] = value
                report.append(u'duplicate key "%s": the last value is kept, the earlier one is dropped' % key)
        return obj
    return hook


def read_json(path):
    """Returns (object, repairs, error)."""
    try:
        text = read_text(path)
    except Exception as exc:
        return None, [], "cannot read %s: %s" % (path, exc)
    return loads_tolerant(text)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ----------------------------------------------------------------------------- paths

class Paths(object):
    """Resolved input, work and output folders of one case."""

    def __init__(self, input_dir, work_dir, out_dir, notes=None):
        self.input_dir = input_dir
        self.work_dir = work_dir
        self.out_dir = out_dir
        self.an_dir = os.path.join(work_dir, STATE_DIR)
        self.notes = notes or []

    def an(self, name):
        return os.path.join(self.an_dir, name)

    def out(self, name):
        return os.path.join(self.out_dir, name)

    def as_dict(self):
        return {"input": self.input_dir, "work": self.work_dir, "an": self.an_dir, "output": self.out_dir}


def _pointer_path():
    return os.path.join(tempfile.gettempdir(), POINTER_NAME)


def _ensure_dir(path):
    try:
        if not os.path.isdir(path):
            os.makedirs(path)
        probe = os.path.join(path, ".an_probe")
        with open(probe, "w") as fh:
            fh.write("")
        os.remove(probe)
        return True
    except Exception:
        return False


def find_input_dir(explicit=None):
    """Locate the case folder. Returns (path or None, note)."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("AN_INPUT")
    if env:
        candidates.append(env)
    candidates += [DEFAULT_INPUT, os.path.join(os.getcwd(), "input"), os.getcwd(), "/app/input",
                   "/app/work/input", "/app", "/data", "/workspace/input", "/mnt/input"]
    seen = set()
    ordered = []
    for cand in candidates:
        key = os.path.abspath(cand)
        if key not in seen:
            seen.add(key)
            ordered.append(key)
    if explicit:
        return ordered[0], "given with --input"
    for cand in ordered:
        if os.path.isfile(os.path.join(cand, "case.json")):
            return cand, "found case.json"
    for cand in ordered:
        if os.path.isfile(os.path.join(cand, "task.md")):
            return cand, "found task.md, no case.json"
    for cand in ordered:
        if os.path.isdir(cand):
            return cand, "no case.json or task.md found; first existing folder"
    return None, "no input folder found among: " + ", ".join(ordered[:6])


def resolve_paths(args, create=True, for_prepare=False):
    """Resolve the three folders from flags, environment, the pointer of the last prepare, then defaults."""
    notes = []
    pointer = {}
    if not for_prepare:
        try:
            with open(_pointer_path(), "r", encoding="utf-8") as fh:
                pointer = json.load(fh)
        except Exception:
            pointer = {}

    work = getattr(args, "work", None) or os.environ.get("AN_WORK")
    out = getattr(args, "out", None) or os.environ.get("AN_OUT")
    inp = getattr(args, "input", None) or os.environ.get("AN_INPUT")

    if not work:
        if not for_prepare and os.path.isfile(os.path.join(DEFAULT_WORK, STATE_DIR, "state.json")):
            work = DEFAULT_WORK
        elif pointer.get("work") and os.path.isdir(os.path.join(pointer["work"], STATE_DIR)):
            work = pointer["work"]
            notes.append("work folder taken from the last prepare: %s" % work)
        else:
            work = DEFAULT_WORK
    work = os.path.abspath(work)

    state = {}
    if not for_prepare:
        try:
            with open(os.path.join(work, STATE_DIR, "state.json"), "r", encoding="utf-8") as fh:
                state = json.load(fh)
        except Exception:
            state = {}
    if not out:
        out = (state.get("paths") or {}).get("output") or DEFAULT_OUT
    if not inp:
        inp = (state.get("paths") or {}).get("input")
    out = os.path.abspath(out)

    if create:
        if not _ensure_dir(os.path.join(work, STATE_DIR)):
            fallback = os.path.abspath(os.path.join(os.getcwd(), "an_work"))
            notes.append("work folder %s is not writable; using %s" % (work, fallback))
            work = fallback
            _ensure_dir(os.path.join(work, STATE_DIR))
        if not _ensure_dir(out):
            fallback = os.path.abspath(os.path.join(os.getcwd(), "an_output"))
            notes.append("output folder %s is not writable; using %s" % (out, fallback))
            out = fallback
            _ensure_dir(out)

    if for_prepare:
        inp, note = find_input_dir(inp)
        if note:
            notes.append("input: " + note)
    paths = Paths(inp, work, out, notes)
    return paths


def save_pointer(paths):
    try:
        with open(_pointer_path(), "w", encoding="utf-8") as fh:
            json.dump(paths.as_dict(), fh)
    except Exception:
        pass


# ----------------------------------------------------------------------------- text

_WS = re.compile(r"\s+")
_DASHES = dict((ord(c), "-") for c in u"\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe63\uff0d")
_QUOTES = dict((ord(c), '"') for c in u"\u201c\u201d\u201e\u201f\u00ab\u00bb")
_QUOTES.update(dict((ord(c), "'") for c in u"\u2018\u2019\u201a\u201b"))


def norm_ws(text):
    return _WS.sub(" ", text or "").strip()


def norm_match(text):
    """Normal form for comparing text: NFKC, lower case, unified dashes and quotes, single spaces."""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_DASHES).translate(_QUOTES)
    return _WS.sub(" ", text).strip().lower()


def is_cjk(ch):
    code = ord(ch)
    return (0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF or 0x3040 <= code <= 0x30FF
            or 0xAC00 <= code <= 0xD7AF or 0xF900 <= code <= 0xFAFF)


def cjk_ratio(text):
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if is_cjk(ch)) / float(len(letters))


def est_tokens(text):
    """Rough token estimate: ASCII at 4 characters per token, other characters at 1 per token."""
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    return int(ascii_chars / 4.0 + (len(text) - ascii_chars) * 1.0) + 1


def clip(text, limit):
    text = text if isinstance(text, str) else str(text)
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…(+%d chars)" % (len(text) - limit)


def compact_json(obj, string_limit=240, depth=0, max_items=40):
    """Copy of obj with long strings clipped and long lists shortened, for printing."""
    if isinstance(obj, str):
        return clip(obj, string_limit)
    if isinstance(obj, list):
        out = [compact_json(v, string_limit, depth + 1, max_items) for v in obj[:max_items]]
        if len(obj) > max_items:
            out.append("…(+%d items)" % (len(obj) - max_items))
        return out
    if isinstance(obj, dict):
        return dict((k, compact_json(v, string_limit, depth + 1, max_items)) for k, v in obj.items())
    return obj


def is_blank(value):
    """True for values that carry no content: None, empty text, empty containers."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, dict, set)):
        return len(value) == 0
    return False


PLACEHOLDERS = set([
    "n/a", "na", "none", "null", "unknown", "tbd", "todo", "pending", "-", "--", "...", "…",
    u"无", u"未知", u"待补充", u"待定", u"暂无", u"不详", u"略", u"待完成", u"待填写",
])


def is_placeholder(value):
    """True for text that only pretends to fill a field."""
    if not isinstance(value, str):
        return False
    core = value.strip().strip(u"。.!！").lower()
    return core in PLACEHOLDERS
