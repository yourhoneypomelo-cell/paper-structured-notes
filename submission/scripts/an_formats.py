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


# Word, and the journal templates made with it, set Greek letters and operators in the Symbol font. The
# text layer then holds private-use code points, 0xF000 plus the code of the character in that font,
# which no reader can show: a minus sign that is not there turns cm^-1 into cm1. The table is the
# Symbol encoding; codes without an entry (digits, brackets, plain punctuation) stand for themselves.
_SYMBOL_CODES = {
    0x22: u"\u2200", 0x24: u"\u2203", 0x27: u"\u220b", 0x2A: u"\u2217", 0x2D: u"\u2212", 0x40: u"\u2245",
    0x5C: u"\u2234", 0x5E: u"\u22a5", 0x7E: u"\u223c",
    0xA1: u"\u03d2", 0xA2: u"\u2032", 0xA3: u"\u2264", 0xA4: u"\u2044", 0xA5: u"\u221e", 0xA6: u"\u0192",
    0xAB: u"\u2194", 0xAC: u"\u2190", 0xAD: u"\u2191", 0xAE: u"\u2192", 0xAF: u"\u2193", 0xB0: u"\u00b0",
    0xB1: u"\u00b1", 0xB2: u"\u2033", 0xB3: u"\u2265", 0xB4: u"\u00d7", 0xB5: u"\u221d", 0xB6: u"\u2202",
    0xB7: u"\u2022", 0xB8: u"\u00f7", 0xB9: u"\u2260", 0xBA: u"\u2261", 0xBB: u"\u2248", 0xBC: u"\u2026",
    0xC0: u"\u2135", 0xC1: u"\u2111", 0xC2: u"\u211c", 0xC3: u"\u2118", 0xC4: u"\u2297", 0xC5: u"\u2295",
    0xC6: u"\u2205", 0xC7: u"\u2229", 0xC8: u"\u222a", 0xC9: u"\u2283", 0xCA: u"\u2287", 0xCB: u"\u2284",
    0xCC: u"\u2282", 0xCD: u"\u2286", 0xCE: u"\u2208", 0xCF: u"\u2209", 0xD0: u"\u2220", 0xD1: u"\u2207",
    0xD5: u"\u220f", 0xD6: u"\u221a", 0xD7: u"\u22c5", 0xD8: u"\u00ac", 0xD9: u"\u2227", 0xDA: u"\u2228",
    0xDB: u"\u21d4", 0xDC: u"\u21d0", 0xDD: u"\u21d1", 0xDE: u"\u21d2", 0xDF: u"\u21d3", 0xE0: u"\u25ca",
    0xE1: u"\u2329", 0xE5: u"\u2211", 0xF1: u"\u232a", 0xF2: u"\u222b",
    # The pieces a tall bracket is built from: top, extension, middle and bottom, each a character of its
    # own on its own row of the formula. The top piece is written as the bracket, so a brace over three
    # rows reads '{' once, where the formula begins. The others are written as BRACKET_PIECE: they
    # still show that the rows they stand on are rows of a formula, and are taken out of the text of
    # the finished blocks.
    0xE6: u"(", 0xE7: u"\uf8fe", 0xE8: u"\uf8fe", 0xE9: u"[", 0xEA: u"\uf8fe", 0xEB: u"\uf8fe", 0xEC: u"{",
    0xED: u"\uf8fe", 0xEE: u"\uf8fe", 0xEF: u"\uf8fe", 0xF6: u")", 0xF7: u"\uf8fe", 0xF8: u"\uf8fe", 0xF9: u"]",
    0xFA: u"\uf8fe", 0xFB: u"\uf8fe", 0xFC: u"}", 0xFD: u"\uf8fe", 0xFE: u"\uf8fe",
}
BRACKET_PIECE = u"\uf8fe"
_SYMBOL_GREEK = (u"\u0391\u0392\u03a7\u0394\u0395\u03a6\u0393\u0397\u0399\u03d1\u039a\u039b\u039c\u039d\u039f\u03a0\u0398\u03a1"
                 u"\u03a3\u03a4\u03a5\u03c2\u03a9\u039e\u03a8\u0396")          # the Symbol font at A..Z
