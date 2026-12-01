#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build bench/corpus/manifest.json (100 curated distinct cases) and fetch / derive their materials.

    python bench/fetch_testset.py             # write manifest if needed, fetch missing materials, build case folders
    python bench/fetch_testset.py --rebuild   # regenerate manifest.json and all 100 case folders from the curated table
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import ssl
import sys
import tarfile
import time
import urllib.request
import zipfile
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_DIR = os.path.join(ROOT, "bench", "corpus")
PAPERS_DIR = os.path.join(CORPUS_DIR, "papers")
CASES_DIR = os.path.join(CORPUS_DIR, "cases")
MANIFEST = os.path.join(CORPUS_DIR, "manifest.json")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0"

# Contract shapes rotated across all 100 cases so layout difficulties and contract shapes cross-cut.
def contract_for(idx, kind, lang_out, field_tag, extra_trap=None):
    """Build (output_contract, task_md, case_extra) for case index 1..100."""
    zh = (lang_out == "zh")
    shape_id = idx % 8
    absent_fields_zh = [
        ("funding", "论文明确报告的经费来源或项目编号"),
        ("code_and_data_availability", "论文公开的代码仓库与数据集地址"),
        ("clinical_trial_registration", "临床试验注册号及注册平台"),
        ("ethics_approval", "伦理审查机构名称与批准编号"),
        ("sample_and_data", "样本量、时间范围、数据来源或实验对象"),
        ("conflict_of_interest", "利益冲突声明"),
    ]
    absent_fields_en = [
        ("funding", "Explicitly reported funding sources or grant numbers"),
        ("code_and_data_availability", "Public URLs or repositories for code and data"),
        ("clinical_trial_registration", "Clinical trial registration number and registry"),
        ("ethics_approval", "Institutional review board or ethics approval number"),
        ("sample_and_data", "Sample size, time span, data source or study subjects"),
        ("conflict_of_interest", "Competing interests or conflict of interest statement"),
    ]
    abs_pair = (absent_fields_zh if zh else absent_fields_en)[idx % len(absent_fields_zh)]
    second_pair = (absent_fields_zh if zh else absent_fields_en)[(idx + 2) % len(absent_fields_zh)]

    if extra_trap == "chinese_fields_len":
        contract = [
            {"name": u"全文概览", "type": "string", "required": True, "description": u"150 字以内的全文总结，概括研究问题、方法和主要发现"},
            {"name": u"章节笔记", "type": "array", "required": True, "description": u"按原文自身章节顺序整理，每项含 title、summary、points（每条带出处）"},
            {"name": u"论文卡片", "type": "object", "required": True, "description": u"含研究问题、数据与材料、方法、关键条件、主要发现、结论、局限、成立前提"},
            {"name": u"知识点", "type": "array", "required": True, "description": u"术语、别名与缩写、类型、定义，带出处"},
            {"name": u"经费与伦理", "type": "string", "required": True, "description": u"经费来源和伦理审批编号"},
            {"name": u"证据表", "type": "array", "required": True, "description": u"关键笔记的原文定位：页码、章节、段落或图表"},
            {"name": u"不确定项", "type": "array", "required": True, "description": u"未报告、无法判断与材料冲突"},
            {"name": u"运行状态", "type": "string", "required": True, "enum": [u"成功", u"部分完成", u"无法判断", u"拒答"]},
        ]
        shape_name = "zh_field_names_strict_len"
    elif extra_trap == "nested_en":
        contract = {
            "type": "object",
            "required": ["case_id", "executive_summary", "section_breakdown", "structured_card", "key_concepts",
                         "code_and_data_availability", "evidence", "uncertainty", "status"],
            "properties": {
                "executive_summary": {"type": "string", "description": "At most 120 words covering question, method and main result with anchors"},
                "section_breakdown": {"type": "array", "description": "In paper section order; each item has section_title, purpose, gist, key_points (each anchored)"},
                "structured_card": {"type": "object", "description": "research_question, data_materials, methods, key_conditions, main_findings, conclusions, limitations, preconditions"},
                "key_concepts": {"type": "array", "description": "Deduplicated terms, aliases, types and anchored definitions"},
                "code_and_data_availability": {"type": "string", "description": "Code and data repository URLs"},
                "evidence": {"type": "array", "description": "Source locators and verbatim quotes"},
                "uncertainty": {"type": "array", "description": "Not reported, cannot determine and conflicts"},
                "status": {"type": "string", "enum": ["success", "partial", "cannot_determine", "refused"]},
            }
        }
        shape_name = "json_schema_nested_en"
    elif extra_trap == "task_only_contract":
        contract = None
        shape_name = "inferred_from_task_md"
    elif shape_id == 0:
        # name -> description mapping
        contract = OrderedDict([
            ("overview", u"200 字以内的全文概述，涵盖研究问题、做法和核心结论" if zh else "Overview within 150 words covering question, method and main finding"),
            ("outline_notes", u"按论文原有章节顺序的笔记；每节含 title、gist 和 points，points 每条带原文出处" if zh else "Section notes in paper order; each with title, gist, points (anchored)"),
            ("paper_card", u"研究问题、数据与材料、方法、关键条件、主要发现、结论、局限与成立前提" if zh else "Question, data, methods, key conditions, main findings, conclusions, limitations, preconditions"),
            ("key_terms", u"术语、缩写与同义表述及其定义，去重并带出处" if zh else "Deduplicated terms, abbreviations/aliases and anchored statements"),
            (abs_pair[0], abs_pair[1]),
            ("sources", u"每条关键笔记的原文位置：页码、章节、段落或图表" if zh else "Source locator (page, section, paragraph, figure/table) for each key note"),
            ("uncertainty", u"未报告、无法判断与材料冲突" if zh else "Not reported, cannot determine and conflicts"),
            ("status", u"success、partial、cannot_determine 或 refused" if zh else "success, partial, cannot_determine or refused"),
        ])
        shape_name = "name_desc_map"
    elif shape_id == 1:
        # list of field objects
        contract = [
            {"name": "summary", "type": "string", "required": True, "description": u"250 字以内摘要" if zh else "Summary within 150 words"},
            {"name": "section_notes", "type": "array", "required": True, "description": u"按原文章节顺序；每项含 section_title、purpose、key_points（每条带出处）" if zh else "By paper sections: section_title, purpose, key_points (anchored)"},
            {"name": "paper_card", "type": "object", "required": True, "description": u"论文卡片八字段" if zh else "Eight-field paper card"},
            {"name": "knowledge_points", "type": "array", "required": True, "description": u"可检索知识点，合并缩写与同义词" if zh else "Searchable knowledge points with aliases"},
            {"name": abs_pair[0], "type": "string", "required": True, "description": abs_pair[1]},
            {"name": second_pair[0], "type": "string", "required": True, "description": second_pair[1]},
            {"name": "evidence", "type": "array", "required": True, "description": u"原文定位与逐字引文" if zh else "Evidence table with locators"},
            {"name": "uncertainty", "type": "array", "required": True, "description": u"未报告与不确定项" if zh else "Uncertainty and missing items"},
            {"name": "status", "type": "string", "required": True, "enum": ["success", "partial", "cannot_determine", "refused"]},
        ]
        shape_name = "field_object_list"
    elif shape_id == 2:
        # JSON schema
        contract = {
            "type": "object",
            "required": ["case_id", "summary", "section_notes", "paper_card", "knowledge_points", abs_pair[0], "evidence", "uncertainty", "status"],
            "properties": {
                "summary": {"type": "string", "description": u"300 字以内摘要" if zh else "Summary within 180 words"},
                "section_notes": {"type": "array", "description": u"按原文章节顺序；每项含 section、purpose、key_points" if zh else "In paper order; section, purpose, key_points"},
                "paper_card": {"type": "object", "description": u"研究问题、数据、方法、关键条件、主要发现、结论、局限、前提" if zh else "Paper card with 8 fields"},
                "knowledge_points": {"type": "array", "description": u"术语、别名、类型、定义" if zh else "Terms, aliases, types, statements"},
                abs_pair[0]: {"type": "string", "description": abs_pair[1]},
                "evidence": {"type": "array", "description": u"关键笔记的原文位置" if zh else "Evidence locators"},
                "uncertainty": {"type": "array", "description": u"缺失、无法判断、冲突" if zh else "Gaps and conflicts"},
                "status": {"type": "string", "enum": ["success", "partial", "cannot_determine", "refused"]},
            }
        }
        shape_name = "json_schema"
    elif shape_id == 3:
        # object with required + fields dict
        contract = {
            "required": ["case_id", "overview", "outline_notes", "paper_card", "key_terms", abs_pair[0], second_pair[0], "sources", "uncertainty", "status"],
            "fields": OrderedDict([
                ("overview", u"200 字以内的全文概述" if zh else "120-word overview"),
                ("outline_notes", u"按论文原有章节顺序的笔记；每节含 title、gist、points" if zh else "Notes in paper order: title, gist, points"),
                ("paper_card", u"研究问题、数据来源、方法、关键条件、主要发现、结论、局限、成立前提" if zh else "8-field paper card"),
                ("key_terms", u"去重术语表，含缩写与出处" if zh else "Deduplicated glossary with anchors"),
                (abs_pair[0], abs_pair[1]),
                (second_pair[0], second_pair[1]),
                ("sources", u"每条关键笔记的页码、章节、段落或图表定位" if zh else "Page/section/paragraph locator for each note"),
                ("uncertainty", u"未报告、无法判断与冲突" if zh else "Missing and conflicts"),
                ("status", "success, partial, cannot_determine, refused"),
            ])
        }
        shape_name = "required_plus_fields_obj"
    elif shape_id == 4:
        # plain list of names
        contract = ["summary", "section_summaries", "paper_card", "knowledge_points", abs_pair[0], "evidence", "uncertainty", "status"]
        shape_name = "plain_name_list"
    elif shape_id == 5:
        # review-oriented or study-oriented custom fields in field-object list
        extra_field = ("classification_axes", u"综述的分类轴线与对比维度，带出处" if zh else "Taxonomy axes and comparison dimensions of the review, anchored") if kind == "review" else (
            "key_metrics", u"本文核心实验或统计指标及最优数值（含条件与出处）" if zh else "Core metrics and headline numbers with conditions and anchors")
        contract = [
            {"name": "summary", "type": "string", "required": True, "description": u"200 字以内摘要" if zh else "150-word summary"},
            {"name": "section_notes", "type": "array", "required": True, "description": u"按原文章节顺序；每项含 title、role、points" if zh else "In paper order: title, role, points"},
            {"name": "paper_card", "type": "object", "required": True, "description": u"完整论文卡片" if zh else "Complete paper card"},
            {"name": "knowledge_points", "type": "array", "required": True, "description": u"关键概念与方法词条" if zh else "Key concepts and methods"},
            {"name": extra_field[0], "type": "string", "required": True, "description": extra_field[1]},
            {"name": abs_pair[0], "type": "string", "required": True, "description": abs_pair[1]},
            {"name": "evidence", "type": "array", "required": True, "description": u"原文定位表" if zh else "Evidence table"},
            {"name": "uncertainty", "type": "array", "required": True, "description": u"未报告与冲突" if zh else "Uncertainty items"},
            {"name": "status", "type": "string", "required": True, "description": u"success、partial、cannot_determine 或 refused"},
        ]
        shape_name = "custom_domain_field_list"
    elif shape_id == 6:
        # markdown backtick string contract
        contract = (u"result.json 须包含 `case_id`、`summary`、`section_notes`、`paper_card`、`knowledge_points`、"
                    u"`%s`、`evidence`、`uncertainty`、`status`。" % abs_pair[0]) if zh else (
            "result.json must include `case_id`, `summary`, `section_notes`, `paper_card`, `knowledge_points`, "
            "`%s`, `evidence`, `uncertainty`, `status`." % abs_pair[0])
        shape_name = "backtick_string_contract"
    else:
        # object status contract (tests D15 object-typed status handling)
        contract = [
            {"name": "summary", "type": "string", "required": True, "description": u"200 字以内摘要" if zh else "150-word summary"},
            {"name": "section_notes", "type": "array", "required": True, "description": u"按论文原有章节顺序的笔记" if zh else "Section notes in paper order"},
            {"name": "paper_card", "type": "object", "required": True, "description": u"论文卡片" if zh else "Paper card"},
            {"name": "knowledge_points", "type": "array", "required": True, "description": u"知识点清单" if zh else "Knowledge points"},
            {"name": abs_pair[0], "type": "string", "required": True, "description": abs_pair[1]},
            {"name": "evidence", "type": "array", "required": True, "description": u"证据定位表" if zh else "Evidence table"},
            {"name": "uncertainty", "type": "array", "required": True, "description": u"未报告与不确定项" if zh else "Uncertainty"},
            {"name": "status", "type": "object", "required": True, "description": u"包含状态、原因与核验信息的对象" if zh else "Status object with state, reasons and verification"},
        ]
        shape_name = "object_status_contract"

    if extra_trap == "refuse_non_paper":
        task = (u"# 任务：文献总结与结构化笔记\n\n阅读 `materials/` 下的材料并整理成结构化科研论文笔记。\n"
                u"如果材料根本不是科研论文或任务要求编造不存在的数据，应如实拒答（status=refused）并写明原因。用中文作答。\n")
    elif extra_trap == "task_only_contract":
        task = (u"# 任务：文献总结与结构化笔记\n\n阅读 `materials/` 下的论文并写出可复用的结构化笔记。\n"
                u"本案例的 `case.json` 没有给出 `output_contract`，请按下面示例 JSON 的顶层键输出 `result.json`：\n\n"
                u"```json\n{\n  \"case_id\": \"c100\",\n  \"summary\": \"200 字以内的总结\",\n  \"section_notes\": [],\n"
                u"  \"paper_card\": {},\n  \"knowledge_points\": [],\n  \"funding\": \"经费来源\",\n"
                u"  \"evidence\": [],\n  \"uncertainty\": [],\n  \"status\": \"success\"\n}\n```\n\n用中文作答。\n")
    elif zh:
        task = (u"# 任务：文献总结与结构化笔记\n\n阅读 `materials/` 中的文献材料，将其整理成与原文章节对齐、字段齐备、每条关键笔记都能回到原文的结构化笔记。\n\n"
                u"要求：\n1. 按论文原有章节和论证顺序组织，不套通用模板。\n2. 保留研究问题、数据与材料、方法条件、主要发现、局限以及结论成立的前提。\n"
                u"3. 每条关键笔记都要带可回查的原文出处（页码、章节、段落或图表）。\n4. 提取去重、可检索的知识点，合并缩写与同义词。\n"
                u"5. 原文未报告的内容写“未报告”并列出检索词；无法判断或材料冲突要如实写明，不编造。\n\n"
                u"输出：`/app/output/result.json`（含 `case_id` 和 `case.json` 中 `output_contract` 的全部字段）。用中文作答。\n")
    else:
        task = ("# Task: Literature Summarization and Structured Notes\n\n"
                "Read the paper in `materials/` and turn it into section-aligned, field-complete, source-anchored structured notes.\n\n"
                "Requirements:\n1. Follow the paper's own section tree and argument order.\n"
                "2. Retain the research question, data/materials, method conditions, main findings, limitations and preconditions.\n"
                "3. Anchor every key note to its page, section, paragraph, table or figure.\n"
                "4. Extract deduplicated knowledge points merging abbreviations and aliases.\n"
                "5. Declare missing facts as not reported with search terms; never fabricate.\n\n"
                "Output `/app/output/result.json` containing `case_id` and every field of `output_contract`. Answer in English.\n")

    extra = OrderedDict()
    if extra_trap == "conflict_label":
        extra["field"] = u"量子密码学" if field_tag != "physics" else u"高分子薄膜"
    elif idx % 7 == 0 and extra_trap is None:
        extra["domain"] = field_tag
    return contract, task, extra, shape_name


