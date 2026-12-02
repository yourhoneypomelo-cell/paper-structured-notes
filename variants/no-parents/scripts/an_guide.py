# -*- coding: utf-8 -*-
"""AnchorNote guided mode: the program's own draft, the plan of units and the small text file of a unit.

A weak model fails where a strong one does not: on one large JSON file, on rules it read long ago, on a
repair loop over a whole draft. Guided mode takes these away. The program first writes a complete draft of
its own choice (sentences of the paper with their anchors), then leads the model through one unit at a
time: the source of the unit, the program's choice for it, a template of a few lines, one small text file
to write. What the model does not write, or writes wrongly twice, stays the program's choice.
"""
from __future__ import annotations

import re
from collections import OrderedDict

from an_common import cjk_ratio, is_blank
from an_draft import CARD_FIELDS, CARD_LIST_FIELDS, TAG_GROUP, build_template, is_directive, strip_tags
from an_index import note_sections, render_block, section_map

TEXT_TYPES = ("para", "abstract", "list")
# Every unit is one model request, and the time of a run goes into requests (thinking included), so the
# plan is short: at most six section units, then contract fields, card and terms.
MAX_SECTION_UNITS = 6
UNIT_CHARS = 5600           # source text one unit shows; with rules and template a step stays under 8,000
STEP_CHARS = 7600           # the whole output of one step (the harness prunes tool results above 8,192)
MAX_POINTS = 10             # points of one section, items of one card list (results sections hold tables: mace)
MAX_TERMS = 15
KP_TYPES = ("concept", "method", "variable", "dataset", "metric", "finding", "condition")
END_MARK = "AN_END"        # the line that ends a unit handed in as a here-document
FIX_MARK = u"   ← 这一行要改"      # put behind a faulty line when a unit is sent back
CHECK_MARK = u"   ← 核对这一行"    # put behind a line the model is asked to look at once more
_FIX_MARK = re.compile(u"\\s*(?:←|<-)\\s*(?:这一行要改|核对这一行|fix this line|check this line)\\s*$")
# Words the program looks for before it proposes "not reported" for a card field (paper's language, English).
# Card fields a paper may truly lack; the other four (question, methods, findings, conclusions) are what a
# paper is made of, so the program never proposes "not reported" for them.
CARD_MAY_BE_ABSENT = ("data_materials", "key_conditions", "limitations", "preconditions")
CARD_SEARCH = {
    "research_question": (u"本文", u"旨在", u"目的", "aim"),
    "data_materials": (u"数据", u"样本", u"材料", "data"),
    "methods": (u"方法", u"采用", u"模型", "method"),
    "key_conditions": (u"条件", u"参数", u"设置", "condition"),
    "main_findings": (u"结果表明", u"发现", u"表明", "result"),
    "conclusions": (u"结论", u"综上", u"总之", "conclusion"),
    "limitations": (u"局限", u"不足", u"有待", u"尚未", u"受限于", "limitation"),
    "preconditions": (u"假设", u"前提", u"适用", "assum"),
}

_NUMBER = re.compile(u"\\d+(?:\\.\\d+)?\\s*(?:%|％|‰|°C|℃|K\\b|nm|μm|mm|cm|kg|mg|MPa|kPa|Pa\\b|mV|mA|kW|min\\b|mol|mL|Hz|eV|倍|次|个|种|组|篇|例|万|亿)")
_RESULT = re.compile(u"结果表明|结果显示|研究表明|实验表明|表明|发现|证明|提高|降低|增加|减少|优于|达到|显著|因此|可见|"
                     u"we (?:find|found|show|showed|demonstrate|observe|report)|results? (?:show|indicate|suggest|demonstrate)|"
                     u"outperform|achiev|improv|significant|reduc|increas", re.I)
_PURPOSE = re.compile(u"本文|本研究|本工作|提出|针对|为了|旨在|目的|构建了|建立了|设计了|"
                      u"this (?:paper|work|study|article)|we propose|we present|we introduce|\\baims?\\b|in order to", re.I)
_METHOD = re.compile(u"采用|利用|基于|通过|方法|模型|算法|实验|测试|制备|合成|表征|仿真|模拟|"
                     u"using|method|approach|model|algorithm|experiment|simulat|prepared|synthesi[sz]ed|fabricat|measured|"
                     u"performed|carried out|conducted|trained|evaluated|\\b(?:is|was|were|are) used|we use|employ|"
                     u"applied|implement|characteri[sz]ed|calculated|computed", re.I)
_DATA = re.compile(u"数据|样本|样品|材料|原料|试样|实验对象|来源于|采集|dataset|data set|samples?\\b|corpus|materials?\\b|"
                   u"specimens?\\b|participants?\\b|subjects\\b|collected from|obtained from|benchmark", re.I)
_CONDITION = re.compile(u"条件下|温度|压力|浓度|比例|配比|转速|时间为|参数|设置为|设定为|阈值|剔除|删除|筛选|纳入|排除|"
                        u"标准化|控制(?:了|变量|研究)|取值|不少于|不低于|至少|"
                        u"\\bunder\\b|temperature|pressure|ratio|parameter|setting|threshold|exclud|filtered|controll?(?:ed|ing) for|"
                        u"\\bat \\d|°C|MPa|wt%|\\brpm\\b|loading|batch size|learning rate|epochs?\\b|for \\d+ ?(?:h|min|s)\\b", re.I)
_LIMIT = re.compile(u"局限|不足|有待|尚未|未来|仍需|进一步研究|缺点|受限于|尚不能|尚无法|难以推广|需要指出的是|"
                    u"however|limitation|future work|remains? to|not yet|drawback|beyond the scope|caveat|"
                    u"(?:should|must) be interpreted with caution|cannot be generali[sz]ed|restricted to", re.I)
# the cues that name a limit outright; 'however' or '未来' alone more often open a result or an outlook
_LIMIT_STRONG = re.compile(u"局限|不足|尚未|仍需|受限于|尚不能|尚无法|难以推广|缺点|"
                           u"limitation|drawback|not yet|beyond the scope|caveat|with caution|cannot be generali[sz]ed", re.I)
_PRECOND = re.compile(u"假设|假定|前提|仅适用于|只适用于|条件下|适用范围|"
                      u"assum|provided that|only (?:when|if|for)|restricted to|valid (?:for|when)", re.I)
_CONCLUDE = re.compile(u"综上|总之|结论|总结|in conclusion|we conclude|in summary|to conclude", re.I)
_CONCLUDE_LEAD = re.compile(u"^(?:综上|总之|总而言之|in conclusion|in summary|to conclude|to sum up)", re.I)
_LEAD_IN = re.compile(u"^(?:其中|式中|这里|此处|同时|此外|另外|where\\b|here\\b|[a-z])")
# a sentence about the work of others ('Wu 等基于引文网络，提出 ... [14]') is no statement of this paper's own
_CITES = re.compile(u"\\[\\d+(?:\\s*[,，\\-–~]\\s*\\d+)*\\]|et al\\.|等人?(?:的|认为|提出|发现|基于|指出)")
_OWN = re.compile(u"本文|本研究|本工作|我们|笔者|this (?:paper|work|study|article)|\\bwe\\b|\\bour\\b", re.I)
# a sentence whose subject is the work before this paper ('传统科研评价…存在不足', 'Existing methods fail to …')
_EARLIER = re.compile(u"^(?:然而|但是?|尽管|虽然|目前|当前)?[，,]?\\s*(?:传统|现有|已有|以往|既有|前人|上述方法|上述指标|这些方法|此类方法|"
                      u"recently|existing|previous(?:ly)?|prior|earlier|traditional|conventional|current (?:methods|approaches)|"
                      u"state-of-the-art)", re.I)
# a limit that is said of the work before this paper, wherever it stands in the sentence
_THEIR_LIMIT = re.compile(u"(?:现有|已有|传统|以往|既有|前人)[^，。；]{0,20}(?:局限|不足|缺点|缺陷)|"
                          u"(?:limitations?|drawbacks?|shortcomings?) of (?:the )?(?:existing|previous|prior|current|traditional|many|most|earlier)|"
                          u"(?:existing|previous(?:ly published)?|prior|current|traditional) [a-z\\- ]{0,40}(?:limit|drawback|fail|suffer)", re.I)
_ZH_TERM = re.compile(u"([\u4e00-\u9fff]{2,10})[（(]((?:[A-Za-z][A-Za-z\\- ]{2,50}[,，]\\s*)?[A-Z][A-Za-z0-9\\-]{1,9})[）)]")
_ABSTRACT_LABEL = re.compile(u"^(?:摘\\s*要|内容摘要|提\\s*要|abstract|summary)\\s*[:：.—–-]*\\s*", re.I)
_T_INTRO = re.compile(u"引\\s*言|前\\s*言|绪\\s*论|背景|概述|introduction|background", re.I)
_T_METHOD = re.compile(u"方法|实验|材料|模型|原理|设计|数据|method|experiment|material|setup|approach|model|data", re.I)
_T_RESULT = re.compile(u"结果|讨论|分析|验证|评价|result|discussion|evaluation|analysis", re.I)
_T_CONCL = re.compile(u"结\\s*论|结\\s*语|总\\s*结|展望|conclusion|summary|concluding", re.I)
_KEYWORDS = re.compile(u"^(?:key\\s?words?|index terms|关键词|關鍵詞|关键字)\\s*[:：]?\\s*", re.I)
_OVERVIEW = re.compile(u"概述|概要|摘要|总结|简介|综述全文|summary|overview|abstract|tl;?dr", re.I)
_UNREPORTED = re.compile(u"^[（(【\\[]?\\s*(?:原文)?(?:未报告|未报道|未提及|未说明|没有报告|没有说明|没有提到|未给出|无法判断|"
                         u"not reported|not mentioned|not stated|n/?a\\b|none\\b)", re.I)

ROLES = {
    "zh": {"abstract": u"概述全文", "intro": u"提出问题并交代背景", "method": u"说明方法与条件",
           "result": u"给出结果并加以分析", "conclusion": u"总结结论与展望", "body": u"展开论述"},
    "en": {"abstract": "gives the overview", "intro": "states the problem and its background",
           "method": "describes the method and its conditions", "result": "reports and analyses the results",
           "conclusion": "draws the conclusions", "body": "develops the argument"},
}
CONFLICT_FIELD = "notes.conflicts"
CONFLICT_NAMES = (u"存疑与冲突", u"存疑", u"冲突", u"矛盾", u"前后不一致", "conflicts", "conflict", "conflicts and doubts",
                  "inconsistencies")
UNSTATED_FIELD = "notes.unstated"
UNSTATED_NAMES = (u"未交代", u"未说明", u"原文未交代", "unstated", "not stated")
_NONE_FOUND = re.compile(u"^(?:无|没有|未发现|暂无|未见|none|no conflicts?|nothing found|n/?a)\\W*$", re.I)
CARD_KEYS = OrderedDict([
    ("research_question", (u"研究问题", "research question", "question")),
    ("data_materials", (u"数据与材料", u"数据材料", u"数据", u"材料", u"样本", "data and materials", "data", "materials")),
    ("methods", (u"方法", "methods", "method")),
    ("key_conditions", (u"关键条件", u"方法条件", u"条件", "key conditions", "conditions")),
    ("main_findings", (u"主要发现", u"发现", "main findings", "findings")),
    ("conclusions", (u"结论", "conclusions", "conclusion")),
    ("limitations", (u"局限", u"局限性", u"不足", "limitations")),
    ("preconditions", (u"成立前提", u"前提", u"前提条件", "preconditions")),
])
# the English key each part of a unit is printed with (every name in CARD_KEYS and SECTION_KEYS is read)
EN_KEYS = {"points": "points", "summary": "summary", "role": "role", "link": "link",
           "research_question": "research question", "data_materials": "data and materials", "methods": "methods",
           "key_conditions": "key conditions", "main_findings": "main findings", "conclusions": "conclusions",
           "limitations": "limitations", "preconditions": "preconditions"}
