"""Draw and package the figures for the frozen RedNote-Vibe split."""
import argparse
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from scipy.stats import gaussian_kde
from chart_style import COLORS, NAMES, STYLES, configure, grid, heading, legend, plt, save
from matplotlib.ticker import PercentFormatter
from features import extract_features
from freeze_data import PARTS, read_rows

FIGURES = ("01-lengths.png", "02-labels.png", "03-stylometry-kde.png")


def draw_lengths(rows, out):
    groups = {k: np.array([len(r["text"]) for r in rows if r["label"] == k]) for k in NAMES}
    bins = np.arange(0, max(max(group) for group in groups.values()) + 51, 50)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=.085, right=.975, top=.64, bottom=.16, wspace=.10)
    heading(fig, "笔记正文有多长？", f"完整划分共 {len(rows):,} 篇，每 50 个字符分一组。")
    for (label, values), ax in zip(groups.items(), axes):
        counts, _ = np.histogram(values, bins)
        ax.stairs(counts / len(values), bins, fill=True, color=COLORS[label], alpha=.82)
        ax.set_title(f"{NAMES[label]}   中位数 {np.median(values):.0f} 字符")
        ax.set(xlabel="正文长度（字符）", xlim=(0, bins[-1]))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        grid(ax)
    axes[0].set_ylabel("本类笔记占比")
    save(fig, out / FIGURES[0])


def draw_labels(rows, out):
    counts = Counter(row["label"] for row in rows)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    fig.subplots_adjust(left=.06, right=.50, bottom=.06, top=.72)
    heading(fig, "两类笔记各有多少？", "统计范围为训练集、验证集和测试集。")
    ax.pie([counts[k] for k in NAMES], startangle=90, counterclock=False,
           colors=list(COLORS.values()), wedgeprops={"width": .36, "linewidth": 2, "edgecolor": "white"})
    ax.text(0, .09, f"{len(rows):,}", ha="center", va="center", fontsize=17, weight="bold")
    ax.text(0, -.17, "总篇数", ha="center", va="center", fontsize=10)
    for k, y in [(0, .53), (1, .32)]:
        fig.text(.55, y, NAMES[k], color=COLORS[k], fontsize=13, weight="bold")
        fig.text(.55, y-.07, f"{counts[k]:,} 篇，占 {counts[k]/len(rows):.1%}", fontsize=12)
    save(fig, out / FIGURES[1])


def draw_kde(train, out):
    by_label = {k: [extract_features(r["text"]) for r in train if r["label"] == k] for k in NAMES}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    fig.subplots_adjust(left=.09, right=.975, top=.64, bottom=.16, wspace=.30)
    heading(fig, "标点与重复表达", f"训练集 {len(train):,} 篇。曲线表示各类笔记的核密度估计。")
    legend(fig)
    for ax, (key, name) in zip(axes, [("punct_ratio", "标点字符占比"), ("bigram_repeat_ratio", "重复二元组占比")]):
        groups = {k: np.array([r[key] * 100 for r in rows]) for k, rows in by_label.items()}
        right = min(100, max(max(vals) for vals in groups.values()) + 5)
        xs = np.linspace(0, right, 512)
        for k, vals in groups.items():
            if len(np.unique(vals)) < 2:
                ax.axvline(vals[0], color=COLORS[k], ls=STYLES[k])
                continue
            kde = gaussian_kde(vals)
            # Percentages have hard bounds. Reflect the kernels at both ends.
            ys = kde(xs) + kde(-xs) + kde(200-xs)
            ax.plot(xs, ys, lw=2.2, color=COLORS[k], ls=STYLES[k])
        ax.set_title(name)
        ax.set(xlabel="占比（%）", xlim=(0, right), ylim=(0, None), ylabel="概率密度")
        grid(ax)
    save(fig, out / FIGURES[2])


def package(out, rows, train):
    counts = Counter(row["label"] for row in rows)
    captions = (
        "# RedNote-Vibe 数据图\n\n"
        f"1. 正文长度分布。统计全部 {len(rows):,} 篇笔记，各长度区间占比在各自类别内计算。\n"
        f"2. 来源标签占比。人工 {counts[0]:,} 篇，AI {counts[1]:,} 篇。类别比例受配平步骤影响。\n"
        f"3. 标点与重复表达。仅使用训练集 {len(train):,} 篇。二元组指正文中相邻的两个非空白字符。\n"
    )
    with ZipFile(out / "P5-eda-p1-v1.zip", "w", ZIP_DEFLATED) as archive:
        for filename in FIGURES:
            archive.write(out / filename, filename)
        archive.writestr("图注.md", captions)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data_dir", type=Path)
    cli.add_argument("output_dir", type=Path)
    cli.add_argument("--font", type=Path)
    args = cli.parse_args()
    configure(args.font)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    parts = {part: read_rows(args.data_dir / f"{part}.jsonl") for part in PARTS}
    rows = [row for group in parts.values() for row in group]
    draw_lengths(rows, args.output_dir)
    draw_labels(rows, args.output_dir)
    draw_kde(parts["train"], args.output_dir)
    package(args.output_dir, rows, parts["train"])
