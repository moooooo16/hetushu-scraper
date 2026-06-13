"""纯 scrapling 解析层 — 输入是 Selector(HTML),输出是 dataclass.

不依赖网络/浏览器,所以可以拿一段保存好的 HTML 单测:
    Selector(content=Path("snapshot.html").read_text()).pipe(parse_chapter)
"""

from scrapling import Selector

from .models import Chapter, ChapterRef
from .sanitize import clean_paragraph


def parse_toc(page: Selector, book_id: int) -> tuple[str, str, tuple[ChapterRef, ...]]:
    """返回 (书名, 作者, 章节引用元组)."""
    title = (page.css(".book_info h2::text").get() or "").strip()
    author = (page.css(".book_info a[href*=author]::text").get() or "").strip()

    refs = tuple(
        ChapterRef(
            book_id=book_id,
            chapter_id=_extract_chapter_id(a.attrib.get("href", "")),
            title=(a.text or "").strip(),
        )
        for a in page.css("#dir dd a")
        if a.attrib.get("href", "").endswith(".html")
    )
    return title, author, refs


def parse_chapter(page: Selector, chapter_id: int) -> Chapter:
    """从一份已清洗反爬的章节 HTML 中提取标题和段落."""
    title = (page.css(".title::text").get() or "").strip()

    # get_all_text(strip=True) 递归子元素,比 ::text 稳:
    # 段落里出现 <span>/<a> 时不会漏字.
    # clean_paragraph 兜底:即使 fetcher 漏删了广告 inline 标签也能在这里拦住.
    paragraphs = tuple(
        cleaned
        for node in page.css("#content > div:not(.mask)")
        if (cleaned := clean_paragraph(node.get_all_text(strip=True)))
    )
    return Chapter(chapter_id=chapter_id, title=title, paragraphs=paragraphs)


def _extract_chapter_id(href: str) -> int:
    # href 形如 /book/293/197743.html
    return int(href.rsplit("/", 1)[-1].removesuffix(".html"))
