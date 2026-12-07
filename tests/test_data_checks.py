import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from freeze_data import PARTS, content_sha, freeze
from preprocess import write_jsonl
from review_audit import verify as verify_workbook
from verify_frozen_data import verify


class FrozenDataTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.bundle = Path(temp.name) / "data"
        self.reference = Path(temp.name) / "reference.json"
        splits = {part: [f"{part}-{i}" for i in range(2)] for part in PARTS}
        rows = {key: {"text": f"笔记 {key}", "label": i, "domain": "旅行"}
                for keys in splits.values() for i, key in enumerate(keys)}
        freeze(rows, {"version": "fixture", "pool_content_sha256": content_sha(rows),
                      "splits": splits}, self.bundle)
        self.metadata = self.bundle / "metadata.json"
        self.reference.write_bytes(self.metadata.read_bytes())

    def refresh_file_hash(self, filename):
        entry = json.loads(self.metadata.read_text(encoding="utf-8"))
        entry["sha256"][filename] = sha256((self.bundle / filename).read_bytes()).hexdigest()
        self.metadata.write_text(json.dumps(entry), encoding="utf-8")

    def test_valid_bundle(self):
        self.assertEqual(verify(self.bundle, None, self.reference), dict.fromkeys(PARTS, 2))

    def test_same_label_rows_swapped_between_splits(self):
        val = self.bundle / "val.jsonl"
        test = self.bundle / "test.jsonl"
        val_rows = val.read_bytes().splitlines(keepends=True)
        test_rows = test.read_bytes().splitlines(keepends=True)
        val_rows[0], test_rows[0] = test_rows[0], val_rows[0]
        for path, rows in ((val, val_rows), (test, test_rows)):
            path.write_bytes(b"".join(rows))
            self.refresh_file_hash(path.name)
        with self.assertRaisesRegex(ValueError, "differ from published split"):
            verify(self.bundle, None, self.reference)

    def test_invalid_scaler_with_matching_local_hash(self):
        (self.bundle / "scaler.pkl").write_bytes(b"invalid scaler")
        self.refresh_file_hash("scaler.pkl")
        with self.assertRaisesRegex(ValueError, "Scaler differs"):
            verify(self.bundle, None, self.reference)


class ReviewTests(unittest.TestCase):
    def test_unicode_line_separator_and_fallback_text(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            text = "上半句\u2028下半句"
            row = {"sample_id": "human-1", "label": 0, "text": text, "domain": "旅行",
                   "source_file": "training_set_human.jsonl", "source_line": 1}
            write_jsonl(root / "sample.jsonl", [row])
            write_jsonl(root / row["source_file"], [{"desc": "", "note_content": text, "domain": "旅行"}])
            write_jsonl(root / "training_set_aigc.jsonl", [])
            book = Workbook()
            book.active.title = "Sheet1"
            book.active.append([json.dumps(row, ensure_ascii=False)])
            book.create_sheet("Sheet2").append(["行", "观察", "原因"])
            book.save(root / "review.xlsx")
            book.close()
            result = verify_workbook(root / "review.xlsx", root / "sample.jsonl", root)
            self.assertEqual((result[0]["matches_p1"], result[0]["matches_source"]), (1, 1))
