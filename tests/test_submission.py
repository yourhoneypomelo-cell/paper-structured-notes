# -*- coding: utf-8 -*-
"""R1 and R5: the submission folder meets the intake limits and carries the required documents."""
from __future__ import annotations

import ast
import io
import json
import os
import re
import subprocess
import sys

import pytest
from conftest import ROOT, SUBMISSION

MAX_FILES = 50
MAX_FILE_BYTES = 500 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024
# What the format precheck of the platform lets through, measured on the refusals in the public attempt list
# of the challenge on 2026-11-30: it refuses .tsv, .jsonl, .log, files without an extension and dot files
# as "unsupported Skill resource", and never a .md, .py, .json or .txt file.
ALLOWED_EXT = {".md", ".py", ".txt", ".json"}
REQUIRED = ["SKILL.md", "README.md", "scripts/anchornote.py", "references/method.md",
            "references/field-dictionary.md", "references/anchor-format.md", "references/failure-handling.md",
            "templates/draft.template.json", "templates/paper-card.md", "templates/section-notes.md",
            "examples/minimal/README.md", "examples/minimal/input/case.json", "examples/minimal/input/task.md",
            "examples/minimal/input/paper.md", "examples/minimal/draft.example.json",
            "examples/minimal/result.example.json", "examples/minimal/notes.example.md"]


def submission_files():
    found = []
    for folder, dirs, files in os.walk(SUBMISSION):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            if name.endswith(".pyc"):
                continue
            path = os.path.join(folder, name)
            found.append((os.path.relpath(path, SUBMISSION).replace(os.sep, "/"), path))
    return sorted(found)


def read(rel):
    with io.open(os.path.join(SUBMISSION, rel), "r", encoding="utf-8") as fh:
        return fh.read()


def frontmatter():
    text = read("SKILL.md")
    assert text.startswith("---\n"), "SKILL.md must start with '---' on line 1 (no BOM, no blank line)"
    end = text.index("\n---\n", 4)
    fields = {}
    for line in text[4:end].split("\n"):
        match = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        assert match, "frontmatter line is not 'key: value': %r" % line
        fields[match.group(1)] = match.group(2).strip()
    return fields, text[end + 5:]


# ----------------------------------------------------------------------------- intake limits (AC1)

def test_file_count_and_sizes_are_within_the_limits():
    files = submission_files()
    assert 0 < len(files) <= MAX_FILES, "%d files" % len(files)
    total = 0
    for rel, path in files:
        size = os.path.getsize(path)
        total += size
        assert size <= MAX_FILE_BYTES, "%s is %d bytes" % (rel, size)
    assert total <= MAX_TOTAL_BYTES, "total %d bytes" % total


def test_only_accepted_file_types():
    for rel, _ in submission_files():
        ext = os.path.splitext(rel)[1].lower()
        assert ext in ALLOWED_EXT, "%s has a file type the intake may refuse" % rel
        assert not os.path.basename(rel).startswith("."), "%s is a hidden file" % rel


def test_one_skill_file_and_it_is_at_the_top():
    """The precheck refuses a folder without a top-level SKILL.md and a bundle with two Skill folders."""
    found = [rel for rel, _ in submission_files() if os.path.basename(rel).lower() == "skill.md"]
    assert found == ["SKILL.md"], found


def test_every_file_is_utf8_text_without_bom_or_crlf():
    for rel, path in submission_files():
        data = open(path, "rb").read()
        assert not data.startswith(b"\xef\xbb\xbf"), "%s starts with a BOM" % rel
        assert b"\x00" not in data, "%s holds NUL bytes" % rel
        data.decode("utf-8")
        assert b"\r\n" not in data, "%s has CRLF line endings" % rel
        assert data.endswith(b"\n"), "%s does not end with a newline" % rel


def test_no_symlinks():
    for rel, path in submission_files():
        assert not os.path.islink(path), rel
    for folder, dirs, _ in os.walk(SUBMISSION):
        for name in dirs:
            assert not os.path.islink(os.path.join(folder, name)), name


def test_required_files_exist():
    present = set(rel for rel, _ in submission_files())
    for rel in REQUIRED:
        assert rel in present, rel


# ----------------------------------------------------------------------------- SKILL.md

def test_frontmatter_has_valid_name_and_description():
    fields, _ = frontmatter()
    assert set(fields) >= {"name", "description"}
    assert re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", fields["name"]), "the name must be kebab-case"
    description = fields["description"].strip("\"'")
    assert 80 <= len(description) <= 500, "the harness caps catalog descriptions at 500 characters (%d)" % len(description)
    for word in (u"论文", u"结构化笔记", u"总结", "case.json", "result.json"):
        assert word in description, "the description should carry the trigger word %s" % word


