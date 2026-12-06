"""Generate the ten original flight mechanics figures. Run with Python 3.

Dimensional stability derivatives and airframe dimensions below are illustrative.
Angular states and inputs use radians internally, time uses seconds, speed uses m/s.
"""
from pathlib import Path
import warnings

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import solve
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1] / "figures"
NAVY, TEAL, CORAL, AMBER, SLATE, LIGHT = (
    "#1B365D", "#20B2AA", "#D95F43", "#E69F00", "#5B6B7C", "#F7FAFC")
GRID, EDGE = "#DDE5EC", "#A7B6C4"
TEAL_LIGHT, CORAL_LIGHT, AMBER_LIGHT = "#E2F5F2", "#FBECE7", "#FFF3D9"
DPI = 300


def configure():
    family = "Noto Sans CJK SC"
    path = font_manager.findfont(family, fallback_to_default=False)
    if font_manager.get_font(path).family_name != family:
        raise RuntimeError(f"Expected the {family} face in {path}")
    print(f"{family}: {path}")
    warnings.filterwarnings("error", message="Glyph .* missing from font")
    mpl.rcParams.update({
        "font.family": family, "axes.unicode_minus": False, "font.size": 10,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlepad": 8,
        "axes.labelsize": 10, "axes.labelcolor": NAVY, "text.color": NAVY,
        "xtick.color": SLATE, "ytick.color": SLATE, "axes.edgecolor": EDGE,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": .65,
        "lines.linewidth": 1.85, "legend.fontsize": 10, "legend.frameon": False,
        "legend.handlelength": 1.55, "legend.handletextpad": .5,
        "legend.columnspacing": 1.1, "mathtext.fontset": "stix",
        "figure.facecolor": "white", "savefig.facecolor": "white",
    })


def save(fig, stem):
    path = ROOT / ("ch" + stem[3:5]) / (stem + ".png")
    path.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(path.name)


def heading(ax, text):
    ax.set_title(text, loc="left", color=NAVY)


def chart(ax, x=None, y=None):
    ax.grid(True)
    ax.tick_params(length=3, width=.75)
    ax.margins(x=0)
    ax.set(xlabel=x or "", ylabel=y or "")


def canvas(ax, x=(0, 1), y=(0, 1)):
    ax.set(xlim=x, ylim=y)
    ax.set_axis_off()


def label(ax, x, y, s, color=NAVY, **kwargs):
    ax.text(x, y, s, color=color, ha=kwargs.pop("ha", "center"),
            va=kwargs.pop("va", "center"), linespacing=1.3, **kwargs)


def arrow(ax, tail, head, color=NAVY, lw=1.6, style="-", size=12):
    ax.annotate("", xy=head, xytext=tail,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                linestyle=style, mutation_scale=size, shrinkA=0, shrinkB=0))


def box(ax, x, y, w, h, text, fill=LIGHT, edge=EDGE):
    ax.add_patch(FancyBboxPatch((x-w/2, y-h/2), w, h,
                 boxstyle="round,pad=0.001,rounding_size=0.015",
                 facecolor=fill, edgecolor=edge, linewidth=1.05))
    label(ax, x, y, text)


def integrate_step(A, B, t, degrees=1):
    forcing = B * np.deg2rad(degrees)
    result = solve_ivp(lambda _, x: A @ x + forcing, (t[0], t[-1]), np.zeros(4),
                       t_eval=t, rtol=2e-9, atol=1e-11)
    if not result.success:
        raise RuntimeError(result.message)
    return result.y


def longitudinal_model():
    # x = [alpha, q, gamma, V]. Lift sets gamma_dot; alpha_dot = q - gamma_dot.
    # Pitch damping and stiffness set the short period. Gravity and speed-dependent
    # lift couple V and gamma into the slower exchange of potential and kinetic energy.
    A = np.array([[-.58, 1., 0., -.00093], [-8.2, -.90, 0., 0.],
                  [.58, 0., 0., .00093], [-.55, 0., -9.81, -.045]])
    B = np.array([-.025, -6., .025, -.12])
    return A, B


