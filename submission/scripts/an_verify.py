# -*- coding: utf-8 -*-
"""AnchorNote checks: resolve anchor tags to verbatim quotes and test the notes against the source.

What a program can decide is decided here: whether a cited block exists, which sentence a quote is,
whether the numbers of a note occur in its evidence, whether every contract field is filled or
declared missing, whether section notes follow the paper's order, whether knowledge points repeat.
What needs a reader (is the paraphrase faithful?) is listed as needing human confirmation.
Standard library only.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import OrderedDict

from an_common import cjk_ratio, is_blank, is_placeholder, norm_match
from an_draft import DIRECTIVES  # noqa: E402
from an_draft import (CARD_FIELDS, MAPPABLE, MISSING_KINDS, TAG_GROUP, directive_of, envelope_directive,
                      is_directive, left_out_by_map, normalize_kind, parse_tag_group, resolve_section_ref,
                      strip_tags, walk_strings)
from an_index import READABLE_TYPES, block_map, note_sections, page_label, section_map, short_title

_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_NUM_STRICT = re.compile(r"(?<![A-Za-z_\d.])(\d+(?:\.\d+)?)(?!\d|\.\d)(\s?[%％‰])?")
_NUM_LOOSE = re.compile(r"\d+(?:\.\d+)?")
_LIST_PREFIX = re.compile(u"^\\s*[（(]?\\d{1,2}[.)、）]\\s+")
_SEC_REF = re.compile(u"[§¶]\\s*\\d+(?:\\.\\d+)*|\\bS\\d+\\b|\\bB\\d{3,5}(?:\\.\\d+)?\\b|\\bE\\d+\\b"
                      # a reference to a part of the paper is no value: '5.1 节', 'Section 5.3.2', 'Table 13', 'Eq. (14)'
                      u"|第?\\s*\\d+(?:\\.\\d+)*\\s*[节章]"
                      u"|\\b(?:Sections?|Sec\\.|Chapters?|Appendix|Fig(?:ure)?s?\\.?|Tables?|Tab\\.|Eqs?\\.?|Equations?)\\s*\\(?\\d+(?:\\.\\d+)*\\)?"
                      u"|[图表式]\\s*[（(]?\\d+(?:[.-]\\d+)?[）)]?"
                      u"|\\b\\d+\\.\\d+\\.\\d+(?:\\.\\d+)*\\b", re.I)
_DERIVED = re.compile(u"推算|估算|换算|折合|约合|derived|computed|calculated by the reader|读者计算", re.I)
_WORD = re.compile(r"[A-Za-z][A-Za-z\-]{3,}")
_STOP = set("""this that with from have been were which their there these those into than then also such
using used based between through within while where when over under more most some other only both each
many much very about after before against among paper study work results result method methods show shows
shown figure table section data model models""".split())
NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
    "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
    "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18", "nineteen": "19", "twenty": "20",
    "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80",
    "ninety": "90", "hundred": "100", "thousand": "1000",
}
_CN_DIGITS = {u"一": 1, u"二": 2, u"两": 2, u"三": 3, u"四": 4, u"五": 5, u"六": 6, u"七": 7, u"八": 8, u"九": 9}
_CN_NUM = re.compile(u"[一二两三四五六七八九十百千]{1,6}")

# Direction words, for a coarse check that a note does not say 'rises' where its evidence says 'falls'.
# Only words with one clear direction are listed; 'loss', 'reduced-order', 'low' and the like are left out.
_UP = re.compile(
    u"\\b(?:increas(?:e|es|ed|ing)|ris(?:e|es|ing)|rose|higher|improv(?:e|es|ed|ing|ement)|enhanc(?:e|es|ed|ing)|"
    u"grow(?:s|ing|th)?|grew|larger|greater|exceed(?:s|ed)?|outperform(?:s|ed)?|boost(?:s|ed)?|rais(?:e|es|ed)|"
    u"faster|accelerat(?:e|es|ed))\\b|"
    u"提高|升高|上升|增加|增大|增长|提升|升至|高于|更高|优于|改善|增强|超过|加快|上涨", re.I)
_DOWN = re.compile(
    u"\\b(?:decreas(?:e|es|ed|ing)|declin(?:e|es|ed|ing)|drop(?:s|ped|ping)?|fall(?:s|ing)?|fell|lower|"
    u"reduc(?:e|es|ed|ing|tion)|worse|degrad(?:e|es|ed|ation)|smaller|hurt(?:s)?|diminish(?:es|ed)?|"
    u"suppress(?:es|ed)?|inhibit(?:s|ed)?|slower|deteriorat(?:e|es|ed))\\b|"
    u"降低|下降|减少|减小|降至|低于|更低|劣于|变差|恶化|削弱|减弱|抑制|减慢|不及|下跌", re.I)


def direction_conflict(statement, evidence):
    """('up', 'down') when the note only speaks of a rise and its evidence only of a fall, or the reverse."""
    note_up = _UP.findall(statement)
    note_down = _DOWN.findall(statement)
    ev_up = _UP.findall(evidence)
    ev_down = _DOWN.findall(evidence)
    if note_up and not note_down and ev_down and not ev_up:
        return note_up[0], ev_down[0]
    if note_down and not note_up and ev_up and not ev_down:
        return note_down[0], ev_up[0]
    return None


MACHINE_CHECKED = [
    u"合同字段是否齐备（非空或已声明缺失）",
    u"锚点指向的块与句是否存在",
    u"引文是否为原文逐字内容（由程序从索引复制）",
    u"笔记中的数值是否出现在所引证据中",
    u"章节摘要（不带锚点）里的数值是否出现在该章节的原文中",
    u"带篇幅上限的合同字段去掉锚点后是否超限",
    u"笔记与证据句的升降、高低方向词是否相反（粗查，仅提示）",
    u"章节笔记是否按论文自身章节顺序并覆盖主要章节",
    u"知识点术语是否重复",
    u"声明“未报告”的检索词在全文中的命中数",
]
NEEDS_HUMAN = [
    u"转述是否忠实于引文的含义（程序只核对数值、位置和方向词，不判断语义）",
    u"结论的适用范围是否被夸大（例如把特定条件下的结果写成普遍结论）",
    u"标为【读者推断】的局限与前提是否合理",
    u"章节之间承接关系（link）的表述",
    u"小于等于 12 的整数（如“3 种催化剂”）未做数值核对",
]


def _norm_number(token):
    token = token.replace(",", "")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
        if token.startswith("."):
            token = "0" + token
        return token or "0"
    return str(int(token)) if token.isdigit() else token


_SUPERSCRIPTS = re.compile(u"[\u2070\u00b9\u00b2\u00b3\u2074-\u2079\u207a\u207b]+")
_SUPER_PLAIN = dict(zip(u"\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207a\u207b", u"0123456789+-"))


def _prep(text):
    """Text ready for number matching.

    A raised run is written '^…' in the reading copy ('10^5', 'cm^−1'). A note may write the same
    power with superscript characters ('10⁵'): these become the '^' form first, because plain
    normalization would turn '10⁵' into '105', a number that is nowhere in the paper.
    """
    text = _SUPERSCRIPTS.sub(lambda m: "^" + "".join(_SUPER_PLAIN[ch] for ch in m.group(0)), text or "")
    text = unicodedata.normalize("NFKC", text)
    return _THOUSANDS.sub("", text)


def statement_numbers(text):
    """Numbers a note states and that must occur in its evidence. Returns [(normal form, as written)].

    Left out on purpose: integers up to 12 without a percent sign (counts such as '3 datasets'),
    list numbering, section and block references, and digits glued to letters (CO2, v1.1).
    """
    text = strip_tags(text)
    text = _SEC_REF.sub(" ", _prep(text))
    text = _LIST_PREFIX.sub("", text)
    found = []
    seen = set()
    for match in _NUM_STRICT.finditer(text):
        raw = match.group(1)
        percent = bool(match.group(2))
        norm = _norm_number(raw)
        if "." not in raw and not percent and len(norm) <= 2 and int(norm) <= 12:
            continue
        if norm not in seen:
            seen.add(norm)
            found.append((norm, raw + ("%" if percent else "")))
    return found


_SPACED_THOUSANDS = re.compile(r"(?<![\d.])\d{1,3}(?:, \d{3})+(?![\d.])")


def evidence_numbers(text):
    """Every number that occurs in evidence text, in normal form, plus digits for number words."""
    prepared = _prep(text)
    numbers = set(_norm_number(tok) for tok in _NUM_LOOSE.findall(prepared))
    for spaced in _SPACED_THOUSANDS.findall(prepared):
        # PDF extraction can leave a space inside '1,000'; the joined value counts as well
        numbers.add(_norm_number(spaced.replace(", ", "")))
    low = prepared.lower()
    for word, digits in NUMBER_WORDS.items():
        if word in low and re.search(r"\b%s\b" % word, low):
            numbers.add(digits)
    for token in _CN_NUM.findall(prepared):
        value = _cn_value(token)
        if value is not None:
            numbers.add(str(value))
    return numbers


def _cn_value(token):
    """Value of a simple Chinese numeral such as 十一, 二十, 三百."""
    total = 0
    current = 0
    for ch in token:
        if ch in _CN_DIGITS:
            current = _CN_DIGITS[ch]
        elif ch == u"十":
            total += (current or 1) * 10
            current = 0
        elif ch == u"百":
            total += (current or 1) * 100
            current = 0
        elif ch == u"千":
            total += (current or 1) * 1000
            current = 0
        else:
            return None
    total += current
    return total if total > 0 else None


def _terms(text):
    return set(w.lower() for w in _WORD.findall(text) if w.lower() not in _STOP)


def _bigrams(text):
    chars = [ch for ch in text if u"\u4e00" <= ch <= u"\u9fff"]
    return set(chars[i] + chars[i + 1] for i in range(len(chars) - 1))


def _sentence(block, number):
    sents = block.get("sents") or [[0, len(block["text"])]]
    if number < 1 or number > len(sents):
        return None
    start, end = sents[number - 1]
    return block["text"][start:end].strip()


def choose_sentences(block, segment):
    """Sentences of a block that best support a statement. Returns ([numbers], how)."""
    sents = block.get("sents") or [[0, len(block["text"])]]
    if len(sents) <= 1:
        return [1], "whole"
    seg_numbers = set(n for n, _ in statement_numbers(segment)) | (evidence_numbers(strip_tags(segment)) - set(
        str(i) for i in range(0, 13)))
    seg_terms = _terms(segment)
    seg_grams = _bigrams(segment)
    scored = []
    for i in range(1, len(sents) + 1):
        text = _sentence(block, i)
        numbers = evidence_numbers(text)
        score = 3.0 * len(seg_numbers & numbers) + len(seg_terms & _terms(text)) + 0.5 * len(seg_grams & _bigrams(text))
        scored.append((score, -i, i, numbers))
    scored.sort(reverse=True)
    best = scored[0]
    if best[0] <= 0:
        return [1], "auto_weak"
    chosen = [best[2]]
    covered = set(best[3])
    remaining = seg_numbers - covered
    for score, _, i, numbers in scored[1:]:
        if remaining and remaining & numbers and len(chosen) < 3:
            chosen.append(i)
            remaining -= numbers
    return sorted(chosen), "auto"


# a number that decides a finding: a percentage, a decimal, or a figure with a sign of comparison
_DECISIVE = re.compile(u"\\d+(?:\\.\\d+)?\\s?%|\\d+\\.\\d+|[<>≤≥±]\\s?\\d+(?:\\.\\d+)?")
_PAPER_TEXT = {}


def _paper_text(index):
    """The readable text of the paper in the form used to compare wording, built once per index."""
    key = id(index)
    if key not in _PAPER_TEXT:
        _PAPER_TEXT.clear()
        text = norm_match(" ".join(b["text"] for b in index["blocks"] if b["type"] in READABLE_TYPES))
        _PAPER_TEXT[key] = (text, re.sub(r"[\s\-_]+", "", text))
    return _PAPER_TEXT[key]


def _paper_cjk(index):
    return cjk_ratio(_paper_text(index)[0][:20000])


def _in_paper(name, index):
    """Whether the paper writes this term: as a whole, or word by word.

    Lenient on purpose, because a warning costs the model a round: 'mass transfer limitation' counts as
    written by a paper that says 'no longer limited by mass transfer' (every word occurs, by its first
    five letters), and a Chinese term counts when most of its character pairs occur. What is left are
    terms with a word the paper does not hold at all.
    """
    plain = norm_match(str(name))
    wanted = re.sub(r"[\s\-_]+", "", plain)
    if len(wanted) < 2:
        return True
    text, squeezed = _paper_text(index)
    if wanted in squeezed or (wanted.endswith("s") and wanted[:-1] in squeezed):
        return True
    han = [ch for ch in wanted if u"\u4e00" <= ch <= u"\u9fff"]
    if len(han) >= 0.5 * len(wanted):
        pairs = [wanted[i:i + 2] for i in range(len(wanted) - 1)]
        return bool(pairs) and sum(1 for pair in pairs if pair in squeezed) >= 0.6 * len(pairs)
    words = [w for w in re.findall(r"[a-z0-9]+", plain) if len(w) >= 3]
    return bool(words) and all(w[:5] in text for w in words)


_LAYOUT_NOISE = re.compile(u"[\\^\ufffd∑∏√∫∂]|[\u2200-\u22ff]{2,}")


class EvidenceBook(object):
    """Evidence entries in order of first use; one entry per block and sentence set."""

    def __init__(self, index):
        self.index = index
        self.blocks = block_map(index)
        self.sections = section_map(index)
        self.entries = OrderedDict()
        self.floats = self._float_homes(index)

    def _float_homes(self, index):
        """For each block of a figure or table: (label, section that discusses it) when the text of the section
        it is printed in does not name it (mace: Figure 2 printed in 5.2, discussed in 5.1)."""
        from an_guide import _float_blocks, float_owners
        try:
            plan = set(s["id"] for s in note_sections(index, appendix=True))
            named, printed = float_owners(index, plan)
        except (KeyError, TypeError, ValueError):
            return {}
        homes = {}
        for (doc, label), at in printed.items():
            caption = index["blocks"][at]
            talk = named.get((doc, label)) or []
            here = caption.get("sec")
            while here and here not in plan:
                here = (self.sections.get(here) or {}).get("parent")
            if talk and here not in talk and talk[0] in self.sections:
                for block in _float_blocks(index["blocks"], at):
                    homes[block["id"]] = (label, self.sections[talk[0]])
        return homes

    def add(self, block_id, sentences, path, how):
        key = (block_id, tuple(sentences))
        entry = self.entries.get(key)
        if entry is None:
            entry = {"ref": "E%d" % (len(self.entries) + 1), "block": block_id, "sentences": list(sentences),
                     "used_in": [], "selected_by": how, "numbers": "n/a"}
            self.entries[key] = entry
        if path not in entry["used_in"]:
            entry["used_in"].append(path)
        return entry

    def extend(self, entry, sentence):
        """Add a sentence to an entry (the number check found the figure in a neighbouring sentence)."""
        old_key = (entry["block"], tuple(entry["sentences"]))
        new_sents = sorted(set(entry["sentences"]) | set([sentence]))
        new_key = (entry["block"], tuple(new_sents))
        if new_key in self.entries and self.entries[new_key] is not entry:
            return self.entries[new_key]
        if old_key in self.entries:
            del self.entries[old_key]
        entry["sentences"] = new_sents
        self.entries[new_key] = entry
        return entry

    def quote(self, entry):
        block = self.blocks[entry["block"]]
        parts = [_sentence(block, n) or "" for n in entry["sentences"]]
        sep = "\n" if block["type"] in ("table", "figtext") else " "
        return sep.join(p for p in parts if p)

    def locator(self, entry):
        block = self.blocks[entry["block"]]
        section = self.sections.get(block["sec"])
        home = self.floats.get(block["id"])
        if home:
            section = home[1]       # a float stands under the section that discusses it, not where it was printed
        parts = []
        page = page_label(block)
        if page:
            parts.append(page.replace("p", "p.", 1) if page.startswith("p") else page)
        if section is not None and section["kind"] != "front":
            parts.append(u"§%s" % (section["num"] if section.get("num") else short_title(section["title"])))
        if home and not block.get("label"):
            parts.append(home[0])
        if block.get("label"):
            parts.append(block["label"])
        elif block["type"] in ("table", "figtext", "equation", "footnote", "title", "heading", "code"):
            parts.append(block["type"])
        elif block.get("para"):
            parts.append(u"¶%d" % block["para"])
        total = len(block.get("sents") or [])
        if total > 1 and block["type"] not in ("heading", "title"):
            sents = entry["sentences"]
            unit = "row" if block["type"] in ("table", "figtext") else "s"
            if len(sents) == 1:
                parts.append("%s%d" % (unit, sents[0]))
            elif sents == list(range(sents[0], sents[-1] + 1)):
                parts.append("%s%d-%d" % (unit, sents[0], sents[-1]))
            else:
                parts.append(unit + ",".join(str(n) for n in sents))
        return " ".join(parts)

    def short_locator(self, entry):
        """Page (or source line) only, for fields with a length limit; the full locator is in the table."""
        page = page_label(self.blocks[entry["block"]])
        if not page:
            return ""
        return page.replace("p", "p.", 1) if page.startswith("p") else page

    def table(self, quote_limit=700):
        """The evidence table for result.json."""
        rows = []
        multi = len(self.index["documents"]) > 1
        files = dict((d["doc"], d["file"]) for d in self.index["documents"])
        for entry in self.entries.values():
            block = self.blocks[entry["block"]]
            section = self.sections.get(block["sec"])
            quote = self.quote(entry)
            row = OrderedDict()
            row["ref"] = entry["ref"]
            row["locator"] = self.locator(entry)
            if multi:
                row["document"] = files.get(block["doc"])
            row["page"] = block.get("page")
            if block.get("page_end") and block["page_end"] != block.get("page"):
                row["page_end"] = block["page_end"]
            if block.get("line"):
                row["source_line"] = block["line"]
            home = self.floats.get(block["id"])
            row["section"] = home[1]["title"] if home else (section["title"] if section is not None else None)
            if home and section is not None:
                row["printed_in"] = section["title"]
            row["paragraph"] = block.get("para")
            row["block"] = entry["block"]
            row["sentences"] = entry["sentences"]
            row["type"] = block["type"]
            if block.get("label"):
                row["label"] = block["label"]
            if block.get("boxes"):
                # where the block of the quote stands: [page, x0, y0, x1, y1] per part, page units, origin top left
                row["bbox"] = block["boxes"]
            row["quote"] = quote if len(quote) <= quote_limit else quote[:quote_limit].rstrip() + u"…"
            if len(quote) > quote_limit:
                # the text before the ellipsis is the source text; the rest is in source_blocks.txt
                row["quote_truncated"] = True
                row["quote_chars"] = len(quote)
            # a sentence carrying formula characters lost their layout too (zh-novelty E33: a sum read as noise)
            noisy = block["type"] not in ("equation", "table") and bool(_LAYOUT_NOISE.search(quote))
            row["verbatim"] = block["type"] not in ("equation", "table") and not noisy
            if not row["verbatim"]:
                # the text layer of a formula loses its structure, and table cells are joined with ' | '
                row["quote_note"] = (u"表格按行读出，单元格之间以 | 分隔，不是页面排版" if block["type"] == "table"
                                     else u"公式的文字层：分式、根号、求和与上下标的结构没有保留，与页面上的公式不同")
            row["numbers_check"] = entry["numbers"]
            row["sentence_selected_by"] = entry["selected_by"]
            if block.get("ocr"):
                row["from_ocr"] = True
            row["used_in"] = entry["used_in"]
            rows.append(row)
        return rows


# ----------------------------------------------------------------------------- does the cited block hold the statement?

_SUPPORT_STOP = set("""a an the of and or to in on at by for with from as is are was were be been it its this that these
those we our their not no but if than so such can may will has have had also only both each all any some more most
very about after before between through within while where when which over under into using used use based via per
et al etc vs fig figure table section eq paper study work result results method methods show shows shown data model
models respectively however thus""".split())
_SUPPORT_RUN = re.compile(r"[A-Za-z0-9]+(?:[-_/.+'][A-Za-z0-9]+)*")
_SUPPORT_NUM = re.compile(r"(?<![A-Za-z_\d.])\d+(?:\.\d+)?(?!\d|\.\d)")
_SUPPORT_GREEK = re.compile(u"[\u0391-\u03a9\u03b1-\u03c9\u00c5]")
_SUPPORT_CJK = re.compile(u"[\u3400-\u4dbf\u4e00-\u9fff]{2,}")
_SUPPORT_TYPES = ("abstract", "para", "list", "caption", "table", "equation", "footnote", "code", "figtext")
_LABEL = re.compile(u"^\\s*【[^】]{1,12}】")


def support_features(text, strict=False):
    """What a statement and a block can share whatever language each is written in, as a set of tokens.

    Numbers by value ('n:3.5'), Latin words and acronyms in lower case without a plural s ('w:mace'),
    Greek letters ('g:η') and, for text in Chinese, every pair of neighbouring characters ('c:误差').
    Words that say nothing are left out; `strict` (the side of the statement) also leaves out the
    whole numbers up to 12, which count things and name sections.
    """
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(u"[\u2010-\u2015\u2212]", "-", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    out = set()
    for num in _SUPPORT_NUM.findall(text):
        if strict and "." not in num and int(num) <= 12:
            continue
        out.add("n:" + (num.rstrip("0").rstrip(".") if "." in num else str(int(num))))
    for run in _SUPPORT_RUN.findall(text):
        for part in re.split(r"[-_/.+']", run):
            low = part.lower()
            if not re.search("[A-Za-z]", part) or low in _SUPPORT_STOP or len(part) < 2 \
                    or (len(part) == 2 and part.islower()):
                continue
            if len(low) > 3 and low.endswith("s") and not low.endswith("ss"):
                low = low[:-1]
            out.add("w:" + low)
    out.update("g:" + ch for ch in _SUPPORT_GREEK.findall(text))
    for run in _SUPPORT_CJK.findall(text):
        out.update("c:" + run[i:i + 2] for i in range(len(run) - 1))
    return out


class Support(object):
    """Whether the blocks a statement cites hold what the statement names.

    Only features that occur somewhere in the paper count, so a note in Chinese on a paper in English
    is judged by the Latin words, numbers and symbols it keeps, and a translated term is ignored. A
    feature weighs more the fewer blocks hold it. `check` returns a finding when the statement has two
    such features or more, the cited blocks hold a tenth of their weight at most, and some other
    block holds half or more; otherwise None. `judgeable` says whether there was enough to compare.
    """

    def __init__(self, index):
        self.feats = OrderedDict()
        self.skip = set()
        for block in index.get("blocks") or []:
            if block.get("type") in _SUPPORT_TYPES:
                self.feats[block["id"]] = support_features(block.get("text") or "")
            if block.get("type") == "equation" or block.get("ocr"):
                self.skip.add(block["id"])  # the text of a formula or of a scanned page is not reliable
        self.df = {}
        for feats in self.feats.values():
            for token in feats:
                self.df[token] = self.df.get(token, 0) + 1

    def weights(self, statement):
        count = float(len(self.feats))
        return dict((token, math.log(1.0 + count / self.df[token]))
                    for token in support_features(statement, strict=True) if self.df.get(token))

    def judgeable(self, statement, cited):
        return len(self.weights(statement)) >= 2 and not any(block in self.skip for block in cited)

    def check(self, statement, cited):
        weight = self.weights(statement)
        if len(weight) < 2 or any(block in self.skip for block in cited):
            return None
        total = sum(weight.values())
        held = set()
        for block in cited:
            held |= self.feats.get(block, set())
        in_cited = sum(w for token, w in weight.items() if token in held) / total
        best, where = 0.0, None
        for block, feats in self.feats.items():
            if block in cited:
                continue
            share = sum(w for token, w in weight.items() if token in feats) / total
            if share > best:
                best, where = share, block
        if in_cited <= 0.10 and best >= 0.50:
            return {"in_cited": round(in_cited, 2), "better_block": where, "better_share": round(best, 2),
                    "tokens": sorted(weight, key=lambda token: -weight[token])}
        return None


def _issue(code, path, message, hint=None):
    out = OrderedDict([("code", code), ("path", path), ("message", message)])
    if hint:
        out["hint"] = hint
    return out


def _find_number(norm, index, limit=3):
    """Blocks and sentences where a number occurs, for the hint of a failed check."""
    hits = []
    for block in index["blocks"]:
        if block["type"] not in READABLE_TYPES:
            continue
        if norm not in evidence_numbers(block["text"]):
            continue
        sents = block.get("sents") or [[0, len(block["text"])]]
        for i in range(1, len(sents) + 1):
            if norm in evidence_numbers(_sentence(block, i) or ""):
                hits.append("%s.%d" % (block["id"], i) if len(sents) > 1 else block["id"])
                break
        if len(hits) >= limit:
            break
    return hits


def term_matcher(term):
    """A function that tells whether a text contains a search term.

    Matching ignores case. A term of up to four ASCII letters or digits must stand as a whole word,
    so 'NCT' does not match inside 'function'; longer terms and Chinese terms match as substrings,
    so 'catalys' finds both 'catalyst' and 'catalysis'.
    """
    needle = norm_match(term)
    if not needle:
        return lambda text: False
    if len(needle) <= 4 and re.match(r"^[a-z0-9]+$", needle):
        pattern = re.compile(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(needle))
        return lambda text: bool(pattern.search(norm_match(text)))
    return lambda text: needle in norm_match(text)


def count_term(term, index):
    """How many readable blocks contain a search term, with the first block ids."""
    matches = term_matcher(term)
    hits = [block["id"] for block in index["blocks"] if block["type"] in READABLE_TYPES and matches(block["text"])]
    return len(hits), hits[:5]


_LIMIT = re.compile(u"(\\d{2,5})\\s*(?:个)?\\s*(字符|字(?![段体母典节])|词(?![汇条典表])|words?\\b|characters?\\b|chars?\\b)",
                    re.I)
# wording that makes the number a ceiling rather than a rough target
_HARD_LIMIT = re.compile(u"以内|之内|以下|不超过|不多于|不得超过|最多|至多|上限|within|at most|no more than|"
                         u"not exceed|up to|maximum|max\\.?|≤|<=", re.I)
_CLAIM = re.compile(u"最优|最好|最高|最低|优于|超过|持平|领先|首次|显著|state-of-the-art|outperform|best|"
                    u"superior|significant", re.I)


# references to other parts of the paper ('第 3.1 节', 'Table 13', '式 (15)'): their numbers are not data
_CROSS_REF = re.compile(
    u"第?\\s*\\d+(?:\\.\\d+)*\\s*(?:节|章|小节|部分)"
    u"|(?:Sections?|Sec\\.?|Chapters?|Appendix|Tables?|Tab\\.?|Figures?|Figs?\\.?|Eqs?\\.?|Equations?|Steps?|"
    u"图|表|式|公式|附录|步骤)\\s*[（(]?\\s*[A-Z]?\\d+(?:\\.\\d+)*[a-z]?\\s*[)）]?", re.I)


def length_limit(spec):
    """(limit, unit, hard) when a contract field states a length limit in its description, else None.

    `hard` is true for a ceiling ('300 字以内', 'at most 200 words') and false for a target ('约 300 字').
    """
    description = spec.get("description") if spec else None
    if not isinstance(description, str):
        return None
    match = _LIMIT.search(description)
    if not match:
        return None
    unit = "words" if match.group(2).lower().startswith(("word", u"词")) else "chars"
    return int(match.group(1)), unit, bool(_HARD_LIMIT.search(description))


def measured_length(text, unit):
    if unit == "words":
        return len(text.split())
    # a reader counts the characters as printed, a space between words included (mace: 328 against 300)
    return len(" ".join(text.split()))


KEY_NOTE = re.compile(r"^notes\.(card\.|sections\[\d+\]\.points|knowledge_points\[\d+\]\.statement)")
SOFT_NOTE = re.compile(r"^notes\.sections\[\d+\]\.(summary|role|link|title|sec)$|^notes\.knowledge_points\[\d+\]\."
                       r"(term|type|aliases)")


def verify(draft, index, case, shown=None):
    """Check a merged draft against the index. Returns the report used by `check` and `finalize`."""
    errors = []
    warnings = []
    changes = []
    unread = []
    book = EvidenceBook(index)
    blocks = book.blocks
    sections = book.sections
    renders = {}
    stats = {"strings": 0, "tag_groups": 0, "refs": 0, "refs_bad": 0, "numbers_checked": 0, "numbers_ok": 0,
             "numbers_extended": 0, "numbers_failed": 0, "numbers_derived": 0, "key_notes": 0,
             "key_notes_anchored": 0, "support_judged": 0, "support_weak": 0, "support_unjudged": 0}
    support = Support(index)
    contract = draft.get("contract") or {}
    notes = draft.get("notes") or {}
    missing_list = draft.get("missing") or []
    missing = OrderedDict()   # the first declaration of each field, to tell whether a field is declared
    declarations = []         # every declaration, in the order written: one field may carry several
    for item in missing_list:
        field = str(item.get("field", "")).strip()
        kind = normalize_kind(item.get("kind"))
        if kind is None:
            errors.append(_issue("missing_kind", "missing[%s]" % field,
                                 u"missing 声明的 kind 无效：%r" % item.get("kind"),
                                 u"kind 取值：%s" % ", ".join(MISSING_KINDS.keys())))
            kind = "cannot_determine"
        searched = []
        for term in item.get("searched") or []:
            count, where = count_term(str(term), index)
            searched.append(OrderedDict([("term", str(term)), ("hits", count), ("blocks", where)]))
            if count and kind == "not_reported":
                warnings.append(_issue("searched_term_found", "missing[%s]" % field,
                                       u"声明未报告，但检索词 “%s” 在原文命中 %d 处（%s）" % (term, count, ", ".join(where)),
                                       u"先读这些块；确属无关则在 note 里说明，否则改为填写并加锚点"))
        if kind == "not_reported" and searched and not any(s["hits"] for s in searched):
            # a search that cannot hit proves nothing: Chinese words in an English paper, or the reverse
            paper_cjk = _paper_cjk(index)
            terms_cjk = [cjk_ratio(s["term"]) >= 0.5 for s in searched]
            if (paper_cjk < 0.05 and all(terms_cjk)) or (paper_cjk > 0.5 and not any(terms_cjk)):
                warnings.append(_issue(
                    "searched_other_script", "missing[%s]" % field,
                    u"检索词（%s）与论文不是同一种文字，命中 0 处不能说明原文没有" % u"、".join(s["term"] for s in searched[:4]),
                    u"用论文的语言再 find 一次，把那些词写进 searched"))
        if kind == "not_reported" and not searched and field != "notes.unstated":
            warnings.append(_issue("missing_no_search", "missing[%s]" % field,
                                   u"声明未报告但未列出检索词（searched）",
                                   u"用 find 检索相关词后把词写进 searched，程序会记录命中数"))
        declaration = OrderedDict([("field", field), ("kind", kind), ("label", MISSING_KINDS[kind]),
                                   ("note", str(item.get("note") or "").strip()), ("searched", searched)])
        declarations.append(declaration)
        missing.setdefault(field, declaration)

    def declared(path):
        for cand in (path, path.replace("notes.", "", 1), path.replace("contract.", "", 1)):
            if cand in missing:
                return missing[cand]
        base = re.sub(r"\[\d+\]$", "", path)
        for cand in (base, base.replace("notes.", "", 1), base.replace("contract.", "", 1)):
            if cand in missing:
                return missing[cand]
        return None

    # ---- anchors and numbers in every string of contract and notes
    for root_name, root in (("contract", contract), ("notes", notes)):
        for path, text, _ in walk_strings(root, root_name):
            if is_directive(text):
                continue
            stats["strings"] += 1
            groups = list(TAG_GROUP.finditer(text))
            is_key = bool(KEY_NOTE.match(path))
            if is_key and text.strip() and not is_placeholder(text):
                stats["key_notes"] += 1
                if groups:
                    stats["key_notes_anchored"] += 1
            if not groups:
                continue
            spans = []
            prev_end = 0
            clusters = []
            for match in groups:
                between = text[prev_end:match.start()]
                if clusters and not re.search(u"[A-Za-z0-9\u4e00-\u9fff]", between):
                    clusters[-1]["matches"].append(match)
                else:
                    clusters.append({"segment": between, "matches": [match]})
                prev_end = match.end()
            for cluster in clusters:
                segment = cluster["segment"]
                entries = []
                for match in cluster["matches"]:
                    stats["tag_groups"] += 1
                    refs_out = []
                    for number, first, last in parse_tag_group(match.group(1)):
                        stats["refs"] += 1
                        block_id = None
                        for width in (3, 4, 5):
                            cand = "B%0*d" % (width, number)
                            if cand in blocks:
                                block_id = cand
                                break
                        if block_id is None:
                            stats["refs_bad"] += 1
                            errors.append(_issue("anchor_unknown_block", path,
                                                 u"锚点 B%03d 不存在（索引共 %d 块）" % (number, len(blocks)),
                                                 u"用 show/find 确认块号后改正"))
                            continue
                        block = blocks[block_id]
                        total = len(block.get("sents") or [1])
                        if block["type"] == "reference":
                            warnings.append(_issue("anchor_reference_entry", path,
                                                   u"%s 是参考文献条目，不是论文正文证据" % block_id))
                        elif block["type"] == "equation":
                            # the text layer of a formula loses fractions, roots and scripts: a cube
                            # root over a fraction arrives as '1 − 3 N ∗(N −1) 2L'
                            warnings.append(_issue(
                                "anchor_equation", path,
                                u"%s 是公式块：文字层常丢失分式、根号和上下标的结构，照它转述的公式可能是错的" % block_id,
                                u"结构读得全才写出公式；读不全时用文字说明各部分算什么，注明“文字层缺失结构，精确形式需看原文版面”；解释它的正文句也作出处"))
                        elif block["type"] in ("heading", "title"):
                            warnings.append(_issue("anchor_heading", path,
                                                   u"%s 是标题，标题不是论断的证据" % block_id,
                                                   u"改引标题下说明这件事的正文句"))
                        if first is None:
                            sentences, how = choose_sentences(block, segment)
                        else:
                            if first < 1 or last > total or first > last:
                                stats["refs_bad"] += 1
                                errors.append(_issue("anchor_sentence_range", path,
                                                     u"%s 只有 %d 句，锚点写的是 %s" % (
                                                         block_id, total,
                                                         first if first == last else "%s-%s" % (first, last)),
                                                     u"句号见阅读稿中的 {n} 标记；不确定就只写块号"))
                                continue
                            sentences, how = list(range(first, last + 1)), "explicit"
                        if shown is not None and block_id not in shown and block_id not in unread:
                            unread.append(block_id)
                        entry = book.add(block_id, sentences, path, how)
                        entries.append(entry)
                        refs_out.append(entry)
                    spans.append((match.start(), match.end(), refs_out))
                # direction words of the statement against its evidence (a coarse check, warning only)
                if entries and len(strip_tags(segment)) <= 400:
                    conflict = direction_conflict(strip_tags(segment), " ".join(book.quote(e) for e in entries))
                    if conflict:
                        warnings.append(_issue(
                            "direction_mismatch", path,
                            u"方向词可能相反：笔记写“%s”，证据句写“%s”（%s）" % (
                                conflict[0], conflict[1], ", ".join(e["block"] for e in entries)),
                            u"对照证据句核对升降、高低的方向；若只是换了比较的主语，可忽略"))
                # The words of the statement against the blocks it cites: an anchor that exists can still
                # point at the wrong place, and a statement without numbers is checked by nothing else.
                # Only the notes are judged. A summary written straight into a contract field speaks
                # about the whole paper in the words of its abstract and may cite any place that bears
                # it out: on three finished runs the rule fired once each there, and never in the notes.
                if entries and root_name == "notes":
                    said = _LABEL.sub("", strip_tags(segment))
                    point = re.match(r"^notes\.knowledge_points\[(\d+)\]\.statement$", path)
                    if point:
                        # the subject of a knowledge point stands in its term, not in its statement
                        items = notes.get("knowledge_points") if isinstance(notes, dict) else None
                        item = items[int(point.group(1))] if isinstance(items, list) and int(point.group(1)) < len(items) else {}
                        if isinstance(item, dict):
                            names = [item.get("term")] + list(item.get("aliases") or [] if isinstance(item.get("aliases"), list) else [])
                            said = " ".join(str(n) for n in names if n) + " " + said
                    cited = [entry["block"] for entry in entries]
                    if not support.judgeable(said, cited):
                        stats["support_unjudged"] += 1
                    else:
                        stats["support_judged"] += 1
                        weak = support.check(said, cited)
                        if weak:
                            stats["support_weak"] += 1
                            if stats["support_weak"] <= 3:
                                shown_tokens = u"、".join(token[2:] for token in weak["tokens"][:4])
                                warnings.append(_issue(
                                    "anchor_unsupported", path,
                                    u"这句话里能在原文定位的词（%s）在所引的 %s 里几乎没有，却集中在 %s" % (
                                        shown_tokens, u"、".join(cited), weak["better_block"]),
                                    u"先 show --blocks %s 核对并改锚；若所引句只是用了代词或换了说法，保留即可" % weak["better_block"]))
                # numbers of the statement against the union of its evidence
                wanted = statement_numbers(segment)
                if wanted and entries:
                    have = set()
                    for entry in entries:
                        have |= evidence_numbers(book.quote(entry))
                    derived = bool(_DERIVED.search(segment))
                    all_ok = True
                    for norm, raw in wanted:
                        stats["numbers_checked"] += 1
                        if norm in have:
                            stats["numbers_ok"] += 1
                            continue
                        extended = False
                        for entry in list(entries):
                            block = blocks[entry["block"]]
                            total = len(block.get("sents") or [1])
                            for i in range(1, total + 1):
                                if i in entry["sentences"]:
                                    continue
                                if norm in evidence_numbers(_sentence(block, i) or ""):
                                    new_entry = book.extend(entry, i)
                                    if new_entry is not entry:
                                        entries[entries.index(entry)] = new_entry
                                        for span in spans:
                                            for k, ref in enumerate(span[2]):
                                                if ref is entry:
                                                    span[2][k] = new_entry
                                        if path not in new_entry["used_in"]:
                                            new_entry["used_in"].append(path)
                                    have |= evidence_numbers(_sentence(block, i) or "")
                                    extended = True
                                    changes.append(OrderedDict([
                                        ("action", "anchor_extended"), ("path", path),
                                        ("detail", u"数值 %s 位于 %s 第 %d 句，已把该句并入证据" % (raw, entry["block"], i))]))
                                    break
                            if extended:
                                break
                        if extended:
                            stats["numbers_ok"] += 1
                            stats["numbers_extended"] += 1
                            continue
                        elsewhere = _find_number(norm, index)
                        if derived:
                            stats["numbers_derived"] += 1
                            warnings.append(_issue("number_derived", path,
                                                   u"数值 %s 标为推算值，未在所引证据中出现" % raw))
                            continue
                        all_ok = False
                        stats["numbers_failed"] += 1
                        if elsewhere:
                            errors.append(_issue("number_not_in_evidence", path,
                                                 u"数值 %s 不在所引证据（%s）中" % (
                                                     raw, ", ".join(e["block"] for e in entries)),
                                                 u"它出现在 %s：改引该处，或更正数值" % ", ".join(elsewhere)))
                        else:
                            errors.append(_issue("number_not_in_source", path,
                                                 u"数值 %s 在全文索引中找不到" % raw,
                                                 u"核对原文后更正；若是自己换算的结果，在句中写明“推算”"))
                    for entry in entries:
                        if entry["numbers"] != "fail":
                            entry["numbers"] = "pass" if all_ok else "fail"
            renders[path] = spans
    if unread:
        unread.sort()
        warnings.append(_issue("cited_unread_block", "draft",
                               u"%d 个被引用的块从未在 show/find 输出中出现：%s" % (len(unread), ", ".join(unread[:20])),
                               u"先 show --blocks %s 读一遍，确认引用无误" % ",".join(unread[:20])))

    # ---- contract coverage
    fields = case["contract"]["fields"]
    coverage = {"required": 0, "filled": 0, "declared_missing": 0, "unfilled": [], "placeholder": [],
                "by_directive": [], "extra": []}
    lowered = dict((str(k).lower(), k) for k in contract.keys())
    notes_directive = False
    short_paths = set()
    fit_limits = {}
    field_names = [spec["name"] for spec in fields]
    for spec in fields:
        name = spec["name"]
        key = name if name in contract else lowered.get(name.lower())
        value = contract.get(key) if key is not None else None
        path = "contract." + name
        decl = declared(path)
        if spec["required"]:
            coverage["required"] += 1
        auto = envelope_directive(spec, field_names)
        if auto and decl is None and (is_blank(value) or is_placeholder(value)):
            # status, evidence, sources, uncertainty and the like are what the program computes; a draft
            # that leaves such a field out gets the program's data, exactly as finalize writes it
            coverage["by_directive"].append(name)
            coverage.setdefault("filled_by_program", []).append(name)
            if spec["required"]:
                coverage["filled"] += 1
            changes.append(OrderedDict([("action", "field_filled_by_program"), ("path", path),
                                        ("detail", u"草稿未填该字段，由程序按 %s 填入" % auto)]))
            continue
        directive = directive_of(value)
        if directive:
            coverage["by_directive"].append(name)
            if directive[0].startswith("@notes"):
                notes_directive = True
            if spec["required"]:
                coverage["filled"] += 1
            if directive[1]:
                known = MAPPABLE.get(directive[0])
                unknown = [str(src) for src in directive[1].values() if known is not None and src not in known]
                if known is None:
                    errors.append(_issue("directive_map", path, u"指令 %s 不支持字段映射" % directive[0],
                                         u"可带映射的指令：%s" % ", ".join(sorted(MAPPABLE))))
                elif unknown:
                    errors.append(_issue("directive_map", path,
                                         u"字段映射读取了不存在的键：%s" % ", ".join(unknown),
                                         u"%s 可读的键：%s" % (directive[0], ", ".join(known))))
                part = directive[0][len("@notes."):] if directive[0].startswith("@notes.") else None
                dropped = left_out_by_map(directive[0], notes.get(part), directive[1]) if part else []
                if dropped:
                    # what the model wrote under keys the map does not name is written after the mapped keys
                    changes.append(OrderedDict([
                        ("action", "field_map_extra_keys"), ("path", path),
                        ("detail", u"字段映射没有列出 %s 的 %s；这些键有内容，已附在映射键之后" % (
                            part, u"、".join(dropped)))]))
            continue
        if isinstance(value, str) and value.strip().startswith("@"):
            errors.append(_issue("directive_unknown", path, u"未知指令 %s" % value.strip(),
                                 u"可用指令：" + u"、".join(DIRECTIVES)))
            continue
        if is_blank(value) or is_placeholder(value):
            if decl is not None:
                coverage["declared_missing"] += 1
                if spec["required"]:
                    coverage["filled"] += 1
            elif spec["required"]:
                coverage["unfilled" if is_blank(value) else "placeholder"].append(name)
                errors.append(_issue("contract_field_empty", path,
                                     u"合同字段 %s %s" % (name, u"为空" if is_blank(value) else u"只有占位词"),
                                     u"填写内容并加锚点；原文确实没有，就在 missing 里声明 kind 和 searched"))
            else:
                warnings.append(_issue("optional_field_empty", path, u"可选字段 %s 为空" % name))
            continue
        if spec["required"]:
            coverage["filled"] += 1
        expected = spec.get("type")
        actual = ("array" if isinstance(value, list) else "object" if isinstance(value, dict)
                  else "boolean" if isinstance(value, bool) else "number" if isinstance(value, (int, float))
                  else "string")
        if expected and expected != actual and not (expected == "number" and actual == "string"):
            warnings.append(_issue("contract_type", path, u"合同写的类型是 %s，草稿给的是 %s" % (expected, actual),
                                   u"按合同类型改写"))
        enum = spec.get("enum")
        if enum and isinstance(value, str) and value not in enum:
            warnings.append(_issue("contract_enum", path, u"取值 %r 不在合同枚举 %s 内" % (value, enum)))
        limit = length_limit(spec)
        if limit and isinstance(value, str):
            # anchors are locators, not content: the limit is measured without them, and they are
            # rendered in the short form so the finished field stays close to the limit
            short_paths.add("contract." + str(key))
            if limit[2]:
                fit_limits["contract." + str(key)] = (limit[0], limit[1])
            own = measured_length(strip_tags(value), limit[1])
            unit = u"词" if limit[1] == "words" else u"字"
            if limit[2] and own > limit[0]:
                errors.append(_issue("contract_length", path,
                                     u"合同要求不超过 %d %s，现在去掉锚点后是 %d %s" % (limit[0], unit, own, unit),
                                     u"压缩到 %d %s 以内，保留锚点" % (limit[0], unit)))
            elif not limit[2] and own > 1.3 * limit[0]:
                warnings.append(_issue("contract_length", path,
                                       u"合同给的篇幅约 %d %s，现在去掉锚点后是 %d %s" % (limit[0], unit, own, unit),
                                       u"适当压缩"))
            elif limit[2] and limit[1] != "words":
                # the finished field also holds the short locators, about nine characters each; a reader
                # who counts the whole field would find it over the limit
                groups = len(TAG_GROUP.findall(value))
                if own + 9 * groups > limit[0]:
                    warnings.append(_issue("contract_length_with_anchors", path,
                                           u"内容 %d 字，加上 %d 个短锚点后约 %d 字，超过合同的 %d 字" % (
                                               own, groups, own + 9 * groups, limit[0]),
                                           u"想让整个字段连同锚点都不超限，就再压缩约 %d 字，或把同一句的多个锚点并成一组" % (
                                               own + 9 * groups - limit[0])))
    known = set(spec["name"].lower() for spec in fields)
    coverage["extra"] = [k for k in contract.keys() if str(k).lower() not in known]
    for path, text, _ in walk_strings(contract, "contract"):
        if not is_directive(text) and len(strip_tags(text).strip()) >= 60 and not TAG_GROUP.search(text) \
                and declared(path) is None:
            warnings.append(_issue("contract_unanchored", path, u"这段内容没有任何锚点",
                                   u"在句末加 [@B…]，让它能回到原文"))

    # ---- note pack
    card = notes.get("card") or {}
    section_notes = notes.get("sections") or []
    points = notes.get("knowledge_points") or []
    has_pack = bool(section_notes) or bool(points) or any(not is_blank(v) for v in card.values())
    pack_required = notes_directive or not fields or has_pack
    strict = errors if (notes_directive or not fields) else warnings

    card_filled = 0
    for name in CARD_FIELDS:
        value = card.get(name)
        if is_blank(value) or is_placeholder(value):
            if declared("notes.card." + name) is None and pack_required:
                strict.append(_issue("card_field_empty", "notes.card." + name, u"论文卡片字段 %s 为空" % name,
                                     u"填写并加锚点，或在 missing 里声明 field=card.%s" % name))
        else:
            card_filled += 1

    # Where the card rests: a card whose every anchor points into the abstract was written from the
    # abstract, and the conditions, data and limits that a card is for stand in the body.
    abstract_secs = set(s["id"] for s in index["sections"] if s["kind"] in ("abstract", "front"))
    has_body = any(s["kind"] == "body" for s in index["sections"])
    card_uses = [(e["block"], u) for e in book.entries.values() for u in e["used_in"] if u.startswith("notes.card")]
    card_fields = set(u.split(".")[2].split("[")[0] for _, u in card_uses if u.count(".") >= 2)
    if has_body and len(card_fields) >= 3 and all(blocks[b]["sec"] in abstract_secs for b, _ in card_uses):
        warnings.append(_issue("card_abstract_only", "notes.card",
                               u"论文卡片 %d 个字段的证据全部出自摘要" % len(card_fields),
                               u"方法条件、数据规模、局限和前提通常写在正文：到方法、结果、讨论章节找出处，改引那里的句子"))
    findings = card.get("main_findings")
    findings = [findings] if isinstance(findings, str) else [f for f in (findings or []) if isinstance(f, str)]
    if findings and not any(statement_numbers(strip_tags(f)) for f in findings):
        held = []
        for entry in book.entries.values():
            if any(u.startswith("notes.card.main_findings") for u in entry["used_in"]):
                held += [m.group(0) for m in _DECISIVE.finditer(book.quote(entry))]
        if len(held) >= 2:
            warnings.append(_issue("findings_without_numbers", "notes.card.main_findings",
                                   u"主要发现里没有一个数值，而所引的证据句里有（如 %s）" % u"、".join(held[:3]),
                                   u"把决定结论的数值连同条件照原文写进去；只写“显著提高”不够用来比较"))

    alignment = {"expected": [], "noted": [], "missing": [], "out_of_order": False, "in_section_share": None}
    main = [s for s in note_sections(index) if s["level"] <= 1]
    alignment["expected"] = [s["id"] for s in main]
    order_positions = dict((s["id"], i) for i, s in enumerate(index["sections"]))
    seen_secs = []
    inside = 0
    total_refs = 0
    for i, item in enumerate(section_notes):
        path = "notes.sections[%d]" % i
        sec_id = resolve_section_ref(item.get("sec"), index)
        if sec_id is None:
            errors.append(_issue("section_unknown", path, u"章节 %r 不在论文目录中" % item.get("sec"),
                                 u"sec 取 prepare 输出的目录中的 S 编号"))
            continue
        item["_sec_id"] = sec_id
        seen_secs.append(sec_id)
        section = sections[sec_id]
        if is_blank(item.get("summary")) and is_blank(item.get("points")):
            strict.append(_issue("section_note_empty", path, u"章节 %s（%s）没有摘要也没有要点" % (
                sec_id, section["title"][:40])))
        first = int(section["first"][1:])
        last = int(section["last"][1:])
        for sub_path, text, _ in walk_strings(item, path):
            for match in TAG_GROUP.finditer(text):
                for number, _, _ in parse_tag_group(match.group(1)):
                    total_refs += 1
                    if first <= number <= last:
                        inside += 1
        # a summary carries no anchor of its own, so its numbers are checked against the section it
        # summarizes: a figure that occurs nowhere in that section was not taken from it
        for key in ("summary",):
            text = item.get(key)
            if not isinstance(text, str) or TAG_GROUP.search(text) or _DERIVED.search(text):
                continue
            wanted = statement_numbers(_CROSS_REF.sub(" ", text))
            if not wanted:
                continue
            have = set()
            for block in index["blocks"]:
                if first <= int(block["id"][1:]) <= last:
                    have |= evidence_numbers(block["text"])
            for norm, raw in wanted:
                if norm in have:
                    continue
                elsewhere = _find_number(norm, index)
                stats["summary_numbers_unsupported"] = stats.get("summary_numbers_unsupported", 0) + 1
                errors.append(_issue(
                    "summary_number_unsupported", "%s.%s" % (path, key),
                    u"%s 里的数值 %s 不在章节 %s 的原文中" % (key, raw, sec_id),
                    (u"它出现在 %s：把这句移到对应章节并加锚点，或删去该数值" % ", ".join(elsewhere)) if elsewhere
                    else u"原文没有这个数：更正，或删去该数值"))
    positions = [order_positions[s] for s in seen_secs]
    if positions != sorted(positions):
        alignment["out_of_order"] = True
        errors.append(_issue("section_order", "notes.sections",
                             u"章节笔记的顺序与论文不一致：%s" % " → ".join(seen_secs),
                             u"按论文顺序排列：%s" % " → ".join(sorted(set(seen_secs), key=lambda s: order_positions[s]))))
    covered = set(seen_secs)
    for sec in seen_secs:
        parent = sections[sec].get("parent")
        while parent:
            covered.add(parent)
            parent = sections[parent].get("parent") if parent in sections else None
    for section in main:
        if section["id"] not in covered and section["kind"] == "body" and pack_required and section_notes:
            alignment["missing"].append(section["id"])
            strict.append(_issue("section_missing", "notes.sections",
                                 u"主要章节 %s（%s）没有笔记" % (section["id"], section["title"][:50]),
                                 u"补一条该章节的 summary 和 points"))
    if pack_required and not section_notes and main:
        strict.append(_issue("sections_absent", "notes.sections", u"没有章节笔记",
                             u"按 draft.template.json 里的章节清单逐节填写"))
    alignment["noted"] = seen_secs
    if total_refs:
        alignment["in_section_share"] = round(inside / float(total_refs), 3)
        if alignment["in_section_share"] < 0.5:
            warnings.append(_issue("section_anchor_outside", "notes.sections",
                                   u"章节笔记的锚点只有 %d%% 落在本章节内" % int(100 * alignment["in_section_share"]),
                                   u"每节的要点应引用该节自己的块"))

    kp_seen = OrderedDict()
    duplicates = []
    for i, item in enumerate(points):
        path = "notes.knowledge_points[%d]" % i
        term = str(item.get("term") or "").strip()
        statement = item.get("statement")
        if not term:
            strict.append(_issue("kp_term_empty", path, u"知识点没有术语名"))
            continue
        if is_blank(statement):
            strict.append(_issue("kp_statement_empty", path, u"知识点 “%s” 没有陈述" % term))
        elif isinstance(statement, str) and not TAG_GROUP.search(statement):
            strict.append(_issue("kp_unanchored", path, u"知识点 “%s” 没有锚点" % term, u"在 statement 末尾加 [@B…]"))
        names = [term] + [str(a) for a in (item.get("aliases") or [])]
        if not any(_in_paper(n, index) for n in names if str(n).strip()):
            # a term the paper never writes cannot be searched for later; a translated term is fine
            # as long as the paper's own wording stands among the aliases
            warnings.append(_issue("term_not_in_source", path,
                                   u"知识点 “%s” 和它的别名在原文里都找不到" % term,
                                   u"把原文里的写法（原语言的术语或缩写）放进 aliases，或改用原文的术语"))
        keys = set(re.sub(r"[\s\-_]+", "", norm_match(n)).rstrip("s") for n in names if str(n).strip())
        for key in keys:
            if key in kp_seen and kp_seen[key] != i:
                duplicates.append((kp_seen[key], i, term))
                break
        for key in keys:
            kp_seen.setdefault(key, i)
    for first, second, term in duplicates:
        warnings.append(_issue("kp_duplicate", "notes.knowledge_points[%d]" % second,
                               u"知识点 “%s” 与第 %d 条重复（同名或同别名）" % (term, first + 1),
                               u"合并为一条，把另一写法放进 aliases"))

    unanchored = []
    for path, text, _ in walk_strings(notes, "notes"):
        if KEY_NOTE.match(path) and text.strip() and not TAG_GROUP.search(text) and not is_placeholder(text) \
                and declared(path) is None and not path.endswith((".term", ".type")) and ".aliases" not in path:
            unanchored.append(path)
    if unanchored and pack_required:
        strict.append(_issue("key_note_unanchored", unanchored[0],
                             u"%d 条关键笔记没有锚点：%s" % (len(unanchored), ", ".join(unanchored[:6])),
                             u"每条要点、卡片字段、知识点陈述都要以 [@B…] 结尾"))

    # ---- language, reading coverage
    language = (case.get("language") or {}).get("value")
    sample = " ".join(strip_tags(t) for _, t, _ in walk_strings(notes, "notes"))[:6000]
    sample += " ".join(strip_tags(t) for _, t, _ in walk_strings(contract, "contract") if not is_directive(t))[:6000]
    if language == "zh" and len(sample) > 200 and cjk_ratio(sample) < 0.25:
        warnings.append(_issue("language", "notes", u"任务要求中文，但笔记大部分不是中文",
                               u"笔记用中文写；专有名词、引文保持原文"))
    if language == "en" and len(sample) > 200 and cjk_ratio(sample) > 0.5:
        warnings.append(_issue("language", "notes", u"任务要求英文，但笔记大部分是中文"))
    readable = [b["id"] for b in index["blocks"] if b["type"] in READABLE_TYPES]
    reading = {"readable_blocks": len(readable), "shown_blocks": None, "share": None, "cited_not_shown": []}
    if shown is not None:
        seen = [b for b in readable if b in shown]
        reading["shown_blocks"] = len(seen)
        reading["share"] = round(len(seen) / float(max(1, len(readable))), 3)
        reading["cited_not_shown"] = sorted(set(e["block"] for e in book.entries.values()
                                                if e["block"] not in shown))

    report = OrderedDict()
    report["ok"] = not errors
    report["errors"] = errors
    report["warnings"] = warnings
    report["stats"] = stats
    report["coverage"] = coverage
    report["alignment"] = alignment
    report["card_filled"] = card_filled
    report["knowledge_points"] = {"total": len(points), "duplicates": len(duplicates)}
    report["reading"] = reading
    report["missing"] = declarations
    report["changes"] = changes
    report["pack_present"] = has_pack
    report["notes_directive"] = notes_directive
    report["_book"] = book
    report["_renders"] = renders
    report["_short_paths"] = short_paths
    report["_fit_limits"] = fit_limits
    return report


def public_report(report):
    """The report without its internal objects, for writing to a file."""
    return OrderedDict((k, v) for k, v in report.items() if not k.startswith("_"))