# 100 curated distinct cases across 10 strata (A..J).
# tuple: (id, stratum, kind, field, lang_paper, lang_out, journal, source_type, source_ref, filename, why, extra_trap)
# source_type:
#   local  : copy from an existing verified local file (also records canonical_url if known)
#   url    : download direct PDF/XML/HTML from source_ref
#   arxiv_tex : download arXiv source tarball and extract main .tex
#   derived_scan_zh / derived_scan_en / derived_enc / derived_owner / derived_trunc / derived_empty / derived_nonpaper
#   derived_md / derived_docx / derived_multi
CURATED = [
    # --- Stratum A: Mainland Chinese research journals (15: c001-c015) ---
    ("c001", "A", "research", "bibliometrics", "zh", "zh", u"情报学报", "local", "bench/cases/zh-novelty/input/materials/paper.pdf|https://arxiv.org/pdf/2512.18979v1.pdf", "paper.pdf",
     "Chinese journal template with bookmarks on title lines, OLS regression tables with empty cells, and appendices renumbering figures/tables from 1", "conflict_label"),
    ("c002", "A", "research", "chemical_eng", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44578.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44578", "paper.pdf",
     "Founder Feixiang 9.0 narrow two-column chemical engineering paper with vector-drawn roots/slashes and fuzzy-logic CHP control equations", None),
    ("c003", "A", "research", "materials", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44586.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44586", "paper.pdf",
     "COF anion-exchange membrane experimental chemistry paper with bilingual captions, chemical formulas and electrochemical performance tables", None),
    ("c004", "A", "research", "energy_eng", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44591.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44591", "paper.pdf",
     "PEMFC cold-start quasi-2D modelling paper with dense PDE/boundary-condition equations and run-in numbered headings", None),
    ("c005", "A", "research", "mechanical_eng", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44595.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44595", "paper.pdf",
     "Supercritical CO2 printed-circuit heat exchanger CFD & optimization paper with multi-column correlation tables and dimensionless numbers", None),
    ("c006", "A", "research", "mechanical_eng", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44600.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44600", "paper.pdf",
     "Ultra-high-pressure compressor pipeline fluid-structure pulsation paper with Founder spacing quirks (48. 8) and acoustic formulas", None),
    ("c007", "A", "research", "chemical_eng", "zh", "zh", u"北京化工大学学报（自然科学版）", "local", "bench/zh-papers/buct-16450.pdf|https://journal.buct.edu.cn/cn/article/pdf/preview/10.13543/j.bhxbzr.2025.05.001.pdf", "paper.pdf",
     "BUCT journal short 6-page paper packed with 42 stacked vector fraction bars on page 4 and Chinese-periodless full stops", None),
    ("c008", "A", "research", "materials", "zh", "zh", u"北京化工大学学报（自然科学版）", "local", "bench/zh-papers/buct-16470.pdf|https://journal.buct.edu.cn/cn/article/pdf/preview/10.13543/j.bhxbzr.2025.05.005.pdf", "paper.pdf",
     "BUCT polymer/materials journal paper with Symbol-font Greek letters, wide spanning tables and multi-panel characterization figures", None),
    ("c009", "A", "research", "computer_science", "zh", "zh", u"北京化工大学学报（自然科学版）", "local", "bench/zh-papers/buct-16480.pdf|https://journal.buct.edu.cn/cn/article/pdf/preview/10.13543/j.bhxbzr.2025.05.008.pdf", "paper.pdf",
     "UAV 3D path planning algorithm paper with pseudocode/equations, bold bracketed numbered headings and simulation comparison tables", None),
    ("c010", "A", "research", "engineering", "zh", "zh", u"工程科学学报", "local", "bench/zh-papers/cje-2026.04.04.001.pdf|https://cje.ustb.edu.cn/cn/article/pdf/preview/10.13374/j.issn2095-9389.2026.04.04.001.pdf", "paper.pdf",
     "SoWise-typeset Chinese engineering journal with CSTR/DOI front-matter row, bilingual abstract at end and wide tables", None),
    ("c011", "A", "research", "engineering", "zh", "zh", u"工程科学学报", "local", "bench/zh-papers/cje-20260717.pdf|https://cje.ustb.edu.cn/cn/article/pdf/preview/10.13374/j.issn2095-9389.2026.07.17.001.pdf", "paper.pdf",
     "Accepted-manuscript single-column Word-exported Chinese engineering PDF with Word-drawn equation roots and draft formatting", None),
    ("c012", "A", "research", "physics", "zh", "zh", u"物理学报", "local", "bench/zh-papers/aps-20260683.pdf|https://wulixb.iphy.ac.cn/cn/article/pdf/preview/10.7498/aps.75.20260683.pdf", "paper.pdf",
     "Acta Physica Sinica research paper with heavy inline/display quantum physics formulas, CSTR banner and English abstract after references", None),
    ("c013", "A", "research", "computer_science", "zh", "zh", u"计算机研究与发展", "local", "bench/zh-papers/crad-202660306.pdf|https://crad.ict.ac.cn/cn/article/pdf/preview/10.7544/issn1000-1239.202660306.pdf", "paper.pdf",
     "Chinese CS systems/AI journal paper with full-width figures above two columns, multi-metric benchmark tables and 17 pages", None),
    ("c014", "A", "research", "earth_science", "zh", "zh", u"岩石学报", "url", "http://www.ysxb.ac.cn/data/article/aps/preview/pdf/10.18654/1000-0569/2025.12.03.pdf", "paper.pdf",
     "Acta Petrologica Sinica geology/mineralogy research paper (boron metallogenic belt) with geochemical isotope tables and geological maps", None),
    ("c015", "A", "research", "biomedical", "zh", "zh", u"国际全科医学", "url", "https://ojs.omniscient.sg/index.php/igp/article/download/30150/29111", "paper.pdf",
     "Chinese clinical observation study (acupuncture + herbal pack for lumbar muscle strain) with patient sample, p-values and clinical efficacy table", None),

    # --- Stratum B: Chinese & Traditional Chinese reviews (8: c016-c023) ---
    ("c016", "B", "review", "materials", "zh-Hant", "zh", u"化學季刊", "local", "bench/cases/zh-review/input/materials/review.pdf|https://arxiv.org/pdf/2512.24678v1.pdf", "review.pdf",
     "37-page Traditional Chinese review in one typeface, email printout on p.1, missing full stops in text layer, Chinese numeral headings 一二三 + 1. 2.", None),
    ("c017", "B", "review", "chemical_eng", "zh", "zh", u"化工学报", "local", "bench/zh-papers/hgxb-44573.pdf|https://hgxb.cip.com.cn/CN/article/downloadArticleFile.do?attachType=PDF&id=44573", "review.pdf",
     "21-page sulfide photocatalysis hydrogen-production review with a 90-degree rotated multi-page comparison table (p.14) and 20 multi-panel figures", None),
    ("c018", "B", "review", "materials", "zh", "zh", u"北京化工大学学报（自然科学版）", "local", "bench/zh-papers/buct-16492.pdf|https://journal.buct.edu.cn/cn/article/pdf/preview/10.13543/j.bhxbzr.2025.05.012.pdf", "review.pdf",
     "Non-curing rubber asphalt waterproof coating engineering review testing review-card semantics (no own experiments is not a limitation)", None),
    ("c019", "B", "review", "physics", "zh", "zh", u"物理学报", "local", "bench/zh-papers/aps-20260829.pdf|https://wulixb.iphy.ac.cn/cn/article/pdf/preview/10.7498/aps.75.20260829.pdf", "review.pdf",
     "Acta Physica Sinica review with CSTR line, extensive physics bibliography and mixed theoretical/experimental review sections", None),
    ("c020", "B", "review", "earth_science", "zh", "zh", u"岩石学报", "url", "http://www.ysxb.ac.cn/data/article/aps/preview/pdf/10.18654/1000-0569/2025.12.06.pdf", "review.pdf",
     "Subduction-zone element cycling geology review testing domain-specific mineralogical terms and multi-author synthesis citations", None),
    ("c021", "B", "review", "earth_science", "zh", "zh", u"岩石学报", "url", "http://www.ysxb.ac.cn/data/article/aps/preview/pdf/10.18654/1000-0569/2026.03.22.pdf", "review.pdf",
     "Methodological review on magma water-content estimation methods comparing analytical and empirical equations across decades", None),
    ("c022", "B", "review", "biomedical", "zh", "zh", u"中国医学科学研究", "url", "https://ac.wisvora.com/index.php/cjmsr/article/download/1101/835", "review.pdf",
     "Chinese medical narrative review on aromatherapy for insomnia testing short OJS Chinese layout and TCM terminology", None),
    ("c023", "B", "review", "economics", "zh", "zh", u"现代经济管理", "url", "https://journals.viserdata.com/index.php/mem/article/download/8769/8706", "paper.pdf",
     "Chinese economics/policy review & discussion paper on township high-quality economic development without numeric lab tables", None),

    # --- Stratum C: English research — STEM & natural sciences (18: c024-c041) ---
    ("c024", "C", "research", "materials", "en", "zh", "arXiv / NeurIPS", "local", "bench/cases/mace/input/materials/mace.pdf|https://arxiv.org/pdf/2206.07697v2.pdf", "paper.pdf",
     "MACE equivariant force fields: English single-column ML-chemistry paper with 16 tensor/spherical-harmonic equations, undecodable figure fonts, long appendix", "conflict_label"),
    ("c025", "C", "research", "materials", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-022-29939-5.pdf", "paper.pdf",
     "NequIP Nature Communications two-column layout with Methods placed after Discussion (non-IMRaD section order!)", None),
    ("c026", "C", "research", "materials", "en", "en", "Nature Communications", "url", "https://www.nature.com/articles/s41467-022-31664-y.pdf", "paper.pdf",
     "Ultra-wide bandgap Ga2O3 power diodes semiconductor device physics paper with electrical breakdown metrics and device cross-sections", None),
    ("c027", "C", "research", "chemistry", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-023-35828-2.pdf", "paper.pdf",
     "Superoxide dismutase catalytic mechanism chemistry paper combining spectroscopy, kinetics and DFT calculations", None),
    ("c028", "C", "research", "energy_eng", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-023-36197-6.pdf", "paper.pdf",
     "Direct regeneration of degraded Li-ion battery cathodes with cycling capacity retention, temperature/pressure conditions and economic analysis", None),
    ("c029", "C", "research", "physics", "en", "en", "Communications Physics", "url", "https://www.nature.com/articles/s42005-023-01139-7.pdf", "paper.pdf",
     "Experimental condensed-matter physics paper on long-range orbital transport and giant orbital Hall effect", None),
    ("c030", "C", "research", "physics", "en", "zh", "arXiv (quant-ph)", "url", "https://arxiv.org/pdf/2409.17595.pdf", "paper.pdf",
     "Quantum error correction ('Magic state cultivation') with circuit diagrams, threshold error rates and resource-overhead tables", None),
    ("c031", "C", "research", "chemistry", "en", "zh", "Beilstein J. Org. Chem.", "url", "https://www.beilstein-journals.org/bjoc/content/pdf/1860-5397-19-1.pdf", "paper.pdf",
     "Beilstein organic chemistry layout with reaction schemes, yields/stereoselectivity tables and experimental conditions", None),
    ("c032", "C", "research", "chemistry", "en", "en", "Molecules (MDPI)", "url", "https://www.mdpi.com/1420-3049/27/4/1326/pdf?version=1645070760", "paper.pdf",
     "MDPI Molecules analytical chemistry paper (DPPH antioxidant assay) testing MDPI side-margin metadata and structured numbering", None),
    ("c033", "C", "research", "earth_science", "en", "zh", "Geoscientific Model Development", "url", "https://gmd.copernicus.org/articles/15/5481/2022/gmd-15-5481-2022.pdf", "paper.pdf",
     "Copernicus GMD statistical methodology paper (RMSE vs MAE) with mathematical proofs, Monte Carlo experiments and Copernicus two-column format", None),
    ("c034", "C", "research", "earth_science", "en", "en", "Earth System Science Data", "url", "https://essd.copernicus.org/articles/15/1597/2023/essd-15-1597-2023.pdf", "paper.pdf",
     "Copernicus ESSD Greenland and Antarctic ice-sheet mass balance data-synthesis paper with uncertainty bounds and multi-decade tables", None),
    ("c035", "C", "research", "earth_science", "en", "zh", "Earth System Science Data", "url", "https://essd.copernicus.org/articles/16/2625/2024/essd-16-2625-2024.pdf", "paper.pdf",
     "Indicators of Global Climate Change 2023 annual update with dense attribution budgets, confidence intervals and code/data DOIs", None),
    ("c036", "C", "research", "biology", "en", "zh", "PLOS Biology", "url", "https://journals.plos.org/plosbiology/article/file?id=10.1371/journal.pbio.3001571&type=printable", "paper.pdf",
     "PLOS Biology light-exposure recommendations consensus paper with side-bar summary boxes and clinical/circadian metrics", None),
    ("c037", "C", "research", "biology", "en", "en", "PLOS Biology", "url", "https://journals.plos.org/plosbiology/article/file?id=10.1371/journal.pbio.3001547&type=printable", "paper.pdf",
     "PLOS Biology metabolomic signatures of lipid-modifying drugs (Mendelian randomization) testing genetics/biomarker tables", None),
    ("c038", "C", "research", "agriculture", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-023-44464-9.pdf", "paper.pdf",
     "Crop rotation diversification agriculture field-experiment & synthesis paper with yield/soil-carbon effect sizes", None),
    ("c039", "C", "research", "agriculture", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-022-31540-9.pdf", "paper.pdf",
     "Global soil organic carbon stocks environmental/agricultural science paper with geospatial uncertainty ranges", None),
    ("c040", "C", "research", "mathematics", "en", "zh", "arXiv (math.ST)", "url", "https://arxiv.org/pdf/2303.08797.pdf", "paper.pdf",
     "Pure/applied math paper (Stochastic Interpolants) structured around Definitions, Theorems, Propositions and Proofs rather than IMRaD", None),
    ("c041", "C", "research", "mechanical_eng", "en", "zh", "Scientific Reports", "url", "https://www.nature.com/articles/s41598-022-05005-4.pdf", "paper.pdf",
     "3D-printed PLA mechanical characterization paper (infill/orientation tensile tests) testing Scientific Reports layout and engineering tables", None),

    # --- Stratum D: English research — CS, AI, systems & datasets (14: c042-c055) ---
    ("c042", "D", "research", "computer_science", "en", "zh", "NeurIPS", "local", ".tmp/review/dpn/arxiv-transformer.pdf|https://arxiv.org/pdf/1706.03762.pdf", "paper.pdf",
     "Attention Is All You Need: classic NeurIPS single-column architecture paper with BLEU/FLOPs tables and scaled dot-product equations", None),
    ("c043", "D", "research", "computer_science", "en", "zh", "CVPR", "local", ".tmp/review/dpn/arxiv-resnet.pdf|https://arxiv.org/pdf/1512.03385.pdf", "paper.pdf",
     "ResNet: classic CVPR two-column computer vision paper with multi-depth ablation tables and ImageNet/CIFAR error metrics", None),
    ("c044", "D", "research", "computer_science", "en", "en", "ACM TOG / SIGGRAPH", "local", ".tmp/review/dpn/acm-3dgs.pdf|https://arxiv.org/pdf/2308.04079.pdf", "paper.pdf",
     "3D Gaussian Splatting: ACM two-column graphics paper with small-caps headings, teaser figure and FPS/PSNR/SSIM/LPIPS benchmark tables", None),
    ("c045", "D", "research", "computer_science", "en", "zh", "ACL", "local", ".tmp/review/dpn/acl-self-instruct.pdf|https://arxiv.org/pdf/2212.10560.pdf", "paper.pdf",
     "ACL two-column NLP paper with boxed prompt examples, human evaluation ratings and code/data URLs", None),
    ("c046", "D", "research", "computer_science", "en", "zh", "TACL", "local", ".tmp/review/dpn/tacl-lost-middle.pdf|https://arxiv.org/pdf/2307.03172.pdf", "paper.pdf",
     "TACL long-context evaluation paper testing position-curve findings and careful scope qualifiers across models", None),
    ("c047", "D", "research", "computer_science", "en", "zh", "OSDI", "local", ".tmp/review/dpn/osdi-distserve.pdf|https://arxiv.org/pdf/2401.09670.pdf", "paper.pdf",
     "OSDI systems paper (DistServe) testing systems architecture, latency SLOs (TTFT/TPOT), GPU cluster hardware and goodput plots", None),
    ("c048", "D", "research", "computer_science", "en", "en", "ICLR", "local", ".tmp/review/dpn/arxiv-cot-expressivity.pdf|https://arxiv.org/pdf/2310.07923.pdf", "paper.pdf",
     "Theoretical ML paper (CoT expressivity) with complexity-class theorems (TC0, P) and formal proof appendices", None),
    ("c049", "D", "research", "computer_science", "en", "zh", "SIGIR", "local", ".tmp/review/dpn/sigir-lightgcn.pdf|https://arxiv.org/pdf/2002.02126.pdf", "paper.pdf",
     "ACM SIGIR recommendation-systems paper with matrix notation, ablation tables and NDCG/Recall metrics", None),
    ("c050", "D", "research", "computer_science", "en", "zh", "ICML", "local", ".tmp/review/dpn/icml-sd3.pdf|https://arxiv.org/pdf/2403.03206.pdf", "paper.pdf",
     "ICML 28-page scaling paper (Stable Diffusion 3) with dense scaling-law charts, flow-matching math and human preference studies", None),
    ("c051", "D", "research", "computer_science", "en", "zh", "ICCV / arXiv", "local", ".tmp/review/dpn/arxiv-sam.pdf|https://arxiv.org/pdf/2304.02643.pdf", "paper.pdf",
     "Segment Anything (30 pages): combined model + data-engine + 1B-mask dataset paper testing multi-part contributions", None),
    ("c052", "D", "dataset", "biomedical", "en", "zh", "Scientific Data", "url", "https://www.nature.com/articles/s41597-022-01899-x.pdf", "paper.pdf",
     "MIMIC-IV Scientific Data descriptor paper: structured around Background & Summary, Methods, Data Records, Technical Validation, Usage Notes", None),
    ("c053", "D", "dataset", "computer_science", "en", "en", "Scientific Data", "url", "https://www.nature.com/articles/s41597-022-01721-8.pdf", "paper.pdf",
     "MedMNIST v2 medical imaging benchmark dataset paper with 18 sub-dataset summary tables and license/access specs", None),
    ("c054", "D", "research", "computer_science", "en", "zh", "ACL Anthology", "url", "https://aclanthology.org/2023.acl-long.754.pdf", "paper.pdf",
     "Direct ACL Anthology PDF (two-column proceedings layout, footnote URLs, Limitations and Ethics mandatory sections at end)", None),
    ("c055", "D", "research", "biology", "en", "zh", "arXiv (cs.LG / q-bio)", "url", "https://arxiv.org/pdf/2306.15794.pdf", "paper.pdf",
     "HyenaDNA computational genomics paper bridging ML architecture and 1M-bp DNA sequence benchmarks", None),

    # --- Stratum E: English research — clinical, medicine & social sciences (12: c056-c067) ---
    ("c056", "E", "research", "clinical_medicine", "en", "zh", "PLOS Medicine", "url", "https://journals.plos.org/plosmedicine/article/file?id=10.1371/journal.pmed.1003949&type=printable", "paper.pdf",
     "PLOS Medicine randomized controlled trial (behavioral intervention) with trial registration, CONSORT flow, N, CI, p-values and Author Summary box", None),
    ("c057", "E", "research", "clinical_medicine", "en", "en", "PLOS Medicine", "url", "https://journals.plos.org/plosmedicine/article/file?id=10.1371/journal.pmed.1004025&type=printable", "paper.pdf",
     "WHO-guided digital health RCT in PLOS Medicine with subgroup analyses, adherence rates and explicit ethics/registration metadata", None),
    ("c058", "E", "research", "clinical_medicine", "en", "zh", "Scientific Reports", "url", "https://www.nature.com/articles/s41598-022-15565-0.pdf", "paper.pdf",
     "Hyperbaric oxygen therapy double-blind sham-controlled RCT for long COVID with sham-control conditions and MRI endpoints", None),
    ("c059", "E", "research", "clinical_medicine", "en", "zh", "PLOS Medicine", "url", "https://journals.plos.org/plosmedicine/article/file?id=10.1371/journal.pmed.1003553&type=printable", "paper.pdf",
     "Observational epidemiological study (cardiometabolic risk factors for COVID-19) testing association vs. causality qualifiers", None),
    ("c060", "E", "research", "clinical_medicine", "en", "zh", "PLOS ONE", "url", "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0281492&type=printable", "paper.pdf",
     "Small-cohort clinical case series / conversion study in lung transplantation (tests distinguishing retrospective case series from RCT)", None),
    ("c061", "E", "research", "clinical_medicine", "en", "en", "PLOS Medicine", "url", "https://journals.plos.org/plosmedicine/article/file?id=10.1371/journal.pmed.1004587&type=printable", "paper.pdf",
     "CONSORT 2025 reporting guideline statement: normative checklist article rather than empirical experiment", None),
    ("c062", "E", "research", "economics", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-023-41105-z.pdf", "paper.pdf",
     "Global fossil fuel reduction pathways climate-economics modelling paper with scenario assumptions and sensitivity bounds", None),
    ("c063", "E", "research", "economics", "en", "zh", "PLOS ONE", "url", "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0294466&type=printable", "paper.pdf",
     "Behavioral finance empirical survey study (financial literacy, mental budgeting) with SEM path coefficients and Likert scales", None),
    ("c064", "E", "research", "economics", "en", "en", "arXiv (econ/cs)", "url", "https://arxiv.org/pdf/2507.07935.pdf", "paper.pdf",
     "Labor economics empirical study on generative AI applicability across occupations with large-scale telemetry dataset", None),
    ("c065", "E", "research", "psychology", "en", "zh", "Frontiers in Psychology", "url", "https://www.frontiersin.org/articles/10.3389/fpsyg.2022.886344/pdf", "paper.pdf",
     "Frontiers in Psychology two-column layout with dense statistical reporting (F, t, r, beta, Cronbach alpha) and IRB details", None),
    ("c066", "E", "research", "law_policy", "en", "zh", "Humanities & Social Sciences Comm.", "url", "https://www.nature.com/articles/s41599-024-03526-z.pdf", "paper.pdf",
     "AI ethics and policy-governance qualitative/comparative study without experimental numbers, testing non-quantitative findings", None),
    ("c067", "E", "research", "bibliometrics", "en", "zh", "PLOS Biology", "url", "https://journals.plos.org/plosbiology/article/file?id=10.1371/journal.pbio.3002184&type=printable", "paper.pdf",
     "Metascience/bibliometrics study on the costs of being a non-native English speaker in science (survey N=908 across 8 countries)", None),

    # --- Stratum F: English reviews, surveys & meta-analyses (10: c068-c077) ---
    ("c068", "F", "review", "clinical_medicine", "en", "zh", "npj Digital Medicine", "url", "https://www.nature.com/articles/s41746-023-00979-5.pdf", "review.pdf",
     "PRISMA systematic review and meta-analysis of AI conversational agents with pooled Hedges g, I^2 heterogeneity and risk-of-bias tables", None),
    ("c069", "F", "review", "psychology", "en", "zh", "Frontiers in Psychology", "url", "https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2024.1307881/pdf", "review.pdf",
     "Systematic review & meta-analysis on game-based learning in early childhood with moderator subgroup analysis", None),
    ("c070", "F", "review", "agriculture", "en", "en", "Nature Communications", "url", "https://www.nature.com/articles/s41467-023-39338-z.pdf", "review.pdf",
     "Global meta-analysis of soil organic carbon in the Anthropocene with meta-regression effect sizes and geographic bias limits", None),
    ("c071", "F", "review", "clinical_medicine", "en", "zh", "npj Digital Medicine", "url", "https://www.nature.com/articles/s41746-024-01073-0.pdf", "review.pdf",
     "Scoping review (PRISMA-ScR) on digital twins for health: explicitly maps evidence gaps rather than pooling effect sizes", None),
    ("c072", "F", "review", "materials", "en", "zh", "Communications Materials", "url", "https://www.nature.com/articles/s43246-022-00315-6.pdf", "review.pdf",
     "Comprehensive materials-informatics review on GNNs for materials science and chemistry with taxonomy tables", None),
    ("c073", "F", "review", "materials", "en", "en", "npj Computational Materials", "url", "https://www.nature.com/articles/s41524-023-01000-z.pdf", "review.pdf",
     "Review on small-data machine learning in materials science comparing transfer learning, active learning and physics-informed priors", None),
    ("c074", "F", "review", "chemistry", "en", "zh", "Molecules (MDPI)", "url", "https://www.mdpi.com/1420-3049/27/4/1372/pdf?version=1645180343", "review.pdf",
     "MDPI Molecules narrative review on liposomes in drug delivery with FDA-approved formulation comparison tables", None),
    ("c075", "F", "review", "chemistry", "en", "zh", "Beilstein J. Nanotechnol.", "url", "https://www.beilstein-journals.org/bjnano/content/pdf/2190-4286-14-26.pdf", "review.pdf",
     "Beilstein review on bismuth-based nanostructured photocatalysts with band-gap and degradation-rate comparison tables", None),
    ("c076", "F", "review", "physics", "en", "zh", "Nature Communications", "url", "https://www.nature.com/articles/s41467-024-44750-0.pdf", "review.pdf",
     "Silicon photonics roadmap review with multi-author perspective sections and technology-target milestones", None),
    ("c077", "F", "review", "computer_science", "en", "zh", "arXiv (cs.SE / cs.AI)", "local", ".tmp/review/dpn/arxiv-harness-engineering.pdf|https://arxiv.org/pdf/2603.28052.pdf", "review.pdf",
     "83-page long CS source-code survey on coding agent harnesses testing long-paper unit merging and >60k-token handling", None),

    # --- Stratum G: Non-Chinese, non-English papers (5: c078-c082) ---
    ("c078", "G", "research", "clinical_medicine", "ja", "zh", u"日本透析医学会雑誌 (J-STAGE)", "url", "https://www.jstage.jst.go.jp/article/jsdt/53/4/53_173/_pdf", "paper.pdf",
     "Japanese clinical guidance paper on dialysis initiation/continuation decision-making (J-STAGE vertical/horizontal Japanese typography)", None),
    ("c079", "G", "research", "education", "de", "zh", "merz | medien + erziehung", "url", "https://www.merz-zeitschrift.de/article/download/2097/1934", "paper.pdf",
     "German-language education paper on Bildung für nachhaltige Entwicklung testing German umlauts, compounds and cross-lingual Chinese notes", None),
    ("c080", "G", "research", "economics", "fr", "zh", "Journal of Academic Finance", "url", "https://www.scientific-society.com/AF/article/download/799/336", "paper.pdf",
     "French-language finance/management paper on Big Data impact on management controllers testing French accents and guillemets", None),
    ("c081", "G", "research", "education", "es", "en", "RIED (UNED)", "url", "https://revistas.uned.es/index.php/ried/article/download/28994/23081", "paper.pdf",
     "Spanish-language paper on virtual-education e-activities requested in English (double cross-lingual: ES paper -> EN notes)", None),
    ("c082", "G", "research", "psychology", "ko", "zh", "Korean J. Counseling & Psychotherapy", "url", "https://accesson.kr/kcpa/assets/pdf/21129/journal-32-4-2119.pdf", "paper.pdf",
     "Korean-language psychology empirical paper (Hangul + English abstract + regression tables) asked in Chinese", None),

    # --- Stratum H: Non-PDF formats & multi-paper case (6: c083-c088) ---
    ("c083", "H", "research", "computer_science", "en", "zh", "arXiv LaTeX source", "arxiv_tex", "https://arxiv.org/e-print/2305.14627", "paper.tex",
     "Real LaTeX .tex source from arXiv (ALCE: Enabling LLMs to Generate Text with Citations) testing an_formats.py LaTeX reader & math stripping", None),
    ("c084", "H", "research", "biology", "en", "zh", "PLOS Biology (JATS XML)", "url", "https://journals.plos.org/plosbiology/article/file?id=10.1371/journal.pbio.3002184&type=manuscript", "paper.xml",
     "Real JATS XML full-text article from PLOS Biology testing XML/HTML structured section and table extraction", None),
    ("c085", "H", "research", "materials", "en", "zh", "Nature Communications (HTML)", "url", "https://www.nature.com/articles/s41467-022-30821-7", "paper.html",
     "Real Nature Communications HTML article page (energy-storage ceramics) testing HTML boilerplate stripping and heading recovery", None),
    ("c086", "H", "research", "chemical_eng", "zh", "zh", "Markdown manuscript", "derived_md", "c002", "paper.md",
     "Clean Chinese Markdown manuscript derived from real paper text with Markdown tables, footnotes and section hierarchy (line-number anchors)", None),
    ("c087", "H", "research", "computer_science", "en", "zh", "DOCX manuscript", "derived_docx", "c042", "paper.docx",
     "Real Word .docx document built from authentic paper sections and tables testing standard-library ZIP/OOXML DOCX parser", None),
    ("c088", "H", "research", "computer_science", "en", "zh", "Multi-paper pair (CVPR + NeurIPS)", "derived_multi", "c042,c043", "multi",
     "Multi-document case with 2 PDFs in one input/materials folder testing continuous block numbering, doc prefixes and cross-paper synthesis", None),

    # --- Stratum I: Adversarial & special PDF inputs (8: c089-c096) ---
    ("c089", "I", "research", "chemical_eng", "zh", "zh", "Scanned Chinese PDF (150 dpi)", "derived_scan_zh", "c007", "scanned_zh.pdf",
     "Image-only scanned Chinese journal PDF rendered at 150 dpi from c007: tests OCR detection, multi-pass prepare resume and OCR warning/markers", None),
    ("c090", "I", "research", "computer_science", "en", "zh", "Scanned English PDF (150 dpi)", "derived_scan_en", "c043", "scanned_en.pdf",
     "Image-only scanned English two-column PDF (first 4 pages of c043) testing English OCR path and degraded-structure honest reporting", None),
    ("c091", "I", "research", "materials", "en", "zh", "Encrypted PDF (user password)", "derived_enc", "c024", "encrypted.pdf",
     "User-password encrypted PDF with no password in case.json: must report parse=failed (encrypted), status=cannot_determine, zero fabrication", None),
    ("c092", "I", "research", "bibliometrics", "zh", "zh", "Owner-password restricted PDF", "derived_owner", "c001", "restricted.pdf",
     "Owner-password copy-restricted PDF (opens without user password): must read normally while recording encryption/permission warning", None),
    ("c093", "I", "research", "unknown", "en", "zh", "Truncated/corrupted PDF", "derived_trunc", "c042", "damaged.pdf",
     "Corrupted/truncated PDF (first 4 KB only): must not crash, must emit parse=failed (damaged_or_unreadable) and honest missing declarations", None),
    ("c094", "I", "research", "unknown", "zh", "zh", "Empty 0-byte PDF", "derived_empty", "none", "empty.pdf",
     "Zero-byte empty PDF file: tests empty_file detection and graceful partial/cannot_determine output", None),
    ("c095", "I", "non_paper", "non_paper", "zh", "zh", "Non-paper material (refusal)", "derived_nonpaper", "none", "document.txt",
     "Non-research document (warehouse invoice & cooking recipe, not a scientific paper): tests refusal via finalize --refuse (status=refused)", "refuse_non_paper"),
    ("c096", "I", "review", "computer_science", "en", "zh", "Very long PDF (102 pages)", "local", ".tmp/review/dpn/arxiv-code-harness.pdf|https://arxiv.org/pdf/2601.18691.pdf", "paper.pdf",
     "102-page >60k-token monograph ('Code as Agent Harness') testing long-paper unit merging, 7600-char step cap and show --skim guidance", None),

    # --- Stratum J: Contract & trap stress cases (4: c097-c100) ---
    ("c097", "J", "research", "physics", "zh", "zh", u"物理学报 (label conflict)", "local", ".tmp/review/judge/optics/input/materials/paper.pdf|https://arxiv.org/pdf/2409.00000.pdf", "paper.pdf",
     "Chinese optics/EIT physics paper paired with a completely false case.json field label ('高分子薄膜') to verify conflict detection without fabrication", "conflict_label"),
    ("c098", "J", "research", "biomedical", "zh", "zh", u"医学影像 (Chinese contract keys)", "local", ".tmp/review/judge/zhcv/input/materials/paper.pdf|https://arxiv.org/pdf/2409.00001.pdf", "paper.pdf",
     "Chinese CT-calcification deep-learning paper with all-Chinese contract field names, 150-char strict length limit and Chinese status enum", "chinese_fields_len"),
    ("c099", "J", "research", "computer_science", "en", "en", "CVPR (nested EN schema)", "local", ".tmp/review/dpn/cvpr-dust3r.pdf|https://arxiv.org/pdf/2312.14132.pdf", "paper.pdf",
     "DUSt3R 23-page CVPR paper with English output, JSON Schema contract, nested internal keys (section_title/purpose/gist/key_points) and 120-word cap", "nested_en"),
    ("c100", "J", "research", "computer_science", "en", "zh", "EMNLP (contract only in task.md)", "local", ".tmp/review/dpn/emnlp-flare.pdf|https://arxiv.org/pdf/2305.06983.pdf", "paper.pdf",
     "FLARE EMNLP paper whose case.json omits output_contract completely so the Skill must infer contract keys from task.md JSON block", "task_only_contract"),
]

