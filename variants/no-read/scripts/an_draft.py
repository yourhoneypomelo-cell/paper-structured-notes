# -*- coding: utf-8 -*-
"""AnchorNote draft: the file the model writes, its template, anchor tags and directives.

The draft has three parts:
  contract  the fields of the output contract, each a value, a directive such as "@evidence",
            or text that carries anchor tags such as [@B037.2]
  notes     the note pack: card, sections (in the paper's own order), knowledge_points
  missing   declarations for what the paper does not answer
Standard library only.
"""
from __future__ import annotations

import glob
import os
import re
from collections import OrderedDict

from an_common import is_blank, read_json
from an_index import note_sections, section_map

TEMPLATE_NAME = "draft.template.json"
DRAFT_NAME = "draft.json"
AUTO_NAME = "draft.auto.json"       # the program's own draft with the units accepted in guided mode

_REF = r"@?\s*B\d{1,5}(?:\.\d{1,3}(?:\s*[-–~]\s*\d{1,3})?)?"
TAG_GROUP = re.compile(r"[\[【]\s*(" + _REF + r"(?:\s*[,;，；、]\s*" + _REF + r")*)\s*[\]】]", re.I)
TAG_REF = re.compile(r"@?\s*B(\d{1,5})(?:\.(\d{1,3})(?:\s*[-–~]\s*(\d{1,3}))?)?", re.I)

CARD_FIELDS = OrderedDict([
    ("research_question", u"研究问题：论文要回答什么"),
    ("data_materials", u"数据/材料/样本：用了什么、规模多大"),
    ("methods", u"方法：怎么做的"),
    ("key_conditions", u"方法条件：关键参数、设置、适用范围"),
    ("main_findings", u"主要发现：每条一句，带数值和锚点"),
    ("conclusions", u"结论：作者最终主张"),
    ("limitations", u"局限：标明【作者自述】或【读者推断】"),
    ("preconditions", u"结论成立的前提条件"),
])
CARD_LIST_FIELDS = set(["main_findings", "limitations", "preconditions"])

MISSING_KINDS = OrderedDict([
    ("not_reported", u"原文未报告"),
    ("cannot_determine", u"无法判断"),
    ("conflict", u"材料冲突"),
    ("material_missing", u"材料缺失"),
])
_KIND_ALIASES = {
    "not reported": "not_reported", "notreported": "not_reported", "unreported": "not_reported",
    "not_mentioned": "not_reported", "not mentioned": "not_reported", "n/a": "not_reported",
    u"未报告": "not_reported", u"原文未报告": "not_reported", u"未提及": "not_reported", u"未说明": "not_reported",
    "cannot determine": "cannot_determine", "undetermined": "cannot_determine", "unknown": "cannot_determine",
    "uncertain": "cannot_determine", u"无法判断": "cannot_determine", u"不确定": "cannot_determine",
    u"无法确定": "cannot_determine",
    "conflicting": "conflict", "contradiction": "conflict", u"冲突": "conflict", u"材料冲突": "conflict",
    u"矛盾": "conflict",
    "missing": "material_missing", "material missing": "material_missing", u"材料缺失": "material_missing",
    u"缺失": "material_missing",
}

ENVELOPE_DIRECTIVES = {
    "status": "@status", "run_status": "@status", "state": "@status.state",
    "sources": "@sources", "source": "@sources",
    "uncertainty": "@uncertainty", "uncertainties": "@uncertainty",
    "change_records": "@change_records", "change_record": "@change_records", "change_log": "@change_records",
    "changelog": "@change_records", "changes": "@change_records",
    "evidence": "@evidence", "anchors": "@evidence", "evidence_links": "@evidence", "evidence_index": "@evidence",
    "source_anchors": "@evidence", "evidence_table": "@evidence",
    "verification": "@verification", "self_check": "@verification", "checks": "@verification",
    "artifacts": "@artifacts",
}
DIRECTIVES = ["@notes", "@notes.card", "@notes.sections", "@notes.knowledge_points", "@evidence", "@status",
              "@status.state", "@status.label", "@sources", "@uncertainty", "@change_records", "@verification",
              "@outline", "@artifacts", "@paper.title", "@paper.language"]
