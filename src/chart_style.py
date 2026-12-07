"""Matplotlib settings shared by the project figures."""
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.lines import Line2D

COLORS = {0: "#345882", 1: "#AB5C27"}
NAMES = {0: "人工笔记", 1: "AI 笔记"}
STYLES = {0: "-", 1: "--"}


def configure(font=None):
    if font:
        font_manager.fontManager.addfont(font)
        family = font_manager.FontProperties(fname=font).get_name()
    else:
        available = {font.name for font in font_manager.fontManager.ttflist}
        preferred = ("Noto Sans CJK SC", "Noto Sans CJK JP", "Microsoft YaHei", "PingFang SC", "SimHei")
        family = next((name for name in preferred if name in available), None)
        if family is None:
            raise RuntimeError("请安装中文字体，或用 --font 指定字体文件")
    plt.rcParams.update({
        "font.family": family, "font.size": 11, "axes.unicode_minus": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#ACB4BE",
        "axes.labelcolor": "#334052", "xtick.color": "#475468", "ytick.color": "#475468",
        "text.color": "#202B3A", "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.titleweight": "medium", "axes.titlelocation": "left", "axes.titlepad": 8,
    })


def heading(fig, title, detail):
    fig.text(.075, .94, title, fontsize=19, weight="bold", va="top")
    fig.text(.075, .855, detail, fontsize=10.5, color="#526075", va="top")


def legend(fig):
    handles = [Line2D([], [], label=NAMES[k], color=COLORS[k], ls=STYLES[k], lw=2.4) for k in NAMES]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(.96, .87), frameon=False,
               ncols=2, handlelength=2, columnspacing=1.3, fontsize=10)


def grid(ax, axis="y"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color="#DCE1E7", linewidth=.65)
    ax.tick_params(length=3)


def save(fig, path):
    fig.savefig(path, dpi=180)
    plt.close(fig)