SECTION_KEYS = OrderedDict([
    ("role", (u"作用", "role")), ("summary", (u"概括", u"小结", u"摘要", "summary", "gist")),
    ("points", (u"要点", "points", "key points")), ("link", (u"承接", u"衔接", u"关联", "link")),
])
_BULLET = re.compile(u"^\\s*(?:[-*•·]|\\d{1,2}[.、)）])\\s*")
_KEY_LINE = re.compile(u"^\\s*(?:#+\\s*)?([^:：\\[\\]|]{1,24}?)\\s*[:：]\\s*(.*)$")
_SEC_HEAD = re.compile(u"^\\s*(?:#+\\s*|【|\\[)?\\s*(S\\d{1,3})\\b")


# ----------------------------------------------------------------------------- the program's choice

def notes_language(case, index):
    """'zh' or 'en': the language the notes are written in (that of the task, else that of the paper)."""
    task = u" ".join(str(case.get(key) or "") for key in ("task", "task_text", "task_md"))
    if not task.strip():
        task = u" ".join(str(spec.get("description") or "") for spec in case["contract"]["fields"])
    if task.strip():
        return "zh" if cjk_ratio(task) >= 0.15 else "en"
    documents = index.get("documents") or []
    return "zh" if (documents and documents[0].get("language") == "zh") else "en"


def _sentences(block):
    sents = block.get("sents") or []
    if not sents:
        text = block["text"].strip()
        return [(1, text, 1)] if text else []
    return [(i, block["text"][start:end].strip(), len(sents)) for i, (start, end) in enumerate(sents, 1)]


def tag(block, number, count):
    return u"[@%s.%d]" % (block["id"], number) if count > 1 else u"[@%s]" % block["id"]


def _usable(text):
    """A sentence that can stand as a note: words, not a formula, not a fragment."""
    if u"\ufffd" in text or len(text) > 320:
        return False
    han = sum(1 for ch in text if u"\u4e00" <= ch <= u"\u9fff")
    if han >= 0.3 * max(1, len(text)):
        # (a line of keywords is words set side by side: it has none of the small words a sentence is held together with)
        return han >= 12 and any(ch in text for ch in u"的了是在和与為为對对中及等有將将可以由到时時从從使被把当當而并並但若则則于於")
    solid = text.replace(" ", "")
    letters = sum(1 for ch in solid if ch.isalpha())
    return letters >= 25 and letters >= 0.6 * len(solid)


def _score(text, first_in_block, order):
    score = 0.0
    if _NUMBER.search(text):
        score += 2.0
    if _RESULT.search(text):
        score += 2.0
    if _PURPOSE.search(text):
        score += 1.5
    if first_in_block:
        score += 1.0
    if order == 0:
        score += 0.5
    if _LEAD_IN.match(text):
        score -= 1.5
    if len(text) > 200:
        score -= 0.5
    return score


def _clip(text, limit=220):
    text = _ABSTRACT_LABEL.sub(u"", u" ".join(text.split()))
    return text if len(text) <= limit else text[:limit].rstrip() + u"…"


def _section_blocks(index, section, skip=()):
    """Text blocks of a section: its own when it has any, else everything in its range but the sections in `skip`.

    `skip` names sub-sections noted on their own: their sentences are theirs, not the parent's as well.
    """
    first, last = int(section["first"][1:]), int(section["last"][1:])
    inside = [b for b in index["blocks"] if first <= int(b["id"][1:]) <= last and b.get("doc") == section.get("doc")]
    own = [b for b in inside if b.get("sec") == section["id"] and b["type"] in TEXT_TYPES]
    if any(_usable(t) for b in own for _, t, _ in _sentences(b)):
        return own
    if skip:
        by_id = section_map(index)

        def under_skipped(sec):
            while sec and sec != section["id"]:
                if sec in skip:
                    return True
                sec = (by_id.get(sec) or {}).get("parent")
            return False

        inside = [b for b in inside if not under_skipped(b.get("sec"))]
    return [b for b in inside if b["type"] in TEXT_TYPES]


def section_candidates(index, section, count=3, skip=()):
    """The sentences of a section the program would note: (block, sentence number, sentences in block, text)."""
    found = []
    order = 0
    for block in _section_blocks(index, section, skip):
        for number, text, total in _sentences(block):
            if _usable(text):
                found.append((_score(text, number == 1, order), order, block, number, total, text))
                order += 1
    best = sorted(found, key=lambda item: (-item[0], item[1]))[:count]
    return [(block, number, total, text) for _, _, block, number, total, text in sorted(best, key=lambda item: item[1])]


def _zone(section, by_id):
    """What part of the argument a section belongs to, read from the title of its top-level section."""
    while section.get("parent") and section["parent"] in by_id and section["level"] > 1:
        section = by_id[section["parent"]]
    title = section.get("title") or ""
    if section["kind"] in ("abstract", "front"):
        return "abstract"
    for name, pattern in (("conclusion", _T_CONCL), ("intro", _T_INTRO), ("method", _T_METHOD), ("result", _T_RESULT)):
        if pattern.search(title):
            return name
    return "body"


_CARD_RULES = [
    # field, zones in the order of preference, cue, how many, extra cue that adds weight
    ("research_question", ("abstract", "intro"), _PURPOSE, 1, None),
    ("data_materials", ("method", "body", "abstract", "result"), _DATA, 1, _NUMBER),
    ("methods", ("abstract", "method", "intro", "body"), _METHOD, 1, _PURPOSE),
    ("key_conditions", ("method", "body", "result"), _CONDITION, 1, _NUMBER),
    ("main_findings", ("abstract", "conclusion", "result"), _RESULT, 3, _NUMBER),
    ("conclusions", ("conclusion", "abstract"), _CONCLUDE, 1, _RESULT),
    ("limitations", ("conclusion", "result", "body"), _LIMIT, 2, _LIMIT_STRONG),
    ("preconditions", ("method", "body", "result", "conclusion"), _PRECOND, 2, None),
]


def card_candidates(index, lang="zh"):
    """For each card field the sentences the program would put there, as note strings with anchors."""
    by_id = section_map(index)
    documents = index.get("documents") or []
    paper_zh = bool(documents) and documents[0].get("language") == "zh"
    pool = []
    for order, block in enumerate(index["blocks"]):
        if block["type"] not in TEXT_TYPES:
            continue
        section = by_id.get(block.get("sec"))
        zone = "abstract" if block["type"] == "abstract" else (_zone(section, by_id) if section else "body")
        if section is not None and section["kind"] not in ("abstract", "front", "body"):
            continue
        for number, text, total in _sentences(block):
            if _usable(text) and (cjk_ratio(text) >= 0.2) == paper_zh:
                pool.append((order, zone, block, number, total, text))
    card = OrderedDict()
    used = set()
    for field, zones, cue, count, extra in _CARD_RULES:
        scored = []
        for order, zone, block, number, total, text in pool:
            key = (block["id"], number)
            if zone not in zones or key in used or not cue.search(text):
                continue
            own = bool(_OWN.search(text))
            if _CITES.search(text) and not own:
                continue    # what others did or found
            if field in ("research_question", "main_findings", "conclusions") and _LIMIT.search(text):
                continue    # a limit the authors state is a limitation, not a finding or the conclusion
            if field == "main_findings" and _CONCLUDE_LEAD.search(text):
                continue    # '综上，…', 'In conclusion, …' is the conclusion
            if _EARLIER.search(text) and not own:
                continue    # a sentence about the work before this paper: its motive, not its content
            if field == "limitations" and _THEIR_LIMIT.search(text):
                continue    # what earlier work lacks is the motive of this paper, not its limit
            score = 3.0 - zones.index(zone) + (1.0 if extra is not None and extra.search(text) else 0.0) + (1.0 if own else 0.0)
            scored.append((-score, order, key, block, number, total, text))
        chosen = sorted(scored)[:count]
        if not chosen and field == "research_question":
            first = [item for item in pool if item[1] in ("abstract", "intro")][:1]
            chosen = [(0, order, (block["id"], number), block, number, total, text)
                      for order, zone, block, number, total, text in first]
        if not chosen and field == "conclusions":
            last = [item for item in pool if item[1] in ("conclusion", "abstract") and (item[2]["id"], item[3]) not in used
                    and not _LIMIT.search(item[5])][-1:]
            chosen = [(0, order, (block["id"], number), block, number, total, text)
                      for order, zone, block, number, total, text in last]
        if not chosen and field == "methods":
            first = [item for item in pool if item[1] == "method" and (item[2]["id"], item[3]) not in used][:1]
            chosen = [(0, order, (block["id"], number), block, number, total, text)
                      for order, zone, block, number, total, text in first]
        if not chosen and field == "main_findings":
            some = [item for item in pool if item[1] in ("abstract", "conclusion", "result")
                    and (item[2]["id"], item[3]) not in used and _NUMBER.search(item[5])][:2]
            chosen = [(0, order, (block["id"], number), block, number, total, text)
                      for order, zone, block, number, total, text in some]
        notes = []
        for _, _, key, block, number, total, text in sorted(chosen, key=lambda item: item[1]):
            used.add(key)
            lead = (u"【作者自述】" if lang == "zh" else "[stated by the authors] ") if field == "limitations" else u""
            notes.append(u"%s%s %s" % (lead, _clip(text), tag(block, number, total)))
        card[field] = notes if field in CARD_LIST_FIELDS else (notes[0] if notes else u"")
    return card


def table_candidates(index, section, rows=3):
    """For a section of captions and tables alone (an appendix of group sizes): each caption and its first data rows."""
    picks = []
    for block in index["blocks"]:
        if block.get("sec") != section["id"] or block["type"] not in ("caption", "table"):
            continue
        sentences = _sentences(block)
        if block["type"] == "caption":
            picks += [(block, number, total, text) for number, text, total in sentences[:1] if text]
        else:
            # row 1 is the header; the rows below it hold the values
            picks += [(block, number, total, text) for number, text, total in sentences[1:1 + rows] if text]
    return picks[:1 + rows]


# words a sentence puts in front of a term it introduces: '即…', '并采用…', '通过…', '称为…'
_TERM_LEAD = re.compile(u"即|并(?=采用|利用|使用|运用|引入|提出|构建|建立|定义)|采用|利用|使用|运用|引入|基于|通过|借助|"
                        u"提出了?|构建了?|建立了?|定义了?|称为|称之为|简称|记为|所谓|包括|例如|本文的?|本研究的?|中的|的")


