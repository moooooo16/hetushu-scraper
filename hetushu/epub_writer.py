"""把 Book 写成 EPUB."""

from html import escape
from pathlib import Path

import httpx
from ebooklib import epub

from .models import Book


def _fetch_cover(url: str) -> bytes | None:
    try:
        resp = httpx.get(url, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        return resp.content
    except Exception:
        return None


def write_epub(book: Book, output: Path) -> Path:
    eb = epub.EpubBook()
    eb.set_identifier(f"hetushu-{book.book_id}")
    eb.set_title(book.title)
    eb.set_language("zh")
    eb.add_author(book.author)

    spine: list = ["nav"]
    toc: list = []

    cover_bytes = _fetch_cover(book.cover_url)
    if cover_bytes:
        eb.set_cover("cover.jpg", cover_bytes)
        spine.insert(0, "cover")

    for chapter in book.chapters:
        item = epub.EpubHtml(
            title=chapter.title,
            file_name=f"chap_{chapter.chapter_id}.xhtml",
            lang="zh",
        )
        # 必须 escape — 段落里可能有 < > & 等字符
        body = "\n".join(f"<p>{escape(p)}</p>" for p in chapter.paragraphs)
        item.content = f"<h2>{escape(chapter.title)}</h2>\n{body}"
        eb.add_item(item)
        spine.append(item)
        toc.append(item)

    eb.toc = tuple(toc)
    eb.spine = spine
    eb.add_item(epub.EpubNcx())
    eb.add_item(epub.EpubNav())

    output.parent.mkdir(parents=True, exist_ok=True)
    epub.write_epub(str(output), eb)
    return output
