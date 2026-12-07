"""Build the frozen P1 split and fit the style scaler on the training rows."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import pickle
import unicodedata

import numpy as np
from sklearn import __version__ as sklearn_version
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from features import FEATURE_NAMES, extract_features
from inspect_data import ROOT
from preprocess import write_jsonl


SEED = 42
PARTS = ("train", "val", "test")
DEFAULT_MANIFEST = ROOT / "data/splits/p1-v1.json"


def read_rows(path):
    with path.open(encoding="utf-8-sig") as source:
        return [json.loads(line) for line in source if line.strip()]


def normalized(text):
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def candidates(pool, review):
    review_ids = {row["sample_id"] for row in review}
    pool_by_id = {row["sample_id"]: row for row in pool}
    if len(pool_by_id) != len(pool) or len(review_ids) != len(review):
        raise ValueError("Duplicate sample_id in pool or review")
    for row in review:
        match = pool_by_id.get(row["sample_id"])
        if match is None or any(match[key] != row[key] for key in ("text", "label", "domain")):
            raise ValueError("Review sample does not match pool")
    keys = {row["sample_id"]: normalized(row["text"]) for row in pool}
    sizes = Counter(keys.values())
    return {
        key: row for key, row in pool_by_id.items()
        if key not in review_ids and keys[key] and sizes[keys[key]] == 1
    }


def content_sha(rows):
    digest = sha256()
    for key, row in sorted(rows.items()):
        line = json.dumps([key, row["text"], row["label"], row["domain"]], ensure_ascii=False)
        digest.update((line + "\n").encode("utf-8"))
    return digest.hexdigest()


def split_content_sha(rows):
    """Identify ordered texts and labels independently of floating-point feature output."""
    digest = sha256()
    for row in rows:
        record = json.dumps([row["text"], row["label"]], ensure_ascii=False, separators=(",", ":"))
        digest.update((record + "\n").encode("utf-8"))
    return digest.hexdigest()


def propose_split(rows):
    ids = sorted(rows)
    strata = {key: (rows[key]["label"], rows[key]["domain"]) for key in ids}
    train, hold = train_test_split(ids, test_size=.30, random_state=SEED,
                                   stratify=[strata[key] for key in ids])
    val, test = train_test_split(hold, test_size=.50, random_state=SEED,
                                 stratify=[strata[key] for key in hold])
    return dict(zip(PARTS, (train, val, test)))


def freeze(rows, manifest, output):
    splits = manifest["splits"]
    if manifest["pool_content_sha256"] != content_sha(rows):
        raise ValueError("Input text, labels or domains differ from the frozen candidate pool")
    combined = [key for part in PARTS for key in splits[part]]
    if len(combined) != len(rows) or set(combined) != set(rows):
        raise ValueError("Split IDs must cover the eligible pool once")
    data = {part: [rows[key] for key in splits[part]] for part in PARTS}
    matrices = {}
    for part, records in data.items():
        vectors = [extract_features(row["text"]) for row in records]
        matrices[part] = np.array([[vector[name] for name in FEATURE_NAMES] for vector in vectors])
    scaler = StandardScaler().fit(matrices["train"])

    output.mkdir(parents=True, exist_ok=True)
    for part, records in data.items():
        scaled = scaler.transform(matrices[part])
        write_jsonl(output / f"{part}.jsonl", (
            {"text": row["text"], "label": row["label"], "styl_feat": vector.tolist()}
            for row, vector in zip(records, scaled)
        ))
    with (output / "scaler.pkl").open("wb") as file:
        pickle.dump(scaler, file, protocol=4)

    stats = {
        "split_version": manifest["version"],
        "scikit_learn": sklearn_version,
        "numpy": np.__version__,
        "feature_names": list(FEATURE_NAMES),
        "styl_feat": "standardized with scaler fitted only on train",
        "rows": {part: dict(Counter(row["label"] for row in data[part])) for part in PARTS},
        "split_content_sha256": {part: split_content_sha(data[part]) for part in PARTS},
        "sha256": {
            name: sha256((output / name).read_bytes()).hexdigest()
            for name in [*(f"{part}.jsonl" for part in PARTS), "scaler.pkl"]
        },
    }
    (output / "metadata.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, default=ROOT / "data/cleaned/rednote_matched.jsonl")
    parser.add_argument("--review", type=Path, default=ROOT / "data/cleaned/rednote_review.jsonl")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/p1-v1")
    parser.add_argument("--create-manifest", action="store_true")
    args = parser.parse_args()
    pool, review = read_rows(args.pool), read_rows(args.review)
    rows = candidates(pool, review)
    if args.create_manifest:
        manifest = {"version": "p1-v1", "seed": SEED, "pool_content_sha256": content_sha(rows),
                    "pool_rows": len(pool), "review_rows": len(review),
                    "excluded_other_rows": len(pool) - len(review) - len(rows),
                    "splits": propose_split(rows)}
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        with args.manifest.open("x", encoding="utf-8", newline="\n") as file:
            json.dump(manifest, file, ensure_ascii=False, separators=(",", ":"))
            file.write("\n")
    else:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    print(json.dumps(freeze(rows, manifest, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