def knowledge_candidates(index, limit=8):
    """Terms the paper itself marks: abbreviations it spells out and its keywords, each with a sentence."""
    blocks = dict((b["id"], b) for b in index["blocks"])
    points = []
    seen = set()

    def sentence_with(term, skip=None):
        low = term.lower()
        for block in index["blocks"]:
            if block["type"] not in TEXT_TYPES or block is skip:
                continue
            for number, text, total in _sentences(block):
                if low in text.lower() and _usable(text) and not _KEYWORDS.match(text):
                    return u"%s %s" % (_clip(text), tag(block, number, total))
        return None

    for item in index.get("abbreviations") or []:
        block = blocks.get(item.get("block"))
        if block is None or item["abbr"].lower() in seen:
            continue
        statement = None
        for number, text, total in _sentences(block):
            if item["abbr"] in text and _usable(text):
                statement = u"%s %s" % (_clip(text), tag(block, number, total))
                break
        statement = statement or sentence_with(item["abbr"])
        if statement:
            seen.add(item["abbr"].lower())
            points.append(OrderedDict([("term", item["abbr"]), ("aliases", [item["full"]]), ("type", "concept"),
                                       ("statement", statement)]))
    for block in index["blocks"]:
        # '费托合成（Fischer-Tropsch synthesis，FTS）', '知识离心度（Knowledge Eccentricity, KE）', '电子束离子阱(EBIT)'
        if len(points) >= limit or block["type"] not in TEXT_TYPES:
            continue
        for number, text, total in _sentences(block):
            for found in _ZH_TERM.finditer(text):
                term = found.group(1)
                leads = list(_TERM_LEAD.finditer(term))
                if leads and len(term) - leads[-1].end() >= 2:
                    term = term[leads[-1].end():]       # '即知识离心度', '中并采用方差膨胀因子': the term follows
                if len(term) < 2:
                    continue
                aliases = [a.strip() for a in re.split(u"[,，;；]", found.group(2)) if a.strip()]
                if term.lower() in seen or len(points) >= limit or not _usable(text) or term[:1] in u"的了和与及在为是将把对从由":
                    continue
                seen.add(term.lower())
                seen.update(a.lower() for a in aliases)
                points.append(OrderedDict([("term", term), ("aliases", aliases), ("type", "concept"),
                                           ("statement", u"%s %s" % (_clip(text), tag(block, number, total)))]))
    for block in index["blocks"]:
        if len(points) >= limit:
            break
        if block["type"] in ("reference", "table", "figtext", "equation") or not _KEYWORDS.match(block["text"]):
            continue
        for word in re.split(u"[；;，,、]", _KEYWORDS.sub(u"", block["text"])):
            word = word.strip(u" 　.。")
            if not 2 <= len(word) <= 30 or word.lower() in seen or len(points) >= limit:
                continue
            statement = sentence_with(word, skip=block)
            if statement:
                seen.add(word.lower())
                points.append(OrderedDict([("term", word), ("aliases", []), ("type", "concept"), ("statement", statement)]))
    return points[:limit]


def _overview(index, spec):
    """The opening sentences of the abstract, as many as the stated length of the field allows."""
    from an_verify import length_limit
    limit = length_limit(spec)
    room = limit[0] if (limit and limit[1] == "chars") else (limit[0] * 6 if limit else 400)
    parts = []
    used = 0
    # the paragraphs of a section titled Abstract count as the abstract (own-run pattern P01, mace)
    abstract_secs = set(s["id"] for s in index["sections"] if s["kind"] == "abstract")
    clause = None
    for block in index["blocks"]:
        if block["type"] != "abstract" and not (block["type"] == "para" and block.get("sec") in abstract_secs):
            continue
        pending, first = u"", None
        for number, text, total in _sentences(block):
            text = _ABSTRACT_LABEL.sub(u"", u" ".join(text.split()))
            if first is None:
                first = number
            if clause is None and _usable(text) and len(text) <= room:
                clause = (re.sub(u"[；;，,]$", u"。", text), tag(block, number, total))
            pending += text
            if not re.search(u"[。.!?！？]$", pending):
                continue        # a clause that ends in '；' waits for the rest of its sentence (v8.3 ended in '；')
            sentence, start, pending, first = pending, first, u"", None
            if not _usable(sentence) or used + len(sentence) > room:
                continue
            anchor = tag(block, number, total) if start == number else u"[@%s.%d-%d]" % (block["id"], start, number)
            parts.append(u"%s %s" % (sentence, anchor))
            used += len(sentence)
    if not parts and clause:
        # no whole sentence fits: the first clause, its '；' made a full stop, rather than an empty field
        parts.append(u"%s %s" % clause)
    return u" ".join(parts)


def _cited(points):
    """The (block, sentence) pairs the anchors of some points cite; a whole-block anchor counts as sentence 1."""
    found = set()
    for point in points:
        for match in re.finditer(u"\\[@(B\\d+)(?:\\.(\\d+)(?:-(\\d+))?)?\\]", point):
            first = int(match.group(2) or 1)
            for number in range(first, int(match.group(3) or first) + 1):
                found.add((match.group(1), number))
    return found


def _roadmap_point(index, part, lang, taken=()):
    """'5.3.1 rMD17 …：<an early sentence of the part> [@B078.1]': what a part takes up, in its own words.

    A sentence the part's own points cite is used only when the part has no other (a part of one sentence).
    """
    usable = [(block, number, total, text) for block in _section_blocks(index, part)
              for number, text, total in _sentences(block) if _usable(text)]
    fresh = [item for item in usable if (item[0]["id"], item[1]) not in taken]
    found = re.match(u"^\\s*(\\d+(?:\\.\\d+)*)[.．]?\\s+(.+)$", part["title"])
    # (the number of a part is written as a reference, '5.1 节', which the number check leaves alone)
    if found:
        name = (u"%s 节「%s」" if lang == "zh" else u"Section %s (%s)") % (found.group(1), _clip(found.group(2), 40))
    else:
        name = (u"「%s」" if lang == "zh" else u"%s") % _clip(part["title"], 40)
    for block, number, total, text in (fresh or usable)[:1]:
        return u"%s%s%s %s" % (name, u"：" if lang == "zh" else u": ", _clip(text, 160), tag(block, number, total))
    return None


_COUNT = re.compile(u"(?<![\\d.,])(\\d{1,3}(?:,\\d{3})+|\\d{3,7})(?![\\d.,]\\d)\\s*(?:篇|个|例|名|份|条|项|人|家|件|"
                    u"configurations?|papers?|articles?|samples?|participants?|patients?|structures?|molecules?|"
                    u"records?|cases?|subjects?|documents?|publications?|respondents?)", re.I)
_COUNT_HEAD = re.compile(u"样本量|样本数|样本|篇数|论文数|数量|人数|例数|^\\s*[Nn]\\s*$|count|sample|size|papers|number of", re.I)
_REF_TABLE = re.compile(u"(?:Table|Tab\\.|表)\\s*(\\d{1,2})")
_PERCENT_CLAIM = re.compile(u"\\d+(?:\\.\\d+)?\\s*[%％]")
_COMPARE = re.compile(u"outperform|better|lower|higher|improv|reduc|exceed|faster|优于|提高|降低|减少|高于|低于", re.I)
_PART_REF = re.compile(u"(?:\\b(?:Appendix|Section|Sec\\.)\\s*|附录\\s*|§\\s*|第\\s*)([A-Z]?\\d*(?:\\.\\d+)*[A-Z]?)(?:\\s*节)?",
                       re.I)


def conflict_candidates(index, lang="zh", limit=6):
    """Places where the paper may disagree with itself, for the model to check: a sum of group counts near but not
    equal to a total stated elsewhere, a reference to a section or appendix the paper does not have, a section
    number given twice or under the wrong parent. Lines carry anchors; they are leads, not findings."""
    from an_index import section_number
    out = []
    counts = []         # (value, block, sentence number, total sentences)
    sums = []           # (sum, [values], block, number, total)
    for block in index["blocks"]:
        if block["type"] not in TEXT_TYPES + ("caption", "table"):
            continue
        for number, text, total in _sentences(block):
            found = [int(m.group(1).replace(",", "")) for m in _COUNT.finditer(text)]
            found = [v for v in found if not (1900 <= v <= 2100 and u"年" in text)]
            counts += [(v, block, number, total) for v in found]
            if 2 <= len(found) <= 6:
                sums.append((sum(found), found, block, number, total))
    for block in index["blocks"]:
        # a column of group sizes in a table (zh-novelty appendix A: 10008 + 7077 + 2939 = 20024, the text 20184)
        if block["type"] != "table" or len(block.get("sents") or []) < 3:
            continue
        rows = [[cell.strip() for cell in block["text"][s:e].split("|")] for s, e in block["sents"]]
        for col, head in enumerate(rows[0]):
            if not _COUNT_HEAD.search(head):
                continue
            values = [row[col] for row in rows[1:] if col < len(row)]
            numbers = [int(v.replace(",", "")) for v in values if re.match(u"^\\d{2,7}$|^\\d{1,3}(?:,\\d{3})+$", v)]
            if 2 <= len(numbers) <= 12 and len(numbers) == len([v for v in values if v]) and len(set(numbers)) > 1:
                sums.append((sum(numbers), numbers, block, 2, len(rows)))
    stated = {}
    for value, block, number, total in counts:
        stated.setdefault(value, (block, number, total))
    for whole, parts, block, number, total in sums:
        if whole in stated:
            continue
        near = [v for v in stated if v != whole and v not in parts and abs(v - whole) <= 0.05 * v and v >= 100]
        if near:
            other = stated[near[0]]
            where = (u"[@%s.%d-%d]" % (block["id"], number, total) if block["type"] == "table" else tag(block, number, total))
            out.append((u"%s = %d %s，与另一处的 %d %s 相差 %d" if lang == "zh" else u"%s = %d %s, against %d %s elsewhere: a difference of %d")
                       % ("+".join(str(p) for p in parts), whole, where, near[0], tag(*other), abs(near[0] - whole)))
    percent_leads = 0
    for block in index["blocks"]:
        # a percentage the text derives from a table (mace 5.3.2: 'by 40%' where Table 2 gives 7.8 against 16.3)
        if block["type"] not in TEXT_TYPES or percent_leads >= 2:
            continue
        table = _REF_TABLE.search(block["text"])
        if not table:
            continue
        for number, text, total in _sentences(block):
            if _PERCENT_CLAIM.search(text) and _COMPARE.search(text) and percent_leads < 2:
                percent_leads += 1
                out.append((u"正文的百分比要对照表 %s 的数核对：“%s” %s" if lang == "zh"
                            else u"Check the percentage against the values of Table %s: '%s' %s")
                           % (table.group(1), _clip(text, 120), tag(block, number, total)))
    numbers = {}
    for section in index["sections"]:
        num = section_number(section.get("title") or u"", appendix=section["kind"] == "appendix")
        if num:
            numbers.setdefault(num, []).append(section)
    for num, same in numbers.items():
        body = [s for s in same if s["kind"] == "body"]
        # '2.1' names one place in the whole paper; '1.' may start again under each part of a review
        groups = [body] if u"." in num else [[s for s in body if s.get("parent") == p]
                                             for p in set(s.get("parent") for s in body)]
        for group in groups:
            if len(group) > 1:
                out.append((u"有 %d 个章节编号都是“%s”：%s" if lang == "zh" else u"%d sections are numbered '%s': %s")
                           % (len(group), num, u"、".join(_clip(s["title"], 30) for s in group)))
    by_id = section_map(index)
    for section in index["sections"]:
        parent = by_id.get(section.get("parent"))
        num = section_number(section.get("title") or u"")
        top = section_number(parent.get("title") or u"") if parent else None
        if parent is not None and section["kind"] == "body" and num and top and "." in num \
                and num.split(".")[0] != top.split(".")[0]:
            out.append((u"小节“%s”排在“%s”之下，编号对不上" if lang == "zh" else u"Sub-section '%s' stands under '%s': the numbers do not match")
                       % (_clip(section["title"], 30), _clip(parent["title"], 30)))
    known = set(n.upper() for n, same in numbers.items() if any(s["kind"] != "appendix" for s in same))
    appendices = set(n.upper() for n, same in numbers.items() if any(s["kind"] == "appendix" for s in same))
    letters = set(n[:1] for n in appendices if n[:1].isalpha())
    for block in index["blocks"]:
        if block["type"] not in TEXT_TYPES:
            continue
        for number, text, total in _sentences(block):
            for match in _PART_REF.finditer(text):
                ref = match.group(1).strip(u".").upper()
                if not ref or not re.search(u"\\d", ref):
                    continue
                appendix_ref = match.group(0).lower().startswith((u"appendix", u"附录"))
                if appendix_ref:
                    # mace 5.3.3: 'For details, see Appendix 5.3.3' while the appendices are A.1 to A.5
                    if ref in appendices or (ref[:1].isalpha() and ref[:1] in letters):
                        continue    # (an appendix the outline did not split, 'Appendix A.5' under 'A Appendix')
                elif ref in known or ref in appendices or (ref[:1].isalpha() and ref[:1] in letters) or u"." not in ref:
                    continue        # ('Section A.5' is an appendix; 'Section 3' of a paper without numbered headings proves nothing)
                out.append((u"正文提到“%s”，论文里没有这一节 %s" if lang == "zh" else u"The text refers to '%s', which the paper does not have %s")
                           % (match.group(0).strip(), tag(block, number, total)))
    seen, unique = set(), []
    for line in out:
        if line not in seen:
            seen.add(line)
            unique.append(line)
    return unique[:limit]