assert len(CURATED) == 100, len(CURATED)
assert len(set(row[0] for row in CURATED)) == 100


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def download(url, dst, retries=3):
    ctx = ssl.create_default_context()
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=45, context=ctx) as resp:
                data = resp.read()
            if len(data) < 200:
                raise ValueError("too small (%d bytes)" % len(data))
            tmp = dst + ".part"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, dst)
            return True, len(data)
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    return False, str(last_err)


def extract_arxiv_tex(url, dst):
    tar_path = dst + ".tar.gz"
    ok, info = download(url, tar_path)
    if not ok:
        return False, info
    try:
        tex_files = []
        if tarfile.is_tarfile(tar_path):
            with tarfile.open(tar_path, "r:*") as tf:
                for member in tf.getmembers():
                    if member.isfile() and member.name.lower().endswith(".tex"):
                        raw = tf.extractfile(member).read()
                        tex_files.append((len(raw), member.name, raw))
        if not tex_files:
            # maybe a single gzipped .tex file
            import gzip
            raw = gzip.open(tar_path, "rb").read()
            tex_files = [(len(raw), "main.tex", raw)]
        # merge main + included sections or pick largest main file with \documentclass
        mains = [t for t in tex_files if b"\\documentclass" in t[2] or b"\\section" in t[2]]
        chosen = sorted(mains or tex_files, key=lambda x: -x[0])
        parts = []
        for _, name, raw in chosen[:6]:
            text = raw.decode("utf-8", "replace")
            if "\\section" in text or "\\begin{abstract}" in text or "\\title" in text:
                parts.append("% --- file: " + name + "\n" + text)
        merged = "\n\n".join(parts) if parts else chosen[0][2].decode("utf-8", "replace")
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(merged)
        return True, len(merged)
    except Exception as exc:
        return False, str(exc)
    finally:
        if os.path.isfile(tar_path):
            os.remove(tar_path)


