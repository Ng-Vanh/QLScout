"""Render the TikZ figures of the essay (../../paper/essay/Figure/fig_*.tex) to PNG for the slides.

    python render_figures.py  ->  slide_figures/fig_*.png

Each figure is compiled as a standalone document with the same TikZ setup and macros as main.tex.
Citations inside figures are dropped (numbers have no meaning on a slide).
"""

import glob
import os
import shutil
import subprocess
import tempfile

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
ESSAY = os.path.join(HERE, "..", "..", "paper", "essay")  # the TikZ figures are those of the essay (Figure/)
OUT = os.path.join(HERE, "slide_figures")
DPI = 300

PREAMBLE = r"""\documentclass{article}
\usepackage[utf8]{vietnam}
\usepackage{times}
\usepackage{amsmath,amssymb,amsbsy,mathtools}
\usepackage{tikz}
\usetikzlibrary{positioning,fit,backgrounds,arrows.meta,calc,shapes.geometric,shapes.misc,decorations.pathreplacing}
\usepackage{xcolor}
\newcommand{\Dm}{D^{-}}
\newcommand{\Dp}{D^{+}}
\newcommand{\Pm}{P^{-}}
\newcommand{\Pp}{P^{+}}
\newcommand{\dV}{\Delta V}
\newcommand{\sem}[1]{[\![#1]\!]}
\newcommand{\Paths}{\mathit{Paths}}
\newcommand{\Touch}{\mathit{Touch}}
\newcommand{\Ends}{\mathit{Ends}}
\newcommand{\Ucal}{\mathcal{U}}
\newcommand{\Acal}{\mathcal{A}}
\newcommand{\Lcal}{\mathcal{L}}
\newcommand{\Xcal}{\mathcal{X}}
\newcommand{\Fcal}{\mathcal{F}}
\newcommand{\Bcal}{\mathfrak{B}}
\newcommand{\inc}{h^{\circ}}
\newcommand{\ops}{\mathit{ops}}
\renewcommand{\cite}[1]{\unskip}
\input{Figure/tikzsetup}
\begin{document}
\setbox0=\hbox{\input{Figure/%s}}
\pdfpagewidth=\dimexpr\wd0+12pt\relax
\pdfpageheight=\dimexpr\ht0+\dp0+12pt\relax
\hoffset=-1in \voffset=-1in
\shipout\vbox{\kern6pt\hbox{\kern6pt\box0}}
\end{document}
"""


def render(name, tmp):
    tex = os.path.join(tmp, name + ".tex")
    with open(tex, "w") as f:
        f.write(PREAMBLE % name)
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", tmp, tex],
                       cwd=ESSAY, capture_output=True, text=True)
    pdf = os.path.join(tmp, name + ".pdf")
    if r.returncode != 0 or not os.path.exists(pdf):
        tail = "\n".join(r.stdout.splitlines()[-25:])
        raise RuntimeError(f"{name} failed:\n{tail}")
    doc = fitz.open(pdf)
    pix = doc[0].get_pixmap(dpi=DPI, alpha=False)
    out = os.path.join(OUT, name + ".png")
    pix.save(out)
    return out, pix.width, pix.height


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="figs_")
    try:
        for path in sorted(glob.glob(os.path.join(HERE, "Figure", "fig_*.tex"))):
            name = os.path.splitext(os.path.basename(path))[0]
            out, w, h = render(name, tmp)
            print(f"{os.path.relpath(out, HERE)}  {w}x{h}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
