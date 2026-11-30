# -*- coding: utf-8 -*-
"""R3: which lines that start with 'Figure 3' or '图3' are captions and which are sentences (T18).

A journal that sets no mark after the number ('Fig. 4 Influence of ...', '图5 中间体的结构': Springer, RSC, and
nearly every Chinese journal) leaves the first word to decide. The list of verbs that mark a sentence was
matched as a prefix and without regard to case, so 'Influence' counted as 'in', 'Western' as 'we', '中间体'
as '中' and '可见光' as '可见', and such captions were read as running text. The corpus that had measured
captions used arXiv papers, which write 'Figure 3:'. The opposite error was measured there: four sentences
of 521 caption blocks ('Figure 2 contrasts ...', 'Algorithm 1 outlines ...') were captions.
"""
from __future__ import annotations

import pytest

from an_formats import caption_label

CAPTIONS = [
    (u"Fig. 4 Influence of temperature on the yield of the product", ("Figure", "4")),
    (u"Fig. 5 In situ XRD patterns of the catalyst during reduction", ("Figure", "5")),
    (u"Fig. 5 in situ XRD patterns of the catalyst during reduction", ("Figure", "5")),
    (u"Fig. 3 Western blot analysis of protein expression", ("Figure", "3")),
    (u"Table 1 Input parameters of the model", ("Table", "1")),
    (u"Fig. 6 Weight loss curves of the samples", ("Figure", "6")),
    (u"Fig. 9 Area-normalised spectra", ("Figure", "9")),
    (u"Table 2 Candidate structures and their energies", ("Table", "2")),
    (u"Fig. 3 Present-day distribution of the species", ("Figure", "3")),
    (u"Fig. 2 Showcase of generated samples", ("Figure", "2")),
    (u"Fig. 7 Isosurface of the charge density difference", ("Figure", "7")),
    (u"Table 3 Above-ground biomass of each plot", ("Table", "3")),
    (u"Fig. 2 Compared spectra of the two samples", ("Figure", "2")),
    (u"Table 4 Welding parameters", ("Table", "4")),
    (u"Fig. 1 Wearable sensor attached to the wrist", ("Figure", "1")),
    (u"Fig. 8 Washing durability of the coated fabric", ("Figure", "8")),
    (u"Table 5 Listing of the hyper-parameters", ("Table", "5")),
    (u"Fig. 3 Hashing pipeline", ("Figure", "3")),
    (u"Fig. 4 Given structure and its optimised geometry", ("Figure", "4")),
    (u"Fig. 5 Indication of the measured points", ("Figure", "5")),
    (u"Fig. 3 schematic of the reactor", ("Figure", "3")),
    (u"Fig. 2 pH dependence of the reaction rate", ("Figure", "2")),
    (u"Fig. 4 results of the simulation at 300 K", ("Figure", "4")),
    (u"Fig. 5 details of the active site", ("Figure", "5")),
    (u"Fig. 6 as-prepared and calcined samples", ("Figure", "6")),
    (u"Fig. 2 a Schematic of the device. b Optical image", ("Figure", "2")),
    (u"Figure 3 (a) Training loss and (b) validation loss", ("Figure", "3")),
    (u"Table 2: results", ("Table", "2")),
    (u"Algorithm 1 High Node-Affinity Placement Algorithm", ("Algorithm", "1")),
    (u"图3 反应器示意图", ("Figure", "3")),
    (u"图 4 在不同温度下的产率", ("Figure", "4")),
    (u"表2 为了比较而选取的参数", ("Table", "2")),
    (u"图5 中间体的结构", ("Figure", "5")),
    (u"图5 中空纤维膜的扫描电镜图", ("Figure", "5")),
    (u"图5 中毒催化剂的XRD谱图", ("Figure", "5")),
    (u"图2 中试装置流程图", ("Figure", "2")),
    (u"图5 中红外光谱", ("Figure", "5")),
    (u"图2 是否添加助剂时的转化率", ("Figure", "2")),
    (u"表 3 可见光区的吸收参数", ("Table", "3")),
    (u"图8 可能的反应机理", ("Figure", "8")),
    (u"图6 和频光谱", ("Figure", "6")),
    (u"图7 对比实验的结果", ("Figure", "7")),
    (u"图7 对比样品的XRD谱图", ("Figure", "7")),
    (u"图1 说明书附图", ("Figure", "1")),
    (u"表1 与文献值的比较", ("Table", "1")),
    (u"图3 及其局部放大图", ("Figure", "3")),
    (u"图4 还原后催化剂的TEM图", ("Figure", "4")),
    (u"图3 均相催化反应的机理", ("Figure", "3")),
    (u"表2 比较例的配方", ("Table", "2")),
]

