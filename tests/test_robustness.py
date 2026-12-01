# -*- coding: utf-8 -*-
"""R4: unreadable, odd and very long inputs end with an honest status; repeated runs agree."""
from __future__ import annotations

import builtins
import json
import os
import shutil

import pytest
from conftest import CONTRACT, PAPER_MD, build_pdf, build_scanned_pdf, fitz_or_skip, good_draft

import an_extract

PDF_PAGES = [[("title", "A Study of Cobalt Catalysts"), ("h1", "1 Introduction"),
              ("p", "Cobalt catalysts matter for synthesis gas conversion and have been studied for a long time. "
                    "The best catalyst in this study reached a conversion of 87.5% at the highest temperature.")],
             [("h1", "2 Results"),
              ("p", "The selectivity to heavy hydrocarbons was 81.2% for the same catalyst under these conditions. "
                    "The methane selectivity stayed low during all of the runs that are reported in this paper.")]]


def declare_all(case, kind="material_missing", note=u"论文无法解析"):
    fields = [f for f in CONTRACT if f not in ("evidence", "uncertainty", "status")]
    case.draft({"contract": {"evidence": "@evidence", "uncertainty": "@uncertainty", "status": "@status"},
                "missing": [{"field": f, "kind": kind, "note": note} for f in fields]})


def assert_honest_failure(case, reason, states=("cannot_determine", "failed")):
    """The early result holds every contract field, a non-success status with the reason, and no evidence."""
    result = case.result()
    assert result["case_id"] == "case-001"
    for field in CONTRACT:
        assert field in result, field
    status = result["status_detail"]
    assert result["status"] == status["state"], "the state word is in status, the reasons in status_detail"
    assert status["state"] in states, status
    assert status["parse"]["state"] == "failed"
    assert status["parse"]["reason"] == reason
    assert result["evidence"] == [], "no text was read, so nothing may be quoted"
    assert status["human_takeover"], "the result says where a person can take over"
    return result


# ----------------------------------------------------------------------------- unreadable PDFs (AC8)

def test_encrypted_pdf_is_reported_not_guessed(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), PDF_PAGES, user_pw="secret")
    code, out = case.run("prepare")
    assert code == 0
    assert "parse=failed (encrypted)" in out
    result = assert_honest_failure(case, "encrypted")
    assert any(u"password" in t or u"密码" in t for t in result["status_detail"]["human_takeover"])
    declare_all(case)
    assert case.run("check")[0] == 0
    case.run("finalize")
    final = case.result()
    assert final["status_detail"]["state"] == "cannot_determine"
    assert final["summary"].startswith(u"【材料缺失】")


def test_encrypted_pdf_opens_with_password_from_case_json(make_case):
    fitz_or_skip()
    case = make_case(paper=None, case_extra={"password": "secret"})
    build_pdf(os.path.join(case.input, "paper.pdf"), PDF_PAGES, user_pw="secret")
    code, out = case.run("prepare")
    assert "parse=ok" in out
    assert case.block("87.5%")["page"] == 1


def test_pdf_with_owner_password_only_is_read_and_flagged(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), PDF_PAGES, user_pw="", owner_pw="owner-only")
    code, out = case.run("prepare")
    assert "parse=ok" in out
    assert case.block("81.2%")["page"] == 2
    assert any("encryption" in w for w in case.index()["documents"][0]["diag"]["warnings"])


def test_scanned_pdf_without_ocr_is_reported(make_case, monkeypatch, tmp_path):
    fitz_or_skip()
    monkeypatch.setattr(an_extract, "ocr_tools", lambda: {"available": False, "languages": [], "render": None,
                                                          "tesseract": None, "pdftoppm": None})
    case = make_case(paper=None)
    text_pdf = build_pdf(str(tmp_path / "text.pdf"), PDF_PAGES)
    build_scanned_pdf(os.path.join(case.input, "paper.pdf"), text_pdf)
    code, out = case.run("prepare")
    assert code == 0
    assert "scanned_no_ocr" in out
    result = assert_honest_failure(case, "scanned_no_ocr")
    assert any("OCR" in t for t in result["status_detail"]["human_takeover"])