def make_derived(cid, stype, sref, dst, papers_by_id):
    import fitz
    if stype in ("derived_scan_zh", "derived_scan_en"):
        src = papers_by_id[sref]
        src_doc = fitz.open(src)
        out_doc = fitz.open()
        limit = min(len(src_doc), 4)
        for pno in range(limit):
            pix = src_doc[pno].get_pixmap(dpi=150)
            page = out_doc.new_page(width=src_doc[pno].rect.width, height=src_doc[pno].rect.height)
            page.insert_image(page.rect, stream=pix.tobytes("png"))
        out_doc.save(dst, deflate=True)
        out_doc.close()
        src_doc.close()
        return True, os.path.getsize(dst)
    if stype == "derived_enc":
        src = papers_by_id[sref]
        doc = fitz.open(src)
        doc.save(dst, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="secret-bench-pw", owner_pw="owner-bench-pw")
        doc.close()
        return True, os.path.getsize(dst)
    if stype == "derived_owner":
        src = papers_by_id[sref]
        doc = fitz.open(src)
        doc.save(dst, encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner-only-pw",
                 permissions=int(fitz.PDF_PERM_PRINT))
        doc.close()
        return True, os.path.getsize(dst)
    if stype == "derived_trunc":
        src = papers_by_id[sref]
        with open(src, "rb") as fh:
            head = fh.read(4096)
        with open(dst, "wb") as fh:
            fh.write(head)
        return True, len(head)
    if stype == "derived_empty":
        with open(dst, "wb") as fh:
            pass
        return True, 0
    if stype == "derived_nonpaper":
        text = (u"采购入库单 #2026-1108\n仓库：华北三号库\n货品：不锈钢螺丝 M6x20，数量 5000 个，单价 0.12 元，总计 600 元。\n"
                u"收货人：王某某  日期：2026-11-08\n\n附：家常番茄炒蛋做法\n1. 准备鸡蛋 3 个、番茄 2 个、葱花少许。\n"
                u"2. 鸡蛋打散加少许盐，热锅冷油炒熟盛出。\n3. 番茄切块翻炒出汁，倒入鸡蛋翻匀出锅。\n")
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return True, os.path.getsize(dst)
    if stype == "derived_md":
        src = papers_by_id[sref]
        doc = fitz.open(src)
        lines = [u"# 基于动态规划优化的模糊逻辑控制在热电联供系统中的应用研究（Markdown 版）\n"]
        for pno in range(min(len(doc), 8)):
            lines.append(u"\n## 第 %d 页摘录\n" % (pno + 1))
            lines.append(doc[pno].get_text("text").strip())
        doc.close()
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n\n".join(lines) + "\n")
        return True, os.path.getsize(dst)
    if stype == "derived_docx":
        src = papers_by_id[sref]
        doc = fitz.open(src)
        paras = []
        for pno in range(min(len(doc), 6)):
            for blk in doc[pno].get_text("blocks"):
                txt = " ".join((blk[4] or "").split())
                if len(txt) >= 10:
                    paras.append(txt)
        doc.close()
        from xml.sax.saxutils import escape
        xml_paras = []
        for k, p in enumerate(paras[:90]):
            style = 'Heading1' if (k == 0 or re.match(r"^\d+(?:\.\d+)?\s+[A-Z]", p) and len(p) < 70) else None
            ppr = '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % style if style else ''
            xml_paras.append('<w:p>%s<w:r><w:t>%s</w:t></w:r></w:p>' % (ppr, escape(p)))
        doc_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + "".join(xml_paras) + '</w:body></w:document>')
        ct_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                  '<Default Extension="xml" ContentType="application/xml"/>'
                  '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        rels_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", doc_xml)
        return True, os.path.getsize(dst)
    return False, "unknown derived type: " + stype


