#!/usr/bin/env python3
"""Render the seven Chapter 5 diagrams at their final aspect ratios and 300 dpi."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, PathPatch, Polygon
from matplotlib.path import Path as Curve
from fontTools.ttLib import TTFont
import numpy as np

NAVY, TEAL, CORAL = "#1B365D", "#20B2AA", "#D95F43"
AMBER, SLATE, FILL = "#E69F00", "#5B6B7C", "#E6EEF5"
OUTPUT = Path(__file__).resolve().parents[1] / "figures/ch05"


def label(ax, x, y, value, color=NAVY, size=15, **kwargs):
    ax.text(x, y, value, va="center", ha="center", color=color, fontsize=size,
            zorder=8, **kwargs)


def arrow(ax, start, end, color, lw=2, scale=15):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=scale,
                                 shrinkA=0, shrinkB=0, lw=lw, color=color, zorder=5))


def path(ax, points, codes, **kwargs):
    ax.add_patch(PathPatch(Curve(points, codes), **kwargs))


def polygon(ax, points, color=FILL):
    ax.add_patch(Polygon(points, closed=True, facecolor=color, edgecolor=NAVY,
                         linewidth=1.45, joinstyle="round"))


def arc(ax, x, y, rx, ry, start, end, color=CORAL):
    theta = np.deg2rad(np.linspace(start, end, 52))
    xx, yy = x + rx*np.cos(theta), y + ry*np.sin(theta)
    ax.plot(xx[:-2], yy[:-2], color=color, lw=2, zorder=5)
    arrow(ax, (xx[-4], yy[-4]), (xx[-1], yy[-1]), color)


def cg(ax, x, y):
    ax.add_patch(Circle((x, y), .095, facecolor="white", edgecolor=NAVY,
                        linewidth=1.5, zorder=6))
    for sign in [-1, 1]:
        ax.plot([x-.062, x+.062], [y-sign*.062, y+sign*.062],
                color=NAVY, lw=1.3, zorder=7)


def fuselage(ax, wide=1):
    # A symmetric cubic outline, nose up in all plan views.
    points = [(0, 2.91), (.34, 2.63), (.23, 1.46), (.12, .48),
              (.10, .39), (-.10, .39), (-.12, .48),
              (-.23, 1.46), (-.34, 2.63), (0, 2.91)]
    path(ax, [(wide*x, y) for x, y in points],
         [Curve.MOVETO] + [Curve.CURVE4]*9, facecolor=FILL, edgecolor=NAVY, lw=1.6)
    ax.add_patch(Ellipse((0, 2.30), .18*wide, .52, facecolor="white", edgecolor=SLATE, lw=1))


def airplane(ax, fin=False):
    for s in (-1, 1):
        polygon(ax, [(s*.12, 1.98), (s*1.49, 1.19), (s*1.49, 1.01),
                     (s*.13, 1.25)])
        polygon(ax, [(s*.1, .90), (s*.59, .53), (s*.57, .43), (s*.09, .58)])
    fuselage(ax)
    if fin:
        polygon(ax, [(0, 1.07), (.065, .57), (.035, .46), (-.055, .46)], AMBER)
    cg(ax, 0, 1.50)


def sideslip(ax):
    arrow(ax, (1.28, 2.68), (.88, 2.09), TEAL)
    label(ax, 1.67, 2.78, r"$\beta>0$", size=15)


def tail_yaw(ax, dual=False):
    airplane(ax, fin=True)
    sideslip(ax)
    arrow(ax, (0, .70), (-1.38, .70), CORAL)
    label(ax, -1.20, .46, r"$C_{\rm vt}$", CORAL)
    arc(ax, 0, 1.50, .63, .65, 152, 34)
    label(ax, -.95, 2.43, r"$N>0$", CORAL)
    if not dual:
        arrow(ax, (.02, .58), (.02, .12), CORAL, scale=12)
        label(ax, .53, .19, "阻力", size=13)


def body_yaw(ax):
    fuselage(ax, 1.36)
    cg(ax, 0, 1.35)
    sideslip(ax)
    ax.plot(0, 2.30, "o", color=AMBER, ms=6, zorder=4)
    arrow(ax, (-.03, 2.30), (-1.51, 2.30), CORAL)
    label(ax, -1.36, 2.57, "$C$", CORAL)
    arc(ax, 0, 1.35, .92, .66, -64, 36)
    label(ax, 1.47, 1.26, "$N<0$", CORAL)
    label(ax, -.67, 1.33, "质心", size=14)
    label(ax, -1.13, 1.98, "气动力作用点", size=12)


def swept(ax, roll=False):
    airplane(ax)
    # The leading edge has slope ±0.79/1.37, so its inward normal
    # on the right wing is (-0.79, -1.37); reflect it on the left.
    for side, length in [(-1, .47), (1, .90)]:
        x = side*.92
        y = 1.98 - (.92-.12)*.79/1.37
        dx = side * length*.79/1.37
        arrow(ax, (x+dx, y+length), (x, y), TEAL)
    ax.plot([.12, .93], [1.98, 1.98], ls=":", lw=1, color=SLATE)
    th = np.deg2rad(np.linspace(-30, 0, 25))
    ax.plot(.12+.48*np.cos(th), 1.98+.48*np.sin(th), color=SLATE, lw=1.1)
    label(ax, .86, 1.81, r"$\chi$", size=13)
    # Isolate the approach vector from both leading-edge components.
    arrow(ax, (1.92, 2.85), (1.67, 2.43), TEAL, scale=13)
    label(ax, 1.30, 2.79, r"$\beta>0$")
    label(ax, -1.19, 2.79, r"$V_{n\mathregular{右}}>V_{n\mathregular{左}}$", size=15)
    if roll:
        # Out-of-plane symbols show lift in plan; the roll arrow is an end view.
        for s, radius, sign in [(-1, .087, "−"), (1, .139, "+")]:
            x = s*1.20
            ax.add_patch(Circle((x, 1.22), radius, facecolor="white",
                                edgecolor=CORAL, lw=1.8, zorder=5))
            ax.plot(x, 1.22, marker="o", color=CORAL, ms=radius*36, zorder=6)
            label(ax, s*1.68, 1.11, f"({sign})", CORAL, size=14)
        label(ax, -1.21, .68, "升力向外", size=13)
        ax.plot([.78, 1.69], [.56, .56], color=NAVY, lw=1.5)
        cg(ax, 1.235, .55)
        arc(ax, 1.235, .55, .45, .33, 18, 166)
        label(ax, 1.24, .27, "后视 · 左滚", size=12)
        label(ax, -.52, .15, r"$C_{l\beta,\rm wing}<0$", CORAL, size=15)
    else:
        for s, length, sign in [(-1, .37, "−"), (1, .71, "+")]:
            x = s*1.23
            arrow(ax, (x, 1.16), (x, 1.16-length), CORAL)
            label(ax, s*1.73, .90, f"({sign})", CORAL, size=14)
        arc(ax, 0, 1.50, .54, .61, -28, -143)
        label(ax, -.62, .20, r"$N>0$", CORAL)
        label(ax, 1.24, .20, "阻力", size=13)


def rear(ax, y=1.15, high=False, dihedral=0, tall=False):
    root = y + (.26 if high else 0)
    for s in (-1, 1):
        polygon(ax, [(s*.14, root+.055), (s*1.95, root+dihedral+.045),
                     (s*1.90, root+dihedral-.005), (s*.14, root-.075)])
    h = .99 if tall else .50
    polygon(ax, [(-.14, y+.20), (-.03, y+h), (.045, y+h), (.16, y+.20)],
            AMBER if tall else FILL)
    ax.add_patch(Ellipse((0, y), .66 if not high else .85, .66 if not high else .80,
                         facecolor=FILL, edgecolor=NAVY, lw=1.5))
    cg(ax, 0, y)


def crossflow(ax, y):
    arrow(ax, (1.84, y), (.75, y), TEAL)
    label(ax, 1.30, y-.22, r"$V\sin\beta$", size=14)


def tail_roll(ax):
    y = .92
    rear(ax, y, tall=True)
    force_y = 1.74
    arrow(ax, (0, force_y), (-1.48, force_y), CORAL)
    label(ax, -1.14, 2.00, r"$C_{\rm vt}$", CORAL)
    ax.plot([.23, .60], [force_y]*2, ":", color=SLATE)
    ax.plot([.46, .46], [y+.04, force_y], color=SLATE, lw=1.35, marker="_")
    label(ax, .74, 1.37, "$z_v$", size=15)
    arrow(ax, (1.87, 1.80), (.95, 1.80), TEAL)
    label(ax, 1.39, 2.04, r"$\beta>0$")
    arc(ax, 0, 1.77, .69, .72, 25, 150)
    label(ax, 0, 2.75, "左滚", CORAL, size=14)


def lift_pair(ax, base, tilt=0):
    for s, length, sign in [(-1, .44, "−"), (1, .81, "+")]:
        x = 1.38*s
        y = base + tilt
        arrow(ax, (x, y), (x, y+length), CORAL)
        label(ax, x+s*.35, y+length-.04, f"({sign})", CORAL, size=14)


def rear_roll(ax, high=False):
    y = 1.06
    tilt = 0 if high else .42
    rear(ax, y, high=high, dihedral=tilt)
    lift_pair(ax, y+(.32 if high else .05), tilt*.72)
    arc(ax, 0, 1.83, .64, .56, 28, 155)
    label(ax, 0, 2.68, "左滚", CORAL)
    crossflow(ax, .56)
    if high:
        # Right-to-left near-body flow: upwash on windward right,
        # downwash on leeward left. Arrowheads follow the local tangent.
        for d in (0, .13):
            points = [(1.86, .89+d), (1.12, .87+d), (.83, .92+d), (.47, 1.17+d)]
            path(ax, points, [Curve.MOVETO]+[Curve.CURVE4]*3,
                 facecolor="none", edgecolor=TEAL, lw=1.65)
            arrow(ax, (.58, 1.10+d), (.47, 1.17+d), TEAL, 1.4, 10)
            points = [(-.48, 1.18+d), (-.85, .86+d), (-1.29, .86+d), (-1.86, .89+d)]
            path(ax, points, [Curve.MOVETO]+[Curve.CURVE4]*3,
                 facecolor="none", edgecolor=TEAL, lw=1.65)
            arrow(ax, (-.58, 1.10+d), (-.69, 1.04+d), TEAL, 1.4, 10)
        label(ax, -1.20, .43, "上单翼", size=14)
    else:
        ax.plot([.32, 1.79], [y]*2, ls=":", lw=1.2, color=SLATE)
        t = np.linspace(0, np.arctan2(tilt, 1.81), 24)
        ax.plot(.14+.80*np.cos(t), y+.80*np.sin(t), color=SLATE, lw=1.2)
        label(ax, 1.20, 1.18, r"$\psi$", size=13)
        label(ax, -1.37, 2.27, r"$\Delta\alpha<0$", size=15)
        label(ax, 1.46, 2.54, r"$\Delta\alpha>0$", size=15)
        label(ax, -1.10, .49, "上反角", size=14)


def axes(fig, rect):
    ax = fig.add_axes(rect, xlim=(-2.15, 2.15), ylim=(0, 3.0), aspect="equal")
    ax.set_axis_off()
    return ax


def dual_panel(fig):
    for i, (title, draw, derivative) in enumerate([
        ("(a) 俯视图：航向静稳定", lambda ax: tail_yaw(ax, True), r"$C_{n\beta,\rm vert}>0$"),
        ("(b) 后视图：横向静稳定", tail_roll, r"$C_{l\beta,\rm vert}<0$"),
    ]):
        center = (i+.5)/2
        ax = axes(fig, [i/2+.009, .13, .482, .73])
        draw(ax)
        fig.text(center, .91, title, ha="center", va="center", fontsize=14, color=NAVY)
        fig.text(center, .085, derivative, ha="center", va="center", fontsize=15, color=CORAL)
    fig.add_artist(plt.Line2D([.5, .5], [.12, .90], lw=.8, color=FILL,
                              transform=fig.transFigure))


DIAGRAMS = [
    ("fig05_01_vertical_tail_sideslip", (4.4, 3.1), tail_yaw),
    ("fig05_03_swept_wing_sideslip", (4.6, 3.2), swept),
    ("fig05_04_fuselage_sideslip", (4.5, 3.0), body_yaw),
    ("fig05_08_vertical_tail_roll", (7.4, 3.1), None),
    ("fig05_10_dihedral_sideslip", (4.6, 3.1), rear_roll),
    ("fig05_11_swept_wing_roll", (4.6, 3.2), lambda ax: swept(ax, roll=True)),
    ("fig05_14_wing_body_roll", (4.6, 3.0), lambda ax: rear_roll(ax, high=True)),
]


def render(output):
    output.mkdir(parents=True, exist_ok=True)
    # Matplotlib can select the Japanese face of a TTC by default. Register
    # the precise SC face reported by fontconfig, including for math subscripts.
    with tempfile.TemporaryDirectory() as tmp:
        family = "Noto Sans CJK SC"
        source, index, actual = subprocess.check_output(
            ["fc-match", "-f", "%{file}\n%{index}\n%{family}", family], text=True).splitlines()
        if family not in actual.split(","):
            raise RuntimeError(f"Missing font: {family}")
        font = Path(tmp) / "NotoSansCJKsc-Regular.otf"
        with TTFont(source, fontNumber=int(index)) as face:
            face.save(font)
        font_manager.fontManager.addfont(font)
        plt.rcParams.update({"font.family": family, "axes.unicode_minus": False,
                             "mathtext.fontset": "dejavusans", "figure.facecolor": "white"})
        for name, size, draw in DIAGRAMS:
            fig = plt.figure(figsize=size, dpi=300)
            if draw is None:
                dual_panel(fig)
            else:
                draw(axes(fig, [0, 0, 1, 1]))
            # Round the physical canvas to integer pixels before Agg truncates.
            fig.set_size_inches(np.nextafter(size, np.inf))
            fig.savefig(output / (name+".png"), dpi=300, facecolor="white")
            plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    render(parser.parse_args().output_dir)