def test_scanned_pdf_with_ocr_is_read_and_marked_as_ocr(make_case, tmp_path):
    fitz_or_skip()
    if not shutil.which("tesseract"):
        pytest.skip("tesseract is not installed")
    case = make_case(paper=None)
    text_pdf = build_pdf(str(tmp_path / "text.pdf"), PDF_PAGES)
    build_scanned_pdf(os.path.join(case.input, "paper.pdf"), text_pdf)
    code, out = case.run("prepare", "--time-budget", "120")
    assert code == 0, out
    doc = case.index()["documents"][0]
    assert doc["diag"]["ocr_pages"] == [1, 2]
    assert "tesseract" in doc["extractor"]
    block = case.block("selectivity")
    assert block["ocr"] is True and block["page"] == 2
    result = case.result()
    assert any(u"OCR" in item["detail"] for item in result["uncertainty"]), "OCR text is flagged as uncertain"
    assert result["sources"][0]["ocr_pages"] == [1, 2]


def test_truncated_pdf_is_reported(make_case, tmp_path):
    fitz_or_skip()
    case = make_case(paper=None)
    whole = build_pdf(str(tmp_path / "whole.pdf"), PDF_PAGES)
    data = open(whole, "rb").read()
    case.add("paper.pdf", data[:400])
    code, out = case.run("prepare")
    assert code == 0
    result = case.result()
    assert result["status_detail"]["parse"]["state"] == "failed"
    assert result["status_detail"]["parse"]["reason"] in ("damaged_or_unreadable", "no_text")
    assert result["status_detail"]["state"] in ("cannot_determine", "failed")
    assert result["evidence"] == []


def test_empty_file_is_reported(make_case):
    case = make_case(paper=b"", paper_name="paper.pdf")
    code, out = case.run("prepare")
    assert code == 0
    assert_honest_failure(case, "empty_file")


def test_file_that_is_not_a_paper_is_reported(make_case):
    case = make_case(paper=bytes(bytearray(range(256))) * 40, paper_name="paper.pdf")
    code, out = case.run("prepare")
    assert code == 0
    result = assert_honest_failure(case, "unsupported_format")
    assert any(u"extension" in item["detail"] or u"unsupported" in item["detail"] for item in result["uncertainty"])


def test_wrong_extension_is_read_by_content(make_case):
    case = make_case(paper=PAPER_MD, paper_name="paper.pdf")
    code, out = case.run("prepare")
    assert "parse=ok" in out
    doc = case.index()["documents"][0]
    assert doc["kind"] == "text"
    assert any("does not match" in w for w in doc["diag"]["warnings"])
    assert case.block("dropped to 61.3%")


def test_missing_paper_is_reported(make_case):
    case = make_case(paper=None)
    code, out = case.run("prepare")
    assert code == 0
    result = case.result()
    for field in CONTRACT:
        assert field in result
    assert result["status_detail"]["state"] in ("failed", "cannot_determine")
    assert any(u"no paper" in item["detail"] for item in result["uncertainty"])
    assert result["evidence"] == []


def test_missing_case_json_still_leaves_a_result(make_case):
    case = make_case(with_case=False)
    code, out = case.run("prepare")
    assert code == 0
    result = case.result()
    assert result["case_id"] == "input"
    assert any("case.json" in item["detail"] for item in result["uncertainty"])
    assert result["status_detail"]["parse"]["state"] == "ok"


def test_invalid_case_json_is_reported_and_paper_still_read(make_case):
    case = make_case(with_case=False)
    case.add("case.json", '{"case_id": "x", "output_contract": [')
    code, out = case.run("prepare")
    assert code == 0
    result = case.result()
    assert any(u"case.json" in item["detail"] and item["kind"] == "material_missing" for item in result["uncertainty"])
    assert case.block("dropped to 61.3%")


def test_missing_input_folder_leaves_a_failed_result(tmp_path):
    import anchornote
    import io
    from contextlib import redirect_stdout
    out_dir = str(tmp_path / "out")
    sink = io.StringIO()
    with redirect_stdout(sink):
        code = anchornote.main(["prepare", "--input", str(tmp_path / "nope"), "--work", str(tmp_path / "work"),
                                "--out", out_dir])
    assert code == 0
    result = json.load(open(os.path.join(out_dir, "result.json"), encoding="utf-8"))
    assert result["status_detail"]["state"] in ("failed", "cannot_determine")
    assert "case_id" in result


# ----------------------------------------------------------------------------- missing extractors (AC10)

def test_no_pdf_extractor_is_reported(make_case, monkeypatch):
    fitz_or_skip()
    monkeypatch.setattr(an_extract, "backend_available", lambda name: False)
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), PDF_PAGES)
    code, out = case.run("prepare")
    assert code == 0
    result = assert_honest_failure(case, "no_pdf_extractor")
    assert any("pymupdf" in t and "pdfplumber" in t for t in result["status_detail"]["human_takeover"])