# What each directive puts into the result, printed by prepare so the choice is not a guess.
DIRECTIVE_HELP = OrderedDict([
    ("@evidence", u"证据表：每条锚点一行，含定位（页码、章节、段落、句号）和逐字引文"),
    ("@sources", u"输入材料清单：文件名、哈希、页数、提取器、解析状态"),
    ("@status", u"状态：合同要对象时给对象，否则给状态词，完整对象另存 status_detail"),
    ("@status.state", u"状态词：success、partial、cannot_determine、refused、failed"),
    ("@uncertainty", u"不确定性清单：missing 声明、解析局限、未通过的校验"),
    ("@change_records", u"变更记录：程序对材料和草稿做过的每一步处理"),
    ("@verification", u"校验结果摘要"),
    ("@notes.sections", u"按论文章节的笔记（可加字段映射改键名）"),
    ("@notes.card", u"论文卡片八个字段（可加字段映射改键名）"),
    ("@notes.knowledge_points", u"知识点清单（可加字段映射改键名）"),
    ("@outline", u"论文目录"),
])
_LOCATOR_HINT = re.compile(u"位置|出处|定位|页码|章节|段落|图表|引文|依据|证据|锚点|locat|page|section|paragraph|quot|"
                           u"anchor|evidence|citation|where", re.I)
_FILE_HINT = re.compile(u"文件|材料清单|输入材料|哈希|file|material|input|hash|sha", re.I)
_EVIDENCE_NAMES = set(name for name, directive in ENVELOPE_DIRECTIVES.items() if directive == "@evidence")


def envelope_directive(spec, names=()):
    """The directive that fits a contract field the program can fill itself, or None.

    The name decides, except for `sources`: a contract that asks under that name for the place of
    each note in the paper wants the evidence table, not the list of input files. That is taken
    from the field's description, and from whether the contract has a field for evidence at all.
    """
    name = str(spec.get("name") or "").lower()
    directive = ENVELOPE_DIRECTIVES.get(name)
    if directive == "@sources":
        description = str(spec.get("description") or "")
        has_evidence_field = any(str(n).lower() in _EVIDENCE_NAMES for n in names)
        if _FILE_HINT.search(description) and not _LOCATOR_HINT.search(description):
            return "@sources"
        if _LOCATOR_HINT.search(description) or not has_evidence_field:
            return "@evidence"
    return directive


def is_directive(value):
    return isinstance(value, str) and value.strip().startswith("@") and (
        value.strip() in DIRECTIVES or value.strip().startswith("@notes."))


# Keys a directive with a field map may read from, per directive.
MAPPABLE = {
    "@notes.sections": ["sec", "title", "pages", "blocks", "role", "summary", "points", "link"],
    "@notes.card": ["research_question", "data_materials", "methods", "key_conditions", "main_findings",
                    "conclusions", "limitations", "preconditions"],
    "@notes.knowledge_points": ["term", "aliases", "type", "statement", "locator"],
    "@evidence": ["ref", "locator", "document", "page", "page_end", "source_line", "section", "paragraph", "block",
                  "sentences", "type", "label", "quote", "verbatim", "numbers_check", "used_in"],
    "@outline": ["sec", "title", "level", "kind", "pages", "blocks"],
}


# The keys of the note pack that hold what the model wrote (the program adds sec, title, pages, blocks, locator).
CONTENT_KEYS = {
    "@notes.sections": ["role", "summary", "points", "link"],
    "@notes.card": list(CARD_FIELDS.keys()),
    "@notes.knowledge_points": ["term", "aliases", "type", "statement"],
}


# Chinese names for content keys that are written beside a field map with Chinese key names.
EXTRA_LABELS = {
    "role": u"作用", "summary": u"摘要", "points": u"要点", "link": u"承接",
    "research_question": u"研究问题", "data_materials": u"数据与材料", "methods": u"方法",
    "key_conditions": u"方法条件", "main_findings": u"主要发现", "conclusions": u"结论",
    "limitations": u"局限", "preconditions": u"结论成立的前提",
    "term": u"术语", "aliases": u"别名", "type": u"类型", "statement": u"陈述",
}


def left_out_by_map(name, data, mapping):
    """Content keys of a note-pack part that hold something and that a field map does not name.

    map_fields writes them after the mapped keys, so nothing the model wrote is dropped.
    """
    keys = CONTENT_KEYS.get(name)
    if not keys or not isinstance(mapping, dict):
        return []
    used = set(v for v in mapping.values() if isinstance(v, str))
    items = data if isinstance(data, list) else [data]
    return [key for key in keys if key not in used
            and any(isinstance(item, dict) and not is_blank(item.get(key)) for item in items)]


