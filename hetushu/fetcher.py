"""抓取层 — 把"协议/反爬"细节关在这一层,parser 不需要知道.

目录页:几乎无反爬 → scrapling.Fetcher (纯 HTTP,最快)
章节页:强反爬     → playwright 浏览器渲染 + JS 删除 display:none 假段落
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from playwright.async_api import BrowserContext, Page, async_playwright
from scrapling import Fetcher, Selector

from .models import Chapter, ChapterRef
from .parser import parse_chapter, parse_toc

# hetushu 在浏览器里通过 styleSheets.insertRule 动态注入 display:none,
# 把克隆出来的"假段落"隐藏掉.离开浏览器后任何静态 HTML 解析器都看不到那条
# CSS,所以必须趁 page 还在,把隐藏元素从 DOM 删掉再交给 scrapling.
#
# 另外段落里还会夹带广告,通过冷门/废弃的 inline 标签塞域名,例如:
#   <acronym>www.hetushu.com.com</acronym>
#   <samp>...</samp>  <u>和_图_书</u>
# 这些标签在小说正文里不会出现,直接清掉最简单.
_AD_SELECTOR = ", ".join(
    f"#content {tag}"
    for tag in ("acronym", "kbd", "samp", "bdo", "big", "tt", "strike", "marquee", "blink", "u", "var")
)
_STRIP_DECOYS_JS = f"""
() => {{
    document.querySelectorAll('#content > div').forEach(d => {{
        if (d.offsetParent === null) d.remove();
    }});
    document.querySelectorAll('{_AD_SELECTOR}').forEach(el => el.remove());
}}
"""
SUCCESS_STATUS = 200


def fetch_toc(book_id: int) -> tuple[str, str, tuple[ChapterRef, ...]]:
    """同步抓目录 — 不开浏览器,几十毫秒搞定."""
    page = Fetcher.get(f"https://hetushu.com/book/{book_id}/index.html")
    if page.status != SUCCESS_STATUS:
        raise RuntimeError(f"目录页 HTTP {page.status}")
    return parse_toc(page, book_id=book_id)


@asynccontextmanager
async def browser_pool(headless: bool = True) -> AsyncIterator[BrowserContext]:
    """打开一个 chromium context,所有章节复用 — 比每章新启动浏览器快几个数量级."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        ctx = await browser.new_context()
        try:
            yield ctx
        finally:
            await ctx.close()
            await browser.close()


async def fetch_chapter(ctx: BrowserContext, ref: ChapterRef) -> Chapter:
    """单章抓取 — 由调用方控制并发(asyncio.gather + Semaphore)."""
    page = await ctx.new_page()
    try:
        await page.goto(ref.url, wait_until="domcontentloaded", timeout=60_000)
        await _prepare(page)
        html = await page.content()
    finally:
        await page.close()
    return parse_chapter(Selector(content=html), ref.chapter_id)


async def _prepare(page: Page) -> None:
    await page.wait_for_selector("#content > div:not(.mask)", timeout=30_000)
    # 等真段落数稳定 — ajax 一次性返回整章,看 DOM 子元素数不再变即可.
    await page.wait_for_function(
        """() => {
            const n = document.querySelectorAll('#content > div').length;
            const stable = n === window.__lastCount;
            window.__lastCount = n;
            return n > 1 && stable;
        }""",
        timeout=15_000,
        polling=400,
    )
    await page.evaluate(_STRIP_DECOYS_JS)