def landing():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.5))
    fig.subplots_adjust(left=.035, right=.975, bottom=.22, top=.90, wspace=.25)
    heading(a, "(a)  地面着陆滑跑受力")
    canvas(a, (0, 10), (0, 7))
    # Side silhouette faces left. Wheel contacts are drawn on the runway.
    a.fill_between([.15, 9.9], 1.93, 2.1, color=GRID)
    a.plot([.15, 9.9], [2.1, 2.1], color=SLATE, lw=1)
    fuselage = [(.65, 3.11), (.88, 3.3), (1.49, 3.47), (2.05, 3.76),
                (2.65, 3.78), (3.18, 3.58), (6.01, 3.54), (6.73, 4.43),
                (7.04, 4.43), (6.86, 3.51), (7.35, 3.52), (7.30, 3.36),
                (6.09, 3.09), (4.45, 2.96), (2.31, 2.96), (1.05, 3.01)]
    a.add_patch(Polygon(fuselage, color=NAVY))
    a.add_patch(Polygon([(2.9, 3.28), (4.2, 3.28), (5.35, 2.76), (4.93, 2.74)],
                        color=SLATE))
    a.add_patch(Polygon([(1.75, 3.49), (2.12, 3.68), (2.5, 3.68), (2.48, 3.51)],
                        color=LIGHT))
    for x in (1.78, 4.52):
        a.plot([x, x], [2.4, 3.03], color=NAVY)
        a.add_patch(Circle((x, 2.30), .2, color=NAVY))
    arrow(a, (3.5, 3.52), (3.5, 5.55), TEAL)
    label(a, 3.5, 5.86, r"升力 $L$", TEAL)
    arrow(a, (3, 3.18), (3, .85), CORAL)
    label(a, 3, .50, r"重力 $W$", CORAL)
    arrow(a, (4.52, 2.1), (4.52, 4.67), NAVY)
    label(a, 4.65, 4.90, r"地面支反力 $N=W-L$", ha="left")
    arrow(a, (6.95, 3.34), (9.75, 3.34), CORAL)
    label(a, 8.65, 3.68, r"气动阻力 $D$", CORAL)
    arrow(a, (4.52, 2.1), (9.75, 2.1), AMBER)
    label(a, 7.40, 1.65, r"机轮刹车 $F=f(W-L)$")
    arrow(a, (1.9, 4.40), (.35, 4.40), SLATE)
    label(a, 1.22, 4.80, "滑跑方向", SLATE)
    label(a, 5, 6.63, "襟翼、减速板、阻力伞可增大气动阻力", SLATE)
    label(a, 5, -.77, r"放减速板 → 升力 $L↓$ → 轮载 $N↑$ → 摩擦力 $F↑$",
          bbox=dict(boxstyle="round,pad=.43", fc=TEAL_LIGHT, ec=TEAL))
    heading(b, "(b)  着陆速度与减速方式")
    chart(b, "时间  $t$ / s", "速度  $V$ / (m/s)")
    t_air = np.linspace(0, 8, 120)
    b.axvspan(0, 8, facecolor=LIGHT)
    b.plot(t_air, 70-10*(t_air/8)**1.45, color=NAVY)
    b.axvline(8, color=SLATE, ls=":", lw=1)
    b.scatter([0, 8], [70, 60], color=NAVY, zorder=5, clip_on=False, s=20)
    b.text(1.6, 71, "$V_H$"); b.text(9.3, 60.5, r"$V_{td}$  接地")
    for duration, color, ls, name in [(34, NAVY, "-", "仅气动＋普通刹车"),
                                     (25, TEAL, "--", "襟翼＋减速板＋刹车"),
                                     (18, CORAL, "-.", "加反推／减速伞")]:
        s = np.linspace(0, 1, 181)
        # The integral from touchdown to stop is 60 * duration * (1/2-.18/6).
        v = 60*(1-s)*(1-.18*s)
        b.plot(8+duration*s, v, color=color, ls=ls, label=name)
        b.scatter(8+duration, 0, s=22, color=color, zorder=4)
    b.set(xlim=(0, 44), ylim=(-3, 80), xticks=[0, 8, 18, 28, 38])
    b.legend(loc="upper right", labelspacing=.28)
    label(b, .5, -.25, r"接地后曲线越早归零，$t_4$ 越短，面积 $d_4=\int V\,dt$ 越小。",
          transform=b.transAxes)
    save(fig, "fig03_19_landing_forces_and_decel")