def directive_of(value):
    """(name, field map or None) when a draft value is a directive, else None.

    Two forms: the plain string "@notes.sections", and an object with one key that renames fields:
    {"@notes.sections": {"section_title": "title", "purpose": "role", "key_points": "points"}}.
    The left side is the key to write, the right side the key of the note pack to read.
    """
    if is_directive(value):
        return value.strip(), None
    if isinstance(value, dict) and len(value) == 1:
        key = list(value.keys())[0]
        if is_directive(key) and isinstance(value[key], dict):
            return key.strip(), value[key]
    return None


def map_fields(value, mapping, keep=None):
    """Rename and select the keys of a directive's data as the field map says.

    `keep` names the keys that hold what the model wrote (CONTENT_KEYS). One of them that the map
    does not name and that is not empty is written after the mapped keys: a map that follows the
    key names of a contract must not drop the rest of a note. It gets its Chinese name when the
    map writes Chinese names, otherwise its own.
    """
    used = set(v for v in mapping.values() if isinstance(v, str))
    chinese = sum(1 for k in mapping if not str(k).isascii()) * 2 > len(mapping)

    def one(item):
        if not isinstance(item, dict):
            return item
        out = OrderedDict()
        for out_key, source in mapping.items():
            out[out_key] = item.get(source) if isinstance(source, str) else None
        for key in keep or ():
            if key not in used and not is_blank(item.get(key)):
                name = EXTRA_LABELS.get(key, key) if chinese else key
                if name not in out:
                    out[name] = item[key]
        return out

    if isinstance(value, list):
        return [one(item) for item in value]
    return one(value)


def normalize_kind(kind):
    key = str(kind or "").strip().lower().replace("-", "_")
    if key in MISSING_KINDS:
        return key
    return _KIND_ALIASES.get(key) or _KIND_ALIASES.get(key.replace("_", " "))


# ----------------------------------------------------------------------------- template

def _empty_for(spec):
    ftype = spec.get("type")
    if ftype == "array":
        return []
    if ftype == "object":
        return {}
    return ""


_PACK_NAME = [
    ("@notes.sections", re.compile(u"(?:section|chapter|outline)[a-z_]*(?:note|summar|point|digest)"
                                    u"|^(?:sections|chapters)$|章节(?:笔记|摘要|要点)", re.I)),
    ("@notes.card", re.compile(u"card|卡片", re.I)),
    ("@notes.knowledge_points", re.compile(u"knowledge|glossary|terminolog|(?:^|_)terms?$|(?:^|_)concepts?$"
                                            u"|知识点|术语", re.I)),
]
_PACK_DESC = [
    ("@notes.sections", re.compile(u"章节.{0,12}(?:笔记|摘要|要点|小结)|(?:notes|summar\\w+) (?:per|for each|by) section", re.I)),
    ("@notes.card", re.compile(u"卡片|paper card", re.I)),
    ("@notes.knowledge_points", re.compile(u"^术语|知识点|^terms\\b|glossary", re.I)),
]
_PACK_TYPE = {"@notes.sections": "array", "@notes.card": "object", "@notes.knowledge_points": "array"}
# Words a contract uses for the keys of the note pack; the first entry that matches wins, so the more
# specific words stand first ('方法条件' is a condition, '结论成立的前提' a precondition).
_PACK_WORDS = {
    "@notes.sections": [
        ("points", u"key_?points|points|notes|bullets|takeaways|要点|笔记|关键点"),
        ("title", u"section_title|title|section|heading|chapter|标题|章节"),
        ("role", u"purpose|role|function|作用|目的|功能"),
        ("summary", u"summary|gist|overview|abstract|摘要|概括|小结|概述"),
        ("link", u"link|relation|connection|transition|承接|关联|衔接"),
        ("pages", u"pages?|页码")],
    "@notes.card": [
        ("preconditions", u"preconditions?|assumptions?|premises?|前提"),
        ("research_question", u"research_question|question|problem|研究问题|问题"),
        ("data_materials", u"data_materials|datasets?|data|materials?|samples?|数据|材料|样本"),
        ("key_conditions", u"key_conditions|conditions|settings|parameters|条件|参数"),
        ("methods", u"methods?|approach|方法"),
        ("main_findings", u"main_findings|findings|results|发现|结果"),
        ("conclusions", u"conclusions?|结论"),
        ("limitations", u"limitations?|limits|局限|不足")],
    "@notes.knowledge_points": [
        ("locator", u"sources?|locator|location|evidence|anchor|出处|来源|定位|位置"),
        ("aliases", u"aliases|alias|synonyms?|abbreviations?|别名|同义|缩写"),
        ("term", u"term|name|concept|keyword|术语|名称|概念"),
        ("type", u"type|kind|category|类型|类别"),
        ("statement", u"statement|definition|description|meaning|explanation|定义|陈述|说明|解释")],
}
# a word after which a description lists inner keys: '每节含 title、gist 和 points', 'each with title, summary'
_LIST_LEAD = re.compile(u"(?:包含|包括|含有|含(?![义量])|字段|键名|\\b(?:keys?|with|containing|contains|includes?|including)\\b)"
                        u"[:：\\s]*", re.I)