def model_fields(case, template):
    """Names of the contract fields the program cannot fill by directive: the model writes them."""
    return [spec["name"] for spec in case["contract"]["fields"]
            if not is_directive(template["contract"].get(spec["name"])) and is_blank(template["contract"].get(spec["name"]))]


def baseline_draft(case, index):
    """A complete draft made of the paper's own sentences: what stands in the result until the model writes."""
    template = build_template(case, index)
    lang = notes_language(case, index)
    by_id = section_map(index)
    missing = []
    sections = []
    noted = [entry["sec"] for entry in template["notes"]["sections"]]
    for entry in template["notes"]["sections"]:
        section = by_id[entry["sec"]]
        chars = section.get("chars", 0)
        # (every proposed line takes room from the source a step can show, so long sections get one more only)
        picks = section_candidates(index, section, 4 if chars >= 1500 else 3 if chars >= 400 else 2,
                                   skip=set(noted) - set([entry["sec"]]))
        if not picks:
            picks = table_candidates(index, section)
        parts = [by_id[sec] for sec in noted if by_id[sec].get("parent") == entry["sec"]]
        if not picks and not parts:
            continue
        item = OrderedDict((key, entry[key]) for key in ("sec", "doc", "title") if key in entry)
        item["role"] = ROLES[lang][_zone(section, by_id)]
        item["summary"] = u""
        if not picks:
            # a parent with no prose of its own: its points stand under its parts (mace '5 Results'); a point
            # of its own could only cite its heading, which judges read as no evidence
            names = (u"、" if lang == "zh" else u", ").join(_clip(part["title"], 40) for part in parts)
            item["summary"] = (u"本节分为 %s %d 部分，要点见各部分。" if lang == "zh"
                               else u"This section has %s, %d parts; their points follow.") % (names, len(parts))
            item["_parts_only"] = True
        item["points"] = [u"%s %s" % (_clip(text), tag(block, number, total)) for block, number, total, text in picks]
        if item.get("_parts_only"):
            item["_parts"] = [part["id"] for part in parts]
            item["_heading_blocks"] = [b["id"] for b in index["blocks"] if b.get("sec") == entry["sec"]
                                       and b["type"] in ("heading", "title")]
        item["link"] = u""
        sections.append(item)
    by_sec = dict((item["sec"], item) for item in sections)
    for item in sections:
        if item.get("_parts_only"):
            # an empty list read as an empty shell to the judges (mace 1.5.2): one line per part, cited to a
            # sentence of the part its own points do not cite (no evidence row twice); a heading is no evidence
            item["points"] = [point for point in (
                _roadmap_point(index, by_id[sec], lang, _cited(by_sec.get(sec, {}).get("points") or []))
                for sec in item["_parts"]) if point]
    sections = [s for s in sections if not s.get("_parts_only")]
    card = card_candidates(index, lang) if index["blocks"] else OrderedDict((name, u"") for name in CARD_FIELDS)
    contract = OrderedDict(template["contract"])
    # What the program cannot fill stays empty, and the check says so: a declaration of "not reported" is
    # for the model to make after it has looked. Only a paper that could not be read at all is declared
    # by the program, because then the reason is known and no reading will change it.
    unreadable = None
    if not index["blocks"]:
        reasons = [d["diag"].get("reason") for d in index.get("documents") or [] if d.get("diag", {}).get("reason")]
        unreadable = (u"论文无法解析：%s" % u"、".join(reasons)) if reasons else u"没有可读的论文材料"
    if index["blocks"] and not any(s["kind"] == "body" for s in index["sections"]):
        missing.append(OrderedDict([("field", "sections"), ("kind", "cannot_determine"),
                                    ("note", u"未识别出章节标题，笔记按出现顺序组织")]))
    specs = dict((spec["name"], spec) for spec in case["contract"]["fields"])
    program_overview = OrderedDict()
    for name in model_fields(case, template):
        spec = specs[name]
        value = contract[name]
        if isinstance(value, str) and index["blocks"] and _OVERVIEW.search(u"%s %s" % (name, spec.get("description") or "")):
            contract[name] = _overview(index, spec)
            # a floor for a run that ends early; the step leaves the line empty for the model to write
            program_overview[name] = contract[name]
        if is_blank(contract[name]) and unreadable:
            missing.append(OrderedDict([("field", name), ("kind", "material_missing" if not index.get("documents")
                                                           else "cannot_determine"), ("note", unreadable)]))
    notes = OrderedDict([("card", card), ("sections", sections), ("knowledge_points", knowledge_candidates(index, 10))])
    out = OrderedDict([("contract", contract), ("notes", notes), ("missing", missing)])
    if program_overview:
        out["_program_overview"] = program_overview
    return out


# ----------------------------------------------------------------------------- units

def _weight(section, by_id):
    """How much text hidden in a section costs: results most (their values and tables are what judges miss),
    appendices and statements least (noted, not required)."""
    if section["kind"] in ("appendix", "back"):
        return 0.5
    return 2.0 if _zone(section, by_id) == "result" else 1.0


def _shares(sizes, room, weights=None):
    """The room of a step for each of its sections, tier by tier of weight: results first, then the body, then
    appendices and statements. Within a tier a short section is shown whole and the long share the rest by length.

    (Shared by length alone, '6 Discussions' next to a long appendix kept its heading only, and 5.3.3 lost
    Table 3 to the appendix beside it: mace.)
    """
    weights = weights or [1.0] * len(sizes)
    shares = [0.0] * len(sizes)
    for weight in sorted(set(weights), reverse=True):
        rest = [i for i in range(len(sizes)) if weights[i] == weight]
        while rest:
            fair = max(room, 0) / float(len(rest))
            short = [i for i in rest if sizes[i] <= fair]
            if not short:
                break
            for i in short:
                shares[i] = float(sizes[i])
                room -= sizes[i]
            rest = [i for i in rest if i not in short]
        total = float(sum(sizes[i] for i in rest)) or 1.0
        for i in rest:
            shares[i] = max(room, 0) * sizes[i] / total
        room -= sum(shares[i] for i in rest)
    return shares


def plan_units(case, index, baseline):
    """The steps of guided mode: section units in the order of the paper, then card, terms and contract fields."""
    by_id = section_map(index)
    groups, waiting = [], []
    for item in baseline["notes"]["sections"]:
        if item.get("_parts_only"):
            # no prose of its own: it rides with its first part instead of taking a request (mace '5 Results')
            waiting.append(item["sec"])
            continue
        groups.append(waiting + [item["sec"]])
        waiting = []
    if waiting:
        if groups:
            groups[-1] += waiting
        else:
            groups.append(waiting)
    planned = set(sec for group in groups for sec in group)
    children = {}
    for section in index["sections"]:
        children.setdefault(section.get("parent"), []).append(section["id"])

    def elsewhere(sec):
        return sum(by_id[child].get("chars", 0) if child in planned else elsewhere(child) for child in children.get(sec, []))

    def size(sec):
        # the text a step of this section shows: its range without the sub-sections that have steps of their own
        # (a section's chars count its sub-sections: zh-novelty '2 研究结果' holds 2.1 to 2.4)
        return by_id[sec].get("chars", 0) - elsewhere(sec)

    sizes = dict((sec, size(sec)) for sec in planned)
    # text hidden in a results section costs twice: its values and tables are what judges miss most (mace)
    weights = dict((sec, _weight(by_id[sec], by_id)) for sec in planned)

    def hidden(group):
        # (a step shows block tags, headers and the floats a section names: raw text gets less than UNIT_CHARS)
        shares = _shares([sizes[sec] for sec in group], UNIT_CHARS - 900, [weights[sec] for sec in group])
        return sum(weights[sec] * (sizes[sec] - share) for sec, share in zip(group, shares))

    # a long paper gets one step more: six steps of mace hid 5.2's timings or Table 1 whichever way they were cut
    # (Qwen used 440 to 700 of the 900 seconds with six; the clock still drops section steps first when short)
    most = MAX_SECTION_UNITS + (1 if sum(sizes.values()) > MAX_SECTION_UNITS * UNIT_CHARS else 0)
    while len(groups) > most:
        # the two neighbours whose merge hides the least text; among equals, the smallest pair
        costs = [(hidden(a + b) - hidden(a) - hidden(b), sum(sizes[sec] for sec in a + b)) for a, b in zip(groups, groups[1:])]
        k = costs.index(min(costs))
        groups[k:k + 2] = [groups[k] + groups[k + 1]]
    units = [OrderedDict([("id", "u%02d" % number), ("kind", "section"), ("secs", group)])
             for number, group in enumerate(groups, 1)]
    names = model_fields(case, build_template(case, index))
    if names:
        # what only the model can write comes first of the three: a required field left empty costs most
        units.append(OrderedDict([("id", "fields"), ("kind", "fields"), ("names", names)]))
    if index["blocks"]:
        units.append(OrderedDict([("id", "card"), ("kind", "card")]))
        units.append(OrderedDict([("id", "terms"), ("kind", "terms")]))
    return units


