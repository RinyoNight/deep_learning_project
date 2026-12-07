"""Check the frozen JSONL schema, split isolation and scaler with a CPU smoke test."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import pickle

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from features import FEATURE_NAMES, extract_features
from freeze_data import PARTS, normalized, read_rows
from inspect_data import ROOT


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(directory, review):
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    check(metadata["feature_names"] == list(FEATURE_NAMES), "Feature order differs")
    keys = set()
    if review:
        keys.update(normalized(row["text"]) for row in read_rows(review))
    features, labels, raw = {}, {}, {}
    for part in PARTS:
        path = directory / f"{part}.jsonl"
        check(sha256(path.read_bytes()).hexdigest() == metadata["sha256"][path.name], f"{part} SHA-256 differs")
        rows = read_rows(path)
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
    check(sha256(scaler_file.read_bytes()).hexdigest() == metadata["sha256"][scaler_file.name], "Scaler hash differs")
    with scaler_file.open("rb") as file:
        scaler = pickle.load(file)
    reference = StandardScaler().fit(raw["train"])
    check(isinstance(scaler, StandardScaler) and scaler.n_samples_seen_ == len(raw["train"]),
          "Scaler was not fitted to the expected training count")
    np.testing.assert_allclose(scaler.mean_, reference.mean_, rtol=1e-12, atol=1e-14)
    np.testing.assert_allclose(scaler.scale_, reference.scale_, rtol=1e-12, atol=1e-14)
    for part in PARTS:
        np.testing.assert_allclose(features[part], scaler.transform(raw[part]), rtol=1e-12, atol=1e-12)

    # Check the handoff can drive a classifier. Predictions here are only a loader check.
    probe = LogisticRegression(max_iter=500).fit(features["train"], labels["train"])
    prediction = probe.predict(features["val"][:16])
    check(prediction.shape == (16,), "Classifier did not accept the exported features")
    return {part: len(labels[part]) for part in PARTS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use only a trusted local scaler file.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--review", type=Path, default=ROOT / "data/cleaned/rednote_review.jsonl")
    args = parser.parse_args()
    print("PASS", verify(args.directory, args.review))