_LIST_SEP = re.compile(u"[、,，]|\\s+(?:和|及|与|and|or)\\s+")
_KEY_TOKEN = re.compile(u"^(?:[A-Za-z][A-Za-z0-9_]{1,30}|[\u4e00-\u9fff]{2,10})$")
_NOT_A_KEY = re.compile(u"^(?:去重|不重复|合并|排序|等|其他|其它)$")      # instructions inside a list of keys
_WITH_SOURCE = re.compile(u"^[带附有]{1,2}(?:原文)?(出处|来源|定位|锚点|页码)$")
_PAREN = re.compile(u"[（(][^）)]*[）)]")


def _pack_key(pack, word):
    for key, pattern in _PACK_WORDS[pack]:
        if re.search(u"(?i)(?:%s)" % pattern, word):
            return key
    return None


def _leading_names(tail):
    """The bare names a text starts with, as [(name, soft)]; stops at the first piece that is not one.

    A piece in brackets is dropped ('key_points（每条带出处）'), an instruction such as 去重 is passed
    over, and '带出处' counts as the soft name 出处: it is used where the pack has such a key.
    """
    names = []
    for piece in _LIST_SEP.split(tail):
        piece = _PAREN.sub("", piece).strip(u" 。.；;：:")
        soft = False
        source = _WITH_SOURCE.match(piece)
        if source:
            piece, soft = source.group(1), True
        elif _NOT_A_KEY.match(piece):
            continue
        if not _KEY_TOKEN.match(piece):
            latin = re.match(u"^([A-Za-z][A-Za-z0-9_]{1,30})(?=[\\s\u4e00-\u9fff])", piece)
            if latin and names and latin.group(1) not in [n for n, _ in names]:
                names.append((latin.group(1), False))   # 'points 每条带原文出处' after other names
            break
        if piece in [n for n, _ in names]:
            break
        names.append((piece, soft))
    return names


def named_keys(description):
    """The inner keys a field description names, as ([(name, soft)], explicit).

    'each item holds title, gist and points' gives three names after the word that introduces them
    (explicit). A description that is nothing but a list, '研究问题、数据来源、方法、局限', gives its
    items (not explicit). ([], False) when the description does not read as a list of names.
    """
    text = (description or "").strip()
    whole = _leading_names(text)
    if len(whole) >= 3:
        return whole, False
    for lead in _LIST_LEAD.finditer(text):
        names = _leading_names(text[lead.end():])
        if len(names) >= 2:
            return names, True
    return [], False


