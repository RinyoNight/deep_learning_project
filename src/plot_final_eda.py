"""Draw the three figures for the P5 handoff from the frozen data."""
import argparse
from collections import Counter
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from scipy.stats import gaussian_kde

from features import extract_features


COLORS = {0: "#216761", 1: "#A9472E"}
LABELS = {0: "人工", 1: "AI 生成"}


def read_splits(directory):
    result = {}
    for part in ("train", "val", "test"):
        with (directory / f"{part}.jsonl").open(encoding="utf-8") as file:
            result[part] = [json.loads(line) for line in file if line.strip()]
    return result


def configure(font):
    if font:
        font_manager.fontManager.addfont(font)
        family = font_manager.FontProperties(fname=font).get_name()
    else:
        available = {entry.name for entry in font_manager.fontManager.ttflist}
        preferred = ("Noto Sans CJK SC", "Noto Sans CJK JP", "Microsoft YaHei", "PingFang SC", "SimHei")
        family = next((name for name in preferred if name in available), None)
        if family is None:
            raise RuntimeError("安装中文字体，或用 --font 指定字体文件")
    plt.rcParams.update({
        "font.family": family, "font.size": 12, "axes.spines.right": False,
        "axes.spines.top": False, "axes.edgecolor": "#C0C8C7", "axes.grid": False,
        "axes.labelcolor": "#24322F", "text.color": "#152724", "axes.unicode_minus": False,
        "figure.facecolor": "white", "axes.facecolor": "white",
    })


def grid(ax):
    ax.grid(axis="y", alpha=.16, color="#536460")
    ax.set_axisbelow(True)


def save(fig, path):
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def draw_lengths(rows, out):
    groups = {label: [len(row["text"]) for row in rows if row["label"] == label] for label in LABELS}
    bins = np.arange(0, max(max(group) for group in groups.values()) + 51, 50)
    fig, ax = plt.subplots(figsize=(8.3, 4.7), layout="constrained")
    ax.set_title(f"正文长度分布 · 全部 {len(rows):,} 篇", loc="left", fontsize=17, pad=12)
    for label, values in groups.items():
        weights = np.full(len(values), 1 / len(values))
        ax.hist(values, bins=bins, weights=weights, histtype="step", lw=2.2, color=COLORS[label],
                label=f"{LABELS[label]}（中位数 {np.median(values):.0f}）")
    ax.set(xlabel="清洗后正文字符数（每组距 50 字符）", ylabel="该长度区间占本类比例", xlim=(0, bins[-1]))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.legend(loc="upper right", frameon=False)
    grid(ax)
    save(fig, out / "01-lengths.png")


def draw_labels(rows, out):
    count = Counter(row["label"] for row in rows)
    fig, (ax, info) = plt.subplots(1, 2, figsize=(7.7, 4.1), gridspec_kw={"width_ratios": (1.15, 1)},
                                  layout="constrained")
    fig.suptitle(f"来源标签占比 · 全部 {len(rows):,} 篇", fontsize=17, fontweight="medium")
    wedges, _ = ax.pie([count[label] for label in LABELS], startangle=90, counterclock=False,
                       colors=list(COLORS.values()), wedgeprops={"linewidth": 2.2, "edgecolor": "white"})
    info.axis("off")
    titles = [f"{LABELS[label]} · {count[label]:,} 篇（{count[label] / len(rows):.1%}）" for label in LABELS]
    info.legend(wedges, titles, loc="center left", frameon=False, labelspacing=1.4, borderaxespad=0)
    save(fig, out / "02-labels.png")


def draw_kde(train, out):
    groups = {label: [extract_features(row["text"]) for row in train if row["label"] == label] for label in LABELS}
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.5), layout="constrained")
    for ax, (feature, title) in zip(axes, [("punct_ratio", "标点占比（%）"),
                                            ("bigram_repeat_ratio", "相邻字符二元组重复占比（%）")]):
        values = {label: np.array([vector[feature] * 100 for vector in group]) for label, group in groups.items()}
        densities = {label: gaussian_kde(group) for label, group in values.items()}
        right = max(group.max() + 3 * np.sqrt(densities[label].covariance[0, 0])
                    for label, group in values.items())
        xs = np.linspace(0, min(100, right), 400)
        for label, density in densities.items():
            # Reflect at the percentage bounds so no density is drawn outside the feasible interval.
            ys = density(xs) + density(-xs) + density(200 - xs)
            ax.plot(xs, ys, lw=2.15, color=COLORS[label], label=LABELS[label])
        ax.set(xlabel=title, ylabel="概率密度", xlim=(0, xs[-1]), ylim=(0, None))
        grid(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper right", frameon=False, ncols=2)
    fig.suptitle(f"文体特征 KDE · 训练集 {len(train):,} 篇", fontsize=17)
    save(fig, out / "03-stylometry-kde.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()
    configure(args.font)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    splits = read_splits(args.data_dir)
    rows = [row for part in splits.values() for row in part]
    draw_lengths(rows, args.output_dir)
    draw_labels(rows, args.output_dir)
    draw_kde(splits["train"], args.output_dir)