# (phi: the font draws the straight form at 'f' and the looped one at 'j'; text fonts draw U+03D5 straight
# and U+03C6 looped, so these two are written by what the page shows, not by the names of the glyphs)
_SYMBOL_GREEK_SMALL = (u"\u03b1\u03b2\u03c7\u03b4\u03b5\u03d5\u03b3\u03b7\u03b9\u03c6\u03ba\u03bb\u03bc\u03bd\u03bf\u03c0\u03b8"
                       u"\u03c1\u03c3\u03c4\u03c5\u03d6\u03c9\u03be\u03c8\u03b6")     # at a..z
SYMBOL_PUA = {}
for _code in range(0x20, 0x7F):
    SYMBOL_PUA[0xF000 + _code] = _SYMBOL_CODES.get(_code, chr(_code))
for _k, _ch in enumerate(_SYMBOL_GREEK):
    SYMBOL_PUA[0xF041 + _k] = _ch
for _k, _ch in enumerate(_SYMBOL_GREEK_SMALL):
    SYMBOL_PUA[0xF061 + _k] = _ch
for _code, _ch in _SYMBOL_CODES.items():
    if _code >= 0xA0:
        SYMBOL_PUA[0xF000 + _code] = _ch
PUA_SYMBOL = re.compile(u"[\uf020-\uf0ff]")
# a raised run that could be read as part of the text before it: a number, letters, or a sign before them
RAISED_RUN = re.compile(u"^(?:[+\\-−–—]?[0-9A-Za-z\u0370-\u03ff]|[+\\-−–—]$)")


# The same code points in a dingbat font are list bullets. Without the font name only those can be told
# that are no letter in the Symbol font and open a line: a line that starts with a Greek letter is far
# more often a sentence of physics going on than a list item.
_PUA_BULLET = re.compile(u"^(\\s*)[\uf0a7\uf0a8\uf0d8\uf0fc](?=\\s)")


def symbol_text(text):
    """Private-use code points of the Symbol font as the characters they show; the rest is left alone."""
    if not PUA_SYMBOL.search(text):
        return text
    text = _PUA_BULLET.sub(u"\\1\u2022", text)
    return text.translate(SYMBOL_PUA)


# Characters of the two private-use planes: an extractor writes them for glyphs of a font without a character
# map (the ornaments of a journal's column label). They stand for nothing, like U+FFFD, and are written as it.
_PRIVATE_PLANES = re.compile(u"[\U000f0000-\U0010ffff]")


def clean_line(text):
    """Normalize one extracted line without changing its words."""
    if not text:
        return ""
    text = symbol_text(text)
    if _PRIVATE_PLANES.search(text):
        text = _PRIVATE_PLANES.sub(u"\ufffd", text)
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
# The label of a figure or table at the start of a line: an optional 'Supplementary', the word, the number
# and what follows the number. The number is '3', 'S3', '3a', by chapter '2-3' or '3.1' (a thesis, a report),
# by appendix 'A1' or 'B.2', in Roman numerals 'IV' (tables of IEEE and APS journals) or in Chinese numerals.
# After it stands a mark, a space, the end of the line, a bracket, or a Chinese character with no space at all.
CAPTION = re.compile(
    u"^(Supplementary\\s+|Supplemental\\s+|Extended Data\\s+)?"
    u"(Fig(?:ure|\\.)?|Table|Tab\\.|Scheme|Chart|Algorithm|Listing|图式|图表|图|圖|表|附图|附圖|附表|算法|续表|續表)\\s*"
    u"(S?\\d{1,3}(?:[.\\-–—‑－]\\d{1,3}(?![\\dA-Za-z%]))?[a-zA-Z]?(?!\\d)|[A-H]\\.?\\d{1,2}(?!\\d)"
    u"|[IVX]{1,5}(?![A-Za-z\\d])|[一二三四五六七八九十]{1,3})"
    u"\\s*([.:：|\\-—，,、]|\\s|$|(?=[(（])|(?=[\u4e00-\u9fff]))", re.I)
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


