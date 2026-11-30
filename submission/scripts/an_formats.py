# -*- coding: utf-8 -*-
"""AnchorNote readers for non-PDF materials: text, Markdown, HTML and XML, LaTeX, DOCX, JSON.

Each reader returns a list of units: {"type", "level", "text", "page", "line", "label"}.
`type` is one of title, heading, para, list, caption, table, equation, code, reference.
Standard library only.
"""
from __future__ import annotations

import re
import zipfile
from html.parser import HTMLParser
from xml.etree import ElementTree

from an_common import decode_text, norm_ws

LIGATURES = {u"\ufb00": "ff", u"\ufb01": "fi", u"\ufb02": "fl", u"\ufb03": "ffi", u"\ufb04": "ffl",
             u"\ufb05": "ft", u"\ufb06": "st"}
_INVISIBLE = re.compile(u"[\u00ad\u200b\u200c\u200d\u2060\ufeff]")
_CONTROL = re.compile(u"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACES = re.compile(u"[ \t\u00a0\u2000-\u200a\u202f\u205f\u3000]+")


def clean_line(text):
    """Normalize one extracted line without changing its words."""
    if not text:
        return ""
    for src, dst in LIGATURES.items():
        if src in text:
            text = text.replace(src, dst)
    text = _INVISIBLE.sub("", text)
    text = _CONTROL.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def unit(utype, text, level=None, page=None, line=None, label=None):
    return {"type": utype, "level": level, "text": text, "page": page, "line": line, "label": label}


# ----------------------------------------------------------------------------- headings in plain text

KNOWN_HEADINGS = set([
    "abstract", "summary", "introduction", "background", "related work", "related works", "preliminaries",
    "method", "methods", "methodology", "materials and methods", "methods and materials", "experimental",
    "experimental section", "experimental methods", "experiments", "experiment", "experimental setup",
    "experimental details", "results", "results and discussion", "results and discussions", "discussion",
    "discussions", "conclusion", "conclusions", "concluding remarks", "conclusion and outlook",
    "conclusions and future work", "limitations", "future work", "acknowledgments", "acknowledgements",
    "acknowledgment", "acknowledgement", "references", "bibliography", "appendix", "supplementary material",
    "supplementary information", "supporting information", "data availability", "code availability",
    "author contributions", "competing interests", "conflict of interest", "keywords", "nomenclature",
    "theory", "computational details", "computational methods", "model", "evaluation", "analysis",
    u"摘要", u"关键词", u"引言", u"前言", u"绪论", u"概述", u"背景", u"相关工作", u"实验", u"实验部分", u"实验方法",
    u"材料与方法", u"方法", u"研究方法", u"结果", u"结果与讨论", u"结果与分析", u"讨论", u"结论", u"结语", u"总结",
    u"结论与展望", u"展望", u"局限性", u"致谢", u"参考文献", u"附录", u"符号说明",
    u"介绍", u"简介", u"导言", u"导论", u"引论", u"研究背景", u"相关研究", u"文献综述", u"文献回顾", u"研究现状",
    u"基本原理", u"理论基础", u"实验装置", u"实验设置", u"实验设计", u"研究设计", u"数据与方法", u"材料和方法",
    u"实验结果", u"实验结果与分析", u"实验与结果", u"实验结果与讨论", u"结果分析", u"分析与讨论", u"研究结果",
    u"结论与讨论", u"讨论与结论", u"总结与展望", u"结束语", u"小结", u"研究结论", u"参考资料", u"关键字",
])
REFERENCE_HEADINGS = set(["references", "bibliography", "reference", "literature cited", "works cited",
                          "references and notes", "notes and references", "references cited",
                          u"参考文献", u"参考资料", u"引用文献", u"主要参考文献", u"参考文献及注释"])
BACK_HEADINGS = set([
    "acknowledgments", "acknowledgements", "acknowledgment", "acknowledgement", u"致谢",
    "acknowledgments and disclosure of funding", "author contributions", "author contribution",
    "competing interests", "conflict of interest", "conflicts of interest", "declaration of competing interest",
    "credit authorship contribution statement", "data availability", "data availability statement",
    "code availability", "funding", "ethics statement", "ethical statement", "ethical statements",
    "reproducibility statement", "reproducibility statements", "broader impact", "impact statement",
    "additional information", "notes", u"作者贡献", u"利益冲突", u"基金项目", u"数据可用性", u"作者简介",
    u"作者贡献声明", u"利益冲突声明", u"基金资助", u"声明",
])

NUM_HEADING = re.compile(u"^(\\d{1,2}(?:\\.\\d{1,2}){0,3})[.．]?\\s+(\\S.{0,110})$")
ROMAN_HEADING = re.compile(r"^([IVX]{1,5})[.．]\s+(\S.{0,100})$")
LETTER_HEADING = re.compile(r"^([A-Z])[.．]\s+([A-Z]\S.{0,100})$")
# '一、引言' and, as some journals set it, '一 引言' with only a space after the numeral
CN_NUM_HEADING = re.compile(u"^([一二三四五六七八九十]{1,3})(?:[、．.]\\s*|\\s+)(\\S.{0,60})$")
CN_PAREN_HEADING = re.compile(u"^[（(]([一二三四五六七八九十]{1,3})[）)]\\s*(\\S.{0,60})$")
CN_CHAPTER_HEADING = re.compile(u"^第\\s*([一二三四五六七八九十\\d]{1,3})\\s*[章节部分篇]\\s*(.{0,60})$")
APPENDIX_HEADING = re.compile(u"^(Appendix|APPENDIX|附录|附錄)\\s*([A-Z\\d]{0,2})[.:：]?\\s*(.{0,80})$")
CAPTION = re.compile(
    u"^(Supplementary\\s+)?(Fig(?:ure|\\.)?|Table|Tab\\.|Scheme|Chart|Algorithm|Listing|图式|图|圖|表|附图|附圖|附表"
    u"|算法)\\s*(S?\\d{1,3}[a-zA-Z]?|[一二三四五六七八九十]{1,3})\\s*([.:：|\\-—，,、]|\\s|$|(?=[(（]))", re.I)
# '(left)', '（a）', '(a, b) and': a panel mark between the number and the words that decide
_PANEL = re.compile(u"^(?:[(（][^()（）]{1,24}[)）]\\s*(?:(?:and|&)\\s+|[,，、和与及]\\s*)?)+", re.I)
_TERMINAL = u".。!！?？;；,，:：、"
_ROMAN = {"I": 1, "V": 5, "X": 10}
_CN_DIGITS = {u"一": 1, u"二": 2, u"三": 3, u"四": 4, u"五": 5, u"六": 6, u"七": 7, u"八": 8, u"九": 9}
# Traditional characters of heading words, folded to the simplified ones the word lists are written in.
# The folding is used only to compare headings; the text of the paper is never changed.
_T2S = dict((ord(pair[0]), pair[1]) for pair in (
    u"參参 獻献 關关 鍵键 詞词 結结 論论 語语 謝谢 錄录 緒绪 實实 驗验 討讨 與与 總总 簡简 圖图 資资 補补 說说 號号 "
    u"貢贡 衝冲 項项 數数 據据 導导 侷局 設设 計计 綜综 顧顾 聲声 現现 狀状 題题 問问 測测 試试 評评 價价 應应 進进 "
    u"發发 處处 預预 備备 識识 礎础 紹绍 釋释 註注 論论 獲获 節节 裝装 置置 過过 類类 體体 樣样 製制 備备").split())
_CJK_GAP = re.compile(u"(?<=[\u2e80-\u9fff])\\s+(?=[\u2e80-\u9fff])")
_NUM_PREFIX = re.compile(
    u"^(\\d{1,2}(?:\\.\\d{1,2}){0,3}(?:[.．](?!\\d)|(?=\\s)|(?=[\u4e00-\u9fff]))|[IVX]{1,5}[.．]|[A-Z][.．]"
    u"|[一二三四五六七八九十]{1,3}(?:[、．.]|(?=\\s))|[（(][一二三四五六七八九十]{1,3}[）)]"
    u"|第\\s*[一二三四五六七八九十\\d]{1,3}\\s*[章节節])\\s*")


def roman_value(text):
    total = 0
    prev = 0
    for ch in reversed(text):
        val = _ROMAN.get(ch, 0)
        if val < prev:
            total -= val
        else:
            total += val
            prev = val
    return total


def cn_number(text):
    """Value of a Chinese numeral up to 99 ('三', '十', '十二', '二十三') or of a digit string, else None."""
    text = (text or "").strip()
    if text.isdigit():
        return int(text)
    if not text or any(ch not in _CN_DIGITS and ch != u"十" for ch in text):
        return None
    if u"十" not in text:
        return _CN_DIGITS[text] if len(text) == 1 else None
    head, _, tail = text.partition(u"十")
    if len(head) > 1 or len(tail) > 1:
        return None
    return (_CN_DIGITS[head] if head else 1) * 10 + (_CN_DIGITS[tail] if tail else 0)


def heading_core(text):
    """Heading text without numbering, lower case, for comparison with the known headings.

    Chinese headings are compared without the spaces some journals set between the characters
    ('参 考 文 献') and with traditional characters folded to simplified ones ('參考文獻').
    """
    core = _NUM_PREFIX.sub("", text.strip())
    core = core.strip(u" :：.—-")
    core = norm_ws(core).lower()
    if any(ord(ch) >= 0x2E80 for ch in core):
        core = _CJK_GAP.sub("", core).translate(_T2S)
    return core


_NOT_CAPTION = re.compile(
    u"^(shows?|showed|illustrates?|presents?|gives?|lists?|summari[sz]es?|compares?|depicts?|displays?|reports?|"
    u"plots?|demonstrates?|provides?|contains?|describes?|indicates?|reveals?|is|are|was|were|and|also|can|"
    u"has|have|in|we|that|which|below|above|"
    u"给出|显示|表明|所示|可见|展示|为|是|中|列出|说明|比较|总结|可知|可以|和|与|及|对比|描述|反映)", re.I)


def caption_label(text):
    """('Figure', '3') for a caption line, else None.

    'Table 2: results' and 'Fig. 3 Schematic of the reactor' are captions; 'Table 2 shows the results'
    is a sentence of the body and is not.
    """
    stripped = text.strip()
    match = CAPTION.match(stripped)
    if not match:
        return None
    # after a space or a comma the words decide: '图2，给出了结果' and 'Table 2, shows ...' are sentences
    rest = stripped[match.end():].lstrip(u" ,，")
    words = _PANEL.sub("", rest)
    if match.group(4).strip() in ("", ",", u"，", u"、") and _NOT_CAPTION.match(words):
        return None  # 'Fig. 13 (left) plots ...', '图3（a）给出了 ...': the verb shows a sentence
    if match.group(4).strip() in (",", u"、") and re.match(u"\\s*(?:\\d|[图圖表]|Fig|Table|and\\b|以及|和)",
                                                              stripped[match.end():], re.I):
        return None  # 'Figure 2, 3 and 5 ...', '图2、图3 ...': a list of figures inside a sentence
    kind = match.group(2).lower().rstrip(".")
    number = match.group(3)
    if number[0] in _CN_DIGITS or number[0] == u"十":
        value = cn_number(number)  # '圖三' is Figure 3
        if value is None:
            return None
        number = str(value)
    if kind in ("fig", "figure", u"图", u"圖", u"附图", u"附圖"):
        name = "Figure"
    elif kind in ("table", "tab", u"表", u"附表"):
        name = "Table"
    elif kind in ("algorithm", u"算法"):
        name = "Algorithm"
    elif kind == u"图式":
        name = "Scheme"
    else:
        name = kind.capitalize()
    if match.group(1) or kind in (u"附图", u"附圖", u"附表"):
        name = "Supplementary " + name
    return name, number


def classify_heading_text(text):
    """Decide from the words alone whether a short line is a heading.

    Returns (level, number or None, strength) or None. `strength` is 'strong' for known headings and
    Chinese chapter forms, 'numbered' for numbered forms that need a sequence check, else 'weak'.
    """
    line = text.strip()
    if len(line) > 3 and line[-1] in u":：" and len(line) <= 120:
        # '三 分子工程:' is a numbered heading with a colon after its name. A bare 'Keywords:' or
        # 'Results:' is a label inside an abstract, a form or a quoted prompt, and stays text.
        inner = classify_heading_text(line[:-1])
        return inner if inner and inner[1] else None
    if not line or len(line) > 120 or line[-1] in _TERMINAL:
        return None
    if caption_label(line):
        return None
    core = heading_core(line)
    match = NUM_HEADING.match(line)
    if match:
        number = match.group(1)
        title = match.group(2)
        words = title.split()
        digits = sum(1 for ch in title if ch.isdigit())
        if (len(words) <= 14 and not re.match(r"^\d", title) and (title[0].isupper() or ord(title[0]) > 0x2E80)
                and digits <= 0.3 * len(title)):  # a row of table values is not a title
            return number.count(".") + 1, number, ("strong" if core in KNOWN_HEADINGS else "numbered")
        return None
    match = CN_CHAPTER_HEADING.match(line)
    if match:
        return 1, None, "strong"
    match = CN_NUM_HEADING.match(line)
    if match and len(match.group(2)) <= 30 and cn_number(match.group(1)):
        return 1, "C%d" % cn_number(match.group(1)), ("strong" if core in KNOWN_HEADINGS else "numbered")
    match = CN_PAREN_HEADING.match(line)
    if match and len(match.group(2)) <= 30 and cn_number(match.group(1)):
        return 2, "P%d" % cn_number(match.group(1)), "numbered"
    match = ROMAN_HEADING.match(line)
    if match:
        title = match.group(2)
        if title.upper() == title or core in KNOWN_HEADINGS or len(title.split()) <= 8:
            return 1, "R%d" % roman_value(match.group(1)), ("strong" if core in KNOWN_HEADINGS else "numbered")
    match = LETTER_HEADING.match(line)
    if match and len(match.group(2).split()) <= 10:
        return 2, None, "weak"
    match = APPENDIX_HEADING.match(line)
    if match:
        return 1, None, "strong"
    if core in KNOWN_HEADINGS and len(line) <= 60:
        return 1, None, "strong"
    letters = [ch for ch in line if ch.isalpha()]
    latin = [ch for ch in letters if ord(ch) < 128]
    # a line in capitals; a Chinese sentence that holds a few acronyms ('EIT 光谱的相位噪声随 PD ...')
    # is not one, so the Latin letters must make up most of the line
    if (6 <= len(line) <= 60 and len(latin) >= 5 and all(ch.isupper() for ch in latin)
            and len(latin) >= 0.7 * len(letters) and len(line.split()) <= 8):
        return 1, None, "weak"
    return None


class NumberSequence(object):
    """Accepts a numbered heading only when its number plausibly follows the previous one.

    This keeps numbered list items in the body ('1. First ...') from becoming headings.

    A number is written '3.2' (decimal), 'C3' (三、), 'P3' (（三）) or 'R3' (III.). The styles nest in
    the order a paper first uses them, with '一、' always outermost: '一、' then '（一）' then '1.' in
    many Chinese papers. A heading of an outer style restarts the styles inside it, so '1.' may
    follow '4.' once a new '二、' section has begun.
    """

    def __init__(self):
        self.last = None      # last decimal number, as a list of ints
        self.styles = []      # numbering styles in nesting order, outermost first
        self.counts = {}      # last value of the styles C, P and R
        self.restart = False  # an outer heading came after the last decimal number

    @staticmethod
    def _style(number):
        number = str(number)
        return number[0] if number[:1] in ("C", "P", "R") else "N"

    def _entered(self, style):
        """A heading of `style` was accepted: the styles nested inside it start again."""
        if style not in self.styles:
            if style == "C":
                self.styles.insert(0, style)
            else:
                self.styles.append(style)
        for inner in self.styles[self.styles.index(style) + 1:]:
            if inner == "N":
                self.restart = True
            else:
                self.counts.pop(inner, None)

    def used(self):
        """Whether the paper numbers its headings at all."""
        return bool(self.styles)

    def level(self, number, default=1):
        """Heading level of an accepted number in this paper's nesting of styles."""
        if not number:
            return default
        style = self._style(number)
        depth = self.styles.index(style) if style in self.styles else len(self.styles)
        if style == "N":
            return depth + 1 + str(number).count(".")
        return depth + 1

    def force(self, number):
        """Record a number that another source (a table of contents) has already confirmed."""
        if not number:
            return
        style = self._style(number)
        try:
            if style == "N":
                self.last = [int(p) for p in str(number).split(".")]
                self.restart = False
            else:
                self.counts[style] = int(str(number)[1:])
        except ValueError:
            return
        self._entered(style)

    def accept(self, number):
        if number is None:
            return True
        style = self._style(number)
        if style != "N":
            value = int(str(number)[1:])
            last = self.counts.get(style)
            ok = value <= (3 if style == "R" else 2) if last is None else 0 < value - last <= 2
            if ok:
                self.counts[style] = value
                self._entered(style)
            return ok
        parts = [int(p) for p in number.split(".")]
        fresh = parts[0] <= 2 and all(p <= 2 for p in parts[1:])
        if self.last is None:
            ok = fresh
        else:
            last = self.last
            ok = False
            if len(parts) == len(last):
                ok = parts[:-1] == last[:-1] and 0 < parts[-1] - last[-1] <= 2
            elif len(parts) == len(last) + 1:
                ok = parts[:-1] == last and parts[-1] <= 2
            elif len(parts) < len(last):
                ok = parts[:-1] == last[:len(parts) - 1] and 0 < parts[-1] - last[len(parts) - 1] <= 2
            if not ok and self.restart:
                ok = fresh
        if ok:
            self.last = parts
            self.restart = False
            self._entered("N")
        return ok


# ----------------------------------------------------------------------------- text and Markdown

PAGE_MARK = re.compile(
    u"^\\s*(?:<!--\\s*)?(?:[-=*#\\[]{2,}\\s*)?(?:page|p\\.|pg\\.?|第)\\s*(\\d{1,4})\\s*(?:页)?"
    u"(?:\\s*(?:/|of)\\s*\\d{1,4})?\\s*(?:[-=*#\\]]{2,})?(?:\\s*-->)?\\s*$", re.I)
ATX = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
LIST_ITEM = re.compile(u"^\\s*(?:[-*+•·]|\\d{1,3}[.)]|[（(]\\d{1,3}[）)])\\s+(\\S.*)$")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def join_lines(lines):
    """Join hard-wrapped lines of one paragraph.

    A hyphen at a line end is a soft hyphen when it splits a plain word ('repre-' + 'sentation') and is
    removed. It is kept, without a space, when the word is a compound that already holds a hyphen
    ('state-of-the-' + 'art') or when the next line starts with a capital ('Clebsch-' + 'Gordan').
    CJK text is joined without a space.
    """
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if not out:
            out = line
            continue
        prev = out[-1]
        first = line[0]
        if prev == "-" and len(out) > 1 and out[-2].isalpha() and first.isalpha():
            last_word = out.rsplit(None, 1)[-1]
            if first.isupper() or "-" in last_word[:-1]:
                out += line
            else:
                out = out[:-1] + line
        elif ord(prev) > 0x2E80 and ord(first) > 0x2E80:
            out += line
        else:
            out += " " + line
    return out


def units_from_text(text, markdown=False):
    """Units from plain text or Markdown. Page numbers come from form feeds or page marker lines."""
    units = []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    page = None
    has_pages = "\f" in text or any(PAGE_MARK.match(l) for l in lines[:4000])
    if has_pages:
        page = 1
    seq = NumberSequence()
    buf = []
    buf_line = None
    table = []
    table_line = None
    in_code = False
    code = []
    code_line = None

    def flush_para():
        if buf:
            joined = join_lines(buf)
            if joined:
                label = caption_label(joined)
                if label and len(joined) < 1500:
                    units.append(unit("caption", joined, None, buf_page[0], buf_line, "%s %s" % label))
                else:
                    units.append(unit("para", joined, None, buf_page[0], buf_line))
        del buf[:]

    def flush_table():
        if table:
            rows = [norm_ws(r.strip().strip("|").replace("|", " | ")) for r in table if not TABLE_RULE.match(r)]
            if rows:
                units.append(unit("table", "\n".join(rows), None, buf_page[0], table_line))
        del table[:]

    buf_page = [page]
    i = 0
    n = len(lines)
    if markdown and n and lines[0].strip() == "---":
        for j in range(1, min(n, 60)):
            if lines[j].strip() == "---":
                for meta in lines[1:j]:
                    match = re.match(r"^title:\s*(.+)$", meta.strip(), re.I)
                    if match:
                        units.append(unit("title", match.group(1).strip("'\" "), 0, page, 2))
                i = j + 1
                break
    boundary = True  # the previous line was blank, a page break or a page marker
    while i < n:
        raw = lines[i]
        lineno = i + 1
        if "\f" in raw:
            flush_para()
            flush_table()
            page = (page or 1) + raw.count("\f")
            raw = raw.replace("\f", "")
            boundary = True
        stripped = clean_line(raw)
        if in_code:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                units.append(unit("code", "\n".join(code), None, page, code_line))
                code = []
                in_code = False
            else:
                code.append(raw.rstrip())
            i += 1
            continue
        mark = PAGE_MARK.match(stripped) if stripped else None
        if mark and len(stripped) < 40:
            flush_para()
            flush_table()
            page = int(mark.group(1))
            boundary = True
            i += 1
            continue
        if not stripped:
            flush_para()
            flush_table()
            boundary = True
            i += 1
            continue
        prev_blank = boundary
        boundary = False
        if markdown and (stripped.startswith("```") or stripped.startswith("~~~")):
            flush_para()
            flush_table()
            in_code = True
            code_line = lineno
            i += 1
            continue
        if not buf:
            buf_page = [page]
            buf_line = lineno
        if markdown:
            if stripped.startswith(">"):
                stripped = stripped.lstrip("> ").strip()  # block quote marker
                if not stripped:
                    i += 1
                    continue
            match = ATX.match(stripped)
            if match:
                flush_para()
                flush_table()
                title = re.sub(r"[*_`]+", "", match.group(2)).strip()
                units.append(unit("heading", title, len(match.group(1)), page, lineno))
                i += 1
                continue
            if i + 1 < n and buf == [] and re.match(r"^\s*(={3,}|-{3,})\s*$", lines[i + 1]) and len(stripped) < 120:
                flush_table()
                level = 1 if lines[i + 1].strip().startswith("=") else 2
                units.append(unit("heading", stripped, level, page, lineno))
                i += 2
                continue
            if TABLE_ROW.match(stripped):
                flush_para()
                if not table:
                    table_line = lineno
                    buf_page = [page]
                table.append(stripped)
                i += 1
                continue
            flush_table()
            bold = re.match(r"^(\*\*|__)(.+?)(\*\*|__)\s*$", stripped)
            if bold and not buf and len(bold.group(2)) < 80 and (i + 1 >= n or not lines[i + 1].strip()):
                units.append(unit("heading", bold.group(2).strip(), 3, page, lineno))
                i += 1
                continue
        item = LIST_ITEM.match(raw)
        next_blank = i + 1 >= n or not lines[i + 1].strip() or "\f" in lines[i + 1]
        if not buf and prev_blank and (next_blank or len(stripped) < 70):
            cand = classify_heading_text(stripped)
            if cand and (markdown is False or cand[2] != "weak"):
                level, number, strength = cand
                is_list_like = bool(item) and not next_blank
                if strength == "strong" or (strength == "numbered" and not is_list_like and seq.accept(number)) \
                        or (strength == "weak" and next_blank and prev_blank):
                    flush_table()
                    if strength == "strong" and number and not seq.accept(number):
                        seq.force(number)
                    if number:
                        level = seq.level(number, level)
                    units.append(unit("heading", stripped, level, page, lineno))
                    i += 1
                    continue
        if item and (markdown or len(stripped) < 400):
            flush_para()
            j = i + 1
            parts = [stripped]
            while j < n and lines[j].strip() and not LIST_ITEM.match(lines[j]) and lines[j].startswith((" ", "\t")):
                parts.append(clean_line(lines[j]))
                j += 1
            units.append(unit("list", join_lines(parts), None, page, lineno))
            i = j
            continue
        buf.append(stripped)
        i += 1
    flush_para()
    flush_table()
    if in_code and code:
        units.append(unit("code", "\n".join(code), None, page, code_line))
    if markdown:
        for item in units:
            if item["type"] in ("para", "list", "heading", "caption"):
                item["text"] = _strip_md_inline(item["text"])
    return units, {"paged": bool(has_pages)}


def _strip_md_inline(text):
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\((?:[^)]*)\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)
    return text.replace("`", "")


