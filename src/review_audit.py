"""Verify P4's two-sheet workbook against review IDs and original RedNote rows."""
import argparse
import csv
import json
from pathlib import Path

from openpyxl import load_workbook
from preprocess import clean_text


def verify(workbook, sample, raw_dir):
    with sample.open(encoding="utf-8-sig") as file:
        expected = [json.loads(line) for line in file if line.strip()]
    book = load_workbook(workbook, read_only=True, data_only=True)
    try:
        review = [json.loads(r[0]) for r in book["Sheet1"].values]
        flags = list(book["Sheet2"].values)[1:]
    finally:
        book.close()
    sample_by_id = {r["sample_id"]: r for r in expected}
    if len(review) != len(expected) or len(sample_by_id) != len(expected) or {r["sample_id"] for r in review} != set(sample_by_id):
        raise ValueError("Workbook IDs do not match review sample")
    comments = {}
    for number, observation, reason in flags:
        number = int(number)
        if number in comments or not 1 <= number <= len(review):
            raise ValueError(f"Invalid Sheet1 row reference {number}")
        comments[number] = (observation, reason)
    evidence = {}
    for label, kind, field in [(0, "human", "desc"), (1, "aigc", "note_content")]:
        name = f"training_set_{kind}.jsonl"
        wanted = {r["source_line"] for r in review if r["source_file"] == name}
        with (raw_dir / name).open(encoding="utf-8-sig") as f:
            for line_no, line in enumerate(f, 1):
                if line_no in wanted:
                    raw = json.loads(line)
                    evidence[(name, line_no)] = (label, clean_text(raw.get(field) or raw.get("note_content")), raw["domain"].strip())
    records = []
    for i, row in enumerate(review, 1):
        ref = sample_by_id[row["sample_id"]]
        same = all(row[k] == ref[k] for k in ("text", "label", "domain", "source_file", "source_line"))
        original = evidence.get((row["source_file"], row["source_line"]))
        matches = original == (row["label"], row["text"], row["domain"])
        observation, reason = comments.get(i, ("", ""))
        records.append({"sheet1_row": i, "sample_id": row["sample_id"], "label": row["label"],
                        "matches_p1": int(same), "matches_source": int(matches),
                        "review_status": row.get("review_status", ""), "review_note": row.get("review_note", ""),
                        "style_observation": observation, "reason": reason})
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("workbook", "sample", "raw_dir", "output"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    records = verify(a.workbook, a.sample, a.raw_dir)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    mismatches = [r["sheet1_row"] for r in records if not (r["matches_p1"] and r["matches_source"])]
    if mismatches:
        raise SystemExit(f"复核记录有差异，请查看 CSV 中的工作簿行号 {mismatches}")
    print(f"核对通过，共 {len(records)} 条。")