def test_frontmatter_is_one_the_harness_will_not_drop():
    """DeepSeek Harness ignores a Skill file, with a log line only, when its first line is not '---', when the
    name is not kebab-case, or when one of three camelCase invocation keys is present; the catalogue shows the
    name and the description cut at 500 characters and never shows whenToUse (read in its source and guide)."""
    raw = open(os.path.join(SUBMISSION, "SKILL.md"), "rb").read()
    assert raw[:4] == b"---\n", "no byte-order mark, no blank line, LF line ends: %r" % raw[:6]
    fields, _ = frontmatter()
    assert fields["name"] == "weekly-skill", "the contest installs the Skill in /skills/weekly-skill"
    for key in ("whenToUse", "disableModelInvocation", "modelInvocable", "userInvocable"):
        assert key not in fields, "%s would hide the Skill from the model or is never shown to it" % key
    shown = re.sub(r"\s+", " ", fields["description"].strip("\"'"))
    assert len(shown.encode("utf-16-le")) // 2 <= 500, "the catalogue cuts the description at 500 characters"
    assert shown.startswith(u"凡任务涉及论文总结"), "the trigger stands in the first words, which are what a model reads of a catalogue"


def test_skill_names_the_exceptions_in_the_words_of_the_task():
    """The task statement lists the exceptions it scores; each has a row in the failure table."""
    _, body = frontmatter()
    table = body.split("## Failure modes", 1)[1].split("\n## ", 1)[0]
    for word in (u"扫描件", u"加密", u"权限受限", u"双栏错序", u"图表或公式缺失", u"超长文", u"非中文论文"):
        assert word in table, word


def test_frontmatter_parses_as_yaml():
    yaml = pytest.importorskip("yaml")
    text = read("SKILL.md")
    end = text.index("\n---\n", 4)
    data = yaml.safe_load(text[4:end])
    assert isinstance(data, dict) and isinstance(data["name"], str) and isinstance(data["description"], str)


def test_skill_body_has_workflow_validation_failures_and_budget():
    _, body = frontmatter()
    for heading in ("## Workflow", "## Validation", "## Failure modes"):
        assert heading in body, heading
    assert u"预算" in body and "64" in body and "900" in body
    for command in ("prepare", "show", "find", "check", "finalize"):
        assert re.search(r"`%s" % command, body), "SKILL.md does not mention the %s command" % command
    for path in ("/input", "/app/work", "/app/output", "result.json", "output_contract"):
        assert path in body, path
    assert len(body.encode("utf-8")) < 16000, "the body is read on every run; keep it short"


def test_skill_names_every_missing_kind_and_status_the_program_uses():
    from an_draft import MISSING_KINDS
    from an_result import STATE_LABELS
    _, body = frontmatter()
    for kind in MISSING_KINDS:
        assert kind in body, kind
    for state in STATE_LABELS:
        assert state in body, state


def test_directives_named_in_skill_exist_in_the_program():
    from an_draft import DIRECTIVES
    _, body = frontmatter()
    named = set(re.findall(r"`(@[a-z_.]+)`", body))
    assert named, "SKILL.md names the directives"
    for name in named:
        assert name in DIRECTIVES or name.startswith("@notes."), "%s is not a directive of the program" % name


def test_documents_reference_only_files_that_exist():
    present = set(rel for rel, _ in submission_files())
    pattern = re.compile(r"`((?:scripts|references|templates|examples)/[A-Za-z0-9_./-]+)`")
    for rel in ("SKILL.md", "README.md", "examples/minimal/README.md"):
        for target in pattern.findall(read(rel)):
            target = target.rstrip("/")
            exists = target in present or any(p.startswith(target + "/") for p in present)
            assert exists, "%s points to %s, which is not in the submission" % (rel, target)


# ----------------------------------------------------------------------------- documents (AC11)

def test_readme_covers_what_a_user_needs():
    text = read("README.md")
    for heading in (u"## 安装", u"## 调用", u"## 输入", u"## 输出", u"## 方法要点", u"## 适用范围与限制", u"## 失败处理",
                    u"## 自查", u"## 维护信息"):
        assert heading in text, heading
    for word in ("Python", "PyMuPDF", "pdftotext", "tesseract", u"版本", u"许可证"):
        assert word in text, word


def test_field_dictionary_lists_every_card_field_and_result_key():
    from an_draft import CARD_FIELDS
    text = read("references/field-dictionary.md")
    for name in CARD_FIELDS:
        assert "`%s`" % name in text, name
    for key in ("case_id", "status", "uncertainty", "sources", "verification", "change_records", "evidence",
                "artifacts", "skill_report"):
        assert "`%s`" % key in text, key