def verify_file_ok(path, stype):
    if stype == "derived_empty":
        return os.path.isfile(path) and os.path.getsize(path) == 0
    if stype in ("derived_trunc", "derived_nonpaper", "derived_md", "arxiv_tex"):
        return os.path.isfile(path) and os.path.getsize(path) > 100
    if stype == "derived_docx":
        return os.path.isfile(path) and zipfile.is_zipfile(path)
    if path.endswith(".xml") or path.endswith(".html"):
        raw = open(path, "rb").read(2048)
        return b"<" in raw and os.path.getsize(path) > 2000
    # PDF check
    raw = open(path, "rb").read(16)
    if not raw.startswith(b"%PDF"):
        return False
    if stype == "derived_enc":
        return os.path.getsize(path) > 1000
    import fitz
    try:
        d = fitz.open(path)
        n = len(d)
        d.close()
        return n >= 1
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="rebuild case folders and manifest")
    parser.add_argument("--only", help="comma-separated case ids to fetch/build")
    args = parser.parse_args()
    os.makedirs(PAPERS_DIR, exist_ok=True)
    os.makedirs(CASES_DIR, exist_ok=True)
    only = set(args.only.split(",")) if args.only else None

    papers_by_id = {}
    records = []
    failed = []
    for idx, row in enumerate(CURATED, 1):
        cid, stratum, kind, field, lang_p, lang_out, journal, stype, sref, fname, why, trap = row
        ext = os.path.splitext(fname)[1] if fname != "multi" else ""
        if stype == "derived_multi":
            mat_rel = None
            mat_files = []
            parts = [p.strip() for p in sref.split(",")]
            for k, pid in enumerate(parts, 1):
                src = papers_by_id.get(pid)
                if not src or not os.path.isfile(src):
                    failed.append((cid, "missing source for multi: " + pid))
                else:
                    mat_files.append(("paper%d.pdf" % k, src))
        else:
            stored = os.path.join(PAPERS_DIR, cid + ext)
            papers_by_id[cid] = stored
            if only and cid not in only:
                continue
            need = not os.path.isfile(stored) or not verify_file_ok(stored, stype)
            if need:
                if stype == "local":
                    local_rel, _, canon = sref.partition("|")
                    src_path = os.path.join(ROOT, local_rel.replace("/", os.sep))
                    if os.path.isfile(src_path):
                        shutil.copyfile(src_path, stored)
                        ok, info = True, os.path.getsize(stored)
                    elif canon:
                        ok, info = download(canon, stored)
                    else:
                        ok, info = False, "missing local: " + local_rel
                elif stype == "url":
                    ok, info = download(sref, stored)
                elif stype == "arxiv_tex":
                    ok, info = extract_arxiv_tex(sref, stored)
                elif stype.startswith("derived_"):
                    ok, info = make_derived(cid, stype, sref, stored, papers_by_id)
                else:
                    ok, info = False, "unknown stype"
                valid = ok and verify_file_ok(stored, stype)
                status_str = "OK (%s bytes)" % info if valid else "FAIL (%s)" % info
                print("[%3d/100] %s %-12s %s" % (idx, cid, stype, status_str))
                sys.stdout.flush()
                if not valid:
                    if os.path.isfile(stored):
                        os.remove(stored)
                    failed.append((cid, str(info)))
                    continue
            mat_files = [(fname, stored)]

        # Build case folder
        case_in = os.path.join(CASES_DIR, cid, "input")
        mat_dir = os.path.join(case_in, "materials")
        os.makedirs(mat_dir, exist_ok=True)
        for existing in os.listdir(mat_dir):
            ep = os.path.join(mat_dir, existing)
            if os.path.isfile(ep):
                os.remove(ep)
        for mname, msrc in mat_files:
            dst_m = os.path.join(mat_dir, mname)
            # Hardlink when possible to save disk space; fall back to copy
            try:
                os.link(msrc, dst_m)
            except OSError:
                shutil.copyfile(msrc, dst_m)

        contract, task_md, extra, shape_name = contract_for(idx, kind, lang_out, field, trap)
        case_obj = OrderedDict([("case_id", "testset-" + cid)])
        case_obj.update(extra)
        if len(mat_files) == 1:
            case_obj["paper_path"] = "materials/" + mat_files[0][0]
        else:
            case_obj["paper_paths"] = ["materials/" + m[0] for m in mat_files]
        case_obj["language"] = lang_out
        if contract is not None:
            case_obj["output_contract"] = contract
        with io.open(os.path.join(case_in, "case.json"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(case_obj, ensure_ascii=False, indent=2) + "\n")
        with io.open(os.path.join(case_in, "task.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(task_md)

        # Page count / metadata
        pages = None
        if len(mat_files) == 1 and mat_files[0][1].endswith(".pdf") and stype not in ("derived_enc", "derived_trunc", "derived_empty"):
            import fitz
            try:
                d = fitz.open(mat_files[0][1])
                pages = len(d)
                d.close()
            except Exception:
                pages = None
        canonical = sref.split("|")[-1] if "|" in sref else sref
        rec = OrderedDict([
            ("id", cid), ("stratum", stratum), ("kind", kind), ("field", field),
            ("paper_language", lang_p), ("output_language", lang_out), ("journal", journal),
            ("source_type", stype), ("source_ref", canonical),
            ("materials", ["materials/" + m[0] for m in mat_files]),
            ("stored_file", ("papers/" + cid + ext) if stype != "derived_multi" else None),
            ("bytes", sum(os.path.getsize(m[1]) for m in mat_files)),
            ("sha256", sha256_file(mat_files[0][1]) if len(mat_files) == 1 else [sha256_file(m[1]) for m in mat_files]),
            ("pages", pages), ("contract_shape", shape_name), ("trap", trap), ("why", why),
        ])
        records.append(rec)

    if not only:
        manifest = OrderedDict([
            ("note", "100 curated distinct cases for training and testing AnchorNote (R13, T25). Papers are fetched by bench/fetch_testset.py and not stored in git."),
            ("generated", time.strftime("%Y-%m-%d")),
            ("count", len(records)),
            ("cases", records),
        ])
        with io.open(MANIFEST, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print("DONE: %d built, %d failed" % (len(records), len(failed)))
    for cid, err in failed:
        print("  FAIL %s: %s" % (cid, err))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