def pack_directive(spec):
    """A directive for a contract field that asks for a part of the note pack: (value, unmatched names).

    The field name or its description shows which part is meant. When the description names the
    inner keys and each has a counterpart of its own in the pack, the value is a field map that
    writes those names. Otherwise it is the plain directive, and the names without a counterpart
    are returned so that prepare can say so. (None, []) when the field is not one of these.
    """
    name = str(spec.get("name") or "")
    description = str(spec.get("description") or "")
    pack = None
    for candidate, pattern in _PACK_NAME:
        if pattern.search(name):
            pack = candidate
            break
    if pack is None:
        for candidate, pattern in _PACK_DESC:
            if pattern.search(description):
                pack = candidate
                break
    if pack is None or spec.get("type") not in (None, "", _PACK_TYPE[pack]):
        return None, []
    names, explicit = named_keys(description)
    mapping = OrderedDict()
    unmatched = []
    doubled = False
    for token, soft in names:
        parts = [token]
        # '定义及出处' names two keys when its halves are two different things; '缩写与同义写法' names one
        halves = re.split(u"[和及与]", token) if not token.isascii() else [token]
        if len(halves) == 2:
            halves[1] = halves[1].lstrip(u"其")
            if all(len(h) >= 2 for h in halves):
                first, second = _pack_key(pack, halves[0]), _pack_key(pack, halves[1])
                if first and second and first != second:
                    parts = halves
        for part in parts:
            key = _pack_key(pack, part)
            if key is None:
                if not soft:
                    unmatched.append(part)
            elif key in mapping.values():
                doubled = True      # two names for one key ('缩写' and '同义表述'): the pack's own keys serve
            else:
                mapping[part] = key
    if not explicit and len(mapping) * 2 < len(names):
        return pack, []             # a description in prose that only looked like a list
    if mapping and not unmatched and not doubled:
        return OrderedDict([(pack, mapping)]), []
    return pack, unmatched


def build_template(case, index):
    """The draft skeleton: contract fields in order, and note sections taken from the paper's own headings."""
    contract = OrderedDict()
    names = [spec["name"] for spec in case["contract"]["fields"]]
    for spec in case["contract"]["fields"]:
        name = spec["name"]
        directive = envelope_directive(spec, names)
        if not directive:
            directive = pack_directive(spec)[0]
        contract[name] = directive if directive else _empty_for(spec)
    multi = len(index["documents"]) > 1
    sections = []
    for section in note_sections(index, appendix=True):
        entry = OrderedDict([("sec", section["id"])])
        if multi:
            entry["doc"] = section["doc"]
        entry["title"] = section["title"]
        entry["role"] = ""
        entry["summary"] = ""
        entry["points"] = []
        entry["link"] = ""
        sections.append(entry)
    card = OrderedDict()
    for name in CARD_FIELDS:
        card[name] = [] if name in CARD_LIST_FIELDS else ""
    notes = OrderedDict([
        ("card", card),
        ("sections", sections),
        ("knowledge_points", [OrderedDict([("term", ""), ("aliases", []), ("type", ""), ("statement", "")])]),
    ])
    return OrderedDict([("contract", contract), ("notes", notes), ("missing", [])])


# ----------------------------------------------------------------------------- loading

def _merge(base, extra):
    if isinstance(base, dict) and isinstance(extra, dict):
        for key, value in extra.items():
            if key in base:
                base[key] = _merge(base[key], value)
            else:
                base[key] = value
        return base
    if isinstance(base, list) and isinstance(extra, list):
        if base and extra and all(isinstance(v, dict) and "sec" in v for v in base + extra):
            by_sec = OrderedDict((v["sec"], v) for v in base)
            for item in extra:
                if item["sec"] in by_sec:
                    by_sec[item["sec"]] = _merge(by_sec[item["sec"]], item)
                else:
                    by_sec[item["sec"]] = item
            return list(by_sec.values())
        return base + extra
    if is_blank(extra):
        return base
    return extra


def load_draft(an_dir, contract_names=None):
    """Read and merge draft.json and its parts (draft.*.json). Returns (draft or None, files, problems).

    `contract_names` are the field names of the output contract; a field written at the top level of the
    draft instead of inside "contract" is moved there.
    """
    files = sorted(glob.glob(os.path.join(an_dir, "draft*.json")))
    files = [f for f in files if os.path.basename(f) not in (TEMPLATE_NAME, AUTO_NAME)]
    problems = []
    merged = None
    used = []
    auto, _, auto_error = read_json(os.path.join(an_dir, AUTO_NAME)) if os.path.isfile(os.path.join(an_dir, AUTO_NAME)) \
        else (None, None, None)
    if auto_error or not isinstance(auto, dict):
        auto = None
    for path in files:
        obj, repairs, err = read_json(path)
        name = os.path.basename(path)
        if err:
            problems.append({"file": name, "error": err})
            continue
        if not isinstance(obj, dict):
            problems.append({"file": name, "error": "the top level must be an object with contract, notes, missing"})
            continue
        if repairs:
            problems.append({"file": name, "repaired": repairs})
        used.append(name)
        merged = obj if merged is None else _merge(merged, obj)
    if merged is not None:
        merged = normalize_draft(merged, contract_names)
    if auto is not None:
        # A draft written by hand stands alone, as it always did, unless units were also written through
        # `step`: then both count, and what is written by hand goes over the program's choice.
        stepped = bool((auto.get("_guided") or {}).get("by_model")) if isinstance(auto.get("_guided"), dict) else False
        broken = any(problem.get("error") for problem in problems)
        if (merged is None and not broken) or (merged is not None and stepped):
            # (a hand-written draft that cannot be read is an error to repair, not a reason to fall back)
            auto = normalize_draft(auto, contract_names)
            merged = auto if merged is None else over_program_choice(auto, merged, used)
            used = [AUTO_NAME] + used
    return merged, used, problems


