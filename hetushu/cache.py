"""每章一个 JSON 文件的持久化缓存.

设计原则:
  - 一章一个文件 — 抓挂掉的章节不影响别人,断点续抓极简单
  - 用 chapter_id 命名,与目录里的 ChapterRef 直接对得上
  - 写入原子化(temp + rename),抓到一半 Ctrl+C 不会留半个文件
"""

import json
from dataclasses import asdict
from pathlib import Path

from .models import Chapter


class ChapterCache:
    def __init__(self, root: Path, book_id: int) -> None:
        self.dir = root / str(book_id)
        self.dir.mkdir(parents=True, exist_ok=True)

    def __contains__(self, chapter_id: int) -> bool:
        return self._path(chapter_id).exists()

    def get(self, chapter_id: int) -> Chapter | None:
        path = self._path(chapter_id)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        # tuple 在 JSON 里是 list,反序列化要还原
        return Chapter(
            chapter_id=data["chapter_id"],
            title=data["title"],
            paragraphs=tuple(data["paragraphs"]),
        )

    def put(self, chapter: Chapter) -> None:
        target = self._path(chapter.chapter_id)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(asdict(chapter), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(target)  # 原子 rename,避免半成品

    def _path(self, chapter_id: int) -> Path:
        return self.dir / f"{chapter_id}.json"
