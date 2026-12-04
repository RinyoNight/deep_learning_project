"""Inspect CommentR sample fields without printing any records."""
import argparse
from collections import Counter
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_records(path):
    with path.open(encoding="utf-8-sig") as file:
        rows = json.load(file)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{path.name} 应为 JSON 对象数组")
    return rows


def inspect(data_dir):
    comments = read_records(data_dir / "Sampled_Comments.json")
    posts = read_records(data_dir / "Sampled_Posts.json")
    users = read_records(data_dir / "Sampled_Users.json")
    authors = [row.get("comment_user") or {} for row in comments]
    author_ids = {author.get("_id") for author in authors} - {None, ""}
    post_ids = {row.get("mblogid") for row in posts} - {None, ""}
    texts = [
        row["content"].strip() for row in comments
        if isinstance(row.get("content"), str) and row["content"].strip()
    ]
    ids = [row["_id"] for row in comments if row.get("_id")]
    return {
        "rows": {"comments": len(comments), "posts": len(posts), "users": len(users)},
        "comment_fields": dict(Counter(key for row in comments for key in row)),
        "comment_author_fields": dict(Counter(key for author in authors for key in author)),
        "comments_without_text": len(comments) - len(texts),
        "comments_without_id": len(comments) - len(ids),
        "duplicate_comment_ids": len(ids) - len(set(ids)),
        "duplicate_trimmed_texts": len(texts) - len(set(texts)),
        "distinct_comment_authors": len(author_ids),
        "comments_matching_sampled_posts": sum(
            row.get("root_post_mblogid") in post_ids for row in comments
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/raw/CommentR")
    args = parser.parse_args()
    print(json.dumps(inspect(args.data_dir), ensure_ascii=False, indent=2))
