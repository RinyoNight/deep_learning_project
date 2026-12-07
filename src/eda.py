"""Describe the full candidate pool and the independent 200-row P4 review sample."""
import argparse
from pathlib import Path
import json

from chart_style import COLORS, NAMES, STYLES, configure, grid, heading, legend, plt, save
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


def describe(pool, sample, matrix, out, font=None):
    configure(font)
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
    if set(heldout.label) != {0, 1}:
        raise ValueError("Review sample must include human and AI notes")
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
    fig, (lengths, topics) = plt.subplots(1, 2, figsize=(11, 5.4), width_ratios=(1.25, 1))
    fig.subplots_adjust(left=.085, right=.965, bottom=.14, top=.68, wspace=.31)
    heading(fig, "初步配平后的样本", f"{len(data):,} 篇笔记，覆盖 {len(domains)} 个主题。")
    legend(fig)
    for k, group in data.groupby("label"):
        values = np.sort(group.n_chars)
        lengths.step(np.r_[0, values], np.arange(len(values)+1)/len(values)*100,
                     where="post", color=COLORS[k], ls=STYLES[k], lw=2)
    lengths.set_title("正文长度的累计分布")
    lengths.set(xlabel="特征计算长度（字符）", ylabel="累计占比（%）", xlim=(0, None), ylim=(0, 102))
    grid(lengths)
    totals = domains.sum(axis=1).sort_values()
    bars = topics.barh(totals.index, totals, color="#708499", height=.60)
    topics.bar_label(bars, fmt="%d", padding=4, fontsize=9)
    topics.set_title("各主题篇数（两类合计）")
    topics.set(xlabel="篇数", xlim=(0, max(totals)*1.22))
    grid(topics, "x")
    save(fig, out / "pool.png")

    fig, axes = plt.subplots(2, 2, figsize=(10.1, 6.5))
    fig.subplots_adjust(left=.09, right=.98, top=.73, bottom=.11, hspace=.82, wspace=.30)
    heading(fig, "复核样本的四项文体指标", f"共 {len(heldout)} 篇。点为中位数，线段为中间 50% 的范围。")
    for ax, (key, title, unit, scale) in zip(axes.flat, [
        ("n_chars", "正文长度", "字符", 1), ("punct_ratio", "标点占比", "%", 100),
        ("linebreaks_100", "换行频率", "次 / 百字符", 1),
        ("emoji_base_100", "图形符号频率", "个 / 百字符", 1),
    ]):
        xmax = 0
        for k, group in heldout.groupby("label"):
            low, middle, high = group[key].quantile([.25,.5,.75]).to_numpy() * scale
            ax.hlines(1-k, low, high, color=COLORS[k], lw=4)
            ax.scatter(middle, 1-k, s=66, color=COLORS[k], edgecolor="white", zorder=3)
            xmax = max(xmax, high)
        ax.set_title(title)
        ax.set(yticks=[1, 0], yticklabels=[NAMES[0], NAMES[1]], ylim=(-.6,1.6),
               xlim=(-.025*max(1,xmax), 1.10*max(1,xmax)), xlabel=unit)
        grid(ax, "x")
    save(fig, out / "review.png")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("pool", "sample", "matrix", "out"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--font", type=Path)
    args = cli.parse_args()
    describe(args.pool, args.sample, args.matrix, args.out, args.font)