def s_plane():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    fig.subplots_adjust(left=.075, right=.965, top=.89, bottom=.28, wspace=.32)
    heading(a, "(a)  复平面特征根的几何意义")
    heading(b, "(b)  飞机纵向与横航向模态")
    for ax, xmax in [(a, 1.35), (b, .5)]:
        chart(ax, r"实部  $\mathrm{Re}(\lambda)$ / s$^{-1}$",
              r"虚部  $\mathrm{Im}(\lambda)$ / s$^{-1}$")
        ax.axvspan(0, xmax, color=CORAL_LIGHT)
        ax.axhline(0, color=SLATE, lw=1)
        ax.axvline(0, color=SLATE, lw=1)
    x, y = -2.25, 1.84
    a.set(xlim=(-3.5, 1.35), ylim=(-2.5, 2.8), aspect="equal", adjustable="box")
    # Equal scaling is essential for reading the natural frequency and angle.
    a.plot([x, 0, x], [-y, 0, y], color=NAVY, lw=1.6)
    a.plot([x, x, 0], [0, y, y], ":", color=TEAL)
    a.scatter([x, x], [y, -y], marker="x", s=70, color=CORAL, zorder=4)
    angle = np.degrees(np.arctan2(y, x))
    a.add_patch(Arc((0, 0), 1.35, 1.35, theta1=angle, theta2=180, color=AMBER, lw=2))
    label(a, -1.15, .28, r"$\arccos\,\zeta$")
    label(a, -1.60, 1.65, r"$\omega_n$")
    label(a, -2.35, -.25, r"$-\zeta\omega_n$")
    label(a, -.17, 2.12, r"$\omega_d=\omega_n\sqrt{1-\zeta^2}$", TEAL, ha="right")
    label(a, .68, -1.66, "发散区\n$\\mathrm{Re}>0$", CORAL)
    modes = [("短周期", [-2.5]*2, [2.1, -2.1], NAVY, "X"),
             ("沉浮", [-.09]*2, [.20, -.20], TEAL, "o"),
             ("滚转收敛", [-3.5], [0], SLATE, "s"),
             ("荷兰滚", [-.83]*2, [1.15, -1.15], CORAL, "D"),
             ("螺旋", [.09], [0], AMBER, "^")]
    for name, xs, ys, color, marker in modes:
        b.scatter(xs, ys, label=name, color=color, marker=marker, s=55, zorder=3)
    b.set(xlim=(-3.9, .5), ylim=(-2.65, 2.65))
    b.legend(loc="upper center", bbox_to_anchor=(.5, -.22), ncol=3)
    fig.text(.255, .102, r"$\lambda_{1,2}=-\zeta\omega_n\,\pm\,i\,\omega_n\sqrt{1-\zeta^2}$",
             ha="center", fontsize=12)
    fig.text(.255, .006, "距虚轴越远，收敛越快，$t_{1/2}$ 越小。\n距实轴越远，振荡越快，周期 $T$ 越短。", ha="center")
    save(fig, "fig06_01_s_plane_modes")


def longitudinal_modes():
    fig = plt.figure(figsize=(11, 7.2))
    grid = fig.add_gridspec(2, 2, left=.085, right=.965, top=.94, bottom=.055,
                            height_ratios=[1, .88], hspace=.64, wspace=.25)
    a, b, c = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, :])
    for ax, name, decay, freq, end in [(a, "(a)  短周期", .7315, 2.8944, 8),
                                      (b, "(b)  长周期（沉浮）", .0066, .0390, 260)]:
        heading(ax, name + rf"     $\lambda=-{decay:.4f}\pm {freq:.4f}i$")
        chart(ax, "时间  $t$ / s", "归一化扰动")
        t = np.linspace(0, end, 1200)
        wave = np.exp(-decay*t + 1j*freq*t)
        if ax is a:
            # q is approximately alpha_dot in a short-period eigenmotion.
            q = (-decay+1j*freq)*wave
            curves = (wave.real, q.real/abs(-decay+1j*freq), 0*t)
            names = (r"$\Delta\alpha$", r"$\Delta q$", r"$\Delta V\approx0$")
        else:
            curves = (wave.real, -wave.real, 0*t)
            names = (r"$\Delta V$", r"$\Delta H$", r"$\Delta\alpha\approx0$")
        for data, color, ls, name in zip(curves, [NAVY, CORAL, TEAL], ["-", "--", ":"], names):
            ax.plot(t, data, color=color, ls=ls, label=name)
        ax.set(ylim=(-1.18, 1.18))
        ax.legend(loc="upper right", ncol=3, columnspacing=.7)
        metric = r"$T=2.17$ s   $t_{1/2}=0.95$ s" if ax is a else r"$T=161$ s   $t_{1/2}=105$ s"
        label(ax, .97, .08, metric, SLATE, ha="right", transform=ax.transAxes)
    heading(c, "(c)  近似等迎角飞行中的动能与势能交换")
    canvas(c, (0, 10), (-1.9, 2.0))
    x = np.linspace(.18, 9.82, 800)
    altitude = lambda pos: np.cos(2*np.pi*(pos-1.7)/8)
    c.fill_between(x, -1.53, altitude(x), color=LIGHT)
    c.plot(x, altitude(x), color=TEAL, lw=2)
    # Top-view aircraft glyph oriented to the flight path in display coordinates.
    vertices = np.array([(1, 0), (.68, .11), (.12, .11), (-.33, .66), (-.46, .66),
                         (-.29, .10), (-.64, .07), (-.85, .26), (-.92, .25),
                         (-.82, 0), (-.92, -.25), (-.85, -.26), (-.64, -.07),
                         (-.29, -.10), (-.46, -.66), (-.33, -.66), (.12, -.11),
                         (.68, -.11), (1, 0)])
    for pos, text, offset in [(1.7, "$H_{\\max},\\ V_{\\min}$  势能最大", .62),
                              (3.7, "下降加速", .64), (5.7, "$H_{\\min},\\ V_{\\max}$  动能最大", -.62),
                              (7.7, "爬升减速", .66)]:
        y = altitude(pos)
        dp = c.transData.transform((pos+.001, altitude(pos+.001))) - c.transData.transform((pos, y))
        marker = Affine2D().rotate(np.arctan2(dp[1], dp[0])).transform_path(MplPath(vertices))
        c.scatter([pos], [y], marker=marker, s=325, color=NAVY, zorder=4)
        label(c, pos, y+offset, text)
    arrow(c, (8.65, -1.25), (9.7, -1.25), SLATE)
    label(c, 9.15, -1.62, "航程", SLATE)
    save(fig, "fig06_03_longitudinal_multiscale")