SENTENCES = [
    u"Table 2 shows the results of the ablation.",
    u"Figure 2 contrasts the three paradigms.",
    u"Figure 11 visualizes the distributions of the logit-normal sampler and the mode sampler introduced in Section 3.",
    u"Algorithm 1 details our deduplication approach. We ran an experiment to see how much data is removed.",
    u"Algorithm 1 outlines the process. We enumerate all feasible parallel configurations.",
    u"Fig. 13 (left) plots the loss against the number of steps.",
    u"Figure 3 further shows that the gap widens with depth.",
    u"Table 4 then compares the three variants.",
    u"Figure 5 clearly demonstrates the trend.",
    u"Figure 2 is a schematic of the reactor used in this work.",
    u"Figure 4 in the appendix gives the full curves.",
    u"Table 1 and Table 2 list the parameters.",
    u"Figure 6 highlights how the error grows.",
    u"Table 3 confirms that the effect is robust.",
    u"Figure 7 suggests a linear relation between the two.",
    u"Fig. 2 was obtained with the same setup.",
    u"Figure 8 breaks the total cost down by stage.",
    u"Fig. 3 for the three catalysts. The conversion rises with temperature",
    u"图3 给出了不同温度下的产率。",
    u"图 4 显示转化率随温度升高而增加。",
    u"表2 列出了各样品的比表面积。",
    u"图5 中可以看出，催化剂的活性明显提高。",
    u"图5 中的曲线表明反应速率随温度升高而加快。",
    u"图3 中曲线a为新鲜催化剂，曲线b为反应后的催化剂。",
    u"图3 中红色曲线为实验值，蓝色曲线为模拟值。",
    u"图4 中，横坐标为反应时间。",
    u"图2 为反应器的示意图。",
    u"图6 表明该催化剂具有良好的稳定性。",
    u"表1 是各组分的含量。",
    u"图7 和图8 分别给出了两种样品的谱图。",
    u"图3 结果表明，随着温度升高转化率逐渐增加。",
    u"图4 的插图给出了局部放大的结果。",
    u"图3 对比了三种催化剂的活性。",
    u"图 8 为无人机出现的局部极小值航迹图，图 9",
]


@pytest.mark.parametrize("text,label", CAPTIONS)
def test_line_is_a_caption(text, label):
    assert caption_label(text) == label


@pytest.mark.parametrize("text", SENTENCES)
def test_line_is_a_sentence(text):
    assert caption_label(text) is None


def test_chinese_label_with_no_space_before_its_title():
    """Text layers of Chinese journals often have no space between the number and the title."""
    assert caption_label(u"图1反应器示意图") == ("Figure", "1")
    assert caption_label(u"表2各样品的比表面积和孔结构参数") == ("Table", "2")
    assert caption_label(u"图1为反应器示意图。") is None
    assert caption_label(u"图2给出了不同温度下的转化率。") is None
    assert caption_label(u"图3中曲线a为新鲜催化剂") is None
    assert caption_label(u"表2数据表明该方法是可行的") is None
    assert caption_label(u"Table 2中的数据") is None, "a Latin label still needs a mark or a space after its number"
    assert caption_label(u"图十分清晰地显示了趋势") is None, "a Chinese numeral needs one too"
    assert caption_label(u"圖三 鍵長交替結構示意圖") == ("Figure", "3")


def test_numbers_that_carry_the_chapter_the_appendix_or_a_roman_numeral():
    """A thesis, a report or a book chapter numbers by chapter ('图2-3', 'Table 3.1'); an appendix by letter
    ('Figure A1'); IEEE and APS journals number tables in Roman numerals ('TABLE IV')."""
    assert caption_label(u"图2-3 反应装置流程图") == ("Figure", "2-3")
    assert caption_label(u"表3.1 实验原料及规格") == ("Table", "3.1")
    assert caption_label("Figure 4.12: Convergence of the residuals") == ("Figure", "4.12")
    assert caption_label("Table 3-1 Materials and reagents") == ("Table", "3-1")
    assert caption_label("Fig. 2. 3D structure of the complex") == ("Figure", "2")
    assert caption_label("Fig. 2.3D structure of the complex") == ("Figure", "2")
    assert caption_label("Figure A1: Additional ablations") == ("Figure", "A1")
    assert caption_label("Table B.2 Hyper-parameters") == ("Table", "B.2")
    assert caption_label("Table S3 Fitted parameters") == ("Table", "S3")
    assert caption_label("TABLE IV") == ("Table", "IV")
    assert caption_label("Table II Comparison with other methods") == ("Table", "II")
    assert caption_label("Table I lists the parameters of the model.") is None
    assert caption_label("Fig. V") is None, "figures are not numbered in Roman numerals"
    assert caption_label(u"图2-3 给出了反应装置的流程。") is None


def test_table_that_goes_on_says_so_in_its_label():
    """'续表1' at the top of the next page is the same table going on, not a second Table 1."""
    assert caption_label(u"续表1") == ("Table", "1 (continued)")
    assert caption_label(u"表1（续）") == ("Table", "1 (continued)")
    assert caption_label("Table 2 (continued)") == ("Table", "2 (continued)")
    assert caption_label("Table 2 (Continued) Results of the second group") == ("Table", "2 (continued)")
    assert caption_label(u"图7（续）") == ("Figure", "7 (continued)")