# What follows the number when the line is a sentence about the figure and not its caption. The words are
# whole words in lower case: 'Fig. 4 Influence of ...' is not 'in', 'Fig. 3 Western blot' is not 'we'. A noun
# that looks like a verb is followed by 'of' ('Fig. 5 details of the active site'). 'in situ' is no preposition.
_SENTENCE_WORD = re.compile(
    u"^(?:(?:also|further|furthermore|then|thus|therefore|hence|clearly|again|additionally|moreover|however|now|here|"
    u"only|both)\\s+)?"
    u"(?:show(?:s|ed|n|ing)?|illustrat(?:es?|ed|ing)|present(?:s|ed|ing)?|giv(?:es?|en|ing)|gave|list(?:s|ed|ing)?|"
    u"summari[sz](?:es?|ed|ing)|compar(?:es?|ed|ing)|depict(?:s|ed|ing)?|display(?:s|ed|ing)?|report(?:s|ed|ing)?|"
    u"plot(?:s|ted|ting)?|demonstrat(?:es?|ed|ing)|provid(?:es?|ed|ing)|contain(?:s|ed|ing)?|describ(?:es?|ed|ing)|"
    u"indicat(?:es?|ed|ing)|reveal(?:s|ed|ing)?|outlin(?:es?|ed|ing)|detail(?:s|ed|ing)?|visuali[sz](?:es?|ed|ing)|"
    u"contrast(?:s|ed|ing)?|highlight(?:s|ed|ing)?|confirm(?:s|ed|ing)?|suggest(?:s|ed|ing)?|exhibit(?:s|ed|ing)?|"
    u"includ(?:es?|ed|ing)|represent(?:s|ed|ing)?|captur(?:es?|ed|ing)|sketch(?:es|ed|ing)?|break(?:s|ing)?|"
    u"explain(?:s|ed|ing)?|examin(?:es?|ed|ing)|explor(?:es?|ed|ing)|evaluat(?:es?|ed|ing)|quantif(?:y|ies|ied)|"
    u"offer(?:s|ed)?|document(?:s|ed)?|cover(?:s|ed)?|enumerat(?:es?|ed)|specif(?:y|ies|ied)|defin(?:es?|ed)|"
    u"tabulat(?:es?|ed)|collect(?:s|ed)?|denot(?:es?|ed)|correspond(?:s|ed)?|refer(?:s|red)?|us(?:es?|ed|ing)|"
    u"tak(?:es?|ing)|mak(?:es?|ing)|is|are|was|were|has|have|had|can|could|will|would|may|might|should|must|does|do|"
    u"did|and|or|we|that|which|where|below|above|to|on|for|from|with|as|at|by|in)(?![\\w-])(?!\\s+of\\b)")
_IN_SITU = re.compile(u"^in\\s+(?:situ|vivo|vitro|operando|silico|planta|utero)\\b", re.I)
# a verb this list does not hold, in the third person or the past, with its object: 'contrasts the three ...'
_VERB_AND_OBJECT = re.compile(u"^[a-z]{3,}(?:s|ed)\\s+(?:the|a|an|our|this|these|that|those|its|their|how|what|why|"
                              u"when|where|which|each|all|both|some|several|two|three|four|five|no|any|every)\\b")