def maneuver_point():
    fig, a = plt.subplots(figsize=(10.5, 4.4))
    fig.subplots_adjust(left=.035, right=.97, bottom=.05, top=.96)
    canvas(a, (-.035, 1.04), (0, 1))
    ac, mp, cg = .36, .69, .18
    label(a, .005, .94, "平均气动弦上的重心位置与稳定性", ha="left", weight="bold", fontsize=12)
    label(a, .99, .94, r"$\bar{x}_{mp}=\bar{x}_{ac}-C_{mq}/(2\mu)$    $(C_{mq}<0)$", ha="right", fontsize=12)
    for lo, hi, fill, title, note, condition in [
        (0, ac, TEAL_LIGHT, "Ⅰ   定速静稳定", "短周期动稳定", r"$\bar{x}_{cg}<\bar{x}_{ac}$"),
        (ac, mp, AMBER_LIGHT, "Ⅱ   放宽静稳定", "静不稳定，短周期仍可动稳定", r"$\bar{x}_{ac}<\bar{x}_{cg}<\bar{x}_{mp}$"),
        (mp, 1, CORAL_LIGHT, "Ⅲ   短周期动不稳定", "需飞控增稳", r"$\bar{x}_{cg}>\bar{x}_{mp}$")]:
        a.add_patch(Rectangle((lo, .455), hi-lo, .235, fc=fill, ec="white", lw=1.5))
        label(a, (hi+lo)/2, .643, title, weight="bold")
        label(a, (hi+lo)/2, .573, note)
        label(a, (hi+lo)/2, .499, condition)
    arrow(a, (0, .725), (1.012, .725))
    for x, text, color in [(cg, r"示例重心 $\bar{x}_{cg}$", NAVY),
                           (ac, r"焦点／握杆中性点 $\bar{x}_{ac}$", TEAL),
                           (mp, r"握杆机动点 $\bar{x}_{mp}$", CORAL)]:
        a.plot([x, x], [.70, .765], color=color, lw=2)
        label(a, x, .805, text)
    label(a, 0, .428, "前缘  0", ha="left")
    label(a, .5, .428, r"弦向坐标  $x/\bar{c}$   →")
    label(a, 1, .428, "1  后缘", ha="right")
    # Conventional tail-aft examples; trim load sign also depends on wing/body moment.
    a.add_patch(Rectangle((0, .025), 1, .305, fc=LIGHT, ec=GRID))
    label(a, .025, .268, "常规尾翼布局的配平示例", ha="left", weight="bold")
    for x, name, up in [(.025, "传统静稳定", False), (.52, "放宽静稳定", True)]:
        label(a, x, .15, name, ha="left")
        tail = x+.139
        a.plot([tail-.037, tail+.037], [.15, .15], color=NAVY, lw=3)
        arrow(a, (tail, .15), (tail, .245 if up else .055), TEAL if up else CORAL)
        label(a, x+.196, .15, "平尾正升力，可减小配平阻力" if up else "平尾负升力配平", ha="left")
    save(fig, "fig06_04_np_vs_mp_diagram")


