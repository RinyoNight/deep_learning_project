"""Describe the full candidate pool and the independent 200-row P4 review sample."""
import argparse
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
import numpy as np
import pandas as pd

from features import FEATURES


def read_metadata(path):
    records = []
    with path.open(encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                row = json.loads(line)
                records.append({k: row[k] for k in ("sample_id", "label", "domain")})
    return pd.DataFrame(records)


def describe(pool, sample, matrix, out):
    out.mkdir(parents=True, exist_ok=True)
    metadata = read_metadata(pool)
    review = read_metadata(sample)
    features = pd.read_csv(matrix)
    if list(features.columns) != ["sample_id", *FEATURES]:
        raise ValueError("Unexpected feature schema")
    data = metadata.merge(features, on="sample_id", how="outer", validate="1:1", indicator=True)
    if not (data.pop("_merge") == "both").all() or not np.isfinite(data[list(FEATURES)]).all().all():
        raise ValueError("Feature rows must match the pool exactly and be finite")
    if set(data.label) != {0, 1}:
        raise ValueError("Expected both source labels")
    heldout = review.merge(data, on=["sample_id", "label", "domain"], how="left", validate="1:1", indicator=True)
    if not (heldout.pop("_merge") == "both").all():
        raise ValueError("Review sample does not match the pool")
    records = []
    for label, group in heldout.groupby("label"):
        for key in FEATURES:
            values = group[key]
            records.append({"label": label, "feature": key, "definition": FEATURES[key], "n": len(group),
                            "mean": values.mean(), "p25": values.quantile(.25), "median": values.median(),
                            "p75": values.quantile(.75), "p90": values.quantile(.9), "nonzero_n": (values != 0).sum()})
    pd.DataFrame(records).to_csv(out / "review_features.csv", index=False, encoding="utf-8-sig", float_format="%.8g")
    domains = data.groupby(["domain","label"]).size().unstack(fill_value=0).rename(columns={0:"human",1:"ai"})
    domains.sort_values("human", ascending=True, inplace=True)
    domains.to_csv(out / "domain_counts.csv", encoding="utf-8-sig")
    lengths = data.groupby("label").n_chars.describe(percentiles=[.25,.5,.75,.9]).T
    lengths.to_csv(out / "pool_lengths.csv", encoding="utf-8-sig", float_format="%.8g")
    draw_figures(data, heldout, domains, out)


def draw_figures(data, heldout, domains, out):
    fonts = ["Noto Sans CJK JP", "Noto Sans CJK SC", "Microsoft YaHei", "PingFang SC", "SimHei"]
    installed = {font.name for font in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = next((name for name in fonts if name in installed), "sans-serif")
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 11,
                         "axes.edgecolor": "#bac4ce", "axes.labelcolor": "#283849", "text.color": "#162e40"})
    colors = ["#007369", "#b64a25"]
    names = ["人工", "AI"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.5, 4.9), layout="constrained")
    bins = np.arange(0, data.n_chars.max() + 51, 50)
    for label, group in data.groupby("label"):
        ax.hist(group.n_chars, bins=bins, histtype="step", linewidth=2, label=names[label], color=colors[label])
    ax.set(title="正文长度分布", xlabel="特征口径字符数 · 每组距 50", ylabel="笔记数")
    ax.legend(frameon=False)
    y = np.arange(len(domains))
    for label, column in [(0,"human"),(1,"ai")]:
        bx.barh(y + (label - .5)*.38, domains[column], height=.35, color=colors[label], label=names[label])
    bx.set(yticks=y, yticklabels=domains.index, title="各领域配平后的数量", xlabel="每类笔记数")
    bx.legend(frameon=False)
    fig.suptitle(f"RedNote-Vibe 候选池   /   {len(data):,} 篇笔记", fontsize=17, fontweight="bold")
    fig.savefig(out / "pool.png", dpi=165)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(9.8, 7), layout="constrained")
    for ax, (key, title) in zip(axes.flat, [("n_chars","正文字数（字符）"), ("punct_ratio","标点占比（%）"),
                                            ("linebreaks_100","每百字符换行数"), ("emoji_base_100","每百字符图形符号数（近似）")]):
        for label, group in heldout.groupby("label"):
            vals = np.sort(group[key].to_numpy() * (100 if key == "punct_ratio" else 1))
            ax.step(np.r_[0, vals], np.arange(len(vals)+1)/len(vals)*100, where="post",
                    lw=2.2, color=colors[label], label=f"{names[label]} · {len(vals)} 篇")
        ax.set(xlabel=title, ylabel="累计占比（%）", ylim=(-2, 104), xlim=(0,None))
        ax.grid(axis="y", alpha=.18)
    axes.flat[0].legend(frameon=False, loc="lower right")
    fig.suptitle(f"P4 独立留样的文体分布   /   {len(heldout)} 篇笔记", fontsize=17, fontweight="bold")
    fig.savefig(out / "review.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("pool", "sample", "matrix", "out"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    describe(args.pool, args.sample, args.matrix, args.out)