# Chinese: a verb, a copula, a particle. Words that also open a title are told apart by what follows them:
# '可见光' against '可见', '还原' against '还给出', '对比实验' against '对比了', '和频光谱' against '和图8'. '中'
# after the number means 'in the figure' ('图3中曲线a为 ...', '图3中红色曲线 ...') unless it opens one of the nouns
# titles start with ('中间体', '中空纤维', '中试装置', '中毒催化剂', '中红外光谱').
_SENTENCE_ZH = re.compile(
    u"^(?:的|(?:的?(?:结果|数据|曲线|谱图))?(?:表明|显示(?![器屏])|说明了)|给出|所示|可见(?![光区近])|可知|可以|可看出|展示|"
    u"列出|说明(?!书)|总结了|汇总了|描述了|反映了|"
    u"是(?!否)|为(?![了何什期])|"
    u"中(?!间[体相层产]|空|心|试|性|温|孔|国|药|等|值|位|频|红外|低温|高温|部|央|微|型|压|和|毒|子|层|段|期|长期|文|强|度|碳|速|"
    u"浓度|尺度|厚|远红外|近红外|石[油化]|继|转|英|美)|"
    u"[和与及、~～至到](?=\\s*(?:[图圖表]|Fig|Table|\\d))|以及(?=\\s*[图圖表])|对比(?=了|可|发现)|比较(?=了|可|发现)|"
    u"(?:还|也|则|均|都|进一步|分别)(?=[给显表列说是为可有展]))")
_CONTINUED = re.compile(u"^[\\s(（]*(?:continued|cont\\.|续|續)[\\s)）]*", re.I)


def caption_label(text):
    """('Figure', '3') for a caption line, else None.

    'Table 2: results' and 'Fig. 3 Schematic of the reactor' are captions; 'Table 2 shows the results'
    is a sentence of the body and is not.
    """
    stripped = text.strip()
    match = CAPTION.match(stripped)
    if not match:
        return None
    kind = match.group(2).lower().rstrip(".")
    cjk_word = ord(match.group(2)[0]) > 0x2E80
    after = stripped[match.end():]
    if not match.group(4) and after[:1] and u"\u4e00" <= after[:1] <= u"\u9fff" \
            and not stripped[match.end() - 1].isspace() and (
                not cjk_word or match.group(3)[0] in _CN_DIGITS or match.group(3)[0] == u"十"):
        # only a Chinese label with a number in digits runs into its title without a space: 'Fig. 3中' is
        # no label, and '图十分清晰地显示了趋势' says that the figure shows the trend very clearly
        return None
    # after a space, a comma or nothing the words decide: '图2，给出了结果' and 'Table 2, shows ...' are sentences
    rest = after.lstrip(u" ,，")
    words = _PANEL.sub("", rest)
    if match.group(4).strip() in ("", ",", u"，", u"、") and not _CONTINUED.match(rest) and (
            (_SENTENCE_WORD.match(words) and not _IN_SITU.match(words)) or _VERB_AND_OBJECT.match(words)
            or _SENTENCE_ZH.match(words)):
        return None  # 'Fig. 13 (left) plots ...', '图3（a）给出了 ...': the verb shows a sentence
    if match.group(4).strip() in (",", u"、") and re.match(u"\\s*(?:\\d|[图圖表]|Fig|Table|and\\b|以及|和)",
                                                              after, re.I):
        return None  # 'Figure 2, 3 and 5 ...', '图2、图3 ...': a list of figures inside a sentence
    number = match.group(3)
    table_word = kind in ("table", "tab", u"表", u"附表", u"续表", u"續表")
    if number[0] in _CN_DIGITS or number[0] == u"十":
        value = cn_number(number)  # '圖三' is Figure 3
        if value is None:
            return None
        number = str(value)
    elif re.match(u"^[IVXivx]+$", number):
        if not table_word or roman_value(number.upper()) < 1:
            return None  # 'Fig. V' is not a figure number; 'Table IV' is a table of an IEEE or APS journal
        number = number.upper()
    else:
        number = re.sub(u"[–—‑－]", "-", number)
        number = number[:1].upper() + number[1:] if number[:1].isalpha() else number
    if kind in (u"续表", u"續表") or _CONTINUED.match(rest):
        number += " (continued)"  # the same table or figure going on over the page, not a second one
    if kind in ("fig", "figure", u"图", u"圖", u"附图", u"附圖", u"图表"):
        name = "Figure"
    elif table_word:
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
        # ('参考文献：' and 'References:' head the list of references in many journals)
        return inner if inner and (inner[1] or heading_core(line[:-1]) in REFERENCE_HEADINGS) else None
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
    if match and len(match.group(2)) <= 30 and not re.search(u"[，。；,;]", match.group(2)):
        # ('第2节融合模拟退火的算法在实际过程中虽然能够……，但是' is a sentence about section 2)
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

    def accept(self, number, reach=2):
        """Whether `number` follows the last one; `reach` is how far a sub-section number may run ahead."""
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
                ok = parts[:-1] == last[:-1] and 0 < parts[-1] - last[-1] <= (reach if len(parts) >= 2 else 2)
            elif len(parts) == len(last) + 1:
                ok = parts[:-1] == last and parts[-1] <= reach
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


