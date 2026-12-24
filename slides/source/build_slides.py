"""Build the defense slides of the thesis on the HUST template (AuQLCoder.pptx).

Content comes from the thesis (Chapters 1-6); every number is taken from the tables of Chapter 4.
Figures are the TikZ figures of the thesis, rendered by render_figures.py into slide_figures/.
    python render_figures.py && python build_slides.py  ->  QLScout_defense.pptx
"""

import json
import os

from pptx import Presentation
from pptx.chart.data import BubbleChartData, CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "slide_figures")

RED = RGBColor(0xC0, 0x20, 0x34)
GOLD = RGBColor(0xE5, 0x9C, 0x0A)
DARK = RGBColor(0x26, 0x26, 0x26)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
LIGHT = RGBColor(0xF3, 0xF3, 0xF3)
PINK = RGBColor(0xF9, 0xE3, 0xE6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

VA, TU, VUONG, HOANG, HIEU, HUY, HAU = ("Nguyễn Việt Anh", "Lường Mạnh Tú", "Trịnh Quốc Vương", "Võ Nguyễn Hoàng",
                                        "Nguyễn Đình Hiếu", "Nguyễn Quang Huy", "Trịnh Văn Hậu")
STATS = os.path.join(HERE, "..", "..", "code", "qlscout", "experiments", "results", "stats.json")
SCOPE_SLIDE = 13  # number of the slide "Phạm vi bảo đảm" in the main talk; checked in arrange()
# Main talk in speaking order: (part, beginning of the title, presenter); the
# presenter is written only in the speaker notes. It is a member who worked on the
# phase of CONTRIBUTIONS.md given in the comment.
MAIN = [(1, "Đặt vấn đề", VA),                 # phase 1
        (1, "Bài toán: từ bản vá", VA),        # 1
        (2, "Phân loại các hướng", TU),        # 3
        (3, "Ý tưởng:", HUY),                  # 5
        (3, "Tổng quan QLScout", HUY),         # 5, 7
        (3, "Đóng góp 1", HUY),                # 5
        (3, "Đóng góp 2", HUY),                # 5, 7
        (3, "Đóng góp 3", HIEU),               # 5 (support), 6
        (3, "Đảm bảo hình thức", HIEU),        # 6
        (3, "Phạm vi bảo đảm", VUONG),         # 12
        (3, "Đóng góp 4", HUY),                # 5, 7
        (4, "Thiết lập thực nghiệm", HIEU),    # 8
        (4, "Nhãn tham chiếu", VA),            # 12
        (4, "Kết quả chính", VUONG),           # 10
        (4, "So sánh công bằng", VUONG),       # 10
        (4, "RQ1 · QLScout+Agent", HOANG),     # 9
        (4, "RQ2 · Khái quát hoá", HAU),       # 9
        (4, "RQ4 · Vòng mở rộng", HAU),        # 9
        (4, "Nhận xét tổng hợp", HOANG),       # 9, 10 (support)
        (5, "Demo:", HUY)]                     # 7, 11, 16 (support)
CONCLUSION_BY = VA                             # 16
# Who answers questions on each appendix slide.
APPENDIX = {"Hạn chế của hướng LLM": TU, "Phân tích taint tĩnh": TU, "Bộ máy CodeQL": HIEU, "Khảo sát tài liệu": TU,
            "Bài toán minh hoạ": HUY, "Không gian giả thuyết": HIEU, "Câu hỏi nghiên cứu": VUONG, "RQ1 · Đơn lẻ": VUONG,
            "RQ1 · Trên cùng 49": HOANG, "RQ2 · Query gọn": HOANG, "RQ3 · Chi phí": HAU, "RQ5 · LLM": VUONG,
            "RQ6 · Chuyển sang Python": HIEU, "Phân tích từ chối": HAU, "Hướng phát triển": VA}


L_COVER, L_TITLE, L_TEAM, L_CONTENT, L_SPLIT, L_END = 0, 1, 2, 3, 7, 12


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


# ------------------------------------------------------------------ helpers
def new_deck():
    prs = Presentation(os.path.join(HERE, "AuQLCoder.pptx"))
    sld = prs.slides._sldIdLst
    for sid in list(sld):
        prs.part.drop_rel(sid.rId)
        sld.remove(sid)
    return prs


def text(slide, x, y, w, h, runs, size=16, color=DARK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {opts})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        parts = para if isinstance(para, list) else [(para, {})]
        for t, o in parts:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", FONT)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = o.get("color", color)
        p.space_after = Pt(o.get("after", 4) if parts else 4)
    return tb


def box(slide, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def boxtext(slide, x, y, w, h, title, body=None, fill=LIGHT, tcolor=DARK, bcolor=DARK, tsize=16, bsize=14,
            align=PP_ALIGN.LEFT, line=None, pad=0.15):
    box(slide, x, y, w, h, fill=fill, line=line)
    paras = [[(title, {"bold": True, "size": tsize, "color": tcolor})]]
    if body:
        for b in (body if isinstance(body, list) else [body]):
            paras.append([(b, {"size": bsize, "color": bcolor})])
    text(slide, x + pad, y + pad, w - 2 * pad, h - 2 * pad, paras, align=align, anchor=MSO_ANCHOR.MIDDLE)


def circle_num(slide, x, y, d, label, fill=RED, size=18):
    s = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    text(slide, x, y, d, d, [[(label, {"bold": True, "size": size, "color": WHITE})]], align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    return s


def arrow(slide, x, y, w=0.45, h=0.35, fill=GOLD, down=False):
    s = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                               Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def stat(slide, x, y, w, value, label, color=RED, vsize=40, lsize=14):
    text(slide, x, y, w, 0.75, [[(value, {"bold": True, "size": vsize, "color": color})]], align=PP_ALIGN.CENTER)
    text(slide, x, y + 0.78, w, 0.7, [[(label, {"size": lsize, "color": DARK})]], align=PP_ALIGN.CENTER)


def content(prs, title, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[L_CONTENT])
    for ph in list(s.placeholders):
        if ph.placeholder_format.type != 1:  # keep only the title
            ph._element.getparent().remove(ph._element)
    s.shapes.title.text = title
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(0.92), prs.slide_width, Inches(5.68))
    bg.fill.solid()
    bg.fill.fore_color.rgb = WHITE
    bg.line.fill.background()
    bg.shadow.inherit = False
    s.shapes._spTree.remove(bg._element)
    s.shapes._spTree.insert(2, bg._element)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def comment(slide, x, y, w, h, items, title="Nhận xét"):
    """Commentary card: gold title, short lines."""
    box(slide, x, y, w, h, fill=PINK)
    paras = [[(title, {"bold": True, "size": 16, "color": RED})]] if title else []
    for it in items:
        if isinstance(it, tuple):
            paras.append([(it[0], {"bold": True, "size": 14}), (it[1], {"size": 14})])
        else:
            paras.append([("• " + it, {"size": 14})])
    text(slide, x + 0.2, y + 0.18, w - 0.4, h - 0.3, paras)


def set_plot_layout(ch, x, y, w, h):
    """Pin the inner plot area to fractions (x, y, w, h) of the chart frame, so labels can be placed by hand."""
    from lxml import etree
    from pptx.oxml.ns import qn
    pa = ch._chartSpace.find(".//" + qn("c:plotArea"))
    lay = pa.find(qn("c:layout"))
    if lay is None:
        lay = etree.Element(qn("c:layout"))
        pa.insert(0, lay)
    for old in lay.findall(qn("c:manualLayout")):
        lay.remove(old)
    ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, val in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"),
                     ("x", x), ("y", y), ("w", w), ("h", h)):
        etree.SubElement(ml, qn("c:" + tag)).set("val", f"{val:.4f}" if isinstance(val, float) else val)


def bar_chart(slide, x, y, w, h, cats, series, colors, title=None, horizontal=True, maxv=None, fmt='0.0"%"',
              legend=False, point_colors=None, label_size=14, gap=60, label_w=None):
    top_cats = list(cats)
    if horizontal:
        cats = list(reversed(cats))
        series = [(n, list(reversed(v))) for n, v in series]
        point_colors = list(reversed(point_colors)) if point_colors else None
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name = FONT
    ch.font.size = Pt(14)
    ch.has_title = bool(title)
    if title:
        ch.chart_title.text_frame.text = title
        tp = ch.chart_title.text_frame.paragraphs[0]
        tp.runs[0].font.size = Pt(16)
        tp.runs[0].font.bold = True
        tp.runs[0].font.color.rgb = DARK
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(12)
    plot = ch.plots[0]
    plot.gap_width = gap
    plot.overlap = -10 if len(series) > 1 else 0
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.font.size = Pt(label_size)
    dl.font.color.rgb = DARK
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, s in enumerate(plot.series):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = colors[i % len(colors)]
        if point_colors and i == 0:
            for j, c in enumerate(point_colors):
                pt = s.points[j]
                pt.format.fill.solid()
                pt.format.fill.fore_color.rgb = c
    va = ch.value_axis
    va.has_major_gridlines = False
    va.visible = False
    if maxv is not None:
        va.maximum_scale = maxv
    va.minimum_scale = 0
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(14)
    ca.tick_labels.font.color.rgb = DARK
    ca.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
    if horizontal and label_w:
        # category labels drawn as text boxes: Keynote clips long tick labels
        from pptx.enum.chart import XL_TICK_LABEL_POSITION
        ca.tick_label_position = XL_TICK_LABEL_POSITION.NONE
        top = (0.5 if title else 0.05) + (0.35 if legend else 0)
        bottom = 0.35
        if legend:
            ch.legend.position = XL_LEGEND_POSITION.TOP
        fx, fy, fh = label_w / w, top / h, (h - top - bottom) / h
        set_plot_layout(ch, fx, fy, 1 - fx - 0.75 / w, fh)
        band = (h - top - bottom) / len(top_cats)
        for j, c in enumerate(top_cats):
            text(slide, x, y + top + j * band, label_w - 0.12, band, [[(c, {"size": 13})]], align=PP_ALIGN.RIGHT,
                 anchor=MSO_ANCHOR.MIDDLE)
    return ch


def doughnut(slide, x, y, w, h, cats, vals, colors, title=None, size=14):
    """Doughnut on the left of (x, y, w, h) with a drawn legend (colour, label, value) on the right.

    The chart has no built-in legend or labels: Keynote drops a doughnut with an external legend.
    """
    top = y
    if title:
        text(slide, x, y, w, 0.4, [[(title, {"bold": True, "size": 16})]], align=PP_ALIGN.CENTER)
        top = y + 0.5
    d = min(h - (top - y), w * 0.55)
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("share", vals)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(top), Inches(d), Inches(d), cd).chart
    ch.font.name = FONT
    ch.has_title = False
    ch.has_legend = False
    for j, c in enumerate(colors):
        pt = ch.plots[0].series[0].points[j]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = c
        pt.format.line.color.rgb = WHITE
    lx, lw = x + d + 0.25, w - d - 0.25
    step = min(0.85, d / len(cats))
    y0 = top + (d - step * len(cats)) / 2
    for j, (c, v) in enumerate(zip(cats, vals)):
        yy = y0 + j * step
        box(slide, lx, yy + 0.08, 0.28, 0.28, fill=colors[j], shape=MSO_SHAPE.RECTANGLE)
        text(slide, lx + 0.42, yy, lw - 0.42, step, [[(f"{v:.1f}%", {"bold": True, "size": size + 4, "color": colors[j] if colors[j] in (RED, GOLD) else DARK})],
                                                      [(c, {"size": size - 1, "color": DARK})]])
    return ch