def test_anchor_format_document_matches_the_program(tmp_path):
    text = read("references/anchor-format.md")
    for form in ("[@B037]", "[@B037.2]", "[@B037.2-3]"):
        assert form in text
    for column in ("ref", "locator", "page", "section", "paragraph", "block", "sentences", "quote", "verbatim",
                   "numbers_check", "used_in"):
        assert "`%s`" % column in text, column


def test_example_is_marked_as_an_example():
    result = json.loads(read("examples/minimal/result.example.json"))
    assert u"示意输出" in result["_example_notice"] and u"不是任何正式评测案例" in result["_example_notice"]
    assert read("examples/minimal/notes.example.md").startswith(u"> 示意输出")
    assert u"示例" in read("examples/minimal/input/task.md")
    assert u"虚构" in read("examples/minimal/input/paper.md")
    assert u"示例" in json.loads(read("examples/minimal/draft.example.json"))["_how_to"]


def test_example_output_is_what_the_program_produces_today():
    code = subprocess.call([sys.executable, os.path.join(ROOT, "tools", "make_example_output.py"), "--check"],
                           stdout=subprocess.DEVNULL)
    assert code == 0, "run python tools/make_example_output.py to refresh the sample output"


def test_templates_are_usable():
    template = json.loads(read("templates/draft.template.json"))
    assert set(template) >= {"contract", "notes", "missing"}
    assert set(template["notes"]) == {"card", "sections", "knowledge_points"}
    from an_draft import CARD_FIELDS
    assert list(template["notes"]["card"]) == list(CARD_FIELDS)


# ----------------------------------------------------------------------------- no prepared answers, no stray imports

def test_no_prepared_case_answers():
    names = [rel for rel, _ in submission_files()]
    for rel in names:
        if rel.endswith("result.json") or re.search(r"(^|/)output/", rel):
            raise AssertionError("%s looks like a prepared output" % rel)
    for rel in names:
        if rel.endswith(".json") and "examples/" in rel:
            assert "example" in rel, "%s must be named as an example" % rel


def test_scripts_use_only_the_standard_library_at_import_time():
    optional = {"fitz", "pymupdf", "pdfplumber", "pdfminer", "pypdf", "PyPDF2", "importlib_metadata"}
    local = set(os.path.splitext(name)[0] for name in os.listdir(os.path.join(SUBMISSION, "scripts")))
    stdlib = getattr(sys, "stdlib_module_names", None)
    for rel, path in submission_files():
        if not rel.endswith(".py"):
            continue
        tree = ast.parse(open(path, encoding="utf-8").read(), filename=rel)
        for node in tree.body:  # top-level imports only: optional libraries are imported inside functions
            modules = []
            if isinstance(node, ast.Import):
                modules = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules = [node.module.split(".")[0]]
            for module in modules:
                if module in local or module == "__future__":
                    continue
                assert module not in optional, "%s imports %s at module level" % (rel, module)
                if stdlib is not None:
                    assert module in stdlib, "%s imports %s, which is not in the standard library" % (rel, module)


def test_scripts_compile_for_old_python():
    for rel, path in submission_files():
        if rel.endswith(".py"):
            source = open(path, encoding="utf-8").read()
            ast.parse(source, filename=rel, feature_version=(3, 8))
            assert "from __future__ import annotations" in source, rel


def test_fault_benchmark_detects_every_injected_fault():
    import an_faults
    result, error = an_faults.run(os.path.join(SUBMISSION, "examples", "minimal", "input"),
                                  os.path.join(SUBMISSION, "examples", "minimal", "draft.example.json"))
    assert error is None, error
    summary = result["summary"]
    # one of the 18 kinds finds no place in the example: its paper is short and on one subject, so no
    # block is unrelated to a statement (tests/test_anchor_support.py injects it into a longer paper)
    assert len(an_faults.FAULTS) == 18 and summary["faults_applied"] == 17
    assert [row["fault"] for row in result["faults"] if not row["applied"]] == ["anchor_moved_elsewhere"]
    assert summary["faults_detected"] == summary["faults_applied"]
    assert summary["errors_that_block_success"] == summary["error_faults"] == 13
    assert summary["blind_spots_detected"] == 0 and summary["blind_spots_shown"] == 2, \
        "the two faults a program cannot see stay documented as such"
    assert [row["loaded"] for row in result["json_tolerance"]] == [True, True, True, False]


def test_numbers_quoted_in_the_documents_match_the_benchmark():
    for rel in ("references/method.md", "examples/minimal/README.md"):
        text = read(rel)
        assert u"17 类" in text, "%s should state the measured number of injected fault kinds" % rel
    assert u"13 类报错" in read("references/method.md") and u"4 类给警告" in read("references/method.md")