# How the paper itself writes its words, learned from the inside of its lines before any line is joined:
# compounds written with a hyphen ('self-attention') and words written without one ('information').
COMPOUNDS = set()
PLAIN_WORDS = set()
_COMPOUND = re.compile(u"[A-Za-z]{2,}(?:-[A-Za-z]{2,})+")
_PLAIN_WORD = re.compile(u"[A-Za-z]{5,}")


def learn_words(lines):
    """Record the hyphenated compounds and the plain words of the given lines of text."""
    COMPOUNDS.clear()
    PLAIN_WORDS.clear()
    for text in lines:
        for found in _COMPOUND.findall(text):
            COMPOUNDS.add(found.lower())
        for found in _PLAIN_WORD.findall(_COMPOUND.sub(" ", text)):
            PLAIN_WORDS.add(found.lower())


def join_lines(lines):
    """Join hard-wrapped lines of one paragraph.

    A hyphen at a line end is a soft hyphen when it splits a plain word ('repre-' + 'sentation') and is
    removed. It is kept, without a space, when the word is a compound that already holds a hyphen
    ('state-of-the-' + 'art'), when the next line starts with a capital ('Clebsch-' + 'Gordan'), or
    when the paper writes the word with the hyphen elsewhere and never without it ('self-' +
    'attention' in a paper about self-attention). CJK text is joined without a space.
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
            head = re.search(u"[A-Za-z]+-$", last_word)
            tail = re.match(u"[A-Za-z]+", line)
            written = (head.group(0) + tail.group(0)).lower() if head and tail else ""
            if first.isupper() or "-" in last_word[:-1]:
                out += line
            elif written in COMPOUNDS and written.replace("-", "") not in PLAIN_WORDS:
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


_TOC_ROW = re.compile(r"(?:\.{2,}|…|·{2,}|\s)(\d{1,4}|[ivxlcdm]{1,4})\s*$", re.I)


def toc_row(text):
    """A contents line ends in a page marker and is not a sentence.

    Dot leaders may be written as '....' or as '. . .', and a contents line can be long when
    several entries were glued into one block.
    """
    bare = clean_line(text or "")
    if not bare:
        return False
    leaders = re.search(r"(?:\.\s*){3,}|…|(?:·\s*){3,}", bare) is not None
    if len(bare) > (240 if leaders else 90):
        return False
    if re.search(u"[。！？:;]$", bare):
        return False
    if bare.endswith(".") and not leaders:
        return False
    if leaders and re.search(r"\d{1,4}\s*$", bare):
        return True
    return _TOC_ROW.search(bare) is not None


def orcid_heading(text):
    """A heading that is only the ORCID iD list, not a section of the paper."""
    return re.match(r"(?i)^orcid(?:\s*®)?(?:\s+ids?)?$", clean_line(text or "")) is not None


# ----------------------------------------------------------------------------- HTML and XML

_BLOCK_TAGS = set(["p", "div", "section", "article", "li", "tr", "table", "figcaption", "caption", "pre",
                   "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "title", "br", "td", "th", "dt", "dd",
                   "abstract", "sec", "head", "figdesc", "article-title", "label", "ref", "bibl", "kwd",
                   "kwd-group", "body", "front", "back", "ul", "ol", "dl", "fig", "table-wrap", "note"])
_SKIP_TAGS = set(["script", "style", "nav", "noscript", "svg", "footer", "form", "button", "select", "iframe",
                  "object", "aside", "journal-meta", "permissions", "contrib-group", "aff", "history",
                  "teiheader", "meta", "link"])
# Void elements have no end tag. Counting them as an open skip region drops every later block.
_VOID_TAGS = set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
                  "source", "track", "wbr"])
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
        self.frames = []
        self.article_depth = 0
        self.article_seen = False
        self.chrome = 0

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
            outer = None
            for tag in reversed(self.stack):
                if tag == "title":
                    continue
                outer = tag
                break
            if outer in ("sec", "app", "abstract"):
                made = unit("heading", text, max(1, self.sec_depth if outer != "abstract" else 1))
                made["markup"] = True
                self.units.append(made)
            elif outer in ("caption", "fig", "table-wrap", "supplementary-material", "fig-group"):
                label = caption_label(text)
                self.units.append(unit("caption", text, None, None, None, ("%s %s" % label) if label else None))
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
            if tag not in _VOID_TAGS:
                self.skip += 1
            return
        if self.skip:
            return
        attrs_map = dict((key.lower(), value or "") for key, value in attrs)
        blob = (attrs_map.get("class") or "") + " " + (attrs_map.get("id") or "")
        opens_article = tag in ("div", "article", "section", "main") and re.search(
            r"article[-_ ]?body", blob, re.I) is not None
        if self.article_seen and self.article_depth == 0 and not opens_article:
            if tag not in _VOID_TAGS:
                self.chrome += 1
            return
        if opens_article:
            if not self.article_seen:
                self.units = []
                self.buf = []
                self.article_seen = True
            self.article_depth += 1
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
            self.frames.append(opens_article)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            if tag not in _VOID_TAGS:
                self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if self.chrome:
            self.chrome = max(0, self.chrome - 1)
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
            while self.stack:
                popped = self.stack.pop()
                opened = self.frames.pop() if self.frames else False
                if opened:
                    self.article_depth = max(0, self.article_depth - 1)
                if popped == tag:
                    break

    def handle_data(self, data):
        if not self.skip and not self.chrome and data.strip():
            self.buf.append(data)


_ORCID_HEAD = re.compile(r"(?i)^orcid(?:\s*®)?(?:\s+ids?)?$")


def _drop_orcid_blocks(units):
    """An ORCID heading followed only by iD links is author metadata, not a section."""
    kept = []
    index = 0
    while index < len(units):
        item = units[index]
        if item["type"] == "heading" and _ORCID_HEAD.match(item["text"].strip()):
            nxt = index + 1
            block = []
            while nxt < len(units) and units[nxt]["type"] != "heading":
                block.append(units[nxt])
                nxt += 1
            if block and all(re.search(r"orcid\.org/0000-", piece["text"], re.I) for piece in block):
                index = nxt
                continue
        kept.append(item)
        index += 1
    return kept


def units_from_html(text):
    parser = _HtmlUnits()
    try:
        parser.feed(text)
        parser.close()
        parser._flush()
    except Exception as exc:
        return parser.units, {"warnings": ["HTML parse stopped early: %s" % exc]}
    units = _drop_orcid_blocks(parser.units)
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