def table(slide, x, y, w, rows, colw, size=13, header_fill=RED, highlight=None, row_h=0.36):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    t = gt.table
    for j, cw in enumerate(colw):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.text = ""
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(size)
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = header_fill
                r.font.bold = True
                r.font.color.rgb = WHITE
            else:
                hl = highlight and i in highlight
                c.fill.fore_color.rgb = PINK if hl else (WHITE if i % 2 else LIGHT)
                r.font.bold = bool(hl)
                r.font.color.rgb = DARK
    return t


def split(prs, title, lines, notes="", big=None):
    """Section/closing slide on the red-panel layout: text on the white right side."""
    s = prs.slides.add_slide(prs.slide_layouts[L_SPLIT])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    if big:
        text(s, 5.3, 1.2, 7.4, 0.9, [[(big, {"bold": True, "size": 20, "color": GOLD})]])
    text(s, 5.3, 1.9 if big else 1.5, 7.4, 1.2, [[(title, {"bold": True, "size": 36, "color": RED})]])
    if lines:
        paras = []
        for ln in lines:
            paras.append([(ln, {"size": 18, "color": DARK, "after": 10})] if isinstance(ln, str) else ln)
        text(s, 5.3, 3.2, 7.4, 3.5, paras)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s



# ------------------------------------------------------------------ figures and extra charts
def picture(slide, name, x, y, w, h, align="center"):
    """Insert slide_figures/<name>.png fitted inside (x, y, w, h), keeping the aspect ratio."""
    from PIL import Image
    path = os.path.join(FIG, name + ".png")
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    return slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))


def caption(slide, x, y, w, t):
    text(slide, x, y, w, 0.35, [[(t, {"size": 12, "color": GREY, "italic": True})]], align=PP_ALIGN.CENTER)


def _style_chart(ch, title=None, legend=False, legend_pos=XL_LEGEND_POSITION.BOTTOM):
    ch.font.name = FONT
    ch.font.size = Pt(13)
    ch.has_title = bool(title)
    if title:
        ch.chart_title.text_frame.text = title
        r = ch.chart_title.text_frame.paragraphs[0].runs[0]
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = DARK
    ch.has_legend = legend
    if legend:
        ch.legend.position = legend_pos
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(12)


def _axis_title(axis, t):
    axis.has_title = True
    axis.axis_title.text_frame.text = t
    r = axis.axis_title.text_frame.paragraphs[0].runs[0]
    r.font.size = Pt(13)
    r.font.bold = False
    r.font.color.rgb = GREY


def bubble(slide, x, y, w, h, points, title=None, xt="", yt="", xmax=100, ymin=0, ymax=105, scale=60):
    """points: list of (label, x, y, size, color, label_position)."""
    cd = BubbleChartData()
    for lab, px, py, sz, _, _ in points:
        cd.add_series(lab).add_data_point(px, py, sz)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.BUBBLE, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    _style_chart(ch, title)
    ch.plots[0].bubble_scale = scale
    for s, (lab, _, _, _, col, pos) in zip(ch.plots[0].series, points):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = col
        s.format.line.color.rgb = WHITE
    # labels drawn by hand at the bubble position (Keynote ignores series-name data labels)
    L = (0.9 / w, 0.5 / h if title else 0.05, 1 - 0.9 / w - 0.25 / w, 1 - (0.5 if title else 0.05) / h - 0.75 / h)
    set_plot_layout(ch, *L)
    for lab, px, py, sz, col, pos in points:
        cx = x + w * (L[0] + L[2] * px / xmax)
        cy = y + h * (L[1] + L[3] * (1 - (py - ymin) / (ymax - ymin)))
        r = 0.12 + 0.0035 * sz
        bw, bh = 1.9, 0.3
        if pos == XL_LABEL_POSITION.RIGHT:
            bx, by, al = cx + r, cy - bh / 2, PP_ALIGN.LEFT
        elif pos == XL_LABEL_POSITION.LEFT:
            bx, by, al = cx - r - bw, cy - bh / 2, PP_ALIGN.RIGHT
        elif pos == XL_LABEL_POSITION.ABOVE:
            bx, by, al = cx - bw / 2, cy - r - bh, PP_ALIGN.CENTER
        else:
            bx, by, al = cx - bw / 2, cy + r, PP_ALIGN.CENTER
        text(slide, bx, by, bw, bh, [[(f"{lab} ({py:g}%)", {"size": 12, "bold": col in (RED, GOLD), "color": DARK})]],
             align=al, anchor=MSO_ANCHOR.MIDDLE)
    for ax, t, lo, hi in ((ch.category_axis, xt, 0, xmax), (ch.value_axis, yt, ymin, ymax)):
        ax.minimum_scale = lo
        ax.maximum_scale = hi
        ax.has_major_gridlines = ax is ch.value_axis
        if ax.has_major_gridlines:
            ax.major_gridlines.format.line.color.rgb = RGBColor(0xE4, 0xE4, 0xE4)
        ax.tick_labels.font.size = Pt(12)
        ax.tick_labels.font.color.rgb = GREY
        ax.tick_labels.number_format = '0"%"'
        ax.tick_labels.number_format_is_linked = False
        ax.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
        _axis_title(ax, t)
    return ch


def stacked100(slide, x, y, w, h, cats, series, colors, title=None, legend_in_layout=False):
    cats = list(reversed(cats))
    series = [(n, list(reversed(v))) for n, v in series]
    cd = CategoryChartData()
    cd.categories = cats
    for n, v in series:
        cd.add_series(n, v)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED_100, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    _style_chart(ch, title, legend=True, legend_pos=XL_LEGEND_POSITION.TOP)
    ch.legend.include_in_layout = legend_in_layout
    plot = ch.plots[0]
    plot.gap_width = 45
    plot.overlap = 100
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = '0"%";;""'
    dl.number_format_is_linked = False
    dl.font.size = Pt(12)
    dl.font.bold = True
    dl.font.color.rgb = WHITE
    dl.position = XL_LABEL_POSITION.CENTER
    for i, s in enumerate(plot.series):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = colors[i]
    ch.value_axis.visible = False
    ch.value_axis.has_major_gridlines = False
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(13)
    ca.tick_labels.font.color.rgb = DARK
    ca.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
    return ch


def line_chart(slide, x, y, w, h, cats, series, colors, title=None, maxv=None, dashed=(), below=()):
    from pptx.enum.chart import XL_MARKER_STYLE
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    cd = CategoryChartData()
    cd.categories = cats
    for n, v in series:
        cd.add_series(n, v)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    _style_chart(ch, title, legend=True)
    plot = ch.plots[0]
    plot.has_data_labels = True
    plot.data_labels.number_format = '0.0"%"'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.font.color.rgb = DARK
    plot.data_labels.position = XL_LABEL_POSITION.ABOVE
    for i, s in enumerate(plot.series):
        s.smooth = False
        s.format.line.color.rgb = colors[i]
        s.format.line.width = Pt(3)
        if i in dashed:
            s.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            s.data_labels.position = XL_LABEL_POSITION.BELOW
        if i in below:  # labels under the line, e.g. the lower of two close series
            dl = s.data_labels  # a series-level dLbls replaces the plot-level one: restate value, format and font
            dl.show_value = True
            dl.number_format = '0.0"%"'
            dl.number_format_is_linked = False
            dl.font.size = Pt(12)
            dl.font.color.rgb = DARK
            dl.position = XL_LABEL_POSITION.BELOW
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 10
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = colors[i]
        s.marker.format.line.color.rgb = WHITE
    va = ch.value_axis
    va.minimum_scale = 0
    if maxv:
        va.maximum_scale = maxv
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE4, 0xE4, 0xE4)
    va.tick_labels.font.size = Pt(12)
    va.tick_labels.font.color.rgb = GREY
    va.tick_labels.number_format = '0"%"'
    va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background()
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(13)
    ca.tick_labels.font.color.rgb = DARK
    ca.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
    return ch


def radar(slide, x, y, w, h, cats, series, colors, title=None):
    from pptx.enum.chart import XL_MARKER_STYLE
    cd = CategoryChartData()
    cd.categories = cats
    for n, v in series:
        cd.add_series(n, v)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.RADAR_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    _style_chart(ch, title, legend=True, legend_pos=XL_LEGEND_POSITION.TOP)
    for i, s in enumerate(ch.plots[0].series):
        s.format.line.color.rgb = colors[i]
        s.format.line.width = Pt(2.75)
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 8
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = colors[i]
    va = ch.value_axis
    va.minimum_scale = 0
    va.maximum_scale = 100
    va.major_unit = 25
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.font.color.rgb = GREY
    va.tick_labels.number_format = '0"%"'
    va.tick_labels.number_format_is_linked = False
    ch.category_axis.tick_labels.font.size = Pt(13)
    ch.category_axis.tick_labels.font.color.rgb = DARK
    return ch


ROSE = RGBColor(0xE8, 0x7A, 0x88)
SILVER = RGBColor(0xBF, 0xBF, 0xBF)
# saturated colours for baselines: grey is hard to see on a projector
BLUE = RGBColor(0x2F, 0x6F, 0xC9)
TEAL = RGBColor(0x14, 0x9C, 0x8C)
PURPLE = RGBColor(0x7B, 0x4F, 0xC0)
SLATE = RGBColor(0x3E, 0x4C, 0x5E)


# ------------------------------------------------------------------ data: Chapter 4 of the thesis
MAROON = RGBColor(0x7A, 0x10, 0x20)
# Table 4.3: effectiveness on D-test-J (accept, success, precision, FA, QLCoder on the same CVEs)
T43 = {"QLScout+Agent": (79.9, 69.2, 86.6, 10.7, 50.9), "QLScout": (32.5, 28.1, 86.5, 4.4, 51.3),
       "QLScout-NoLLM": (28.8, 23.8, 82.6, 5.0, 51.3), "QLScout-Min": (24.8, 22.2, 89.5, 2.6, 51.0),
       "CodeQL-SE": (100, 5.7, 5.7, 94.3, 51.6), "PatchSig": (98.1, 54.4, 55.4, 43.8, 51.3),
       "LLM-OneShot": (24.8, 10.9, 43.8, 14.0, 51.2), "LLM-Agent": (85.7, 61.2, 71.4, 24.5, 42.9),
       "LLM-Agent+Check": (75.5, 69.4, 91.9, 6.1, 42.9)}
# Table 4.4: same 49 CVEs of D-test-J60 (accept, success, precision, FA)
T44 = {"QLScout+Agent": (77.6, 69.4, 89.5, 8.2), "QLScout": (32.7, 30.6, 93.8, 2.0), "QLScout-NoLLM": (28.6, 26.5, 92.9, 2.0),
       "CodeQL-SE": (100, 6.1, 6.1, 93.9), "PatchSig": (98.0, 51.0, 52.1, 46.9), "LLM-OneShot": (18.4, 10.2, 55.6, 8.2),
       "LLM-Agent": (85.7, 61.2, 71.4, 24.5), "LLM-Agent+Check": (75.5, 69.4, 91.9, 6.1)}
QLC49 = 42.9
# Table 4.5: overlap with QLCoder (ours, QLCoder, both, only ours, union) on 160 / 159 CVEs
T45 = {"QLScout": (28.1, 51.3, 20.6, 7.5, 58.8), "QLScout-NoLLM": (23.8, 51.3, 18.1, 5.6, 56.9),
       "QLScout+Agent": (69.2, 50.9, 42.8, 26.4, 77.4)}