def elevator_step():
    fig = plt.figure(figsize=(11, 7.8))
    grid = fig.add_gridspec(3, 2, left=.085, right=.97, top=.94, bottom=.09,
                            height_ratios=[.52, 1, 1], wspace=.24, hspace=.64)
    strip = fig.add_subplot(grid[0, :])
    canvas(strip)
    heading(strip, "升降舵正阶跃的纵向响应")
    sequence = ["升降舵正偏\n推杆 $\\Delta\\delta_e>0$", "尾翼附加\n正升力", "低头力矩\n$\\Delta M<0$",
                "迎角迅速减小\n$\\Delta\\alpha<0$", "全机升力\n暂时下降", "航迹下弯\n$\\Delta\\gamma<0$",
                "重力分量加速\n新配平 $\\Delta V>0$"]
    centers = np.linspace(.064, .936, len(sequence))
    for i, (x, text) in enumerate(zip(centers, sequence)):
        box(strip, x, .54, .123, .65, text, TEAL_LIGHT if i in (0, 6) else LIGHT)
        if i:
            arrow(strip, (centers[i-1]+.062, .54), (x-.062, .54), SLATE, 1, size=9)
    A, B = longitudinal_model()
    t = np.linspace(0, 250, 4001)
    x = integrate_step(A, B, t)
    ss = solve(-A, B*np.deg2rad(1))
    for i, (title, unit, color) in enumerate([
        ("(a)  迎角", r"$\Delta\alpha$ / °", NAVY),
        ("(b)  俯仰角速率", r"$\Delta q$ / (°/s)", CORAL),
        ("(c)  航迹倾角", r"$\Delta\gamma$ / °", TEAL),
        ("(d)  飞行速度", r"$\Delta V$ / (m/s)", NAVY)]):
        ax = fig.add_subplot(grid[1+i//2, i%2])
        heading(ax, title)
        chart(ax, "时间  $t$ / s" if i >= 2 else "", unit)
        scale = 180/np.pi if i < 3 else 1
        ax.set_xscale("symlog", linthresh=6, linscale=.9)
        ticks = [0, 3, 6, 15, 40, 100, 250]
        ax.set_xticks(ticks, labels=[str(n) for n in ticks])
        ax.axvspan(0, 6, color=AMBER_LIGHT)
        ax.axhline(ss[i]*scale, color=SLATE, ls=":", lw=1.2)
        ax.plot(t, x[i]*scale, color=color)
    fig.text(.515, .016, r"输入 $\Delta\delta_e=+1°$     淡黄色为短周期初段（0–6 s）；其后时间轴按对数展开。虚线为新配平值。",
             ha="center")
    save(fig, "fig06_05_elevator_causal_and_step")


def windtunnel():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    fig.subplots_adjust(left=.083, right=.97, top=.90, bottom=.25, wspace=.29)
    heading(a, "(a)  俯仰角的单位阶跃响应")
    heading(b, "(b)  俯仰角速率")
    chart(a, "时间  $t$ / s", r"$\Delta\theta$ / 单位舵偏")
    chart(b, "时间  $t$ / s", r"$q$ / (单位舵偏/s)")
    t = np.linspace(0, 6.3, 1501)
    def theta(t):
        return -1 + np.exp(-t)*(np.cos(2*t)+.5*np.sin(2*t))
    q = -2.5*np.exp(-t)*np.sin(2*t)
    tr, tp = (np.pi-np.arctan(2))/2, np.pi/2
    # Last band crossing after the second extremum; four time constants is an estimate.
    ts = brentq(lambda u: theta(u)+.98, np.pi, 1.25*np.pi)
    a.axhspan(-1.02, -.98, color=TEAL_LIGHT)
    a.axhline(-1, color=TEAL, lw=1, ls="--")
    a.plot(t, theta(t), color=NAVY)
    a.scatter([tr, tp, ts], [theta(tr), theta(tp), theta(ts)],
              color=[TEAL, CORAL, SLATE], zorder=5, s=26)
    for text, point, xy in [(r"$t_r$（首次到达）", (tr, -1), (1.56, -.53)),
                            (r"$t_p=\pi/2$", (tp, theta(tp)), (2.20, -1.42)),
                            (r"$t_s\approx 4$ s", (ts, -.98), (4.72, -.67))]:
        a.annotate(text, point, xy, color=NAVY,
                   arrowprops=dict(arrowstyle="-", color=SLATE, lw=1))
    label(a, 3.87, -.14, r"$\Delta\theta=-1+e^{-t}(\cos 2t+\frac{1}{2}\sin 2t)$")
    a.set_ylim(-1.50, .08)
    b.plot(t, q, color=CORAL)
    b.axhline(0, color=SLATE, lw=1, ls=":")
    b.scatter(tp, 0, color=CORAL, s=26, zorder=5)
    b.annotate("俯仰角首个负峰\n$q=0$", (tp, 0), (2.35, -.52),
               arrowprops=dict(arrowstyle="-", color=SLATE), ha="center")
    label(b, 4.4, -1.21, r"$q=-\frac{5}{2}e^{-t}\sin 2t$")
    fig.text(.5, .046, rf"稳态 $\Delta\theta_{{ss}}=-1$     上升时间 $t_r={tr:.2f}$ s     峰值时间 $t_p=1.57$ s     超调量 $M_p=e^{{-\pi/2}}=20.8\%$     淡绿色为 ±2% 稳态带",
             ha="center")
    save(fig, "fig06_06_windtunnel_example")


def lateral_modes():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(12, 4.2))
    fig.subplots_adjust(left=.065, right=.98, bottom=.29, top=.87, wspace=.31)
    for ax, title in zip((a, b, c), ["(a)  滚转收敛", "(b)  荷兰滚", "(c)  螺旋"]):
        heading(ax, title)
        chart(ax, "时间  $t$ / s")
    a.set_ylabel("归一化扰动")
    t = np.linspace(0, 3, 301)
    a.plot(t, np.exp(-2.5*t), color=NAVY, label="$p$")
    a.plot(t, 0*t, color=TEAL, ls="--", label=r"$\beta,\ r\approx0$")
    a.plot([.4, .4, 0], [0, np.exp(-1), np.exp(-1)], ":", color=SLATE, lw=1)
    label(a, 1.33, .44, r"$\tau_R=0.4$ s")
    a.legend(loc="upper right")
    t = np.linspace(0, 18, 901)
    for phase, amp, color, ls, name in [(0, 1, NAVY, "-", r"$\beta$"), (.65, .85, TEAL, "--", "$r$"),
                                        (1.65, .66, CORAL, "-.", r"$\phi$")]:
        b.plot(t, amp*np.exp(-.18*t)*np.cos(2.1*t-phase), color=color, ls=ls, label=name)
    b.set_ylim(-1, 1.28)
    b.legend(loc="upper right", ncol=3)
    c.set_ylabel("角扰动 / °")
    t = np.linspace(0, 120, 601)
    for rate, color, name in [(-.012, TEAL, "收敛"), (.010, CORAL, "发散")]:
        bank = np.exp(rate*t)  # initial bank = 1 degree, heading perturbation = 0
        # Small-bank coordinated turn at 150 m/s: psi_dot = (g/V0) * phi.
        yaw = (9.81/150)*np.expm1(rate*t)/rate
        c.plot(t, bank, color=color, label=name+r" $\phi$")
        c.plot(t, yaw/10, color=color, ls="--", label=name+r" $\psi/10$")
    c.legend(loc="upper left", ncol=2, columnspacing=.6, handlelength=1.1)
    for ax, text in [(a, r"$\lambda_R=-2.5\ \mathrm{s}^{-1}$"),
                     (b, r"$\lambda_{DR}=-0.18\pm 2.1i\ \mathrm{s}^{-1}$"),
                     (c, "$L_\\beta N_r>L_r N_\\beta$：$\\lambda_s=-0.012$\n$L_\\beta N_r<L_r N_\\beta$：$\\lambda_s=+0.010$")]:
        label(ax, .5, -.42, text, transform=ax.transAxes)
    save(fig, "fig06_08_lateral_modes_timeline")


def lateral_model():
    # [beta, p, r, phi]. Choose a neutral spiral root to isolate the roll-rate
    # plateau over a small-bank maneuver. Gravity couples bank into sideslip.
    L_beta, N_beta, N_r = -.75, 3.8, -.5
    L_r = L_beta*N_r/N_beta
    A = np.array([[-.30, .11, -1., .075], [L_beta, -2.5, L_r, 0.],
                  [N_beta, .48, N_r, 0.], [0., 1., 0., 0.]])
    return A, np.array([-.05, -2.6, .8, 0.])


def summing(ax, x, y):
    # Annotation in points keeps the junction circular at any subplot aspect.
    label(ax, x, y, "Σ", bbox=dict(boxstyle="circle,pad=.16", fc="white", ec=SLATE, lw=1))


def elbow(ax, points, color=SLATE):
    coords = np.asarray(points)
    ax.plot(coords[:-1, 0], coords[:-1, 1], lw=1.25, color=color)
    arrow(ax, points[-2], points[-1], color, lw=1.25, size=10)


def aileron_and_sas():
    fig = plt.figure(figsize=(12, 6.2))
    outer = fig.add_gridspec(1, 2, left=.065, right=.985, top=.90, bottom=.19,
                             width_ratios=[1, 1.02], wspace=.15)
    left = outer[0].subgridspec(2, 2, wspace=.43, hspace=.55)
    right = outer[1].subgridspec(2, 1, hspace=.30)
    t = np.linspace(0, 12, 961)
    A, B = lateral_model()
    x = np.rad2deg(integrate_step(A, B, t))
    for j, (i, unit, color) in enumerate([(1, "$p$ / (°/s)", NAVY), (3, r"$\phi$ / °", TEAL),
                                          (0, r"$\beta$ / °", CORAL), (2, "$r$ / (°/s)", AMBER)]):
        ax = fig.add_subplot(left[j//2, j%2])
        chart(ax, "时间  $t$ / s" if j>=2 else "", unit)
        ax.axhline(0, lw=.85, color=SLATE)
        ax.plot(t, x[i], color=color)
        ax.set_xticks([0, 4, 8, 12])
        if j == 0:
            heading(ax, "(a)  正副翼阶跃（右副翼下偏）")
            ax.axhline(-B[1]/A[1, 1], lw=1.1, ls=":", color=SLATE)
        if j == 3:
            ax.annotate("初始反偏航", (t[x[i].argmax()], x[i].max()), (4.2, .08),
                        arrowprops=dict(arrowstyle="-", lw=1, color=SLATE), va="center")
    fig.text(.274, .064, r"负滚转角速率近似恒定，坡度持续向左增大。", ha="center")
    fig.text(.274, .017, r"虚线：$\hat p_{ss}\approx -(C_{l\delta_a}/C_{lp})\,\Delta\delta_a$，其中 $\hat p=pb/(2V_0)$。", ha="center")
    a, b = fig.add_subplot(right[0]), fig.add_subplot(right[1])
    for ax in (a, b):
        canvas(ax)
    heading(a, "(b)  偏航阻尼器")
    box(a, .13, .73, .24, .21, "驾驶员方向舵指令")
    arrow(a, (.251, .73), (.322, .73), size=10)
    summing(a, .35, .73)
    label(a, .294, .81, "+", SLATE)
    label(a, .38, .60, "−", SLATE)
    arrow(a, (.377, .73), (.45, .73), size=10)
    box(a, .55, .73, .20, .21, r"方向舵 $\delta_r$", TEAL_LIGHT, TEAL)
    arrow(a, (.651, .73), (.73, .73), size=10)
    box(a, .86, .73, .26, .21, "飞机横航向动力学")
    box(a, .72, .33, .26, .23, "冲洗滤波器\n$s\\tau/(1+s\\tau)$", AMBER_LIGHT, AMBER)
    box(a, .42, .33, .19, .23, r"增益 $K_r$")
    elbow(a, [(.89, .62), (.89, .33), (.852, .33)])
    label(a, .916, .48, "$r$", ha="left")
    arrow(a, (.589, .33), (.517, .33), SLATE, size=10)
    elbow(a, [(.325, .33), (.295, .33), (.295, .52), (.35, .52), (.35, .66)])
    label(a, .5, .045, "稳态转弯时滤波输出趋零，驾驶员可保持转弯指令。", SLATE)
    heading(b, "(c)  放宽静稳定飞机的纵向增稳回路")
    box(b, .185, .70, .34, .24, "反馈控制律")
    box(b, .54, .70, .22, .24, r"升降舵 $\delta_e$", TEAL_LIGHT, TEAL)
    box(b, .86, .70, .25, .24, "静不稳定本体")
    arrow(b, (.356, .70), (.428, .70))
    arrow(b, (.651, .70), (.734, .70))
    box(b, .52, .23, .51, .27, "迎角 $\\alpha$／过载 $n_z$：增刚度\n俯仰角速率 $q$：增阻尼", AMBER_LIGHT, AMBER)
    elbow(b, [(.86, .578), (.86, .23), (.777, .23)])
    elbow(b, [(.263, .23), (.185, .23), (.185, .578)])
    save(fig, "fig06_10_aileron_step_and_sas_loop")


def stick_force():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    fig.subplots_adjust(left=.082, right=.97, top=.90, bottom=.30, wspace=.28)
    heading(a, "(a)  杆力—速度平衡曲线")
    heading(b, "(b)  重量—重心包线示例")
    chart(a, "飞行速度  $V$ / (m/s)", "杆力  $P_e$ / N")
    chart(b, r"重心位置  $\bar{x}_{cg}$ / % MAC", "重量  $W$ / kN")
    v = np.linspace(47, 106, 201)
    rho, offset = 1.225, -65
    for i, (vtrim, color, ls) in enumerate([(65, NAVY, "-"), (77, TEAL, "--"), (89, CORAL, "-.")], 1):
        slope = -offset/(.5*rho*vtrim**2)
        a.plot(v, offset + slope*.5*rho*v**2, ls=ls, color=color,
               label=rf"$\delta_{{\tau {i}}}$")
        a.scatter(vtrim, 0, color=color, s=32, zorder=4)
        label(a, vtrim, -10, str(vtrim), color, bbox=dict(fc="white", ec="none", pad=.35))
    a.axhline(0, color=SLATE, lw=.9)
    a.legend(loc="upper left", ncol=3)
    a.set(ylim=(-60, 122), yticks=[-50, 0, 50, 100])
    label(a, 49, 75, r"$P_e=A+B\,\rho V^2/2$", ha="left")
    weight = np.array([420, 490, 620, 715, 770])
    fwd, aft = np.array([16, 16, 18.2, 21.1, 23.7]), np.array([36.5, 36.5, 36, 34.5, 32.2])
    b.fill_betweenx(weight, fwd, aft, fc=TEAL_LIGHT)
    b.plot(fwd, weight, color=CORAL, lw=2.6)
    b.plot(aft, weight, color=NAVY, lw=2.6)
    for k in (0, -1):
        b.plot([fwd[k], aft[k]], [weight[k]]*2, color=TEAL)
    label(b, 26.5, 590, "允许重心范围", weight="bold")
    label(b, 17.4, 672, "前限", CORAL)
    label(b, 38.0, 656, "后限", NAVY)
    b.set(xlim=(13, 40), ylim=(390, 810))
    label(a, .5, -.34, r"圆点为零杆力配平速度 $V_{\mathrm{trim}}$；$\partial P_e/\partial V>0$。"
          "\n推杆加速（正杆力），拉杆减速（负杆力）。", transform=a.transAxes)
    label(b, .5, -.34, "前限由起降拉平舵偏饱和及每 $g$ 杆力限制。\n"
          r"后限需对松杆／握杆中性点 $h_n',\,h_n$ 及机动点 $h_m$ 留裕度。",
          transform=b.transAxes)
    save(fig, "fig07_02_stick_force_and_cg_envelope")


def bode_fbw():
    fig = plt.figure(figsize=(12, 5.2))
    outer = fig.add_gridspec(1, 2, left=.075, right=.985, bottom=.17, top=.90, wspace=.20)
    charts = outer[0].subgridspec(2, 1, hspace=.16, height_ratios=[1.15, 1])
    mag = fig.add_subplot(charts[0])
    phase = fig.add_subplot(charts[1], sharex=mag)
    loop = fig.add_subplot(outer[1])
    heading(mag, "(a)  纵向开环频率响应")
    heading(loop, "(b)  电传飞控与人—机闭环")
    chart(mag, y="幅值 / dB")
    chart(phase, r"角频率  $\omega$ / (rad/s)", "相位 / °")
    omega = np.geomspace(.01, 100, 1601)
    A, B = longitudinal_model()
    response = np.array([solve(1j*w*np.eye(4)-A, B) for w in omega])
    # dB references are 1 rad/rad and 1 (m/s)/rad for angle and speed respectively.
    for i, color, ls, name in [
        (0, NAVY, "-", r"$\Delta\alpha/\Delta\delta_e$"),
        (3, TEAL, "--", r"$\Delta V/\Delta\delta_e$")]:
        transfer = response[:, i]
        mag.semilogx(omega, 20*np.log10(abs(transfer)), color=color, ls=ls, label=name)
        phase.semilogx(omega, np.rad2deg(np.unwrap(np.angle(transfer))), color=color, ls=ls)
    for i, band, color, name in [(3, (.035, .18), TEAL, r"沉浮 $\omega_{ph}$"),
                                        (0, (1, 5), NAVY, r"短周期 $\omega_{sp}$")]:
        indices = np.flatnonzero((omega>band[0]) & (omega<band[1]))
        peak = indices[np.argmax(abs(response[indices, i]))]
        w, h = omega[peak], 20*np.log10(abs(response[peak, i]))
        for ax in (mag, phase):
            ax.axvline(w, color=color, ls=":", lw=1)
        mag.scatter(w, h, color=color, s=23, zorder=4)
        mag.annotate(name, (w, h), xytext=(1, 5), textcoords="offset points", ha="center")
    mag.set_ylim(-75, 88)
    mag.set_xlim(.01, 100)
    mag.tick_params(labelbottom=False)
    mag.legend(loc="lower left", labelspacing=.1)
    phase.set(yticks=[-270, -180, -90, 0, 90, 180], ylim=(-325, 215))
    label(phase, .022, 129, r"$180°$", NAVY)
    label(mag, 86, 26, "高频舵面输入\n飞机跟不上", SLATE, ha="right")
    canvas(loop)
    box(loop, .125, .79, .22, .13, "飞行员指令")
    box(loop, .48, .79, .28, .13, "杆力／位移传感器")
    box(loop, .82, .79, .31, .17, "飞控计算机\n控制律／极点配置", TEAL_LIGHT, TEAL)
    arrow(loop, (.236, .79), (.338, .79))
    arrow(loop, (.621, .79), (.663, .79))
    box(loop, .82, .45, .27, .16, "作动器\n延迟环节", AMBER_LIGHT, AMBER)
    box(loop, .45, .45, .23, .13, "飞机本体")
    box(loop, .125, .45, .22, .13, "姿态／航迹")
    arrow(loop, (.82, .702), (.82, .532))
    arrow(loop, (.683, .45), (.568, .45))
    arrow(loop, (.333, .45), (.237, .45))
    arrow(loop, (.125, .516), (.125, .721), SLATE)
    label(loop, .144, .615, "感知", SLATE, ha="left")
    box(loop, .58, .16, .42, .15, "传感器反馈\n$\\alpha, q, n_z, p, r$", TEAL_LIGHT, TEAL)
    elbow(loop, [(.45, .383), (.45, .237)], TEAL)
    elbow(loop, [(.792, .16), (.988, .16), (.988, .63), (.912, .63), (.912, .702)], TEAL)
    # Use a separate dotted leader so the annotation cannot be mistaken for feedback.
    loop.annotate("相位滞后", (.82, .365), (.83, .265), ha="center", color=CORAL,
                  arrowprops=dict(arrowstyle="-", linestyle=":", color=CORAL, lw=1.1))
    label(loop, .54, .005, "作动器相位滞后叠加较高驾驶员增益，可导致驾驶员诱发振荡（PIO）。", CORAL)
    fig.text(.295, .036, r"0 dB 基准：迎角 1 rad/rad，速度 1 (m/s)/rad。", ha="center")
    save(fig, "fig07_04_bode_and_fbw_loop")


if __name__ == "__main__":
    configure()
    for draw in (landing, s_plane, longitudinal_modes, maneuver_point, elevator_step,
                 windtunnel, lateral_modes, aileron_and_sas, stick_force, bode_fbw):
        draw()