def over_program_choice(auto, hand, files=()):
    """The program's own draft with everything a hand-written draft holds put in its place.

    A section, a card field, the knowledge points or a contract field written by hand replaces the
    program's choice; it is not added to it. What the hand-written draft leaves out keeps the
    program's choice, and `_guided` says which units those are.
    """
    out = auto
    for name, value in (hand.get("contract") or {}).items():
        if not is_blank(value):
            out["contract"][name] = value
    notes = hand.get("notes") or {}
    card = out["notes"].setdefault("card", OrderedDict())
    card_written = 0
    for name, value in (notes.get("card") or {}).items():
        if not is_blank(value):
            card[name] = value
            card_written += 1
    by_sec = OrderedDict((item.get("sec"), item) for item in out["notes"].get("sections") or [])
    written = set()
    for item in notes.get("sections") or []:
        sec = item.get("sec")
        if item.get("points"):
            by_sec[sec] = item
            written.add(sec)
        elif sec in by_sec:
            by_sec[sec] = _merge(by_sec[sec], item)
        else:
            by_sec[sec] = item
    sections = list(by_sec.values())
    if all(re.match(r"^S\d+$", str(item.get("sec") or "")) for item in sections):
        sections.sort(key=lambda item: (item.get("doc") or 0, int(item["sec"][1:])))
    out["notes"]["sections"] = sections
    if notes.get("knowledge_points"):
        out["notes"]["knowledge_points"] = notes["knowledge_points"]

    def settled(entry):
        field = str(entry.get("field") or "")
        if field.startswith("card."):
            return not is_blank(card.get(field[5:]))
        return field in out["contract"] and not is_blank(out["contract"][field])

    out["missing"] = [m for m in out.get("missing") or [] if not settled(m)] + list(hand.get("missing") or [])
    for key in ("refuse", "_how_to"):
        if hand.get(key):
            out[key] = hand[key]
    guided = out.get("_guided")
    if isinstance(guided, dict):
        by_model = set(guided.get("by_model") or [])
        for unit in guided.get("plan") or []:
            if unit["kind"] == "section" and all(sec in written for sec in unit["secs"]):
                by_model.add(unit["id"])
            elif unit["kind"] == "card" and card_written >= 4:
                by_model.add(unit["id"])
            elif unit["kind"] == "terms" and notes.get("knowledge_points"):
                by_model.add(unit["id"])
            elif unit["kind"] == "fields" and any(not is_blank((hand.get("contract") or {}).get(name))
                                                   for name in unit.get("names") or []):
                by_model.add(unit["id"])
        guided["by_model"] = [u for u in guided.get("units") or [] if u in by_model]
        guided["by_program"] = [u for u in guided.get("units") or [] if u not in by_model]
        guided["hand_files"] = list(files)
    return out


