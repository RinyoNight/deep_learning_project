"""Export fixed-order P1 writing-style features from cleaned JSONL, keyed by sample_id."""
import argparse
import csv
import gzip
import json
import os
import re
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path


# Order is the input contract for the new P1 feature branch.
FEATURES = {
    "n_chars": "正文长度，含空白的 Unicode 码点数",
    "han_ratio": "汉字占比，按 Unicode CJK 统一及兼容表意文字计",
    "latin_ratio": "ASCII 英文字母占比",
    "digit_ratio": "十进制数字占比",
    "space_ratio": "空白字符占比，含换行和制表符",
    "linebreaks_100": "每百字符的换行符数",
    "punct_ratio": "Unicode 标点占比（P 类）",
    "commas_100": "每百字符的中英文逗号和顿号数",
    "questions_100": "每百字符的中英文问号数",
    "exclaims_100": "每百字符的中英文叹号数",
    "quotes_100": "每百字符的中英文单双引号和直角引号数",
    "hashes_100": "每百字符的全角与半角井号数",
    "emoji_base_100": "每百字符的常见图形符号码点数，近似 emoji 基符号密度",
    "unique_ratio": "非空白字符中不同字符数占比",
    "adjacent_repeat_ratio": "相邻非空白字符对中同字对的比例，空白处断开",
    "bigram_repeat_ratio": "连续非空白二元组中重复出现的额外次数占比",
    "sentence_count": "按中英文句末标点或换行分段，有文字或符号的非空段数",
    "mean_sentence_chars": "非空段平均字符数，去除段首尾空白及分隔符",
}
FEATURE_NAMES = tuple(FEATURES)
PRIVATE_MARKS = re.compile(r"<(?:URL|EMAIL|PHONE|CONTACT|USER)>")
SENTENCE_END = re.compile(r"[。！？!?…\.\n]+")
EMOJI_BASE = re.compile("[\U0001F300-\U0001F3FA\U0001F400-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
QUOTES = frozenset("\"'“”‘’「」『』")


def extract_features(text):
    """Return 18 named, unscaled features for one cleaned string."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    # A privacy replacement occupies one neutral position (no Latin or punctuation cue).
    text = PRIVATE_MARKS.sub(" ", text.replace("\r\n", "\n").replace("\r", "\n"))
    n = len(text)
    denom = max(n, 1)
    counts = Counter(text)
    compact = [c for c in text if not c.isspace()]
    pairs = [(a, b) for a, b in zip(text, text[1:]) if not (a.isspace() or b.isspace())]
    segments = [part.strip() for part in SENTENCE_END.split(text) if part.strip()]
    def per100(chars):
        return 100 * sum(counts[c] for c in chars) / denom

    return {
        "n_chars": n,
        "han_ratio": sum(k for c, k in counts.items() if unicodedata.name(c, "").startswith(
            ("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))) / denom,
        "latin_ratio": sum(k for c, k in counts.items() if c.isascii() and c.isalpha()) / denom,
        "digit_ratio": sum(k for c, k in counts.items() if c.isdecimal()) / denom,
        "space_ratio": (n - len(compact)) / denom,
        "linebreaks_100": per100("\n"),
        "punct_ratio": sum(k for c, k in counts.items() if unicodedata.category(c).startswith("P")) / denom,
        "commas_100": per100("，,、"),
        "questions_100": per100("?？"),
        "exclaims_100": per100("!！"),
        "quotes_100": per100(QUOTES),
        "hashes_100": per100("#＃"),
        "emoji_base_100": 100 * len(EMOJI_BASE.findall(text)) / denom,
        "unique_ratio": len(set(compact)) / max(len(compact), 1),
        "adjacent_repeat_ratio": sum(a == b for a, b in pairs) / max(len(pairs), 1),
        "bigram_repeat_ratio": (len(pairs) - len(set(pairs))) / max(len(pairs), 1),
        "sentence_count": len(segments),
        "mean_sentence_chars": sum(map(len, segments)) / max(len(segments), 1),
    }


def export(source, target):
    if source.resolve() == target.resolve():
        raise ValueError("Choose a separate output file")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=target.parent)
    os.close(fd)
    seen = set()
    try:
        with source.open(encoding="utf-8-sig") as src, open(name, "w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, ["sample_id", *FEATURE_NAMES])
            writer.writeheader()
            for i, line in enumerate(src, 1):
                if not line.strip():
                    continue
                row = json.loads(line)
                key = row.get("sample_id")
                if not isinstance(key, str) or not key or key in seen:
                    raise ValueError(f"Missing or duplicate sample_id at line {i}")
                seen.add(key)
                writer.writerow({"sample_id": key, **extract_features(row["text"])})
        if not seen:
            raise ValueError("No input rows")
        if target.suffix == ".gz":
            import shutil
            with tempfile.TemporaryFile() as compressed:
                with open(name, "rb") as original, gzip.GzipFile(fileobj=compressed, mode="wb", mtime=0) as archive:
                    shutil.copyfileobj(original, archive)
                compressed.seek(0)
                with open(name, "wb") as out:
                    shutil.copyfileobj(compressed, out)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)
    return len(seen)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="JSONL with sample_id and text, e.g. P2 data/train.jsonl")
    cli.add_argument("output", type=Path, help="CSV or .csv.gz")
    args = cli.parse_args()
    print(f"{export(args.source, args.output)} rows · {len(FEATURE_NAMES)} features")