def unit_title(unit, index, lang="zh"):
    by_id = section_map(index)
    if unit["kind"] == "section":
        return u"；".join(u"%s「%s」" % (sec, _clip(by_id[sec]["title"], 40)) for sec in unit["secs"])
    zh = {"card": u"论文卡片（八个字段）", "terms": u"知识点（术语、方法、变量、指标）", "fields": u"合同里要你自己写的字段"}
    en = {"card": "paper card (eight fields)", "terms": "knowledge points", "fields": "contract fields you write yourself"}
    return (zh if lang == "zh" else en)[unit["kind"]]


def abstract_lines(index, room=1400):
    """The abstract as the reading copy shows it, in the language of the paper. Returns (lines, ids shown).

    No step of the plan is about the abstract, yet it is what the card rests on and what tells a reader
    where a section stands in the whole: it is shown with the first step and with the card.
    """
    documents = index.get("documents") or []
    paper_zh = bool(documents) and documents[0].get("language") == "zh"
    lines, shown = [], []
    used = 0
    for block in index["blocks"]:
        if block["type"] != "abstract" or (cjk_ratio(block["text"]) >= 0.2) != paper_zh:
            continue
        text = render_block(block)
        if used + len(text) > room and shown:
            break
        lines.append(text if len(text) <= room else text[:room] + u"…")
        shown.append(block["id"])
        used += len(text)
    return lines, shown


_MENTION = (
    (re.compile(u"(?<![附A-Za-z])(?:Fig(?:ure|s)?\\.?|图)\\s*(\\d{1,2})(?!\\d)"), "Figure"),
    (re.compile(u"(?<![附A-Za-z])(?:Table|Tab\\.|表)\\s*(\\d{1,2})(?!\\d)"), "Table"),
    (re.compile(u"附图\\s*(\\d{1,2})(?!\\d)"), "Appendix Figure"),
    (re.compile(u"附表\\s*(\\d{1,2})(?!\\d)"), "Appendix Table"),
)


def _float_blocks(blocks, at):
    """The blocks of the float whose caption stands at blocks[at]: the caption with its table, or with the
    words of its figure (figure text, unlabelled formula text) next to it on the same page."""
    caption = blocks[at]
    table = "Table" in (caption.get("label") or "")

    def part(block):
        return (block.get("doc") == caption.get("doc") and block.get("page") == caption.get("page")
                and (block["type"] in ("table", "figtext") or (block["type"] == "equation" and not block.get("label"))))

    start = at
    while not table and start > 0 and part(blocks[start - 1]):
        start -= 1      # (a figure stands above its caption; a table below it)
    end = at + 1
    while end < len(blocks) and part(blocks[end]):
        end += 1
    return blocks[start:end]


def float_owners(index, plan):
    """Where each figure and table is discussed and printed, by the sections of the plan.

    Returns ({(doc, label): [sections whose text names it, in order]}, {(doc, label): position of its caption}).
    A float is printed where the layout put it, often a page after the text that discusses it (mace:
    Figure 2 is discussed in 5.1 and printed in 5.2; Table 2 holds the timings 5.2 reports).
    """
    by_id = section_map(index)

    def owner(sec):
        while sec and sec not in plan:
            sec = (by_id.get(sec) or {}).get("parent")
        return sec

    named, printed = {}, {}
    for at, block in enumerate(index["blocks"]):
        if block["type"] == "caption" and block.get("label"):
            printed.setdefault((block.get("doc"), block["label"]), at)
        elif block["type"] in TEXT_TYPES:
            sec = owner(block.get("sec"))
            if not sec:
                continue
            for regex, kind in _MENTION:
                for number in regex.findall(block["text"]):
                    found = named.setdefault((block.get("doc"), "%s %d" % (kind, int(number))), [])
                    if sec not in found:
                        found.append(sec)
    return named, printed


