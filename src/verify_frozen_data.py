"""Check the frozen JSONL schema, split isolation and scaler with a CPU smoke test."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import pickle

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from features import FEATURE_NAMES, extract_features
from freeze_data import PARTS, normalized, read_rows, split_content_sha
from inspect_data import ROOT


def check(condition, message):
    if not condition:
        raise ValueError(message)


REFERENCE = ROOT / "outputs/p1-final/metadata.json"


def verify(directory, review, reference_path=REFERENCE):
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    check(metadata["feature_names"] == list(FEATURE_NAMES), "Feature order differs")
    published = json.loads(reference_path.read_text(encoding="utf-8"))
    check(metadata["split_version"] == published["split_version"], "Split version differs from reference")
    if "split_content_sha256" in metadata:
        check(metadata["split_content_sha256"] == published["split_content_sha256"],
              "Split content hashes differ from published reference")
    keys = set()
    if review:
        keys.update(normalized(row["text"]) for row in read_rows(review))
    features, labels, raw = {}, {}, {}
    for part in PARTS:
        path = directory / f"{part}.jsonl"
        check(sha256(path.read_bytes()).hexdigest() == metadata["sha256"][path.name], f"{part} SHA-256 differs")
        rows = read_rows(path)
        check(split_content_sha(rows) == published["split_content_sha256"][part],
              f"{part} text, labels or row order differ from published split")
        counts = dict(Counter(str(row["label"]) for row in rows))
        check(counts == metadata["rows"][part] == published["rows"][part], f"{part} class counts differ")
        for row in rows:
            check(set(row) == {"text", "label", "styl_feat"}, f"{part} record has unexpected fields")
            check(isinstance(row["text"], str) and type(row["label"]) is int and row["label"] in (0, 1),
                  f"{part} record has invalid text or label")
            key = normalized(row["text"])
            check(key and key not in keys, f"{part} contains a duplicate or review example")
            keys.add(key)
        features[part] = np.array([row["styl_feat"] for row in rows], dtype=np.float64)
        labels[part] = np.array([row["label"] for row in rows])
        check(features[part].shape == (len(rows), len(FEATURE_NAMES)) and np.isfinite(features[part]).all(),
              f"{part} has invalid feature dimensions or values")
        vectors = [extract_features(row["text"]) for row in rows]
        raw[part] = np.array([[vector[key] for key in FEATURE_NAMES] for vector in vectors])

    scaler_file = directory / "scaler.pkl"
    scaler_bytes = scaler_file.read_bytes()
    scaler_sha = sha256(scaler_bytes).hexdigest()
    check(scaler_sha == metadata["sha256"][scaler_file.name], "Scaler hash differs")
    reference = StandardScaler().fit(raw["train"])
    check(scaler_sha == published["sha256"][scaler_file.name] or scaler_bytes == pickle.dumps(reference, protocol=4),
          "Scaler differs from both the published file and a fresh training fit")
    scaler = pickle.loads(scaler_bytes)
    check(isinstance(scaler, StandardScaler) and scaler.n_samples_seen_ == len(raw["train"]),
          "Scaler was not fitted to the expected training count")
    np.testing.assert_allclose(scaler.mean_, reference.mean_, rtol=1e-12, atol=1e-14)
    np.testing.assert_allclose(scaler.scale_, reference.scale_, rtol=1e-12, atol=1e-14)
    for part in PARTS:
        np.testing.assert_allclose(features[part], scaler.transform(raw[part]), rtol=1e-12, atol=1e-12)

    # Check the handoff can drive a classifier. Predictions here are only a loader check.
    probe = LogisticRegression(max_iter=500).fit(features["train"], labels["train"])
    sample = features["val"][:16]
    prediction = probe.predict(sample)
    check(prediction.shape == (len(sample),), "Classifier did not accept the exported features")
    return {part: len(labels[part]) for part in PARTS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use only a trusted local scaler file.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--review", type=Path, default=ROOT / "data/cleaned/rednote_review.jsonl")
    parser.add_argument("--reference", type=Path, default=REFERENCE, help="Published version metadata")
    args = parser.parse_args()
    print("PASS", verify(args.directory, args.review, args.reference))