def normalize_draft(draft, contract_names=None):
    """Bring a draft into the expected shape without changing its content."""
    known = ("contract", "notes", "missing", "refuse", "_how_to", "_guided", "_program_overview")
    names = set(str(n).lower() for n in (contract_names or []))
    extras = [k for k in list(draft.keys()) if k not in known]
    contract = draft.get("contract")
    if not isinstance(contract, dict):
        contract = OrderedDict()
    have = set(str(k).lower() for k in contract.keys())
    for key in extras:
        low = str(key).lower()
        if low in names:
            # a contract field written at the top level instead of inside "contract" still counts
            value = draft.pop(key)
            if low not in have:
                contract[key] = value
                have.add(low)
        elif key in ("card", "sections", "knowledge_points"):
            continue  # parts of the note pack written at the top level; moved into notes below
        else:
            contract.setdefault(key, draft.pop(key))
    draft["contract"] = contract
    notes = draft.get("notes")
    if not isinstance(notes, dict):
        notes = OrderedDict()
    for key in ("card", "sections", "knowledge_points"):
        if key in draft and key not in notes:
            notes[key] = draft.pop(key)
    sections = notes.get("sections")
    if isinstance(sections, dict):
        converted = []
        for sec, value in sections.items():
            item = OrderedDict([("sec", sec)])
            if isinstance(value, dict):
                item.update(value)
            else:
                item["summary"] = value
            converted.append(item)
        sections = converted
    if not isinstance(sections, list):
        sections = []
    clean = []
    for item in sections:
        if isinstance(item, dict):
            if isinstance(item.get("points"), str):
                item["points"] = [item["points"]]
            clean.append(item)
    notes["sections"] = clean
    points = notes.get("knowledge_points")
    if isinstance(points, dict):
        points = [OrderedDict([("term", k), ("statement", v if isinstance(v, str) else "")]) for k, v in points.items()]
    if not isinstance(points, list):
        points = []
    normalized = []
    for item in points:
        if isinstance(item, str):
            term, _, statement = item.partition(u"：" if u"：" in item else ":")
            item = OrderedDict([("term", term.strip()), ("statement", statement.strip())])
        if isinstance(item, dict):
            if isinstance(item.get("aliases"), str):
                item["aliases"] = [a.strip() for a in re.split(u"[,;，；、/]", item["aliases"]) if a.strip()]
            if is_blank(item.get("term")) and is_blank(item.get("statement")):
                continue
            normalized.append(item)
    notes["knowledge_points"] = normalized
    card = notes.get("card")
    if not isinstance(card, dict):
        card = OrderedDict()
    notes["card"] = card
    draft["notes"] = notes
    missing = draft.get("missing")
    if isinstance(missing, dict):
        converted = []
        for field, value in missing.items():
            if isinstance(value, dict):
                item = dict(value)
                item["field"] = field
            else:
                kind, _, note = str(value).partition(":")
                item = {"field": field, "kind": kind.strip(), "note": note.strip()}
            converted.append(item)
        missing = converted
    if not isinstance(missing, list):
        missing = []
    out = []
    for item in missing:
        if not isinstance(item, dict) or is_blank(item.get("field")):
            continue
        searched = item.get("searched")
        if isinstance(searched, str):
            searched = [s.strip() for s in re.split(u"[,;，；、|]", searched) if s.strip()]
        item["searched"] = searched if isinstance(searched, list) else []
        out.append(item)
    draft["missing"] = out
    return draft


# ----------------------------------------------------------------------------- tags and walking

def parse_tag_group(text):
    """References inside one tag group: [(block number, first sentence or None, last sentence or None)]."""
    refs = []
    for match in TAG_REF.finditer(text):
        first = int(match.group(2)) if match.group(2) else None
        last = int(match.group(3)) if match.group(3) else first
        refs.append((int(match.group(1)), first, last))
    return refs


def strip_tags(text):
    return TAG_GROUP.sub("", text)


def walk_strings(obj, path=""):
    """Yield (path, string, setter) for every string inside a draft value."""
    if isinstance(obj, dict):
        for key in list(obj.keys()):
            value = obj[key]
            here = (path + "." if path else "") + str(key)
            if isinstance(value, str):
                yield here, value, (obj, key)
            else:
                for item in walk_strings(value, here):
                    yield item
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            here = "%s[%d]" % (path, i)
            if isinstance(value, str):
                yield here, value, (obj, i)
            else:
                for item in walk_strings(value, here):
                    yield item


def resolve_section_ref(ref, index):
    """Section id for what the model wrote in `sec`: an id, the paper's own number, or the title."""
    by_id = section_map(index)
    text = str(ref or "").strip()
    if text in by_id:
        return text
    upper = text.upper().lstrip(u"§")
    if upper in by_id:
        return upper
    stripped = text.lstrip(u"§ ").rstrip(".")
    for section in index["sections"]:
        if section.get("num") and section["num"] == stripped:
            return section["id"]
    low = stripped.lower()
    for section in index["sections"]:
        if section["title"].strip().lower() == low:
            return section["id"]
    for section in index["sections"]:
        if low and len(low) >= 6 and low in section["title"].lower():
            return section["id"]
    return None