# Table 4.6: structure of accepted queries (location, internal names, H6 verified, barrier)
T47 = {"QLScout": (0, 15.4, 59.6, 30.8), "QLScout-NoLLM": (0, 21.7, 47.8, 30.4), "QLScout-Min": (0, 15.8, 42.1, 31.6)}
# Table 4.7: alert burden
ALERTS_BOTH = {"QLScout": (3.0, 90.6, 0.67), "QLCoder": (3.9, 88.6, 0.94)}
ALERT_PREC = [("QLScout", 76.0), ("QLCoder", 69.5), ("CodeQL", 4.6), ("IRIS", 3.2)]
# Table 4.8: generalization (preliminary): X2a invariant, X2b clean, X2b regression, X2c hits, X2c alerts/pair
# Table 4.8 (final G3, second run w9-*): X2a invariant | X2b clean | outside-GT alerts | regression (clean reverts) | X2c
G3 = [("QLScout", "30/40 (75%)", "37/39", "0.54", "23/29", "39/569 (6.9%)", "5.5"),
      ("   · nhãn H6 = đúng", "27/29 (93%)", "26/28", "0.75", "16/20", "–", "–"),
      ("   · nhãn H6 = sai", "3/11 (27%)", "11/11", "0.00", "7/9", "–", "–"),
      ("QLScout-NoLLM", "20/37 (54%)", "35/35", "0.09", "22/26", "–", "–"),
      ("QLScout+Agent", "51/74 (69%)", "67/72", "0.61", "42/54", "63/1281 (4.9%)", "3.2"),
      ("LLM-Agent", "46/63 (73%)", "61/62", "1.37", "38/49", "52/1378 (3.8%)", "6.4"),
      ("LLM-Agent+Check", "48/74 (65%)", "68/71", "0.28", "44/54", "60/1252 (4.8%)", "0.6")]
# Speaker script for the G3 slide
G3_SCRIPT = """Bảng 4.8 — kết quả G3 cuối cùng (lần chạy thứ hai, đã sửa bộ đo). Chỉ tính các query vốn Success trên ca gốc, trên D-test-J60 + D-test-P.

[Mục đích G3] Tiêu chí T1 chỉ đòi query báo trên bản lỗi và im trên bản vá. Một query "học thuộc" chính đoạn code bị sửa (tên hàm, tên lớp nội bộ của repo) cũng đạt T1. G3 kiểm tra query mô tả LỖ HỔNG chứ không mô tả COMMIT, bằng ba phép thử chạy nguyên query, không sửa một ký tự:
• X2a — đổi tên: đổi tên nhất quán mọi định danh khai báo trong repo (theo vị trí CodeQL đã phân giải; chỉ giữ tên khi lời gọi trỏ tới khai báo ngoài hoặc override hàm thư viện), dựng lại DB, query vẫn phải Success.
• X2b — theo thời gian: trên bản phát hành ≥ 6 tháng sau bản vá (trung vị 195 ngày), query phải im ở các hàm đã vá (sạch), kèm số cảnh báo mới ngoài GT; trên bản phát hành đầu tiên chứa bản vá mà đảo ngược bản vá (git apply -R, chỉ tính revert áp sạch), query phải bắt lại lỗi.
• X2c — dự án khác: chạy query của CVE A lên bản lỗi của mọi CVE B cùng CWE, đếm số lần trúng hàm lỗi của B.

[Kết quả chính]
• H6 dự đoán đúng tính bất biến khi đổi tên: 27/29 query có nhãn H6 vẫn Success (93%; Java 12/12), so với 3/11 query không có nhãn (27%; Java 0/4). Đây là kiểm chứng thực nghiệm của Mệnh đề bất biến đổi tên. Không phương pháp nào khác biết trước query nào sẽ sống sót.
• Tổng thể, QLScout 75% ≈ LLM-Agent 73% > LLM-Agent+Check 65%. QLScout-NoLLM phụ thuộc tên dự án nhiều nhất (54%, Java chỉ 5/14). Lần chạy đầu LLM-Agent đạt 91% là do công cụ đổi tên cũ bỏ sót tên nội bộ trùng thư viện; khi sửa, lợi thế đó biến mất.
• Theo thời gian: mọi phương pháp đều sạch 93–100% trên bản sau 6 tháng, và bắt lại lỗi 78–85% khi revert. Query của search ít cảnh báo mới ngoài GT (0.09 không LLM, 0.54 có LLM) so với LLM-Agent 1.37.
• X2c giữ nguyên: QLScout trúng hàm lỗi ở dự án khác nhiều nhất (6.9%) nhưng ồn hơn agent có bộ kiểm (5.5 so với 0.6 cảnh báo/cặp).

[Nói gì nếu bị hỏi] Python chấm lại tại máy với GT AST và bảng vị trí class đã sửa. QLScout+Agent = query của search khi search accept, query tầng 2 khi search từ chối. Điểm yếu thật: về tổng thể QLScout không bất biến hơn agent — ưu thế nằm ở việc nhãn H6 cho biết trước query nào bất biến."""
# Table 4.9: median cost per accepted case (runs, minutes, tokens)
T49 = [("QLScout-NoLLM", 11, 50.1, "0"), ("QLScout", 11, 53.4, "140k"), ("QLScout-OneShot", 6, 27.2, "43k"),
       ("LLM-Agent", 11, 34.0, "721k"), ("LLM-Agent+Check", 9, 32.9, "730k"), ("LLM-OneShot", 0, 2.1, "13k"),
       ("PatchSig", 3, 4.2, "0"), ("CodeQL-SE", 2, 4.4, "0")]
# Table 4.10: solved share of the 49 CVEs by budget (10, 20, 40, 80 runs)
T410 = {"QLScout-NoLLM": [8.2, 24.5, 26.5, 30.6], "QLScout": [18.4, 30.6, 30.6, 30.6]}
# Table 4.11: ablations on the 49 CVEs (variant success %, full success %)
T411 = [("QLScout-OneShot", 4.1, 30.6), ("w/o Frontier", 4.1, 26.5), ("w/o Batch", 10.2, 26.5),
        ("QLScout-Min (153 CVE)", 22.2, 28.8), ("Tier 1 only", 22.4, 26.5), ("w/o Descent", 24.5, 26.5),
        ("w/o Pruning", 26.5, 26.5), ("w/o H4", 24.5, 26.5)]
# Table 4.12: with and without LLM on 160 CVEs (accept, success, FA, precision)
T412 = {"QLScout-NoLLM": (28.8, 23.8, 5.0, 82.6), "QLScout": (32.5, 28.1, 4.4, 86.5)}
# Table 4.14: Python (accept, success, precision, FA)
T413 = {"QLScout+Agent": (80, 74, 92.5, 6), "QLScout": (48, 48, 100, 0), "QLScout-NoLLM": (46, 46, 100, 0),
        "QLScout-Min": (40, 40, 100, 0), "PatchSig": (100, 64, 64.0, 36), "LLM-OneShot": (26, 14, 53.8, 12),
        "LLM-Agent": (86, 60, 69.8, 26), "LLM-Agent+Check": (82, 74, 90.2, 8)}
# Table 4.15: refusals (share NoLLM, QLCoder NoLLM, share QLScout, QLCoder QLScout)
T414 = [("Search chạm giới hạn thời gian", 55.3, 49.2, 63.0, 50.0), ("Không có barrier nhân quả", 24.6, 50.0, 17.6, 42.1),
        ("Thiếu cặp source–sink", 12.3, 21.4, 9.3, 20.0), ("Không có code phân tích được", 6.1, 14.3, 6.5, 14.3),
        ("Hết ngân sách", 0.9, 100.0, 1.9, 100.0), ("Khác", 0.9, 0.0, 1.9, 0.0)]


def arrange(prs, concl, end, app):
    """Order the slides as: opening, main talk (MAIN), conclusion, end, appendix; add the presenter to the notes."""
    slides = list(prs.slides)
    ids = dict(zip([s.slide_id for s in slides], list(prs.slides._sldIdLst)))
    title = {s.slide_id: (s.shapes.title.text if s.shapes.title is not None else "") for s in slides}
    order = slides[:3]

    def tag(s, who, role="Trình bày"):
        nt = s.notes_slide.notes_text_frame
        nt.text = f"{role}: {who}. " + nt.text

    for part, beg, who in MAIN:
        hit = [s for s in slides if title[s.slide_id].startswith(beg)]
        assert len(hit) == 1, (beg, len(hit))
        order.append(hit[0])
        tag(hit[0], who)
    order += [concl, end]
    tag(concl, CONCLUSION_BY)
    done = {s.slide_id for s in order} | {app.slide_id}
    n_main = len(order)
    rest = [s for s in slides if s.slide_id not in done]
    for s in rest:
        tag(s, next(w for b, w in APPENDIX.items() if title[s.slide_id].startswith(b)), "Trả lời")
    order += [app] + rest
    assert title[order[SCOPE_SLIDE - 1].slide_id].startswith("Phạm vi bảo đảm")
    lst = prs.slides._sldIdLst
    for s in order:
        el = ids[s.slide_id]
        lst.remove(el)
        lst.append(el)
    print(n_main, "main slides,", len(order) - n_main - 1, "in the appendix")


