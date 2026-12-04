"""Build local first-pass data and aggregate statistics for the P1 handoff."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import re
from statistics import median
import unicodedata

from inspect_data import ROOT, read_records


SEED = 42
URL = re.compile(r"(?:https?://|www\.)[^\s<>，。！？；、（）【】\[\]]+", re.IGNORECASE)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.IGNORECASE | re.ASCII)
PHONE = re.compile(r"(?<!\d)(?:(?:\+?86)[ -]?)?1[3-9](?:[ -]?\d){9}(?!\d)")
MENTION = re.compile(r"[@＠][\w\-·.]+")
CONTACT = re.compile(r"(微信号?|weixin|wx|qq)\s*[:：]\s*[\w-]{4,}", re.IGNORECASE)


def clean_text(value):
    if not isinstance(value, str):
        return ""
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cc" or char in "\n\t"
    )
    text = URL.sub(lambda match: "<URL>" + match[0][len(match[0].rstrip(".,!?;:")):], text)
    text = EMAIL.sub("<EMAIL>", text)
    text = PHONE.sub("<PHONE>", text)
    text = CONTACT.sub("<CONTACT>", text)
    return MENTION.sub("<USER>", text).strip()


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def length_stats(rows):
    lengths = [len(row["text"]) for row in rows]
    if not lengths:
        return {"count": 0}
    return {
        "count": len(lengths),
        "min_chars": min(lengths),
        "median_chars": median(lengths),
        "mean_chars": round(sum(lengths) / len(lengths), 2),
        "max_chars": max(lengths),
    }


def prepare_commentr(data_dir, output_dir):
    rows = read_records(data_dir / "Sampled_Comments.json")
    post_groups, cleaned = {}, []
    seen_ids, seen_texts = set(), set()
    counts = Counter({"input": len(rows)})
    for row in rows:
        text = clean_text(row.get("content"))
        if not text:
            counts["empty_text"] += 1
            continue
        comment_id = row.get("_id")
        if comment_id and comment_id in seen_ids:
            counts["duplicate_id"] += 1
            continue
        if comment_id:
            seen_ids.add(comment_id)
        if text in seen_texts:
            counts["duplicate_text"] += 1
            continue
        seen_texts.add(text)
        original_group = row.get("root_post_mblogid")
        group = (
            post_groups.setdefault(original_group, f"post-{len(post_groups) + 1:04d}")
            if original_group else None
        )
        cleaned.append({"sample_id": f"cr-{len(cleaned) + 1:05d}", "text": text,
                        "post_group": group, "label": None})
    write_jsonl(output_dir / "commentr_unlabeled.jsonl", cleaned)
    return {"processing": dict(counts), "unknown_label": length_stats(cleaned)}


def collect_rednote(data_dir):
    # Human rows in the published files use desc, while AI rows use note_content.
    sources = (
        ("training_set_human.jsonl", 0, "desc"),
        ("training_set_aigc.jsonl", 1, "note_content"),
    )
    by_text, counts = {}, {label: Counter() for _, label, _ in sources}
    for filename, label, field in sources:
        with (data_dir / filename).open(encoding="utf-8-sig") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                row = json.loads(line)
                counts[label]["input"] += 1
                text = clean_text(row.get(field) or row.get("note_content"))
                if not text:
                    counts[label]["empty_text"] += 1
                    continue
                domain = row.get("domain")
                if not isinstance(domain, str) or not domain.strip():
                    counts[label]["missing_domain"] += 1
                    continue
                sample = {"sample_id": f"rn-{label}-{line_number:06d}",
                          "text": text, "label": label, "domain": domain.strip()}
                labels = by_text.setdefault(text, {})
                if label in labels:
                    counts[label]["duplicate_text"] += 1
                    continue
                labels[label] = sample
    cleaned = []
    for labels in by_text.values():
        if len(labels) > 1:
            for label in labels:
                counts[label]["cross_label_text"] += 1
            continue
        cleaned.append(next(iter(labels.values())))
    return cleaned, {label: dict(stats) for label, stats in counts.items()}


def length_bucket(text):
    length = len(text)
    return next((limit for limit in (50, 100, 200, 400, 800) if length <= limit), 801)


def prepare_rednote(data_dir, output_dir):
    cleaned, counts = collect_rednote(data_dir)
    strata = defaultdict(lambda: ([], []))
    for row in cleaned:
        strata[(row["domain"], length_bucket(row["text"]))][row["label"]].append(row)
    rng = random.Random(SEED)
    matched = []
    for key in sorted(strata):
        human, ai = strata[key]
        size = min(len(human), len(ai))
        matched.extend(rng.sample(human, size))
        matched.extend(rng.sample(ai, size))
    rng.shuffle(matched)
    # Audit samples stay inside the matched pool. They can also be used to check redaction.
    by_label = {label: [row for row in matched if row["label"] == label] for label in (0, 1)}
    review = []
    for label, rows in by_label.items():
        for row in rng.sample(rows, min(100, len(rows))):
            _, _, line = row["sample_id"].split("-")
            source = "training_set_aigc.jsonl" if label else "training_set_human.jsonl"
            review.append({**row, "source_file": source, "source_line": int(line),
                           "review_status": "", "review_note": ""})
    rng.shuffle(review)
    write_jsonl(output_dir / "rednote_matched.jsonl", matched)
    write_jsonl(output_dir / "rednote_review.jsonl", review)
    return {
        "seed": SEED,
        "processing_by_label": counts,
        "cleaned_by_label": {
            label: length_stats([row for row in cleaned if row["label"] == label])
            for label in (0, 1)
        },
        "matched_by_label": {label: length_stats(rows) for label, rows in by_label.items()},
        "review_by_label": dict(Counter(row["label"] for row in review)),
        "matched_by_domain": dict(sorted(Counter(row["domain"] for row in matched).items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("commentr", "rednote"))
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/cleaned")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.source == "commentr":
        stats = prepare_commentr(args.data_dir or ROOT / "data/raw/CommentR", args.output_dir)
    else:
        stats = prepare_rednote(args.data_dir or ROOT / "data/raw/RedNote-Vibe", args.output_dir)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