@pytest.mark.parametrize("backend", ["pdfplumber", "pdfminer", "pypdf", "pdftotext"])
def test_each_pdf_extractor_alone_reads_the_paper(make_case, monkeypatch, backend):
    fitz_or_skip()
    if not an_extract.backend_available(backend):
        pytest.skip("%s is not installed" % backend)
    real = an_extract.backend_available
    monkeypatch.setattr(an_extract, "backend_available", lambda name: name == backend and real(name))
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), PDF_PAGES)
    code, out = case.run("prepare")
    assert code == 0, out
    doc = case.index()["documents"][0]
    assert doc["diag"]["state"] == "ok", doc["diag"]
    assert backend.replace("pypdf", "pypdf").lower()[:6] in doc["extractor"].lower()
    assert case.block("87.5%")["page"] == 1
    assert case.block("81.2%")["page"] == 2
    assert [s["title"] for s in case.index()["sections"] if s["kind"] == "body"] == ["1 Introduction", "2 Results"]


def test_extraction_continues_where_the_time_budget_stopped_it(make_case, monkeypatch):
    import anchornote
    fitz_or_skip()
    backend = "pdfplumber" if an_extract.backend_available("pdfplumber") else "pypdf"
    if not an_extract.backend_available(backend):
        pytest.skip("no slow extractor installed")
    real = an_extract.backend_available
    monkeypatch.setattr(an_extract, "backend_available", lambda name: name == backend and real(name))
    pages = [[("h1", "%d Part %d" % (n, n)),
              ("p", "Page %d holds the value %d.5 and enough further words to make a full paragraph of text. "
                    "The sentence after it only adds length so that the block is clearly a paragraph." % (n, n))]
             for n in range(1, 7)]
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), pages)

    class ShortBudget(object):
        """Reports time left for three page checks, then none."""

        def __init__(self, seconds):
            self.calls = 0

        def left(self):
            self.calls += 1
            return 30.0 if self.calls <= 3 else 0.0

    real_budget = anchornote.Budget
    monkeypatch.setattr(anchornote, "Budget", ShortBudget)
    code, out = case.run("prepare")
    assert code == 0
    doc = case.index()["documents"][0]
    assert doc["diag"]["state"] == "partial" and doc["diag"]["reason"] == "time_budget"
    assert doc["diag"]["pages_pending"] == [4, 5, 6]
    assert "run prepare again" in out
    assert case.result()["status_detail"]["parse"]["state"] == "partial"
    assert os.listdir(os.path.join(case.an, "pages")), "the extracted pages are kept for the next call"

    monkeypatch.setattr(anchornote, "Budget", real_budget)
    code, out = case.run("prepare")
    doc = case.index()["documents"][0]
    assert doc["diag"]["state"] == "ok", doc["diag"]
    assert [case.block("value %d.5" % n)["page"] for n in range(1, 7)] == [1, 2, 3, 4, 5, 6]


