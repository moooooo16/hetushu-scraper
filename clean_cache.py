"""一次性脚本: 把已缓存章节里夹带的广告擦掉.

为什么需要它?
    早期 fetcher 没有删 acronym/kbd 这类广告标签,广告文本被 get_all_text
    捞进 paragraphs 写入缓存.改完 fetcher 后,新抓的章节是干净的,
    但 cache/ 里几百章已经污染,不可能全删重抓.
    本脚本只动 paragraphs 文本,不重抓网络.

用法:
    uv run python clean_cache.py 293
    uv run python clean_cache.py 293 --dry-run
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from hetushu import Chapter, ChapterCache, clean_paragraph

CACHE_ROOT = Path("cache")


def clean_chapter(chapter: Chapter) -> tuple[Chapter, int]:
    """返回 (清洗后的 chapter, 被剔除的字符数)."""
    cleaned_paragraphs = tuple(p for raw in chapter.paragraphs if (p := clean_paragraph(raw)))
    before = sum(len(p) for p in chapter.paragraphs)
    after = sum(len(p) for p in cleaned_paragraphs)
    return Chapter(
        chapter_id=chapter.chapter_id,
        title=chapter.title,
        paragraphs=cleaned_paragraphs,
    ), before - after


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("book_id", type=int)
    parser.add_argument("--dry-run", action="store_true", help="只统计,不写回")
    args = parser.parse_args()

    cache = ChapterCache(CACHE_ROOT, args.book_id)
    files = sorted(cache.dir.glob("*.json"))
    if not files:
        print(f"cache/{args.book_id}/ 是空的,没东西可清洗")
        return

    total_removed = 0
    touched = 0
    for path in files:
        chapter_id = int(path.stem)
        chapter = cache.get(chapter_id)
        if chapter is None:
            continue
        cleaned, removed = clean_chapter(chapter)
        if removed <= 0:
            continue
        touched += 1
        total_removed += removed
        print(f"  - {chapter_id} {chapter.title}: -{removed} 字")
        if not args.dry_run:
            # 直接复用 ChapterCache 的写入(原子 rename)
            cache.put(cleaned)

    verb = "可清" if args.dry_run else "已清"
    print(f"\n{verb}章节 {touched}/{len(files)} 共 {total_removed} 字广告")


if __name__ == "__main__":
    main()