def unit_source(unit, index, room=UNIT_CHARS, keep=(), noted=(), lang="zh"):
    """The blocks of a section unit as the reading copy shows them. Returns (lines, ids shown, ids left out).

    The room is shared among the sections of the unit by their length, so that each of them is seen from
    its start. The blocks named in `keep` (those the template of the unit cites) are shown in any case:
    an anchor the model is handed must point at text it can see. A section whose sub-sections have steps
    of their own (`noted` names every section of the plan) leaves their text to their steps.
    A figure or table the text of a section names but the layout printed elsewhere follows that section;
    a caption printed in a section whose text does not name it says which section discusses it.
    """
    by_id = section_map(index)
    lines, shown, left = [], [], []
    keep = keep if isinstance(keep, dict) else dict((block, None) for block in keep)
    plan = set(noted) | set(unit["secs"])
    per_section = []
    for sec in unit["secs"]:
        section = by_id[sec]
        first, last = int(section["first"][1:]), int(section["last"][1:])
        blocks = [block for block in index["blocks"]
                  if first <= int(block["id"][1:]) <= last and block["type"] != "reference"
                  and block.get("doc") == section.get("doc")]
        inner = set(other for other in noted if other != sec and other in by_id
                    and by_id[other].get("doc") == section.get("doc")
                    and first <= int(by_id[other]["first"][1:]) and int(by_id[other]["last"][1:]) <= last)
        if inner:
            def under_inner(block_sec):
                while block_sec and block_sec != sec:
                    if block_sec in inner:
                        return True
                    block_sec = (by_id.get(block_sec) or {}).get("parent")
                return False
            blocks = [block for block in blocks if not under_inner(block.get("sec")) or block["id"] in keep]
        per_section.append((sec, section, [(block, render_block(block)) for block in blocks]))
    named, printed = float_owners(index, plan)
    in_unit = set(block["id"] for _, _, rows in per_section for block, _ in rows)
    extras, taken = {}, set()
    for sec, section, rows in per_section:
        for block, _ in rows:
            if block["type"] not in TEXT_TYPES:
                continue
            for regex, kind in _MENTION:
                for number in regex.findall(block["text"]):
                    key = (block.get("doc"), "%s %d" % (kind, int(number)))
                    at = printed.get(key)
                    if at is None or key in taken or index["blocks"][at]["id"] in in_unit:
                        continue
                    taken.add(key)
                    extras.setdefault(sec, []).append((key[1], _float_blocks(index["blocks"], at)))
    extra_size = sum(len(render_block(b)) for groups in extras.values() for _, group in groups for b in group)
    reserve = min(extra_size, room // 4)    # (the section's own text first: mace 5.2 lost its timings to Table 2)
    spare = room - reserve
    room -= reserve
    extra_left = reserve
    shares = _shares([sum(len(text) for _, text in rows) for _, _, rows in per_section], room,
                     [_weight(section, by_id) for _, section, _ in per_section])
    seen = set()
    for (sec, section, rows), share in zip(per_section, shares):
        share = max(500, int(share))
        pages = (u" (p.%s-%s)" % (section["page_start"], section.get("page_end"))) if section.get("page_start") else u""
        lines.append(u"--- %s %s%s ---" % (sec, section["title"], pages))
        used = 0
        cut = 0
        for block, text in rows:
            if block["id"] in seen:
                continue        # a sub-section listed after its parent: its blocks were shown there
            fits = (used + len(text) <= share or not used) and len(text) <= spare
            if not fits and block["id"] in keep:
                # a block the proposal cites does not fit: the cited sentences of it are shown, and when
                # even they do not fit they stand in the proposal itself, word for word
                text = render_sentences(block, keep[block["id"]])
                cut += 1
                if len(text) > spare:
                    shown.append(block["id"])
                    seen.add(block["id"])
                    continue
            elif not fits and block["type"] in ("table", "figtext") and min(share - used, spare) >= 400:
                # the head of a table (its header and first rows) is worth more than no table (mace 5.3.3, Table 3)
                text = text[:min(share - used, spare) - 50].rstrip() + u" …(show --blocks %s --full)" % block["id"]
                cut += 1
            elif not fits:
                left.append(block["id"])
                cut += 1
                continue
            lines.append(text)
            shown.append(block["id"])
            seen.add(block["id"])
            used += len(text)
            spare -= len(text)
            others = [s for s in named.get((block.get("doc"), block.get("label")), []) if s != sec]
            if block["type"] == "caption" and others and sec not in named[(block.get("doc"), block["label"])]:
                there = by_id[others[0]]
                lines.append((u"  （本节正文没有提到 %s；讨论它的是 %s「%s」：它的内容写进那一节的要点）" if lang == "zh"
                              else u"  (The text of this section does not name %s; %s '%s' discusses it: note it there.)")
                             % (block["label"], others[0], _clip(there["title"], 30)))
        if cut:
            lines.append(u"  （%s 还有 %d 块没显示全）" % (sec, cut))
        for label, group in extras.get(sec) or []:
            rows = [(block, render_block(block)) for block in group if block["id"] not in seen]
            room_here = extra_left + spare - 120     # (the line that says where the float is printed)
            over = sum(len(text) for _, text in rows) - room_here
            if over > 0:
                # the caption whole; a long table or figure text cut down to what is left, with the way to the rest
                cut_rows = []
                for block, text in rows:
                    if over > 0 and block["type"] != "caption" and len(text) - over >= 300:
                        keep_chars = len(text) - over - 60
                        text = text[:keep_chars].rstrip() + u" …(show --blocks %s --full)" % block["id"]
                        over = 0
                    cut_rows.append((block, text))
                rows = cut_rows if over <= 0 else [(block, text) for block, text in rows if block["type"] == "caption"]
            size = sum(len(text) for _, text in rows)
            if not rows or size > room_here:
                continue
            caption = [block for block in group if block["type"] == "caption"][0]
            home = by_id.get(caption.get("sec")) or {}
            shared = [s for s in named.get((caption.get("doc"), label), []) if s != sec]
            if shared:
                # (mace 1.5.2: Table 2, appended to 5.2 for its timings, carried its 3BPA errors into 5.2's notes)
                lines.append((u"--- 本节正文提到的 %s（印在 %s「%s」，p.%s；%s 也讨论它）：只写本节正文说到的那几行，其余留给那一节 ---"
                              if lang == "zh" else
                              u"--- %s, named in this section and printed in %s '%s' (p.%s; %s discusses it too): note only the rows "
                              u"this section's text speaks of, leave the rest to that section ---")
                             % (label, caption.get("sec"), _clip(home.get("title") or u"", 30), caption.get("page"),
                                u"、".join(shared) if lang == "zh" else ", ".join(shared)))
            else:
                lines.append((u"--- 本节正文提到的 %s（印在 %s「%s」，p.%s）：它的内容写进本节要点 ---" if lang == "zh"
                              else u"--- %s, named in this section and printed in %s '%s' (p.%s): note it with this section ---")
                             % (label, caption.get("sec"), _clip(home.get("title") or u"", 30), caption.get("page")))
            for block, text in rows:
                lines.append(text)
                shown.append(block["id"])
                seen.add(block["id"])
            take = min(size, extra_left)
            extra_left -= take
            spare -= size - take
    return lines, shown, left


def _points_text(points):
    return [u"- %s" % point for point in points] or [u"- "]


# What a contract field asks for, by the words of its name and description: the words to look for in the paper.
FIELD_SYNONYMS = [
    ((u"经费", u"资助", u"基金", "fund", "grant"), (u"基金", u"资助", u"经费", "funding", "grant", "supported by")),
    ((u"代码", u"开源", u"可得", u"公开", "code", "availab", "repositor"), (u"代码", u"开源", u"GitHub", u"公开", "available", "repository", "http")),
    ((u"样本", "sample"), (u"样本", u"样品", "sample", "n=")),
    ((u"数据库", u"数据来源", "database", "dataset"), (u"数据库", u"数据来源", u"来源于", "database", "dataset")),
    ((u"时间范围", u"年份", u"时间跨度", "period"), (u"年", u"期间", "period")),
    ((u"伦理", "ethic"), (u"伦理", u"知情同意", "ethic", "consent")),
    ((u"注册", "registr"), (u"注册", "registration", "registered")),
    ((u"利益冲突", "conflict of interest", "competing"), (u"利益冲突", "conflict of interest", "competing interest")),
    ((u"局限", "limitation"), (u"局限", u"不足", u"有待", "limitation")),
    ((u"软件", u"工具", "software"), (u"软件", u"工具", u"平台", "software", "package")),
]
_CHUNK_CUT = re.compile(u"[\\s,，、;；。.:：()（）/|“”\"']|以及|及其|所用|所有|每条|每个|的|和|与|及|或|各")
_STOP_CHUNKS = set(u"说明 内容 情况 信息 全文 论文 原文 出处 包括 给出 列出 是否 如有 以内 概述 字以内 主要 相关 具体 本文 研究".split())


def field_terms(spec):
    """Words to look for in the paper for one contract field: stock synonyms, then the nouns of its description."""
    text = (u"%s %s" % (spec.get("name") or u"", spec.get("description") or u"")).lower()
    terms = []
    for triggers, words in FIELD_SYNONYMS:
        if any(trigger in text for trigger in triggers):
            terms += [word for word in words if word not in terms]
    for chunk in _CHUNK_CUT.split(spec.get("description") or u""):
        chunk = chunk.strip()
        if 2 <= len(chunk) <= 8 and cjk_ratio(chunk) >= 0.5 and chunk not in terms and chunk not in _STOP_CHUNKS:
            terms.append(chunk)
    return terms[:10]


def field_is_fact(spec):
    """True for a field that asks for a fact a paper may not state (funding, code, sample size ...).

    Only such a field can be 'not reported'. A field that asks for writing (a summary, an overview) has no
    sentence to be found, and nothing found says nothing about it.
    """
    text = (u"%s %s" % (spec.get("name") or u"", spec.get("description") or u"")).lower()
    return any(trigger in text for triggers, _ in FIELD_SYNONYMS for trigger in triggers)


def field_candidates(spec, index, limit=3):
    """Sentences of the paper that may hold what a contract field asks for. Returns (words looked for, [(ref, text)])."""
    terms = field_terms(spec)
    documents = index.get("documents") or []
    paper_zh = bool(documents) and documents[0].get("language") == "zh"
    scored = []
    for order, block in enumerate(index["blocks"]):
        if block["type"] not in TEXT_TYPES + ("footnote",):
            continue        # (funding, ethics and code lines of a journal often stand in footnotes of page 1)
        for number, text, total in _sentences(block):
            low = text.lower()
            hits = [term for term in terms if term.lower() in low]
            # one short word ('数据') stands in half the sentences of a paper: it takes a longer word or two words
            weight = sum(2 if len(term) >= 3 else 1 for term in hits)
            if any(re.match(u"\\s*%s[^：:。.]{0,6}[：:]" % re.escape(term.lower()), low) for term in hits):
                weight += 2     # a labelled line: '基金项目：…', 'Funding: …'
            if weight < 2 or len(text) < 8 or (_CITES.search(text) and not _OWN.search(text)):
                continue        # (too little in common, or a sentence about the work of others)
            weight += (1 if re.search(u"\\d", text) else 0) - (0 if (cjk_ratio(text) >= 0.2) == paper_zh else 2)
            scored.append((-weight, order, number, block, total, text))
    return terms, [(tag(block, number, total)[2:-1], _clip(text, 160))
                   for _, _, number, block, total, text in sorted(scored, key=lambda item: item[:3])[:limit]]


def searched_note(field, index, lang="zh"):
    """'未报告（查过：局限、不足、有待、limitation）' for a card field the program found nothing for."""
    words = CARD_SEARCH.get(field) or ()
    return (u"未报告（查过：%s）" % u"、".join(words)) if lang == "zh" else (u"not reported (searched: %s)" % u", ".join(words))


def cited_blocks(lines):
    """Block ids the anchors of some template lines point at."""
    return set(found.group(1) for line in lines for found in re.finditer(u"\\[@(B\\d+)", line))


def cited_sentences(lines):
    """For each block the anchors of some lines point at: the sentence numbers cited, or None for the whole block."""
    cited = {}
    for line in lines:
        for found in re.finditer(u"\\[@(B\\d+)(?:\\.(\\d+)(?:-(\\d+))?)?\\]", line):
            block, first, last = found.group(1), found.group(2), found.group(3)
            if first is None or cited.get(block, ()) is None:
                cited[block] = None
            else:
                cited.setdefault(block, set()).update(range(int(first), int(last or first) + 1))
    return cited


def render_sentences(block, numbers, limit=420):
    """A block cut down to the sentences that are cited: '[B014|p2] … {3}third sentence. …'."""
    full = render_block(block)
    head = full.split("] ", 1)[0] + "]"
    sents = block.get("sents") or []
    if not numbers or not sents:
        body = full[len(head):].strip()
        return u"%s %s" % (head, body if len(body) <= limit else body[:limit] + u"…")
    parts = []
    for number in sorted(numbers):
        if 1 <= number <= len(sents):
            start, end = sents[number - 1]
            parts.append((u"{%d}" % number if number > 1 else u"") + block["text"][start:end].strip())
    lead = u"" if 1 in numbers else u"… "
    return u"%s %s%s …" % (head, lead, u" … ".join(parts))


def unit_template(unit, draft, case, lang="zh", index=None, marks=None, soft=()):
    """The content of a unit as it stands now (the program's choice, or what was accepted), points first.

    `marks` is what bad_items() returns: the lines it names get FIX_MARK appended (a unit sent back);
    the fields named in `soft` get CHECK_MARK instead (a line to look at once more, which may stay).

    The order is the order of writing: the points with their anchors, then what is said about them
    (summary, role, link). A card field the program found no sentence for carries 'not reported' with
    the words that were looked for, so that the true answer is also the one that needs no work.
    """
    # the keys a unit is printed with: the Chinese ones, or the English ones the English rules speak of
    key = (lambda name, names: names[0]) if lang == "zh" else (lambda name, names: EN_KEYS.get(name, names[-1]))
    colon = u"：" if lang == "zh" else u": "
    marks = marks or {}

    def flag(line, hit, name=None):
        return (line + (CHECK_MARK if name in soft else FIX_MARK)) if hit else line

    lines = []
    if unit["kind"] == "section":
        sections = dict((item["sec"], item) for item in draft["notes"]["sections"])
        for sec in unit["secs"]:
            item = sections.get(sec) or {}
            hits = marks.get(sec) or ()
            if len(unit["secs"]) > 1:
                lines.append(u"## %s %s" % (sec, _clip(item.get("title") or u"", 30)))
            points = item.get("points") or []
            lines.append(flag(key("points", SECTION_KEYS["points"]) + colon.rstrip(), -1 in hits and not points))
            lines += [flag(u"- %s" % point, k in hits) for k, point in enumerate(points)] or [u"- "]
            lines.append(flag(key("summary", SECTION_KEYS["summary"]) + colon + (item.get("summary") or u""),
                              -1 in hits and bool(points)))
            lines.append(key("role", SECTION_KEYS["role"]) + colon + (item.get("role") or u""))
            lines.append(key("link", SECTION_KEYS["link"]) + colon + (item.get("link") or u""))
    elif unit["kind"] == "card":
        card = draft["notes"]["card"]
        declared = dict((m.get("field"), m) for m in draft.get("missing") or [])
        for name in CARD_FIELDS:
            label = key(name, CARD_KEYS[name])
            value = card.get(name)
            if is_blank(value):
                gone = declared.get("card." + name)
                note = (gone.get("note") if gone else None) or (searched_note(name, index, lang) if name in CARD_MAY_BE_ABSENT else u"")
                value = ([note] if note else []) if name in CARD_LIST_FIELDS else note
            if name in CARD_LIST_FIELDS:
                # (the mark stands on the items: a model that deletes a marked line must not cut the key off)
                lines.append(label + colon.rstrip())
                lines += [flag(line, name in marks, name) for line in _points_text(value or [])]
            else:
                lines.append(flag(label + colon + (value or u""), name in marks, name))
        # what the paper says twice in two ways (a total against the sum of its groups): the model's to find
        found = [m.get("note") for m in draft.get("missing") or []
                 if m.get("kind") == "conflict" and m.get("field") == CONFLICT_FIELD and m.get("note")]
        lines.append((u"存疑与冲突" if lang == "zh" else u"conflicts") + colon.rstrip())
        lines += [u"- %s" % note for note in found] or [u"- 无" if lang == "zh" else u"- none"]
        gaps = [m.get("note") for m in draft.get("missing") or [] if m.get("field") == UNSTATED_FIELD and m.get("note")]
        lines.append((u"未交代" if lang == "zh" else u"unstated") + colon.rstrip())
        lines += [u"- %s" % note for note in gaps] or [u"- 无" if lang == "zh" else u"- none"]
    elif unit["kind"] == "terms":
        hits = marks.get("terms") or ()
        for k, point in enumerate(draft["notes"]["knowledge_points"] or []):
            lines.append(flag(u"- %s | %s | %s | %s" % (point.get("term") or u"", u", ".join(point.get("aliases") or []),
                                                        point.get("type") or "concept", point.get("statement") or u""), k in hits))
        if not lines:
            lines.append(u"- ")
    else:
        declared = dict((m.get("field"), m) for m in draft.get("missing") or [])
        specs = dict((spec["name"], spec) for spec in (case or {}).get("contract", {}).get("fields", []))
        for name in unit["names"]:
            value = draft["contract"].get(name)
            if name in (draft.get("_program_overview") or {}):
                value = u""     # the abstract stands above the step: an overview is the model's to write
            if is_blank(value) and declared.get(name):
                value = declared[name].get("note") or u""
            elif is_blank(value) and index is not None and name in specs:
                terms, found = field_candidates(specs[name], index)
                if terms and not found and field_is_fact(specs[name]):
                    # the program looked and found no sentence: the true answer is also the one that needs no work
                    value = (u"未报告（查过：%s）" if lang == "zh" else u"not reported (searched: %s)") % (
                        (u"、" if lang == "zh" else u", ").join(terms[:4]))
            if isinstance(value, (list, tuple)):
                lines.append(name + colon.rstrip())
                lines += [flag(line, name in marks, name) for line in _points_text([v if isinstance(v, str) else str(v) for v in value])]
            else:
                lines.append(flag(name + colon + (value if isinstance(value, str) else u""), name in marks, name))
    return lines


def _match_key(word, table):
    word = word.strip().lower().replace(u"　", u" ")
    for name, names in table.items():
        if word == name or word in [n.lower() for n in names]:
            return name
    return None


def _missing_note(value):
    """The reason a model gave when it wrote 'not reported' instead of a value, or None."""
    return (value.strip() or u"未报告") if _UNREPORTED.match(value.strip()) else None


_SEE_TAG = re.compile(u"[\\[（(]\\s*(?:见|参见|see)\\s*@(B\\d+(?:\\.\\d+(?:-\\d+)?)?)\\s*[\\]）)]", re.I)
_BARE_TAG = re.compile(u"@(B\\d{3,5}(?:\\.\\d+(?:-\\d+)?)?)\\b")
_TAG_GROUP_TEXT = re.compile(u"\\[@[^\\]]*\\]")


def _standard_tags(line):
    """'[见 @B009.3]', '（见 @B009.3）' and a bare '@B009.3' as the anchor '[@B009.3]' (mace 1.5.4: the summary kept
    '[见 @B009.3]', which nothing resolved). Anchors already in brackets are left as they are."""
    line = _SEE_TAG.sub(lambda m: u"[@%s]" % m.group(1), line)
    kept = []

    def hold(match):
        kept.append(match.group(0))
        return u"\u0000%d\u0000" % (len(kept) - 1)

    line = _TAG_GROUP_TEXT.sub(hold, line)
    line = _BARE_TAG.sub(lambda m: u"[@%s]" % m.group(1), line)
    return re.sub(u"\u0000(\\d+)\u0000", lambda m: kept[int(m.group(1))], line)


def parse_unit(text, unit, case=None):
    """Read a unit file. Returns (content, remarks): content as the draft holds it, remarks on what was ignored."""
    text = text.replace(u"\ufeff", u"").replace("\r\n", "\n")
    lines = [line for line in text.split("\n") if line.strip() and not line.strip().startswith(("```", "---"))]
    # (a unit written to a file may carry the command line and the end mark of the here-document)
    lines = [_standard_tags(_FIX_MARK.sub(u"", line)) for line in lines if line.strip() != END_MARK and "anchornote.py" not in line]
    remarks = []
    seen, kept, repeated = set(), [], 0
    for line in lines:
        mark = u" ".join(line.split())
        if len(mark) > 14 and mark in seen:
            repeated += 1       # a model that runs away repeats its lines: each is read once
            continue
        seen.add(mark)
        kept.append(line)
    lines = kept
    if repeated:
        remarks.append(u"%d 行重复" % repeated)
    content = _parse_lines(lines, unit, case, remarks)
    for item in (content.get("sections") or {}).values():
        if len(item.get("points") or []) > MAX_POINTS:
            remarks.append(u"要点多于 %d 条，只收前 %d 条" % (MAX_POINTS, MAX_POINTS))
            item["points"] = item["points"][:MAX_POINTS]
    for name, value in (content.get("card") or {}).items():
        if isinstance(value, list) and len(value) > MAX_POINTS:
            content["card"][name] = value[:MAX_POINTS]
    if len(content.get("knowledge_points") or []) > MAX_TERMS:
        remarks.append(u"知识点多于 %d 条，只收前 %d 条" % (MAX_TERMS, MAX_TERMS))
        content["knowledge_points"] = content["knowledge_points"][:MAX_TERMS]
    return content, remarks


def _parse_lines(lines, unit, case, remarks):
    if unit["kind"] == "section":
        sections = OrderedDict()
        current = OrderedDict() if len(unit["secs"]) == 1 else None
        if current is not None:
            sections[unit["secs"][0]] = current
        field = None
        for line in lines:
            head = _SEC_HEAD.match(line)
            if head and head.group(1) in unit["secs"] and not _BULLET.match(line):
                current = sections.setdefault(head.group(1), OrderedDict())
                field = None
                continue
            if current is None:
                current = sections.setdefault(unit["secs"][0], OrderedDict())
            bullet = _BULLET.match(line)
            keyed = None if bullet else _KEY_LINE.match(line)
            name = _match_key(keyed.group(1), SECTION_KEYS) if keyed else None
            if name:
                field = name
                rest = keyed.group(2).strip()
                if name == "points":
                    if rest:
                        current.setdefault("points", []).append(rest)
                else:
                    current[name] = rest
            elif bullet:
                current.setdefault("points", []).append(line[bullet.end():].strip())
                field = "points"
            elif field == "points" and TAG_GROUP.search(line):
                current.setdefault("points", []).append(line.strip())
            elif field in ("role", "summary", "link"):
                current[field] = (current.get(field, u"") + u" " + line.strip()).strip()
            else:
                remarks.append(line.strip()[:40])
        for item in sections.values():
            item["points"] = [p for p in item.get("points") or [] if p.strip(u" -…")]
        return {"sections": sections}
    if unit["kind"] == "card":
        card = OrderedDict()
        missing = OrderedDict()
        extras = OrderedDict()      # the lists after the eight fields: conflicts, what is left unstated
        field = None
        for line in lines:
            bullet = _BULLET.match(line)
            keyed = None if bullet else _KEY_LINE.match(line)
            name = _match_key(keyed.group(1), CARD_KEYS) if keyed else None
            word = keyed.group(1).strip().lower() if keyed and name is None else None
            extra = "conflicts" if word in CONFLICT_NAMES else "unstated" if word in UNSTATED_NAMES else None
            if extra:
                field = extra
                extras.setdefault(extra, [])
                rest = keyed.group(2).strip()
                if rest and not _NONE_FOUND.match(rest):
                    extras[extra].append(rest)
                continue
            if field in ("conflicts", "unstated") and not name:
                value = (line[bullet.end():] if bullet else line).strip()
                if value and not _NONE_FOUND.match(value):
                    extras[field].append(value)
                continue
            if name:
                field = name
                rest = keyed.group(2).strip()
                card.setdefault(name, [] if name in CARD_LIST_FIELDS else u"")
                if rest:
                    if name in CARD_LIST_FIELDS:
                        card[name].append(rest)
                    else:
                        card[name] = rest
            elif field is None:
                remarks.append(line.strip()[:40])
            elif bullet or field in CARD_LIST_FIELDS:
                value = line[bullet.end():].strip() if bullet else line.strip()
                if field in CARD_LIST_FIELDS:
                    card[field].append(value)
                else:
                    card[field] = (card[field] + u" " + value).strip()
            else:
                card[field] = (card[field] + u" " + line.strip()).strip()
        for name in list(card.keys()):
            values = card[name] if isinstance(card[name], list) else [card[name]]
            notes = [n for n in (_missing_note(v) for v in values if v.strip()) if n]
            if notes and len(notes) == len([v for v in values if v.strip()]):
                missing[name] = notes[0]
                card[name] = [] if name in CARD_LIST_FIELDS else u""
            elif isinstance(card[name], list):
                # ('局限：未报告' followed by real items: the items are what the model found)
                card[name] = [v for v in card[name] if v.strip(u" -…") and not _missing_note(v)]
        content = {"card": card, "missing": missing}
        content.update(extras)
        return content
    if unit["kind"] == "terms":
        points = []
        for line in lines:
            bullet = _BULLET.match(line)
            body = line[bullet.end():] if bullet else line
            parts = [part.strip() for part in re.split(u"\\s*[|｜]\\s*", body)]
            if len(parts) < 2 or not parts[0]:
                if body.strip():
                    remarks.append(body.strip()[:40])
                continue
            term, statement = parts[0], parts[-1]
            aliases, kind = [], "concept"
            for part in parts[1:-1]:
                if part.lower() in KP_TYPES:
                    kind = part.lower()
                elif part:
                    aliases += [a.strip() for a in re.split(u"[,，、;；]", part) if a.strip()]
            points.append(OrderedDict([("term", term), ("aliases", aliases), ("type", kind), ("statement", statement)]))
        return {"knowledge_points": points}
    fields = OrderedDict()
    missing = OrderedDict()
    specs = dict((spec["name"], spec) for spec in (case or {}).get("contract", {}).get("fields", []))
    field = None
    wanted = dict((name.lower(), name) for name in unit["names"])
    # the names are known, so a line is taken by its name, however long ('code_and_data_availability：')
    named = re.compile(u"^\\s*(?:[-*#]+\\s*)?(%s)\\s*[:：]\\s*(.*)$" % u"|".join(
        re.escape(name) for name in sorted(unit["names"], key=len, reverse=True)), re.I)
    for line in lines:
        keyed = named.match(line)
        bullet = None if keyed else _BULLET.match(line)
        name = wanted.get(keyed.group(1).lower()) if keyed else None
        if name:
            field = name
            rest = keyed.group(2).strip()
            fields[name] = [rest] if rest else []
        elif field is None:
            remarks.append(line.strip()[:40])
        else:
            fields[field].append(line[bullet.end():].strip() if bullet else line.strip())
    for name, values in list(fields.items()):
        values = [v for v in values if v.strip()]
        notes = [n for n in (_missing_note(v) for v in values) if n]
        if values and len(notes) == len(values):
            missing[name] = notes[0]
            fields[name] = u""
            continue
        kind = (specs.get(name) or {}).get("type")
        fields[name] = values if kind in ("array", "list") else u" ".join(values)
    return {"fields": fields, "missing": missing}


def compose(baseline, units, accepted, source):
    """The draft as it stands: the program's choice, with every accepted unit in its place."""
    import copy
    draft = copy.deepcopy(baseline)
    sections = OrderedDict((item["sec"], item) for item in draft["notes"]["sections"])
    missing = list(draft.get("missing") or [])

    def declare(field, note, keep=False, search=True):
        if not keep:
            missing[:] = [m for m in missing if m.get("field") != field]
        entry = OrderedDict([("field", field), ("kind", "not_reported"), ("note", note)])
        # (an unstated definition is often named in the paper without being given: its words prove nothing)
        looked = re.search(u"(?:查过|检索过?|searched)\\s*[:：]?\\s*([^)）]+)", note, re.I) if search else None
        if looked:
            # '未报告（查过：经费、资助）': the words the model looked for, which the check counts in the paper
            entry["searched"] = [w.strip() for w in re.split(u"[、,，;；/]|\\s+and\\s+", looked.group(1)) if w.strip()][:8]
        missing.append(entry)

    def settle(field):
        missing[:] = [m for m in missing if m.get("field") != field]

    for unit in units:
        content = accepted.get(unit["id"])
        if not content:
            continue
        if unit["kind"] == "section":
            for sec, item in content["sections"].items():
                target = sections.get(sec)
                if target is None:
                    continue
                for key in ("role", "summary", "link"):
                    if item.get(key):
                        target[key] = item[key]
                points = list(item.get("points") or [])
                if target.get("_parts_only"):
                    # a line that cites only the heading of a section without prose says nothing checkable
                    headings = set(target.get("_heading_blocks") or [])
                    points = [p for p in points
                              if not (set(re.findall(u"@(B\\d+)", p)) and set(re.findall(u"@(B\\d+)", p)) <= headings)]
                if points:
                    target["points"] = points
        elif unit["kind"] == "card":
            for name, value in content["card"].items():
                if not is_blank(value):
                    draft["notes"]["card"][name] = value
                    settle("card." + name)
            for name, note in content.get("missing", {}).items():
                draft["notes"]["card"][name] = [] if name in CARD_LIST_FIELDS else u""
                declare("card." + name, note)
            if content.get("conflicts") is not None:
                settle(CONFLICT_FIELD)
                for note in content["conflicts"]:
                    missing.append(OrderedDict([("field", CONFLICT_FIELD), ("kind", "conflict"), ("note", note)]))
            if content.get("unstated") is not None:
                settle(UNSTATED_FIELD)
                for note in content["unstated"]:
                    declare(UNSTATED_FIELD, note, keep=True, search=False)
        elif unit["kind"] == "terms":
            if content["knowledge_points"]:
                draft["notes"]["knowledge_points"] = list(content["knowledge_points"])
        else:
            for name, value in content["fields"].items():
                if not is_blank(value):
                    draft["contract"][name] = value
                    (draft.get("_program_overview") or {}).pop(name, None)
                    settle(name)
            for name, note in content.get("missing", {}).items():
                draft["contract"][name] = u""
                declare(name, note)
    draft["missing"] = missing
    draft["_guided"] = OrderedDict([
        ("plan", [OrderedDict((key, unit[key]) for key in ("id", "kind", "secs", "names") if key in unit) for unit in units]),
        ("units", [unit["id"] for unit in units]),
        ("by_model", [unit["id"] for unit in units if source.get(unit["id"], "").startswith("model")]),
        ("by_program", [unit["id"] for unit in units if not source.get(unit["id"], "").startswith("model")]),
        ("repaired", [unit["id"] for unit in units if source.get(unit["id"]) == "model-repaired"]),
        # handed in by the model with the program's lines unchanged: still the program's choice
        ("confirmed", [unit["id"] for unit in units if source.get(unit["id"]) == "confirmed"]),
    ])
    return draft


def _squeeze(text):
    return u"".join((text or u"").split())


def same_as_program(unit, content, baseline):
    """True when a unit that was handed in adds nothing to the program's choice: every line is the program's.

    A weak model may send the proposal back as it stands. The notes are then still the program's
    selection of sentences, and the result has to say so.
    """
    def within(values, base):
        theirs = set(_squeeze(v) for v in (base if isinstance(base, (list, tuple)) else [base]) if v)
        return all(_squeeze(v) in theirs for v in (values if isinstance(values, (list, tuple)) else [values]) if _squeeze(v))

    if unit["kind"] == "section":
        mine = dict((item["sec"], item) for item in baseline["notes"]["sections"])
        for sec, item in content["sections"].items():
            base = mine.get(sec) or {}
            if not within(item.get("points") or [], base.get("points") or []):
                return False
            if any(_squeeze(item.get(key)) and _squeeze(item.get(key)) != _squeeze(base.get(key)) for key in ("summary", "link")):
                return False
        return True
    if unit["kind"] == "card":
        return all(within(value, baseline["notes"]["card"].get(name)) for name, value in content["card"].items())
    if unit["kind"] == "terms":
        mine = set(_squeeze(p.get("statement")) for p in baseline["notes"]["knowledge_points"] or [])
        return all(_squeeze(p.get("statement")) in mine for p in content["knowledge_points"])
    return all(within(value, baseline["contract"].get(name)) for name, value in content["fields"].items()) \
        and not content.get("missing")


def term_hits(terms, index, limit=4):
    """Places of the paper that hold one of some words, as 'B052.3 sentence': what a model is sent to look at.

    Running text first, sentence by sentence; then tables and captions, where a word may stand in a header.
    """
    lows = [term.lower() for term in ([terms] if isinstance(terms, str) else terms)]
    found = []
    for wanted in (True, False):
        for block in index["blocks"]:
            if (block["type"] in TEXT_TYPES) != wanted or block["type"] == "reference":
                continue
            for number, text, total in _sentences(block):
                if any(low in text.lower() for low in lows):
                    kind = u"" if wanted else (u"（%s）" % block["type"])
                    found.append(u"%s%s %s" % (tag(block, number, total)[2:-1], kind, _clip(text, 150)))
                    if len(found) >= limit:
                        return found
    return found


def unit_paths(unit, draft):
    """Prefixes of the issue paths that belong to a unit in the composed draft."""
    if unit["kind"] == "section":
        order = [item["sec"] for item in draft["notes"]["sections"]]
        return ["notes.sections[%d]" % order.index(sec) for sec in unit["secs"] if sec in order]
    if unit["kind"] == "card":
        return ["notes.card"]
    if unit["kind"] == "terms":
        return ["notes.knowledge_points"]
    return ["contract.%s" % name for name in unit["names"]]


def unit_issues(unit, draft, report, content):
    """What is wrong with a unit as written: the errors of the check in its paths, and what guided mode asks."""
    prefixes = unit_paths(unit, draft)
    issues = [issue for issue in report["errors"] if any(issue["path"].startswith(p) for p in prefixes)]
    issues += [issue for issue in report["warnings"] if issue["code"] == "key_note_unanchored"
               and any(issue["path"].startswith(p) for p in prefixes)]
    if unit["kind"] == "section":
        parts_only = set(item["sec"] for item in draft["notes"]["sections"] if item.get("_parts_only"))
        for sec in unit["secs"]:
            item = content["sections"].get(sec)
            if sec in parts_only:
                continue
            if not item or not item.get("points"):
                issues.append({"code": "unit_no_points", "path": sec, "message": u"%s 没有要点" % sec,
                               "hint": u"在“要点：”下面写 2 到 4 行，每行以“- ”开头、以 [@块号.句号] 结尾"})
            elif TAG_GROUP.search(item.get("summary") or u""):
                issues.append({"code": "unit_summary_anchor", "path": sec, "message": u"%s 的“概括”里带了出处" % sec,
                               "hint": u"概括只写一两句总括，不带 [@…]；出处写在要点里"})
    elif unit["kind"] == "terms" and not content["knowledge_points"]:
        issues.append({"code": "unit_no_points", "path": "terms", "message": u"没有读到知识点",
                       "hint": u"每行一条：- 术语 | 别名 | 类型 | 一句说明 [@块号.句号]"})
    if unit["kind"] in ("card", "fields"):
        # 'not reported', while a word that was looked for stands in the paper: the model is shown the
        # sentences once and decides. It is asked once only ('soft'): a second 'not reported' stands.
        fields = dict((("card." + name) if unit["kind"] == "card" else name, name) for name in content.get("missing") or {})
        found = OrderedDict()
        for issue in report["warnings"]:
            field = issue["path"][len("missing["):-1]
            if issue["code"] == "searched_term_found" and field in fields:
                found.setdefault(field, []).extend(re.findall(u"“([^”]+)”", issue["message"])[:1])
        for field, terms in found.items():
            issues.append({"code": "searched_term_found", "path": "missing[%s]" % field, "soft": True, "field": field,
                           "terms": terms, "message": u"你写的是“未报告”，但查过的词（%s）在原文里出现了" % u"、".join(terms)})
    return issues


def bad_items(unit, draft, issues):
    """Indexes of the points of each section, or the names of card and contract fields, that the issues name."""
    order = [item["sec"] for item in draft["notes"]["sections"]]
    bad = {}
    for issue in issues:
        path = issue["path"]
        found = re.match(r"notes\.sections\[(\d+)\]\.points\[(\d+)\]", path)
        if found:
            bad.setdefault(order[int(found.group(1))], set()).add(int(found.group(2)))
            continue
        found = re.match(r"notes\.sections\[(\d+)\]", path)
        if found:
            bad.setdefault(order[int(found.group(1))], set()).add(-1)
            continue
        found = re.match(r"notes\.card\.(\w+)", path) or re.match(r"contract\.([^.\[]+)", path)
        if found:
            bad.setdefault(found.group(1), set()).add(-1)
            continue
        found = re.match(r"notes\.knowledge_points\[(\d+)\]", path)
        if found:
            bad.setdefault("terms", set()).add(int(found.group(1)))
            continue
        found = re.match(r"missing\[(?:card\.)?([^\]]+)\]", path)
        if found:
            bad.setdefault(found.group(1), set()).add(-1)
        elif path in order:
            bad.setdefault(path, set()).add(-1)
        elif path == "terms":
            bad.setdefault("terms", set()).add(-1)
    return bad


_SENTENCE_PIECE = re.compile(u"[^。！？!?；;]+[。！？!?；;]?(?:\\s*\\[@[^\\]]*\\])*[。！？!?；;]?\\s*")


def fit_to_limit(text, limit, unit):
    """The leading sentences of `text`, anchors kept, that stay inside a length limit; None when not even one does.

    Used when a field is still over its limit after the one retry: the model's own sentences, cut at a sentence
    end, are better than a field left empty (mace v8). Nothing is rewritten.
    """
    from an_verify import measured_length
    from an_draft import strip_tags
    kept = u""
    for piece in _SENTENCE_PIECE.findall(text):
        if not piece.strip():
            continue
        if measured_length(strip_tags(kept + piece), unit) > limit:
            break
        kept += piece
    kept = kept.strip()
    # a cut after a clause ends the text with a full stop: '…不可直接比较；' read as a sentence broken off (Hy 1.5.2)
    end = re.search(u"[；;](\\s*(?:\\[@[^\\]]*\\]\\s*)*)$", kept)
    if end:
        stop = u"。" if cjk_ratio(kept) >= 0.2 else u"."
        kept = kept[:end.start()] + stop + end.group(1).rstrip()
    return kept or None


def keep_valid(unit, content, bad):
    """What is left of a unit when the faulty parts are taken out. Returns (content or None, parts dropped)."""
    dropped = 0
    if unit["kind"] == "section":
        sections = OrderedDict()
        for sec, item in content["sections"].items():
            marks = bad.get(sec, set())
            points = [p for k, p in enumerate(item.get("points") or []) if k not in marks]
            dropped += len(item.get("points") or []) - len(points)
            if -1 in marks and not any(k >= 0 for k in marks):
                item = OrderedDict((k, v) for k, v in item.items() if k not in ("summary",))
            if points:
                kept = OrderedDict(item)
                kept["points"] = points
                sections[sec] = kept
        return ({"sections": sections}, dropped) if sections else (None, dropped)
    if unit["kind"] == "card":
        card = OrderedDict((name, value) for name, value in content["card"].items() if name not in bad)
        dropped = len(content["card"]) - len(card)
        return ({"card": card, "missing": content.get("missing", {})}, dropped) if card or content.get("missing") else (None, dropped)
    if unit["kind"] == "terms":
        marks = bad.get("terms", set())
        points = [p for k, p in enumerate(content["knowledge_points"]) if k not in marks]
        return ({"knowledge_points": points}, len(marks)) if points else (None, len(marks))
    fields = OrderedDict((name, value) for name, value in content["fields"].items() if name not in bad)
    dropped = len(content["fields"]) - len(fields)
    return ({"fields": fields, "missing": content.get("missing", {})}, dropped) if fields or content.get("missing") else (None, dropped)


def recap(draft, limit=2600):
    """What the notes hold so far, section by section: the material for the card and for an overview."""
    lines = []
    for item in draft["notes"]["sections"]:
        lines.append(u"%s %s：%s" % (item["sec"], _clip(item.get("title") or u"", 30), item.get("summary") or item.get("role") or u""))
        for point in item.get("points") or []:
            lines.append(u"  - %s" % _clip(point, 200))
    text = u"\n".join(lines)
    return text if len(text) <= limit else text[:limit] + u"\n  …"


def has_anchor(text):
    return bool(TAG_GROUP.search(text or u""))


def plain(text):
    return strip_tags(text or u"").strip()