def test_text_formats_need_only_the_standard_library(make_case, monkeypatch):
    blocked = ("fitz", "pymupdf", "pdfplumber", "pdfminer", "pypdf", "PyPDF2", "pytesseract", "PIL", "numpy", "yaml")
    real_import = builtins.__import__

    def guarded(name, *args, **kwargs):
        if name.split(".")[0] in blocked:
            raise ImportError("blocked for the test: %s" % name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    monkeypatch.setattr(an_extract, "_AVAIL", {})
    case = make_case()
    assert case.run("prepare")[0] == 0
    case.draft(good_draft(case))
    assert case.run("check")[0] == 0
    assert case.run("finalize")[0] == 0
    assert case.result()["status_detail"]["state"] == "success"


# ----------------------------------------------------------------------------- repeatability (AC9)

def strip_timing(result):
    """A result without what the clock and the number of commands put into it."""
    result = json.loads(json.dumps(result))
    result["skill_report"].pop("timing", None)
    for key in ("status_detail", "status"):
        if isinstance(result.get(key), dict):
            result[key].pop("effort", None)
    return result


def test_same_draft_gives_the_same_result(ready_case):
    ready_case.run("finalize")
    first = strip_timing(ready_case.result())
    ready_case.run("check")
    ready_case.run("finalize")
    second = strip_timing(ready_case.result())
    second["change_records"] = [r for r in second["change_records"] if r["action"] != "check_rounds"]
    first["change_records"] = [r for r in first["change_records"] if r["action"] != "check_rounds"]
    assert first == second


def test_prepare_twice_gives_the_same_index_and_keeps_the_draft(ready_case):
    before = ready_case.index()
    draft_path = os.path.join(ready_case.an, "draft.json")
    draft_before = open(draft_path, encoding="utf-8").read()
    code, out = ready_case.run("prepare")
    assert code == 0
    assert ready_case.index() == before
    assert open(draft_path, encoding="utf-8").read() == draft_before
    assert "draft.json already exists" in out


def test_two_cases_with_the_same_input_agree(make_case):
    results = []
    for _ in range(2):
        case = make_case()
        case.run("prepare")
        case.draft(good_draft(case))
        case.run("finalize")
        result = strip_timing(case.result())
        result["skill_report"].pop("paths", None)
        results.append(result)
    assert results[0] == results[1]


# ----------------------------------------------------------------------------- long and odd inputs

def test_very_long_paper_is_indexed_within_the_time_budget(make_case):
    import time
    sections = []
    for s in range(1, 41):
        paragraphs = "\n\n".join(
            "Section %d paragraph %d reports a measured value of %d.%d units under the stated conditions. " % (s, p, s, p) * 5
            for p in range(1, 26))
        sections.append("## %d Section number %d\n\n%s" % (s, s, paragraphs))
    paper = "# A Very Long Paper\n\n" + "\n\n".join(sections)
    assert len(paper) > 400000
    case = make_case(paper=paper)
    started = time.time()
    code, out = case.run("prepare")
    elapsed = time.time() - started
    assert code == 0
    assert elapsed < 30, "prepare took %.1fs" % elapsed
    assert len(out.encode("utf-8")) <= 64000
    assert "show --skim" in out, "a long paper gets the skim advice"
    index = case.index()
    assert len([s for s in index["sections"] if s["kind"] == "body"]) == 40
    code, out = case.run("show", "--skim")
    assert code == 0 and "skim" in out and len(out.encode("utf-8")) <= 64000


def test_paper_without_headings_is_flagged(make_case):
    paper = "\n\n".join("This is paragraph %d of a document that has no headings at all and just runs on. " % i * 4
                        for i in range(8))
    case = make_case(paper=paper, paper_name="paper.txt")
    code, out = case.run("prepare")
    assert code == 0
    assert any(u"章节" in item["detail"] and item["kind"] == "parse_limit" for item in case.result()["uncertainty"])


def test_two_papers_are_indexed_as_two_documents(make_case):
    case = make_case(paper=None)
    case.add("first.md", PAPER_MD)
    case.add("second.md", PAPER_MD.replace("Cobalt", "Nickel").replace("87.5", "77.7"))
    code, out = case.run("prepare")
    assert code == 0
    index = case.index()
    assert [d["file"] for d in index["documents"]] == ["first.md", "second.md"]
    assert case.block("77.7")["doc"] == 2
    assert "DOC 2" in out
    block = case.block("77.7")
    case.draft({"contract": {"summary": u"第二篇的转化率为 77.7% [@" + block["id"] + "]", "status": "@status"}})
    case.run("finalize")
    row = case.result()["evidence"][0]
    assert row["document"] == "second.md"


def test_same_paper_in_two_formats_is_indexed_once(make_case):
    case = make_case()
    case.add("paper.txt", PAPER_MD)
    code, out = case.run("prepare")
    assert len(case.index()["documents"]) == 1
    assert "another format" in out


def test_domain_label_that_contradicts_the_paper_is_reported(make_case):
    case = make_case(case_extra={"domain": "protein folding"})
    code, out = case.run("prepare")
    assert "CASE LABELS" in out and "LABEL CHECK" in out and "protein folding" in out
    case.draft(good_draft(case))
    case.run("finalize")
    result = case.result()
    conflict = [u for u in result["uncertainty"] if u["kind"] == "conflict"]
    assert conflict and "protein folding" in conflict[0]["detail"]


def test_matching_label_is_not_reported_as_conflict(make_case):
    case = make_case(case_extra={"domain": "cobalt catalysts"})
    code, out = case.run("prepare")
    assert "CASE LABELS" in out and "LABEL CHECK" not in out


def test_crash_in_prepare_leaves_a_failed_result(make_case, monkeypatch):
    import anchornote

    def boom(*args, **kwargs):
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(anchornote, "build_index", boom)
    case = make_case()
    code, out = case.run("prepare")
    assert code == 2 and "simulated crash" in out
    result = case.result()
    assert result["status_detail"]["state"] == "failed"
    assert result["case_id"] == "case-001"
    assert os.path.isfile(os.path.join(case.an, "crash.log"))


def test_selftest_runs_the_bundled_example():
    import anchornote
    import io
    from contextlib import redirect_stdout
    sink = io.StringIO()
    with redirect_stdout(sink):
        code = anchornote.main(["selftest"])
    assert code == 0, sink.getvalue()
    assert "SELFTEST PASSED" in sink.getvalue()