def build():
    prs = new_deck()

    # ================================================================ opening
    prs.slides.add_slide(prs.slide_layouts[L_COVER])

    s = prs.slides.add_slide(prs.slide_layouts[L_TITLE])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    text(s, 1.2, 1.55, 10.9, 1.2, [[("QLScout", {"bold": True, "size": 60, "color": WHITE})]], align=PP_ALIGN.CENTER)
    text(s, 1.2, 2.85, 10.9, 1.3, [[("Tổng hợp truy vấn CodeQL có kiểm chứng từ bản vá bảo mật", {"size": 26, "color": WHITE})],
                                   [("bằng tìm kiếm dẫn hướng bởi phần dư", {"size": 26, "color": WHITE})]],
         align=PP_ALIGN.CENTER)
    text(s, 1.2, 4.6, 10.9, 0.9, [[("Tiểu luận học phần IT5440 · Trường Công nghệ Thông tin và Truyền thông, ĐHBK Hà Nội", {"size": 16, "color": WHITE})],
                                  [("Nhóm M4 · GVHD: PGS.TS Huỳnh Quyết Thắng", {"size": 16, "color": WHITE, "bold": True})]],
         align=PP_ALIGN.CENTER)

    s = content(prs, "Nội dung")
    items = [("1", "Đặt vấn đề & bài toán", "CVE tăng nhanh, query viết tay không theo kịp"),
             ("2", "Nghiên cứu liên quan", "Các hướng tổng hợp query và khoảng trống"),
             ("3", "Phương pháp QLScout", "Ràng buộc chấp nhận · Evidence tensor · RGX · QLScout+Agent"),
             ("4", "Thực nghiệm", "251 CVE Java & Python · bộ kiểm · tìm kiếm · kết hợp với agent"),
             ("5", "Demo và kết luận", "Tái lập một kết quả · Đóng góp · Hạn chế")]
    for i, (n, t, d) in enumerate(items):
        y = 1.25 + i * 1.02
        circle_num(s, 0.9, y, 0.75, n, fill=RED if i % 2 == 0 else GOLD, size=22)
        text(s, 1.9, y + 0.02, 9.5, 0.45, [[(t, {"bold": True, "size": 22})]])
        text(s, 1.9, y + 0.45, 9.5, 0.35, [[(d, {"size": 15, "color": GREY})]])

    # ================================================================ 1. problem
    s = content(prs, "Đặt vấn đề", notes="CVE tăng nhanh; query chuẩn bỏ sót; viết tay tốn thời gian.")
    stat(s, 0.7, 1.4, 3.7, ">40,000", "CVE mới được công bố\nchỉ riêng năm 2024")
    stat(s, 4.8, 1.4, 3.7, "27 / 120", "lỗ hổng được bộ query CodeQL\nchuẩn phát hiện (CWE-Bench-Java)")
    stat(s, 8.9, 1.4, 3.7, "giờ → ngày", "để viết tay một query\ncho một CVE")
    box(s, 0.7, 3.65, 11.9, 1.25, fill=LIGHT)
    text(s, 1.0, 3.8, 11.3, 1.0,
         [[("Bản vá bảo mật = nguồn tri thức sẵn có: ", {"bold": True, "size": 18, "color": RED}),
           ("phiên bản lỗi, phiên bản đã vá và diff mô tả chính xác lỗ hổng.", {"size": 18})]],
         anchor=MSO_ANCHOR.MIDDLE)
    for i, (t, d) in enumerate([("Phát hiện tái phát", "lỗi không quay lại khi chưa ai để ý"),
                                ("Variant analysis", "tìm cùng lỗi ở chỗ khác, dự án khác"),
                                ("Bộ query của đội", "detector có thể tái sử dụng")]):
        boxtext(s, 0.7 + i * 4.05, 5.15, 3.8, 1.2, t, d, fill=WHITE, line=GOLD, tcolor=RED)

    s = content(prs, "Bài toán: từ bản vá đến query có kiểm chứng",
                notes="Hình 1.1 của báo cáo. Đầu vào công khai, không ground truth, không người trong vòng lặp.")
    picture(s, "fig_task", 0.5, 1.15, 12.3, 4.3)
    box(s, 0.7, 5.6, 11.9, 0.85, fill=PINK)
    text(s, 0.95, 5.6, 11.4, 0.85, [[("Yêu cầu: ", {"bold": True, "size": 16, "color": RED}),
                                     ("báo luồng qua code vá trên P⁻ · im lặng trên P⁺ · khái quát vượt tên nội bộ · "
                                      "đúng với bộ kiểm dù LLM sai · nếu không được thì từ chối có lý do", {"size": 16})]],
         anchor=MSO_ANCHOR.MIDDLE)

    s = content(prs, "Hạn chế của hướng LLM viết query", notes="Năm hạn chế L1-L5 của Chương 1.")
    lim = [("L1", "Tính đúng phụ thuộc LLM", "lỗi của LLM thành lỗi của kết quả"),
           ("L2", "Tiêu chí chấp nhận lỏng", "query học thuộc repo vẫn ‘đạt’"),
           ("L3", "Không gian phi cấu trúc", "không thể tìm kiếm có hệ thống"),
           ("L4", "Chi phí theo số vòng", "mỗi ứng viên = 1 lần chạy CodeQL"),
           ("L5", "Thất bại im lặng", "không biết vì sao không có query")]
    for i, (k, t, d) in enumerate(lim):
        x = 0.6 + (i % 3) * 4.1
        y = 1.3 + (i // 3) * 2.45
        box(s, x, y, 3.85, 2.15, fill=LIGHT)
        circle_num(s, x + 0.2, y + 0.2, 0.7, k, size=16)
        text(s, x + 1.05, y + 0.25, 2.65, 0.7, [[(t, {"bold": True, "size": 17})]], anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.25, y + 1.1, 3.4, 0.9, [[(d, {"size": 15, "color": GREY})]])
    box(s, 8.8, 3.75, 3.85, 2.15, fill=RED)
    text(s, 9.05, 3.95, 3.4, 1.8, [[("QLCoder (2025)", {"bold": True, "size": 17, "color": WHITE})],
                                   [("53.4% / 176 CVE Java — nhưng LLM vẫn là người viết và quyết định query",
                                     {"size": 15, "color": WHITE})]], anchor=MSO_ANCHOR.MIDDLE)

    s = content(prs, "Ý tưởng: tìm kiếm có cấu trúc thay vì sinh văn bản tự do",
                notes="Hình 1.2 của báo cáo: hai paradigm tổng hợp query.")
    picture(s, "fig_paradigms", 0.4, 1.15, 8.6, 5.3)
    comment(s, 9.3, 1.25, 3.55, 5.1, [
        ("(a) Hướng hiện có: ", "LLM viết cả query, validator chỉ kiểm tra thô."),
        ("(b) QLScout: ", "LLM chỉ đề xuất từ vựng có căn cứ; tìm kiếm + CodeQL chạy thật quyết định."),
        ("Quan sát 1: ", "bản vá cho sẵn ví dụ dương (P⁻) và âm (P⁺)."),
        ("Quan sát 2: ", "taint reachability đơn điệu → cắt tỉa an toàn."),
    ], title="Hai hướng tiếp cận")

    # ================================================================ 2. related work
    s = content(prs, "Phân tích taint tĩnh",
                notes="Hình 2.1: ví dụ path traversal. Luồng tới new FileReader bị báo; luồng qua check canonical path thì không.")
    picture(s, "fig_taint", 0.5, 1.1, 12.3, 3.75)
    for i, (t, d) in enumerate([("Đơn điệu", "thêm source/sink chỉ thêm luồng; thêm barrier chỉ bớt luồng"),
                                ("Chỉ luồng tường minh", "theo phụ thuộc dữ liệu, không theo luồng điều khiển ngầm"),
                                ("Phụ thuộc đặc tả", "source, sink, sanitizer quá rộng → nhiều báo động giả")]):
        boxtext(s, 0.7 + i * 4.05, 5.05, 3.8, 1.35, t, d, fill=LIGHT if i else PINK, tcolor=RED, tsize=16, bsize=14)

    s = content(prs, "Bộ máy CodeQL: đơn vị chi phí là một lần chạy",
                notes="Hình 2.2: database dựng 1 lần / phiên bản; mỗi lần đánh giá query là 1 lần chạy.")
    picture(s, "fig_codeql", 0.5, 1.15, 12.3, 3.5)
    stat(s, 0.7, 4.85, 3.7, "1 DB", "dựng một lần cho\nmỗi phiên bản P⁻, P⁺", vsize=34)
    stat(s, 4.8, 4.85, 3.7, "1 run", "= 1 lần đánh giá query\n(đơn vị chi phí trong tiểu luận)", vsize=34)
    stat(s, 8.9, 4.85, 3.7, "MaD", "mô tả source / sink\ntheo sink kind, threat model", vsize=34)

    s = content(prs, "Khảo sát tài liệu theo PRISMA 2020",
                notes="Hình 2.3: tìm 1–13/12/2026 trên OpenAlex (gồm ACM, IEEE, USENIX) và arXiv. Quyết định sàng lọc do LLM (DeepSeek-V4-Flash) đưa ra "
                      "theo tiêu chí và quy tắc tác giả đặt, ở cả bước title/abstract và bước toàn văn. Người mới kiểm 6 quyết định "
                      "(3 ở mỗi bước); tệp kiểm tra 816 bản ghi đã chuẩn bị nhưng chưa kiểm, nên chưa có kappa. "
                      "977 bản ghi bị loại vì không có toàn văn mở; 34 trong số đó khớp cụm từ cốt lõi của nhóm G1–G3 (cận trên phần bỏ sót).")
    picture(s, "fig_prisma", 0.4, 1.1, 8.4, 5.4)
    comment(s, 9.1, 1.25, 3.75, 5.1, [
        ("Nguồn: ", "OpenAlex (ACM, IEEE, USENIX) + arXiv, 1–13/12/2026."),
        ("Quy tắc tự động: ", "loại trùng, ngoài lĩnh vực, không có bản truy cập mở."),
        ("Sàng lọc: ", "LLM quyết định theo tiêu chí của tác giả; người mới kiểm 6 quyết định."),
        ("Kết quả: ", "7.208 bản ghi → 48 công trình (42 tìm kiếm + 6 trích dẫn)."),
    ], title="Quy trình")

    s = content(prs, "Phân loại các hướng liên quan",
                notes="Hình 2.4: mỗi nhóm đóng góp một thành phần cho QLScout. VulFix2Rule (2026) là công trình gần nhất.")
    picture(s, "fig_taxonomy", 0.35, 1.1, 8.9, 5.35)
    comment(s, 9.45, 1.25, 3.4, 5.1, [
        ("LLM viết query: ", "đúng sai phụ thuộc LLM, chấp nhận lỏng."),
        ("Fix làm phép kiểm: ", "VulFix2Rule có đảm bảo, nhưng chỉ rule cú pháp trong một hàm."),
        ("Suy luận đặc tả: ", "IRIS ~238 cảnh báo / CVE, precision 3.2%."),
        ("Khoảng trống: ", "với query taint liên thủ tục: chưa có tìm kiếm có cấu trúc, ràng buộc nhân quả, giải thích từ chối."),
    ], title="Khoảng trống")

    # ================================================================ 3. method
    s = content(prs, "Bài toán minh hoạ trên một bản vá path traversal",
                notes="Hình 3.1: một giả thuyết được đánh giá trên cả hai phiên bản.")
    picture(s, "fig_problem", 0.35, 1.1, 8.7, 5.35)
    comment(s, 9.3, 1.25, 3.55, 5.1, [
        ("Trên P⁻: ", "query phải báo luồng đi qua callable bị vá (cam)."),
        ("Trên P⁺: ", "không còn luồng nào chạm code vá."),
        ("Barrier: ", "mô tả check mới bằng hành vi (thao tác public) để check yếu cũ không khớp."),
    ], title="Query cần làm gì")

    s = content(prs, "Tổng quan QLScout",
                notes="Hình 3.2: chuẩn bị 1 lần / ca; vòng RGX; chỉ bước kiểm chứng thật (V) được chấp nhận query.")
    picture(s, "fig_framework", 0.35, 1.05, 6.6, 5.45)
    steps = [("1", "Khai thác chính xác", "evidence tensor: 1 lần chạy chấm mọi tổ hợp"),
             ("2", "Phân tích phần dư", "ràng buộc nào vi phạm, ở đâu"),
             ("3", "Sinh ứng viên", "frontier · luật · LLM đề xuất có căn cứ"),
             ("4", "Lập lịch", "cắt tỉa chứng minh được · UCB theo chi phí"),
             ("5", "Mở rộng vùng", "atom → form → ngữ nghĩa"),
             ("V", "Kiểm chứng thật", "bước duy nhất được chấp nhận query")]
    for i, (k, t, d) in enumerate(steps):
        y = 1.2 + i * 0.86
        circle_num(s, 7.3, y + 0.08, 0.55, k, fill=RGBColor(0x1F, 0x7A, 0x70) if k == "V" else (RED if i % 2 == 0 else GOLD), size=15)
        text(s, 8.05, y, 4.8, 0.4, [[(t, {"bold": True, "size": 17})]])
        text(s, 8.05, y + 0.38, 4.8, 0.4, [[(d, {"size": 14, "color": GREY})]])

    s = content(prs, "Đóng góp 1 · Ràng buộc chấp nhận không cần ground truth",
                notes="Bảng 3.2 của báo cáo; H4, H5 chặt hơn tiêu chí hai phiên bản của QLCoder.")
    rows = [["", "Yêu cầu", "Loại bỏ query sai kiểu"],
            ["H2", "có luồng chạm code vá trên P⁻", "không bắt lỗi ở chỗ được vá"],
            ["H3", "không luồng nào chạm code vá trên P⁺", "không phân biệt lỗi và bản vá"],
            ["H4", "nếu có barrier: bỏ barrier → luồng trên P⁺ quay lại", "im lặng do trùng hợp (refactor)"],
            ["H5", "nếu có barrier: không cắt luồng nào trên P⁻", "khớp cả check yếu cũ"],
            ["S1", "giới hạn số cảnh báo", "quá rộng, nhiều nhiễu"],
            ["H6", "không atom tên nội bộ (mềm)", "học thuộc repository"]]
    table(s, 0.6, 1.3, 8.2, rows, [0.7, 3.75, 3.75], size=14, highlight={3, 4}, row_h=0.6)
    box(s, 9.2, 1.3, 3.5, 4.2, fill=PINK)
    text(s, 9.45, 1.5, 3.0, 3.9, [[("Khác biệt", {"bold": True, "size": 18, "color": RED})],
                                  [("H4: giải thích nhân quả", {"bold": True, "size": 15})],
                                  [("H5: barrier phân biệt", {"bold": True, "size": 15})],
                                  [("Trên D-QLC, 16/52 query accept có barrier và qua H4, H5 thật: đúng 16/16. 36 query còn lại (H4, H5 đúng hiển nhiên): đúng 29/36; 5/7 ca sai do code bị xóa hoặc chuyển chỗ",
                                    {"size": 13})],
                                  [("Mọi ràng buộc đơn điệu theo một chiều của lattice → dùng được để cắt tỉa trong tìm kiếm",
                                    {"size": 14})]])

    s = content(prs, "Không gian giả thuyết là một lattice → cắt tỉa an toàn",
                notes="Hình 3.4: (a) dải khả thi giữa up-set của H2 và down-set của H3, S1; (b) barrier tối tiểu = hitting set tối tiểu.")
    picture(s, "fig_lattice", 0.35, 1.1, 8.9, 5.35)
    comment(s, 9.45, 1.25, 3.4, 5.1, [
        ("(a) ", "H2 đúng trên up-set, H3 và S1 trên down-set → nghiệm khả thi là một dải lồi."),
        ("Cắt tỉa: ", "vi phạm H2 loại mọi giả thuyết nhỏ hơn; vi phạm H3/S1 loại mọi giả thuyết lớn hơn."),
        ("(b) ", "barrier tối tiểu = hitting set tối tiểu, ví dụ {g} và {t}."),
    ], title="Tính đơn điệu")

    s = content(prs, "Đóng góp 2 · Evidence tensor: một lần chạy, chấm mọi tổ hợp",
                notes="Hình 3.3: mỗi ô lưu cảnh báo chạm vùng vá của một cặp (source, sink) trên D⁻ và D⁺.")
    picture(s, "fig_tensor", 0.35, 1.1, 8.9, 5.35)
    stat(s, 9.5, 1.3, 3.3, "2 runs", "một lần / database\nlấp đầy mọi ô", vsize=36)
    stat(s, 9.5, 3.05, 3.3, "∪ ô", "đánh giá một giả thuyết\nkhông chạy lại CodeQL", vsize=36)
    stat(s, 9.5, 4.8, 3.3, "lưu lại", "đổi chiến lược tìm kiếm\nkhông cần chạy lại", vsize=36)

    s = content(prs, "Đóng góp 3 · Mở rộng dẫn hướng bởi phần dư (RGX)",
                notes="Hình 3.5: (a) ứng viên theo bán kính call graph quanh vùng vá; (b) ngôn ngữ giả thuyết lớn dần theo tầng.")
    picture(s, "fig_expansion", 0.35, 1.1, 8.9, 5.35)
    comment(s, 9.45, 1.25, 3.4, 5.1, [
        ("Bán kính ρ: ", "ρ=0 trong vùng vá, ρ=1, 2 ra các hàm lân cận; relevance 1 / 0.5 / 0.25."),
        ("Tầng I → II → III: ", "atom → form ngữ pháp mới → ngữ nghĩa (χ = arg); chỉ mở tầng trên khi tầng dưới cạn."),
        ("Phần dư: ", "chỉ sinh ứng viên sửa đúng ràng buộc đang vi phạm."),
    ], title="Mở rộng có định hướng")

    s = content(prs, "Đảm bảo hình thức của RGX", notes="Các mệnh đề của Chương 3.")
    gs = [("Dừng", "số vòng bị chặn bởi ngân sách và số tầng"),
          ("Anytime", "query tốt nhất chỉ tốt lên theo thời gian"),
          ("Đúng với bộ kiểm", "mọi query được chấp nhận đều qua CodeQL chạy thật, LLM sai cũng vậy"),
          ("Bất biến đổi tên", f"query không atom nội bộ giữ nguyên khi đổi tên (có điều kiện, xem slide {SCOPE_SLIDE})"),
          ("Đầy đủ tương đối", f"tìm được nghiệm nếu có trong ngôn ngữ giả thuyết (có điều kiện, xem slide {SCOPE_SLIDE})"),
          ("Chứng chỉ từ chối", "nêu phần dư còn mở và các tầng đã cạn")]
    for i, (t, d) in enumerate(gs):
        x = 0.6 + (i % 3) * 4.1
        y = 1.35 + (i // 3) * 2.5
        box(s, x, y, 3.85, 2.2, fill=PINK if i == 2 else LIGHT)
        circle_num(s, x + 0.25, y + 0.25, 0.65, str(i + 1), fill=RED if i % 2 == 0 else GOLD, size=16)
        text(s, x + 1.1, y + 0.25, 2.6, 0.65, [[(t, {"bold": True, "size": 18, "color": RED})]], anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.25, y + 1.1, 3.4, 0.95, [[(d, {"size": 15})]])

    # ---- method: combination with a certificate-guided agent
    s = content(prs, "Đóng góp 4 · QLScout+Agent: kết hợp qua chứng chỉ từ chối",
                notes="Mục 3.10 của báo cáo. Giữ nguyên mọi câu trả lời của QLScout; chỉ ca bị từ chối chuyển cho agent, "
                      "kèm chứng chỉ; mọi bài nộp của agent phải qua H2, H3, S1 trên CodeQL chạy thật (H4, H5 chỉ áp dụng cho barrier của tìm kiếm).")
    boxtext(s, 0.6, 1.35, 2.9, 1.3, "Ca CVE", "diff · P⁻ · P⁺ · CWE", fill=LIGHT, tcolor=DARK, tsize=17, bsize=13)
    arrow(s, 3.6, 1.82)
    boxtext(s, 4.15, 1.35, 3.0, 1.3, "Tầng 1 · QLScout", "tìm kiếm RGX + kiểm chứng thật", fill=RED, tcolor=WHITE,
            bcolor=WHITE, tsize=17, bsize=13)
    arrow(s, 7.25, 1.82)
    boxtext(s, 7.8, 1.35, 4.95, 1.3, "accepted / flagged → trả về nguyên vẹn",
            "giữ mọi đảm bảo của Chương 3 · không tốn thêm chi phí", fill=PINK, tcolor=RED, tsize=16, bsize=13)
    arrow(s, 5.45, 2.75, down=True)
    boxtext(s, 4.15, 3.25, 3.0, 1.45, "refused", "+ chứng chỉ: phần dư R2/R3, lớp lỗi và mức đã tìm, ứng viên đã loại",
            fill=LIGHT, tcolor=DARK, tsize=17, bsize=12)
    arrow(s, 7.25, 3.75)
    boxtext(s, 7.8, 3.25, 4.95, 1.45, "Tầng 2 · Agent LLM viết query",
            "ngân sách CodeQL còn lại (≥ 12) · mỗi bài nộp phải qua H2, H3, S1 · không qua → từ chối",
            fill=GOLD, tcolor=WHITE, bcolor=WHITE, tsize=17, bsize=13)
    comment(s, 0.6, 4.95, 12.15, 1.45, [
        ("Đảm bảo: ", "độ phủ không giảm (ca QLScout giải giữ nguyên query) · mọi câu trả lời đều qua bộ ràng buộc."),
        ("Minh bạch: ", "mỗi query gắn nguồn gốc — từ tìm kiếm (có đảm bảo hình thức) hay từ agent (chỉ qua bộ kiểm)."),
    ], title="Tính chất")


    # ---- scope of the guarantees (Evidence/THEOREM_AUDIT.md section 2)
    s = content(prs, "Phạm vi bảo đảm: điều gì được chứng minh, điều gì không",
                notes="THEOREM_AUDIT §2. A8 phải nói về cả lô vì rollback loại mọi atom của lô: một atom của nghiệm có thể mất do atom khác trong lô chậm. Mọi bảo đảm là đối với bộ kiểm H1–H5, S1, không phải đối với nhãn tham chiếu. "
                      "A7 bị vi phạm ở 3 CVE: CVE-2019-10219, CVE-2022-28367, CVE-2025-26074 (không LLM, 80 lượt chạy vẫn không giải). "
                      "A8 bị vi phạm ở 5 CVE: CVE-2019-17572, CVE-2023-41044, CVE-2025-24790, CVE-2025-27528, CVE-2025-53622 "
                      "(có LLM thì hết giờ; CVE-2025-24790 không LLM xong trong 49 phút).")
    rows = [["Được bảo đảm", "Điều kiện"],
            ["Query accept đã chạy thật trên P⁻, P⁺ và qua H1–H5, S1, với mọi đầu ra LLM", "không (H4, H5 chỉ có nội dung khi query có barrier: 16/52)"],
            ["Incumbent chỉ tốt lên; dừng lúc nào cũng có nghiệm tốt nhất đã kiểm", "không"],
            ["Dừng trong giới hạn I, B, thời gian", "không"],
            ["Query nhãn H6 bất biến khi đổi tên", "đổi tên giữ tên thư viện, literal, override"],
            ["Đầy đủ tương đối. A8: không lô mở rộng hay nhóm barrier nào chứa một thành phần của nghiệm bị hết giờ", "A1 chính xác, A4–A9, C1–C6"]]
    table(s, 0.5, 1.2, 7.3, rows, [4.9, 2.4], size=12, row_h=0.6, highlight={1})
    box(s, 8.05, 1.2, 4.8, 3.6, fill=LIGHT)
    text(s, 8.3, 1.3, 4.4, 3.4, [[("Không được bảo đảm", {"bold": True, "size": 17, "color": RED, "after": 6})],
                                 [("• Đúng so với nhãn: 7/52 query Java accept vẫn sai (D-QLC)", {"size": 13, "after": 4})],
                                 [("• Check chặn được mọi payload", {"size": 13, "after": 4})],
                                 [("• Đầy đủ trong cài đặt thật: A1 chỉ xấp xỉ với CodeQL", {"size": 13, "after": 4})],
                                 [("• Tối ưu toàn cục giữa các tầng", {"size": 13, "after": 4})],
                                 [("• Query do agent viết (tầng 2): chỉ qua H2, H3, S1", {"size": 13})]])
    comment(s, 0.5, 5.0, 12.35, 1.45, [
        ("A7 bị vi phạm (3 CVE): ", "CVE-2019-10219, CVE-2022-28367, CVE-2025-26074 chỉ giải được khi có LLM, kể cả khi không LLM chạy 80 lượt: thành phần còn thiếu nằm ngoài frontier."),
        ("A8 bị vi phạm (5 CVE): ", "CVE-2019-17572, CVE-2023-41044, CVE-2025-24790, CVE-2025-27528, CVE-2025-53622 giải được khi không LLM nhưng hết giờ khi có LLM."),
    ], title="Phản ví dụ trong thực nghiệm (8/160 CVE)")

    # ================================================================ 4. experiments
    s = content(prs, "Thiết lập thực nghiệm", notes="Bảng 4.1 và 4.2; môi trường Kaggle (11 tài khoản). 7.362 đơn vị log = 6.811 trong kaggle_units.json "
                      "(6.254 lượt chạy phương pháp trên ca, còn lại là dựng database, facts và 7 đơn vị lệch mã) + 551 của phép kiểm khái quát.")
    rows = [["Tập dữ liệu", "Nội dung", "CVE"],
            ["D-test-J", "CWE-Bench-Java (test chính)", "201"],
            ["D-QLC", "tập con có kết quả QLCoder công bố", "161"],
            ["D-test-J60", "60 ca phân tầng theo CWE", "60"],
            ["D-test-P", "Python mới, chọn từ OSV, seed cố định", "50"],
            ["D-dev", "chỉ dùng để thiết kế, tinh chỉnh", "20"]]
    table(s, 0.6, 1.3, 6.4, rows, [1.5, 4.0, 0.9], size=14, row_h=0.52, highlight={4})
    text(s, 7.4, 1.25, 5.3, 0.45, [[("So sánh với", {"bold": True, "size": 18, "color": RED})]])
    groups = [("QLCoder", "kết quả công bố"), ("CodeQL-SE", "bộ query chuẩn"), ("PatchSig", "chữ ký bản vá"),
              ("LLM-OneShot", "LLM viết 1 lần"), ("LLM-Agent", "agent + CodeQL"), ("LLM-Agent+Check", "+ bộ kiểm QLScout")]
    for i, (t, d) in enumerate(groups):
        x = 7.4 + (i % 2) * 2.7
        y = 1.8 + (i // 2) * 0.95
        boxtext(s, x, y, 2.55, 0.8, t, d, fill=LIGHT, tcolor=RED, tsize=14, bsize=12, pad=0.1)
    for i, (v, l) in enumerate([("≈1,010", "phiên Kaggle"), ("≈8,200", "giờ máy"), ("7,362", "đơn vị trong log"),
                                ("Success · Precision · FA", "chấm như QLCoder (T1)")]):
        x = 0.6 + i * 3.05
        text(s, x, 4.85, 2.9, 0.6, [[(v, {"bold": True, "size": 24 if i < 3 else 17, "color": RED})]], align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.BOTTOM)
        text(s, x, 5.5, 2.9, 0.5, [[(l, {"size": 14, "color": GREY})]], align=PP_ALIGN.CENTER)
    text(s, 0.6, 6.05, 12.2, 0.4, [[("Nhãn Python: sinh bằng luật tự động từ các hàm không phải test bị bản vá thay đổi, "
                                     "nên kết quả Python chỉ là thăm dò.", {"size": 12, "color": GREY, "italic": True})]])

    # ---- independence of the ground truth (Evidence/GROUND_TRUTH.md)
    s = content(prs, "Nhãn tham chiếu: phụ thuộc vào bản vá đến mức nào?",
                notes="GROUND_TRUTH.md; đo bằng Evidence/scripts/gt_overlap_java.py trên 161/161 CVE của D-QLC. "
                      "Nhãn Python: 227/227 dòng sinh bằng luật AST. Gán nhãn độc lập: Phương án 2, P2.2, trước 20/04/2027.")
    for i, (v, l) in enumerate([("98,3%", "dòng nhãn Java lấy từ commit sửa lỗi (972/989)"),
                                ("77,7%", "nhãn Java không phải test nằm trong ΔV (634/816)"),
                                ("227/227", "dòng nhãn Python sinh bằng luật AST từ bản vá")]):
        x = 0.6 + i * 4.1
        box(s, x, 1.25, 3.85, 1.9, fill=PINK if i < 2 else LIGHT)
        text(s, x + 0.15, 1.35, 3.55, 0.8, [[(v, {"bold": True, "size": 34, "color": RED if i < 2 else GOLD})]],
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.2, 2.2, 3.45, 0.85, [[(l, {"size": 14})]], align=PP_ALIGN.CENTER)
    text(s, 0.6, 3.35, 12.2, 0.45, [[("Nhãn Java không trùng ΔV:", {"bold": True, "size": 15}),
                                     (" 164 nhãn là phương thức test · 142 nhãn là phương thức không bị sửa trong tệp thuộc ΔV · "
                                      "một đường được tính khi đi qua một phương thức có nhãn (như QLCoder)", {"size": 15})]])
    comment(s, 0.6, 4.0, 12.2, 2.4, [
        ("Hệ quả cho Java: ", "nhãn và H2, H3 cùng dựa trên bản vá, nên một phần precision có thể đến từ đó. Đúng/accept của QLScout: mọi nhãn trong ΔV 29/34, một phần 12/14; chưa có ca nào xác nhận nhãn nằm ngoài ΔV."),
        ("Hệ quả cho Python: ", "nhãn gần như trùng ΔV, nên kết quả Python chỉ là thăm dò, không dùng làm bằng chứng; kiểm định chính chỉ dùng Java."),
        ("Kế hoạch: ", "2 người gán nhãn độc lập (không xem ΔV và đầu ra QLScout), đo Cohen's κ; Java: dùng PoC hoặc báo cáo khai thác thay cho diff."),
    ], title="Đánh giá")

    s = content(prs, "Câu hỏi nghiên cứu",
                notes="Bảng 1.2 tiểu luận: bài báo gộp 6 RQ thành 4. RQ1 tin cậy = RQ2 (tính đúng); RQ2 độ phủ = RQ1; "
                      "RQ3 khái quát = RQ2 (đổi tên); RQ4 cơ chế, LLM, chi phí = RQ3 + RQ4 + RQ5; Python (RQ6) nằm trong RQ1–RQ3.")
    rqs = [("RQ1", "Hiệu quả", "giải được bao nhiêu CVE — đơn lẻ và khi kết hợp agent?"),
           ("RQ2", "Chất lượng", "query có chính xác, gọn, khái quát?"),
           ("RQ3", "Chi phí", "bao nhiêu lần chạy CodeQL, token?"),
           ("RQ4", "Ablation", "mỗi thành phần đóng góp gì?"),
           ("RQ5", "Vai trò LLM", "LLM đổi tính đúng hay chỉ tốc độ?"),
           ("RQ6", "Độc lập ngôn ngữ", "có chuyển sang Python được không?")]
    for i, (k, t, d) in enumerate(rqs):
        x = 0.6 + (i % 2) * 6.15
        y = 1.3 + (i // 2) * 1.65
        box(s, x, y, 5.9, 1.4, fill=LIGHT)
        circle_num(s, x + 0.2, y + 0.25, 0.9, k, size=15, fill=RED if i % 2 == 0 else GOLD)
        text(s, x + 1.3, y + 0.2, 4.4, 0.5, [[(t, {"bold": True, "size": 19})]])
        text(s, x + 1.3, y + 0.72, 4.4, 0.5, [[(d, {"size": 15, "color": GREY})]])
    text(s, 0.6, 6.15, 12.2, 0.4, [[("Bài báo gộp thành 4 RQ: tin cậy (RQ2) · độ phủ (RQ1) · khái quát (RQ2) · "
                                     "cơ chế, LLM, chi phí (RQ3–RQ5); Python (RQ6) nằm trong cả ba RQ đầu.",
                                     {"size": 12, "color": GREY, "italic": True})]])

    # ---- RQ1 headline: QLScout+Agent vs QLCoder
    s = content(prs, "RQ1 · QLScout+Agent: +18,2 điểm % so với kết quả công bố của QLCoder",
                notes="Bảng 4.3 và 4.5: 159–160 CVE của D-QLC; QLCoder là kết quả CÔNG BỐ (Claude, CodeQL 2.22.2), không chạy lại. McNemar p<0,001.")
    cats = ["QLScout-NoLLM", "QLScout", "QLScout+Agent"]
    bar_chart(s, 0.4, 1.1, 7.0, 4.0, cats,
              [("Phương pháp", [T45[k][0] for k in cats]), ("QLCoder công bố (cùng CVE)", [T45[k][1] for k in cats])],
              [RED, GREY], title="Success trên D-QLC (% CVE)", horizontal=False, maxv=85, legend=True, gap=70)
    b = T45["QLScout+Agent"]
    stat(s, 7.7, 1.3, 2.5, "110 / 81", "CVE giải được\nQLScout+Agent / QLCoder", vsize=32, lsize=13)
    stat(s, 10.3, 1.3, 2.5, "42", "CVE chỉ QLScout+Agent\ngiải được", vsize=32, lsize=13)
    stat(s, 7.7, 3.2, 2.5, "13", "CVE QLCoder giải\nmà ta bỏ sót", vsize=32, lsize=13)
    stat(s, 10.3, 3.2, 2.5, f"{b[4]:.0f}%", "độ phủ khi chạy\ncả hai công cụ", vsize=32, lsize=13)
    comment(s, 0.6, 5.3, 12.2, 1.1, [
        ("Nhận xét: ", "so với số công bố (khác mô hình, khác phiên bản CodeQL): 69.2% vs 50.9%, p<0,001, CI theo cụm repo của chênh lệch [9,4; 26,8]. 45/110 ca do search giải (41%), "
                       "65 ca do agent. Trên 49 CVE, bằng đúng LLM-Agent+Check (34 = 34; CI chênh lệch [−10,2; +9,6], không đặt biên non-inferiority trước) → phần lớn chênh lệch do mô hình mới + bộ kiểm, không do RGX."),
    ], title="")

    # ---- RQ1 bubble: success vs precision, size = accept (all methods on the same 49 CVEs of D-test-J60)
    s = content(prs, "RQ1 · Đơn lẻ, QLScout ít accept sai nhưng trả lời ít",
                notes="Bảng 4.4: cùng 49 CVE của D-test-J60 cho mọi phương pháp. Trục ngang Success, trục dọc Precision, "
                      "kích thước = tỉ lệ accept. Trên toàn D-QLC (160 CVE) precision của QLScout là 86.5% [75, 93].")
    R_, L_, A_, B_ = XL_LABEL_POSITION.RIGHT, XL_LABEL_POSITION.LEFT, XL_LABEL_POSITION.ABOVE, XL_LABEL_POSITION.BELOW
    # LLM-Agent+Check sits almost on QLScout+Agent: draw it first (QLScout+Agent on top), label it above and ours to the right
    style = {"LLM-Agent+Check": (GOLD, A_), "QLScout+Agent": (MAROON, R_), "QLScout": (RED, A_), "QLScout-NoLLM": (RED, L_),
             "LLM-Agent": (BLUE, R_), "PatchSig": (TEAL, R_), "LLM-OneShot": (PURPLE, R_), "CodeQL-SE": (SLATE, R_)}
    pts = [(k, T44[k][1], T44[k][2], T44[k][0], style[k][0], style[k][1]) for k in style]
    ch = bubble(s, 0.4, 1.1, 8.4, 5.35, pts, title="Success vs Precision trên cùng 49 CVE (kích thước = tỉ lệ accept)",
                xt="Success (%)", yt="Precision khi accept (%)", xmax=100, ymax=120, scale=45)
    ch.value_axis.major_unit = 20
    comment(s, 9.05, 1.25, 3.8, 5.1, [
        ("Mạnh: ", "trên cùng 49 CVE, 15/16 query QLScout accept là đúng (93.8%); LLM-Agent 30/42 (71.4%), Fisher p=0,087. "
                   "Trên toàn 160 CVE: 45/52 (86.5%)."),
        ("Ngang: ", "LLM-Agent+Check 34/37 (91.9%), dùng chính bộ kiểm của QLScout."),
        ("Yếu: ", f"Success đơn lẻ 26.5–30.6% < QLCoder {QLC49}% (công bố), vì QLScout từ chối thay vì đoán → lý do có QLScout+Agent."),
    ])

    # ---- RQ1 composition on 49 common CVEs
    s = content(prs, "RQ1 · Trên cùng 49 CVE: kết hợp giữ được độ chính xác",
                notes="Bảng 4.4: mọi phương pháp trên cùng 49 CVE của D-test-J60. Từ chối = 100% − Accept.")
    order = ["QLScout+Agent", "QLScout", "QLScout-NoLLM", "LLM-Agent+Check", "LLM-Agent", "PatchSig", "LLM-OneShot", "CodeQL-SE"]
    succ = [T44[k][1] for k in order]
    fa = [T44[k][3] for k in order]
    ref = [round(100 - T44[k][0], 1) for k in order]
    stacked100(s, 0.4, 1.1, 8.4, 5.35, order, [("Đúng (Success)", succ), ("Accept sai", fa), ("Từ chối", ref)],
               [RED, GOLD, SILVER], title="Kết quả trên mỗi CVE (% của 49 CVE)")
    comment(s, 9.05, 1.25, 3.8, 5.1, [
        ("QLScout+Agent: ", "34 CVE đúng (69.4%) so với QLCoder công bố 21 (42.9%); bằng LLM-Agent+Check (34, p=1)."),
        ("QLScout: ", "accept 16: 15 đúng, 1 sai (93.8%); ít accept sai, nhưng chỉ trả lời 16/49 CVE."),
        ("LLM-Agent: ", "24.5% số ca là accept sai; bộ kiểm giảm 12 → 3 (p=0,035 sau Holm)."),
        ("Từ chối ", "là kết quả an toàn: người dùng không nhận query sai."),
    ])

    # ---- RQ2 alerts
    s = content(prs, "RQ2 · Query gọn: ít cảnh báo, chính xác hơn QLCoder",
                notes="Bảng 4.7. Trung bình mỗi CVE; QLCoder, IRIS, CodeQL theo kết quả công bố.")
    a, q = ALERTS_BOTH["QLScout"], ALERTS_BOTH["QLCoder"]
    bar_chart(s, 0.4, 1.1, 5.3, 4.1, ["Cảnh báo trên P⁻", "Còn lại trên P⁺"],
              [("QLScout", [a[0], a[2]]), ("QLCoder", [q[0], q[2]])], [RED, GREY],
              title="33 CVE cả hai cùng giải (trung bình / CVE)", horizontal=False, fmt="0.0#", maxv=5, legend=True, gap=80)
    bar_chart(s, 6.0, 1.1, 4.2, 4.1, [n for n, _ in ALERT_PREC], [("p", [v for _, v in ALERT_PREC])], [RED],
              title="Precision cảnh báo", maxv=100, point_colors=[RED, GREY, SILVER, SILVER], gap=50, label_w=1.1)
    stat(s, 10.3, 1.4, 2.6, "238 → 3.1", "cảnh báo / CVE\nIRIS → QLScout", vsize=28, lsize=13)
    stat(s, 10.3, 3.2, 2.6, "13.6 → 3.1", "cảnh báo / CVE\nCodeQL chuẩn → QLScout", vsize=28, lsize=13)
    comment(s, 0.6, 5.4, 12.2, 1.0, [
        ("Nhận xét: ", "ít cảnh báo hơn QLCoder (3.0 vs 3.9), precision cảnh báo cao hơn (90.6% vs 88.6%), "
                       "ít cảnh báo sót sau khi vá (0.67 vs 0.94)."),
    ], title="")

    # ---- RQ2 checker
    s = content(prs, "Kết quả chính · Bộ ràng buộc làm agent LLM chính xác hơn",
                notes="LLM-Agent vs LLM-Agent+Check trên cùng 49 CVE (Bảng 4.4); cấu trúc query (Bảng 4.6). "
                      "Cùng chiều với VulFix2Rule: rule của LLM phải qua phép kiểm thì cảnh báo trên code chưa thấy giảm 8,6 → 0,9 / fix (đại lượng khác, không so trực tiếp).")
    ag, ck = T44["LLM-Agent"], T44["LLM-Agent+Check"]
    bar_chart(s, 0.4, 1.1, 6.0, 4.25, ["Accept sai", "Success", "Precision"],
              [("LLM-Agent", [ag[3], ag[1], ag[2]]), ("LLM-Agent+Check", [ck[3], ck[1], ck[2]])],
              [GREY, RED], title="Cùng agent, thêm bộ kiểm của QLScout (49 CVE)", horizontal=False, maxv=110,
              legend=True, gap=70)
    stat(s, 6.8, 1.3, 2.9, "0%", "query QLScout gắn cứng\nđường dẫn / số dòng", vsize=44)
    stat(s, 9.85, 1.3, 2.9, f"{T47['QLScout'][2]:.0f}%", "query QLScout kiểm chứng\nH6 (không atom nội bộ)", vsize=44)
    stat(s, 6.8, 3.25, 2.9, "12 → 3", "accept sai của agent\ntrên Java khi có bộ kiểm", vsize=44)
    stat(s, 9.85, 3.25, 2.9, "13 → 4", "accept sai của agent trên Python\n(thăm dò: GT lấy từ bản vá)", vsize=44)
    comment(s, 0.6, 5.5, 12.2, 0.9, [
        ("Nhận xét: ", "H2, H3, S1 đưa precision của agent từ 30/42 (71.4%) lên 34/37 (91.9%): +20,5 điểm, CI theo cụm repo [6,9; 34,7]; "
                       "accept sai p_H = 0,035; Success không giảm (30 → 34). H4, H5 không được đo ở đây."),
    ], title="")

    # ---- selective comparison (stats.json, key "selective")
    s = content(prs, "So sánh công bằng khi một phương pháp được quyền từ chối",
                notes="Một công cụ từ chối mọi ca sẽ không có accept sai, nên phải đọc precision cùng số ca được trả lời "
                      "(selective classification, El-Yaniv & Wiener 2010). McNemar cho accept sai: p_H = 0,014. "
                      "Trên D-QLC, 52 CVE mà cả QLScout và PatchSig cùng accept: 45 so với 33 đúng (p = 0,004).")
    SEL = json.load(open(STATS, encoding="utf-8"))["selective"]
    j60 = SEL["D-test-J60 (49)"]
    names = ["QLScout", "LLM-Agent", "LLM-Agent+Check", "QLScout+Agent"]
    rows = [["49 CVE của D-test-J60"] + names]
    for lab, key in (("accept", "accepted"), ("từ chối", "refused"), ("cắm cờ", "flagged"), ("không có query hợp lệ", "invalid"),
                     ("đúng (Success)", "correct"), ("accept sai", "false_accepts")):
        rows.append([lab] + [str(j60[n][key]) for n in names])
    rows.append(["đúng / accept"] + [f"{j60[n]['correct']}/{j60[n]['accepted']}" for n in names])
    both = SEL["both accept: QLScout vs LLM-Agent (J60-49)"]
    rows.append([f"đúng trên {both['n']} CVE cả hai cùng accept", str(both["a_correct"]), str(both["b_correct"]), "–", "–"])
    table(s, 0.6, 1.2, 12.1, rows, [4.3, 1.9, 1.9, 2.1, 1.9], size=14, highlight={7, 8}, row_h=0.4)
    comment(s, 0.6, 5.0, 12.1, 1.45, [
        ("Ít accept sai hơn: ", "1 so với 12 của LLM-Agent, p_H = 0,014 (có ý nghĩa)."),
        ("Precision cao hơn: ", "15/16 so với 30/42, Fisher p = 0,087 (cùng chiều, chưa có ý nghĩa). Lợi thế nằm ở việc từ chối các ca agent làm sai, đổi lại số ca đúng ít hơn một nửa."),
    ], title="")

    # ---- RQ2 generalization (final)
    s = content(prs, "RQ2 · Khái quát hoá (G3): nhãn H6 dự đoán đúng query bất biến", notes=G3_SCRIPT)
    rows = [["Phương pháp", "X2a đổi tên", "X2b sạch", "ngoài GT", "X2b revert", "X2c dự án khác", "cảnh báo/cặp"]]
    for r in G3:
        rows.append(list(r))
    table(s, 0.6, 1.2, 12.1, rows, [2.7, 1.7, 1.3, 1.2, 1.4, 2.3, 1.5], size=12, highlight={2}, row_h=0.44)
    comment(s, 0.6, 4.95, 12.1, 1.5, [
        ("X2a: ", "query có nhãn H6 vẫn đúng sau đổi tên 93% (Java 12/12), không nhãn 27%; tổng thể QLScout 75% ≈ LLM-Agent 73%."),
        ("X2b: ", "mọi phương pháp sạch 93–100% sau ≥ 6 tháng; search ít cảnh báo ngoài GT hơn LLM-Agent (0.54 vs 1.37)."),
        ("X2c: ", "QLScout trúng hàm lỗi ở dự án khác cùng CWE nhiều nhất (6.9%), nhưng ồn hơn agent có bộ kiểm."),
    ], title="")

    # ---- RQ3 cost
    s = content(prs, "RQ3 · Chi phí: không cần LLM, hoặc 1/5 token của agent",
                notes="Bảng 4.9 và 4.10. Nếu hỏi QLCoder: công bố trung bình 62 phút, 4,6M token (tính cả cache), 2,90 USD / CVE với Claude; khác model và máy, chỉ so bậc độ lớn.")
    rows = [["Phương pháp", "CodeQL runs", "Phút", "Token LLM"]]
    for n, r_, m, t in T49:
        rows.append([n, f"{r_}", f"{m:.0f}", t])
    table(s, 0.6, 1.25, 6.6, rows, [2.4, 1.5, 1.2, 1.5], size=13, highlight={1, 2}, row_h=0.46)
    text(s, 0.6, 5.5, 6.6, 0.4, [[("Trung vị trên mỗi ca được accept (D-test-J).", {"size": 12, "color": GREY, "italic": True})]])
    line_chart(s, 7.5, 1.1, 5.4, 3.3, ["10 runs", "20 runs", "40 runs", "80 runs"],
               [("QLScout-NoLLM", T410["QLScout-NoLLM"]), ("QLScout", T410["QLScout"])],
               [GREY, RED], title="Success theo ngân sách CodeQL (49 CVE)", maxv=40, below=(0,))
    comment(s, 7.5, 4.55, 5.4, 1.85, [
        ("Mạnh: ", "0 token; 11 lần chạy / ca nhờ evidence tensor; 140k token so với ~720k của agent; bão hoà từ ~20 runs."),
        ("Yếu: ", "50–53 phút / ca, ~1.5× agent."),
    ])

    # ---- RQ4 ablation
    s = content(prs, "RQ4 · Vòng mở rộng theo phần dư là lõi của phương pháp",
                notes="Bảng 4.11: chênh lệch Success bản đầy đủ − biến thể trên cùng CVE (điểm %).")
    drops = [round(f - v, 1) for _, v, f in T411]
    bar_chart(s, 0.4, 1.1, 8.4, 5.35, [n for n, _, _ in T411], [("drop", drops)], [RED],
              title="Success giảm khi bỏ thành phần (điểm %)", maxv=30, fmt='0.0',
              point_colors=[RED if d >= 9 else (GOLD if d > 0 else SILVER) for d in drops], gap=45, label_w=2.2)
    comment(s, 9.05, 1.25, 3.8, 5.1, [
        ("Lõi: ", "bỏ vòng mở rộng → 15 còn 2 ca; bỏ frontier → 13 còn 2; bỏ batch → còn 5."),
        ("S1: ", "bỏ giới hạn số cảnh báo → accept sai tăng 1 → 3."),
        ("Hạn chế: ", "pruning, descent, scheduler, H4, H5 chưa thấy khác biệt trên 49 CVE."),
    ])

    # ---- RQ5 LLM role
    s = content(prs, "RQ5 · LLM không đổi tính đúng; tác động lên độ phủ chưa có ý nghĩa",
                notes="Bảng 4.12 (160 CVE chung) và 4.13 (từng vai LLM); ổn định: 3 lần chạy, Flash 30 CVE, Pro 26 CVE.")
    nl, ll = T412["QLScout-NoLLM"], T412["QLScout"]
    radar(s, 0.4, 1.1, 6.4, 5.35, ["Accept", "Success", "Precision", "Không accept sai"],
          [("Không LLM", [nl[0], nl[1], nl[3], round(100 - nl[2], 1)]),
           ("Có LLM", [ll[0], ll[1], ll[3], round(100 - ll[2], 1)])], [GREY, RED],
          title="Cùng 160 CVE Java")
    stat(s, 7.1, 1.3, 2.8, "+7", "ròng nhờ LLM (12 thêm,\n5 mất) · p = 0,14", vsize=44)
    stat(s, 10.0, 1.3, 2.8, "8 → 7", "accept sai:\nkhông tăng", vsize=44)
    stat(s, 7.1, 3.25, 2.8, "27/30", "kết quả giống nhau\nqua 3 lần (Flash)", vsize=40)
    stat(s, 10.0, 3.25, 2.8, "25/26", "kết quả giống nhau\nqua 3 lần (Pro)", vsize=40)
    comment(s, 7.1, 5.2, 5.75, 1.2, [
        ("Nhận xét: ", "5 ca mất: LLM chạm giới hạn thời gian; 3 ca thêm: frontier không với tới → Hệ quả 3.19 vi phạm. Flash = Pro trên 25 CVE chung (mẫu nhỏ)."),
    ], title="")

    # ---- RQ6 Python
    s = content(prs, "RQ6 · Chuyển sang Python chỉ cần adapter mới",
                notes="Bảng 4.14; GT Python: mọi hàm không phải test bị bản vá thay đổi (luật tất định).")
    order = ["QLScout+Agent", "QLScout", "QLScout-NoLLM", "QLScout-Min", "LLM-Agent+Check", "LLM-Agent", "PatchSig", "LLM-OneShot"]
    bar_chart(s, 0.4, 1.1, 8.6, 5.35, ["QLScout\n+Agent", "QLScout", "QLScout-\nNoLLM", "QLScout-\nMin", "LLM-Agent\n+Check",
                                       "LLM-\nAgent", "PatchSig", "LLM-\nOneShot"],
              [("Success", [T413[k][1] for k in order]), ("Precision", [T413[k][2] for k in order]),
               ("Accept sai", [T413[k][3] for k in order])],
              [GREY, RED, GOLD], title="D-test-P (Python, 50 CVE)", horizontal=False, maxv=112, legend=True, gap=55,
              label_size=10, fmt='0"%"')
    comment(s, 9.25, 1.25, 3.6, 5.1, [
        ("Mạnh: ", "chỉ viết adapter mới, lõi và tham số giữ nguyên; 24/24 query QLScout accept đều đúng (CI 86–100%)."),
        ("Lưu ý: ", "GT Python sinh từ các hàm bị sửa = vùng ΔV của H2/H3 → precision 100% gần như đúng theo cấu tạo, không phải bằng chứng độc lập."),
        ("Kết hợp: ", "QLScout+Agent giải 74%, precision 92.5%."),
        ("So sánh: ", "để LLM hay template viết query không có bộ kiểm: precision 54–70%."),
    ])

    # ---- refusals
    s = content(prs, "Phân tích từ chối: phần lớn do giới hạn thời gian",
                notes="Bảng 4.15; QLScout-NoLLM và QLScout trên D-test-J.")
    keep = T414[:5]
    doughnut(s, 0.4, 1.1, 6.4, 5.35, [n for n, *_ in keep], [v[3] for v in keep],
             [RED, GOLD, ROSE, GREY, SILVER], title="Lý do từ chối (% số ca, QLScout)", size=13)
    bar_chart(s, 7.0, 1.1, 5.9, 3.4, ["Vượt thời gian", "Không barrier", "Thiếu cặp", "Không có code", "Hết ngân sách"],
              [("QLScout-NoLLM", [v[2] for v in keep]), ("QLScout", [v[4] for v in keep])], [GREY, RED],
              title="% số ca đó QLCoder giải được", maxv=110, legend=True, gap=40, label_size=11,
              fmt='0"%"', label_w=1.55)
    comment(s, 7.0, 4.65, 5.9, 1.75, [
        ("55–63%: ", "search chạm giới hạn 115 phút trên repo lớn (máy 4 nhân) — không phải lỗi phương pháp."),
        ("Chứng chỉ: ", "chỉ ra phần ngôn ngữ còn thiếu → đầu vào cho mở rộng và cho tầng 2 của QLScout+Agent."),
    ])

    # ---- strengths / weaknesses
    s = content(prs, "Nhận xét tổng hợp", notes="Tổng hợp điểm mạnh và điểm yếu.")
    box(s, 0.6, 1.3, 7.2, 5.0, fill=PINK)
    text(s, 0.9, 1.45, 6.7, 0.5, [[("Điểm mạnh", {"bold": True, "size": 22, "color": RED})]])
    good = [("45/52", "query QLScout accept là đúng (86.5%, Java, 160 CVE, CI 75–93%)"), ("12 → 3", "accept sai của agent khi gắn bộ kiểm"),
            ("93%", "query nhãn H6 vẫn đúng khi đổi tên"), ("0", "token LLM vẫn giải được ca"),
            ("1/5", "token so với agent viết query")]
    for i, (v, l) in enumerate(good):
        y = 2.05 + i * 0.82
        text(s, 0.9, y, 2.2, 0.7, [[(v, {"bold": True, "size": 24, "color": RED})]], anchor=MSO_ANCHOR.MIDDLE)
        text(s, 3.2, y, 4.5, 0.7, [[(l, {"size": 16})]], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 8.1, 1.3, 4.7, 5.0, fill=LIGHT)
    text(s, 8.4, 1.45, 4.2, 0.5, [[("Điểm yếu", {"bold": True, "size": 22, "color": DARK})]])
    text(s, 8.4, 2.1, 4.2, 4.0, [[("Search đơn lẻ: độ phủ Java 24–28% vs 51%", {"size": 16, "after": 10})],
                                 [("36/52 query accept không có barrier: H4, H5 đúng hiển nhiên", {"size": 16, "after": 10})],
                                 [("Nhãn Java trùng một phần vùng vá; nhãn Python không độc lập", {"size": 16, "after": 10})],
                                 [("Query tầng 2 không có đảm bảo của search", {"size": 16, "after": 14})],
                                 [("Chậm hơn agent ~1.5× mỗi ca", {"size": 16, "after": 14})],
                                 [("Đổi tên: tổng thể không hơn agent; ablation trên 49 CVE", {"size": 16, "after": 14})]])


    # ---- demo and reproduction
    s = content(prs, "Demo: chạy công cụ và tái lập kết quả",
                notes="Chạy trước trên đúng máy bảo vệ; có sẵn kết quả offline. Gói repro: 5 ca phát triển (không thuộc tập kiểm thử), "
                      "CodeQL 2.27.4, --no-llm. CVE-2022-4963: accepted, 27 lượt CodeQL. Level 1: stats.json trùng từng byte.")
    steps = [("1", "Chạy 1 CVE, không LLM", "python -m qlscout run --cases repro/cases.json --cve CVE-2022-4963 --no-llm",
              "CWE-89 · accepted · 27 lượt CodeQL (mỗi ca 2,5–5 phút)"),
             ("2", "So với kết quả kỳ vọng", "python repro/install.py --check", "CVE-2022-4963: accepted như kỳ vọng; chạy đủ 5 ca: 5/5 khớp (Mac, 11/12/2026)"),
             ("3", "Tính lại số liệu từ log", "python -m qlscout.experiments.stats_report --out /tmp/stats.json",
              "cmp với stats.json: trùng từng byte"),
             ("4", "So số trong bài với tệp kết quả", "python Evidence/check_numbers.py", "mọi kiểm tra đều OK")]
    for i, (n, t1, cmd, res) in enumerate(steps):
        y = 1.25 + i * 1.18
        circle_num(s, 0.6, y + 0.12, 0.75, n, fill=RED if i < 2 else GOLD, size=18)
        text(s, 1.6, y, 4.6, 0.45, [[(t1, {"bold": True, "size": 17})]])
        text(s, 1.6, y + 0.45, 7.0, 0.5, [[(cmd, {"size": 11, "color": DARK, "font": "Menlo"})]])
        text(s, 8.8, y + 0.1, 4.1, 0.8, [[(res, {"size": 14, "color": GREY})]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.6, 6.05, 12.2, 0.4, [[("Bước 1–3 chạy trong code/, bước 4 ở thư mục gốc · Hướng dẫn: INSTALL.md · REPRODUCE.md (3 mức tái lập) · Evidence/PROVENANCE.md",
                                     {"size": 12, "color": GREY, "italic": True})]])

    # ================================================================ 5. conclusion
    concl = split(prs, "Kết luận", [
        [("QLScout: ", {"bold": True, "size": 18, "color": RED}),
         ("tổng hợp query CodeQL bằng tìm kiếm có cấu trúc, chấp nhận chỉ sau kiểm chứng thật", {"size": 18})],
        [("Đóng góp: ", {"bold": True, "size": 18, "color": RED}),
         ("ràng buộc không cần GT · evidence tensor · RGX · đảm bảo hình thức · QLScout+Agent · hệ thống Java + Python", {"size": 18})],
        [("Kết quả: ", {"bold": True, "size": 18, "color": RED}),
         ("QLScout: tin cậy, giải thích được, rẻ; QLScout+Agent 69% so với 51% công bố của QLCoder, bằng agent có bộ kiểm", {"size": 18})],
    ], big="Phần 5", notes="Tóm tắt đóng góp và kết quả.")

    s = content(prs, "Hướng phát triển")
    fw = [("Máy mạnh hơn / cache query theo repo", "giải quyết nhóm từ chối lớn nhất (giới hạn thời gian)"),
          ("Đánh giá đối chứng đầy đủ", "GT Python độc lập, chạy lại QLCoder, ablation trên D-QLC"),
          ("Mở rộng ngôn ngữ giả thuyết", "từ các từ chối unexplained / spec-gap"),
          ("Agent làm generator trong RGX", "đóng góp của agent cũng mang đảm bảo của search"),
          ("Thêm ngôn ngữ", "JavaScript, Go, C/C++")]
    for i, (t, d) in enumerate(fw):
        y = 1.3 + i * 1.0
        circle_num(s, 0.8, y + 0.08, 0.7, str(i + 1), fill=RED if i < 2 else GOLD, size=18)
        text(s, 1.8, y, 6.0, 0.45, [[(t, {"bold": True, "size": 19})]])
        text(s, 1.8, y + 0.45, 6.0, 0.4, [[(d, {"size": 15, "color": GREY})]])
    box(s, 8.4, 1.3, 4.4, 3.1, fill=PINK)
    text(s, 8.7, 1.5, 3.8, 2.8, [[("Ưu tiên", {"bold": True, "size": 20, "color": RED})],
                                 [("1 · Giảm từ chối do thời gian", {"bold": True, "size": 16})],
                                 [("55–63% số ca từ chối là do giới hạn máy", {"size": 14, "color": GREY, "after": 12})],
                                 [("2 · Mở rộng mẫu đánh giá", {"bold": True, "size": 16})],
                                 [("ablation, ngân sách, mô hình trên nhiều CVE hơn", {"size": 14, "color": GREY})]])

    s = end = prs.slides.add_slide(prs.slide_layouts[L_END])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    text(s, 5.5, 2.6, 7.2, 1.2, [[("Xin cảm ơn!", {"bold": True, "size": 48, "color": RED})]])
    text(s, 5.5, 3.8, 7.2, 0.8, [[("Hỏi & đáp", {"size": 24, "color": GREY})]])

    app = split(prs, "Phụ lục", ["Slide dự phòng cho phần hỏi đáp"])
    arrange(prs, concl, end, app)

    out = os.path.join(HERE, "..", "QLScout_defense_final.pptx")
    prs.save(out)
    print(out, len(prs.slides), "slides")


if __name__ == "__main__":
    build()
