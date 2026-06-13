# hetushu-scraper

并发抓取 [和图书](https://hetushu.com) 全本小说,带增量缓存,导出 EPUB.

## 特性

- **异步并发**:`asyncio.gather` + `Semaphore` 控制并发数,所有章节复用同一个 BrowserContext
- **EPUB 输出**:`ebooklib` 直接生成可塞进 Kindle/微信读书的 epub

## 安装

依赖 Python 3.14,用 [uv](https://docs.astral.sh/uv/) 管理:

```bash
uv sync
uv run playwright install chromium
```

## 用法

```bash
# 抓一本书(book_id 从 hetushu.com/book/<id> 的 URL 拿)
uv run get-book 293

# 调并发 + 后台跑
uv run get-book 293 --concurrency 6 --headless

# 清缓存里早期版本夹带的广告(不重抓,只擦文本)
uv run clean-cache 293 --dry-run
uv run clean-cache 293
```

输出:`output/<书名>.epub`,缓存:`cache/<book_id>/<chapter_id>.json`.

## 目录结构

```
hetushu/            # 核心库
  models.py         # Book / Chapter / ChapterRef — 只描述形状,不做 IO
  fetcher.py        # 抓取层 — 关住反爬细节,parser 不感知
  parser.py         # HTML → Chapter
  sanitize.py       # 文本清洗(去广告/空段)
  cache.py          # 一章一文件的 JSON 缓存
  epub_writer.py    # Book → .epub
download_book.py    # CLI 入口:目录 + 并发抓 + 导出
clean_cache.py      # 一次性脚本:擦掉历史缓存里的广告
```

分层原则:`fetcher` 处理协议/反爬,`parser` 处理结构,`models` 只描述数据,
互不越界.IO(HTTP/文件/EPUB)从业务逻辑里隔离出去.

## 协议

MIT.仅供个人学习与备份已购阅读资源,请勿用于商业分发.