# ----------------------------------------------------------------------------- HTML and XML

_BLOCK_TAGS = set(["p", "div", "section", "article", "li", "tr", "table", "figcaption", "caption", "pre",
                   "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "title", "br", "td", "th", "dt", "dd",
                   "abstract", "sec", "head", "figdesc", "article-title", "label", "ref", "bibl", "kwd",
                   "kwd-group", "body", "front", "back", "ul", "ol", "dl", "fig", "table-wrap", "note"])
_SKIP_TAGS = set(["script", "style", "nav", "noscript", "svg", "footer", "form", "button", "select", "iframe",
                  "object", "aside", "journal-meta", "permissions", "contrib-group", "aff", "history",
                  "teiheader", "meta", "link"])
_HEADING_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


class _HtmlUnits(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.units = []
        self.stack = []
        self.buf = []
        self.skip = 0
        self.sec_depth = 0
        self.div_depth = 0
        self.row = None
        self.in_refs = 0
        self.page_title = None

    def _context(self):
        for tag in reversed(self.stack):
            if tag in _HEADING_TAGS or tag in ("figcaption", "caption", "figdesc", "li", "title", "head",
                                               "article-title", "pre", "label", "ref", "bibl", "abstract"):
                return tag
            if tag in ("p", "div", "section", "article", "body", "sec", "td", "th"):
                return tag
        return None

    def _flush(self):
        text = clean_line(" ".join(self.buf))
        self.buf = []
        if not text:
            return
        ctx = self._context()
        parent = self.stack[-2] if len(self.stack) >= 2 else None
        if self.row is not None and ctx in ("td", "th"):
            self.row.append(text)
            return
        if self.in_refs:
            self.units.append(unit("reference", text))
            return
        if ctx in _HEADING_TAGS:
            self.units.append(unit("heading", text, _HEADING_TAGS[ctx]))
        elif ctx == "article-title":
            self.units.append(unit("title", text, 0))
        elif ctx == "title":
            if "sec" in self.stack or "abstract" in self.stack:
                self.units.append(unit("heading", text, max(1, self.sec_depth)))
            elif self.page_title is None:
                self.page_title = text
        elif ctx == "head":
            self.units.append(unit("heading", text, max(1, self.div_depth)))
        elif ctx in ("figcaption", "caption", "figdesc"):
            label = caption_label(text)
            self.units.append(unit("caption", text, None, None, None, ("%s %s" % label) if label else None))
        elif ctx == "label" and parent in ("fig", "table-wrap"):
            self.buf = [text]
        elif ctx == "li":
            self.units.append(unit("list", text))
        elif ctx == "pre":
            self.units.append(unit("code", text))
        else:
            label = caption_label(text)
            if label and len(text) < 1200:
                self.units.append(unit("caption", text, None, None, None, "%s %s" % label))
            else:
                self.units.append(unit("para", text))

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in _BLOCK_TAGS and not (tag == "label" and self.stack and self.stack[-1] in ("fig", "table-wrap")):
            self._flush()
        if tag == "sec":
            self.sec_depth += 1
        if tag == "div":
            self.div_depth += 1
        if tag == "tr":
            self.row = []
        if tag in ("ref-list", "listbibl"):
            self.in_refs += 1
            self.units.append(unit("heading", "References", 1))
        if tag == "abstract":
            self.units.append(unit("heading", "Abstract", 1))
        if tag != "br":
            self.stack.append(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in _BLOCK_TAGS:
            self._flush()
        if tag == "tr" and self.row is not None:
            if self.row:
                self.units.append(unit("table", " | ".join(self.row)))
            self.row = None
        if tag == "sec":
            self.sec_depth = max(0, self.sec_depth - 1)
        if tag == "div":
            self.div_depth = max(0, self.div_depth - 1)
        if tag in ("ref-list", "listbibl"):
            self.in_refs = max(0, self.in_refs - 1)
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.buf.append(data)


def units_from_html(text):
    parser = _HtmlUnits()
    try:
        parser.feed(text)
        parser.close()
        parser._flush()
    except Exception as exc:
        return parser.units, {"warnings": ["HTML parse stopped early: %s" % exc]}
    units = parser.units
    merged = []
    for item in units:
        if item["type"] == "table" and merged and merged[-1]["type"] == "table":
            merged[-1]["text"] += "\n" + item["text"]
        else:
            merged.append(item)
    if parser.page_title and not any(u["type"] == "title" for u in merged):
        merged.insert(0, unit("title", parser.page_title, 0))
    return merged, {}


# ----------------------------------------------------------------------------- LaTeX

def _balanced(text, start):
    """Content of the brace group that opens at text[start] == '{'. Returns (content, end index)."""
    depth = 0
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
        i += 1
    return text[start + 1:], n


def _latex_inline(text):
    text = re.sub(r"\\(?:cite|citep|citet|citealp|parencite|textcite|autocite)\*?(?:\[[^\]]*\])*\{([^}]*)\}",
                  r"[cite: \1]", text)
    text = re.sub(r"\\(?:eqref|ref|autoref|cref|Cref)\{([^}]*)\}", r"[ref: \1]", text)
    text = re.sub(r"\\label\{[^}]*\}", "", text)
    text = re.sub(r"\\(?:footnote|thanks)\{", "{ (footnote: ", text)
    for _ in range(4):
        new = re.sub(r"\\(?:textbf|textit|emph|textrm|textsc|texttt|textsf|underline|mbox|text|uline)\{([^{}]*)\}",
                     r"\1", text)
        if new == text:
            break
        text = new
    text = text.replace("~", " ").replace("\\%", "%").replace("\\&", "&").replace("\\_", "_")
    text = text.replace("\\#", "#").replace("\\,", " ").replace("\\ ", " ").replace("\\\\", " ")
    text = re.sub(r"\\(?:noindent|centering|small|footnotesize|normalsize|large|Large|par|item|hline|toprule|"
                  r"midrule|bottomrule|maketitle|tableofcontents|newpage|clearpage|bigskip|medskip|smallskip)\b", " ", text)
    text = re.sub(r"``|''", '"', text)
    return clean_line(text)


def units_from_latex(text):
    units = []
    text = re.sub(r"(?<!\\)%.*", "", text)
    title = re.search(r"\\title(?:\[[^\]]*\])?\s*\{", text)
    if title:
        content, _ = _balanced(text, title.end() - 1)
        units.append(unit("title", _latex_inline(content), 0, None, text.count("\n", 0, title.start()) + 1))
    begin = text.find("\\begin{document}")
    offset_lines = 0
    if begin >= 0:
        offset_lines = text.count("\n", 0, begin)
        text = text[begin + len("\\begin{document}"):]
    end = text.find("\\end{document}")
    if end >= 0:
        text = text[:end]
    counters = {"figure": 0, "table": 0, "equation": 0, "algorithm": 0}
    token = re.compile(
        r"\\(section|subsection|subsubsection|paragraph|chapter)\*?\s*(?:\[[^\]]*\])?\s*\{"
        r"|\\begin\{(abstract|figure\*?|table\*?|equation\*?|align\*?|eqnarray\*?|gather\*?|multline\*?|"
        r"algorithm\*?|thebibliography)\}"
        r"|\\\[")
    levels = {"chapter": 1, "section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4}
    pos = 0

    def add_paragraphs(chunk, base):
        line = offset_lines + text.count("\n", 0, base) + 1
        for para in re.split(r"\n\s*\n", chunk):
            cleaned = _latex_inline(para.replace("\n", " "))
            if len(cleaned) > 1:
                units.append(unit("para", cleaned, None, None, line))
            line += para.count("\n") + 2

    while True:
        match = token.search(text, pos)
        if not match:
            add_paragraphs(text[pos:], pos)
            break
        add_paragraphs(text[pos:match.start()], pos)
        lineno = offset_lines + text.count("\n", 0, match.start()) + 1
        if match.group(1):
            content, after = _balanced(text, match.end() - 1)
            units.append(unit("heading", _latex_inline(content), levels[match.group(1)], None, lineno))
            pos = after
            continue
        if match.group(0) == "\\[":
            close = text.find("\\]", match.end())
            close = len(text) if close < 0 else close
            units.append(unit("equation", norm_ws(text[match.end():close]), None, None, lineno))
            pos = close + 2
            continue
        env = match.group(2)
        closer = "\\end{%s}" % env
        close = text.find(closer, match.end())
        close = len(text) if close < 0 else close
        body = text[match.end():close]
        base = env.rstrip("*")
        if base == "abstract":
            units.append(unit("heading", "Abstract", 1, None, lineno))
            add_paragraphs(body, match.end())
        elif base in ("figure", "table", "algorithm"):
            counters[base] += 1
            name = base.capitalize()
            cap = re.search(r"\\caption(?:\[[^\]]*\])?\s*\{", body)
            cap_text = ""
            if cap:
                content, _ = _balanced(body, cap.end() - 1)
                cap_text = _latex_inline(content)
            label = "%s %d" % (name, counters[base])
            units.append(unit("caption", "%s: %s" % (label, cap_text), None, None, lineno, label))
            if base == "table":
                tab = re.search(r"\\begin\{tabular[x*]?\}(?:\{[^}]*\})+(.*?)\\end\{tabular[x*]?\}", body, re.S)
                if tab:
                    rows = []
                    for row in tab.group(1).split("\\\\"):
                        cells = [_latex_inline(c) for c in row.split("&")]
                        cells = [c for c in cells if c]
                        if cells:
                            rows.append(" | ".join(cells))
                    if rows:
                        units.append(unit("table", "\n".join(rows), None, None, lineno, label))
        elif base == "thebibliography":
            units.append(unit("heading", "References", 1, None, lineno))
            for entry in re.split(r"\\bibitem(?:\[[^\]]*\])?\{[^}]*\}", body)[1:]:
                cleaned = _latex_inline(entry.replace("\n", " "))
                if cleaned:
                    units.append(unit("reference", cleaned, None, None, lineno))
        else:
            label = None
            if not env.endswith("*"):
                counters["equation"] += 1
                label = "Eq. (%d)" % counters["equation"]
            eq = norm_ws(re.sub(r"\\label\{[^}]*\}", "", body))
            units.append(unit("equation", eq + (" (%d)" % counters["equation"] if label else ""), None, None,
                              lineno, label))
        pos = close + len(closer)
    return units, {}


# ----------------------------------------------------------------------------- DOCX

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def units_from_docx(path):
    """Paragraphs, headings and tables of a .docx file, read from its XML with the standard library."""
    units = []
    info = {"warnings": []}
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        if "word/document.xml" not in names:
            raise ValueError("not a Word document: word/document.xml is missing")
        style_names = {}
        if "word/styles.xml" in names:
            try:
                root = ElementTree.fromstring(archive.read("word/styles.xml"))
                for style in root.iter(_W + "style"):
                    sid = style.get(_W + "styleId")
                    name = style.find(_W + "name")
                    if sid and name is not None:
                        style_names[sid] = (name.get(_W + "val") or "").lower()
            except Exception as exc:
                info["warnings"].append("styles.xml not readable: %s" % exc)
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    body = root.find(_W + "body")
    if body is None:
        return units, info
    page = 1
    saw_break = False

    def para_text(par):
        parts = []
        for node in par.iter():
            if node.tag == _W + "t":
                parts.append(node.text or "")
            elif node.tag == _W + "tab":
                parts.append(" ")
            elif node.tag in (_W + "br", _W + "cr"):
                parts.append(" ")
        return clean_line("".join(parts))

    for child in body:
        if child.tag == _W + "p":
            breaks = 0
            for node in child.iter():
                if node.tag == _W + "lastRenderedPageBreak":
                    breaks += 1
                elif node.tag == _W + "br" and node.get(_W + "type") == "page":
                    breaks += 1
            text = para_text(child)
            style = ""
            ppr = child.find(_W + "pPr")
            level = None
            if ppr is not None:
                pstyle = ppr.find(_W + "pStyle")
                if pstyle is not None:
                    sid = pstyle.get(_W + "val") or ""
                    style = style_names.get(sid, sid.lower())
                outline = ppr.find(_W + "outlineLvl")
                if outline is not None:
                    try:
                        level = int(outline.get(_W + "val")) + 1
                    except (TypeError, ValueError):
                        level = None
            if breaks:
                page += breaks
                saw_break = True
            if not text:
                continue
            match = re.search(u"(?:heading|标题)\\s*(\\d)", style)
            if match:
                units.append(unit("heading", text, int(match.group(1)), page))
            elif style in ("title", u"标题"):
                units.append(unit("title", text, 0, page))
            elif level is not None and level <= 6 and len(text) < 150:
                units.append(unit("heading", text, level, page))
            elif "caption" in style or u"题注" in style:
                label = caption_label(text)
                units.append(unit("caption", text, None, page, None, ("%s %s" % label) if label else None))
            else:
                label = caption_label(text)
                if label and len(text) < 1200:
                    units.append(unit("caption", text, None, page, None, "%s %s" % label))
                else:
                    units.append(unit("para", text, None, page))
        elif child.tag == _W + "tbl":
            rows = []
            for row in child.iter(_W + "tr"):
                cells = []
                for cell in row.iter(_W + "tc"):
                    cells.append(" ".join(t for t in (para_text(p) for p in cell.iter(_W + "p")) if t))
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                units.append(unit("table", "\n".join(rows), None, page))
    if not saw_break:
        for item in units:
            item["page"] = None
        info["paged"] = False
    else:
        info["paged"] = True
        info["warnings"].append("page numbers come from the page breaks stored in the file and are approximate")
    return units, info


# ----------------------------------------------------------------------------- JSON

_PAGE_KEYS = ("page", "page_number", "page_no", "pageno", "page_num", "pagenum", "page_idx", "page_index")
_TEXT_KEYS = ("text", "content", "body", "paragraphs", "paragraph", "markdown", "md", "abstract", "sentences")
_HEAD_KEYS = ("heading", "section_title", "section", "title", "header", "name", "section_name")
_CHILD_KEYS = ("sections", "subsections", "children", "blocks", "pages", "paragraphs", "items", "body_text",
               "elements", "chunks", "content", "body")


def units_from_json(obj):
    """Units from a pre-parsed paper in JSON. Reads the common shapes: pages, sections, blocks."""
    units = []
    state = {"page": None}

    def emit_text(value, level):
        if isinstance(value, str):
            for para in re.split(r"\n\s*\n", value):
                cleaned = clean_line(para.replace("\n", " "))
                if cleaned:
                    label = caption_label(cleaned)
                    if label and len(cleaned) < 1200:
                        units.append(unit("caption", cleaned, None, state["page"], None, "%s %s" % label))
                    else:
                        units.append(unit("para", cleaned, None, state["page"]))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    emit_text(item, level)
                else:
                    walk(item, level + 1)

    def walk(node, level):
        if level > 8:
            return
        if isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    emit_text(item, level)
                else:
                    walk(item, level)
            return
        if not isinstance(node, dict):
            return
        low = dict((str(k).lower(), k) for k in node.keys())
        for key in _PAGE_KEYS:
            if key in low and isinstance(node[low[key]], (int, float)):
                number = int(node[low[key]])
                state["page"] = number + 1 if key in ("page_idx", "page_index") else number
                break
        ntype = str(node.get(low.get("type", ""), "")).lower() if "type" in low else ""
        heading = None
        for key in _HEAD_KEYS:
            if key in low and isinstance(node[low[key]], str) and node[low[key]].strip():
                heading = clean_line(node[low[key]])
                break
        text_keys = [k for k in _TEXT_KEYS if k in low]
        if ntype in ("heading", "title", "header", "section_header", "section-header") and "text" in low \
                and isinstance(node[low["text"]], str):
            lvl = node.get(low.get("level", ""), level) if "level" in low else level
            units.append(unit("title" if ntype == "title" and level <= 1 else "heading",
                              clean_line(node[low["text"]]), int(lvl) if isinstance(lvl, (int, float)) else level,
                              state["page"]))
            return
        if heading and (text_keys or any(k in low for k in _CHILD_KEYS)):
            units.append(unit("title" if level == 0 and "title" in low else "heading", heading, max(1, level),
                              state["page"]))
        done = set()
        for key in text_keys:
            value = node[low[key]]
            if key == "abstract" and isinstance(value, str) and value.strip():
                units.append(unit("heading", "Abstract", 1, state["page"]))
            if isinstance(value, str) and ntype in ("caption", "figure_caption", "table_caption"):
                label = caption_label(value)
                units.append(unit("caption", clean_line(value), None, state["page"], None,
                                  ("%s %s" % label) if label else None))
            elif isinstance(value, str) and ntype in ("table",):
                units.append(unit("table", value.strip(), None, state["page"]))
            elif isinstance(value, str) and ntype in ("equation", "formula"):
                units.append(unit("equation", clean_line(value), None, state["page"]))
            else:
                emit_text(value, level)
            done.add(low[key])
        for key in _CHILD_KEYS:
            if key in low and low[key] not in done and isinstance(node[low[key]], (list, dict)):
                walk(node[low[key]], level + 1)
                done.add(low[key])
        if not text_keys and not heading:
            for key, value in node.items():
                if key in done:
                    continue
                if isinstance(value, (list, dict)):
                    walk(value, level + 1)
                elif isinstance(value, str) and len(value) >= 200:
                    units.append(unit("heading", str(key), max(1, level), state["page"]))
                    emit_text(value, level)

    walk(obj, 0)
    return units, {"paged": any(u["page"] is not None for u in units)}


def units_from_bytes(data, ext):
    """Dispatch for text-like formats given as bytes. Returns (units, info)."""
    text, encoding = decode_text(data)
    if ext in ("md", "markdown", "rst"):
        units, info = units_from_text(text, markdown=True)
    elif ext in ("html", "htm", "xhtml", "xml"):
        units, info = units_from_html(text)
    elif ext in ("tex", "latex"):
        units, info = units_from_latex(text)
    else:
        units, info = units_from_text(text, markdown=False)
    info["encoding"] = encoding
    info["chars"] = len(text)
    return units, info
