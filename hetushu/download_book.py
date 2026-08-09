"""并发抓全本 + 增量缓存 + 导 EPUB.

用法:
    uv run python download_book.py 293
    uv run python download_book.py 293 --concurrency 6 --headless

为什么用 asyncio 而不是 ThreadPoolExecutor?
    playwright 同步 API 单进程内只能有一个事件循环线程(基于 greenlet),
    跨线程开多个 page 会爆.async API 天然适合 IO 密集的并发抓取,
    asyncio.Semaphore 一行就限好并发数.
"""

import argparse
import asyncio
from pathlib import Path

from playwright.async_api import BrowserContext

from hetushu import (
    Book,
    ChapterCache,
    ChapterRef,
    browser_pool,
    fetch_chapter,
    fetch_toc,
    write_epub,
)

CACHE_ROOT = Path("cache")
OUTPUT_ROOT = Path("output")


async def _run_one(
    ctx: BrowserContext,
    ref: ChapterRef,
    cache: ChapterCache,
    sem: asyncio.Semaphore,
    progress: list[int],
    total: int,
) -> None:
    async with sem:
        try:
            chapter = await fetch_chapter(ctx, ref)
            cache.put(chapter)
            progress[0] += 1
            print(f"  [{progress[0]:>3}/{total}] ✓ {ref.title}")
        except Exception as exc:
            print(f"  ✗ {ref.title} ({ref.chapter_id}): {exc}")


async def download_book(book_id: int, concurrency: int, headless: bool) -> Book:
    title, author, refs = fetch_toc(book_id)
    cache = ChapterCache(CACHE_ROOT, book_id)
    pending = [r for r in refs if r.chapter_id not in cache]
    print(
        f"《{title}》 by {author}\n"
        f"  目录 {len(refs)} 章 / 已缓存 {len(refs) - len(pending)} / 待抓 {len(pending)}\n"
    )

    if pending:
        sem = asyncio.Semaphore(concurrency)
        progress = [0]
        async with browser_pool(headless=headless) as ctx:
            await asyncio.gather(*(_run_one(ctx, r, cache, sem, progress, len(pending)) for r in pending))

    # 按目录顺序还原章节序列(并发抓的顺序是乱的)
    chapters = tuple(c for r in refs if (c := cache.get(r.chapter_id)) is not None)
    return Book(book_id=book_id, title=title, author=author, chapters=chapters)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download book pages from the website",
        epilog="Example: uv run download_book.py 8880 --concurrency 6 --no-headless",
    )
    parser.add_argument("book_id", type=int, help="Book ID to download")
    parser.add_argument(
        "--concurrency", type=int, default=4, help="Number of concurrent downloads (default: %(default)s)"
    )
    parser.add_argument(
        "--no-headless", action="store_true", help="Run browser in non-headless mode (show window)"
    )
    args = parser.parse_args()

    book = asyncio.run(download_book(args.book_id, args.concurrency, headless=not args.no_headless))

    out = write_epub(book, OUTPUT_ROOT / f"{book.title}.epub")
    print(f"\n完成: {out} ({out.stat().st_size / 1024:.1f} KB, {book.word_count} 字)")


if __name__ == "__main__":
    main()
