"""数据模型 — 只描述形状,不做任何 IO."""

from dataclasses import dataclass

HOST = "https://hetushu.com"


@dataclass(frozen=True, slots=True)
class ChapterRef:
    """目录里一条链接 — 抓正文前唯一拥有的信息."""

    book_id: int
    chapter_id: int
    title: str

    @property
    def url(self) -> str:
        return f"{HOST}/book/{self.book_id}/{self.chapter_id}.html"


@dataclass(frozen=True, slots=True)
class Chapter:
    """抓回来 + 解析完成的章节正文."""

    chapter_id: int
    title: str
    paragraphs: tuple[str, ...]  # 不可变 — frozen dataclass 不该藏 list

    @property
    def word_count(self) -> int:
        return sum(len(p) for p in self.paragraphs)


@dataclass(frozen=True, slots=True)
class Book:
    book_id: int
    title: str
    author: str
    chapters: tuple[Chapter, ...]

    @property
    def cover_url(self) -> str:
        return f"{HOST}/book/cover.pic/cover_{self.book_id}.jpg"

    @property
    def word_count(self) -> int:
        return sum(c.word_count for c in self.chapters)
