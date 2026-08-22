"""段落级广告清洗 — 兜底层.

正常情况下 fetcher 层已经在浏览器里把广告 inline 标签(<acronym>/<kbd>/...)
删掉了,parser 拿到的 HTML 不会带广告.但是:
  - 旧缓存 JSON 里段落已经把广告文本固化进去了
  - 站方哪天换了新标签,DOM 兜不住时这里能再拦一道

广告特征:
  - 占独立一行(被 `\\n` 包围,因为原本是 inline 元素被 get_all_text 切开)
  - 含 hetushu 域名(可能混全角字符)或 "和*图*书" 之类的变体
"""

import re

# 全角字符 -> ASCII,只覆盖 hetushu 域名里出现过的几个字母
_FULLWIDTH_MAP = str.maketrans(
    {
        "ｈ": "h",  # noqa: RUF001
        "ｅ": "e",  # noqa: RUF001
        "ｔ": "t",  # noqa: RUF001
        "ｕ": "u",  # noqa: RUF001
        "ｓ": "s",  # noqa: RUF001
        "ｃ": "c",  # noqa: RUF001
        "ｏ": "o",  # noqa: RUF001
        "ｍ": "m",  # noqa: RUF001
    }
)

# 行里只要含这些关键字之一,就当作广告行
# 用 re.IGNORECASE 处理 Hetushu / HETUSHU
# 和*图*书 / 和-图-书 / 和_图_书 — 中间用任意非汉字字符分隔
_AD_PATTERN = re.compile(r"hetushu|和[^一-鿿]图[^一-鿿]书", re.IGNORECASE)
_REMOVE_PATTERN = re.compile("和图书")


def clean_paragraph(text: str) -> str:
    """按行过滤广告,返回去广告后的段落.若清洗后为空返回 ''."""
    normalized = text.translate(_FULLWIDTH_MAP)
    if "\n" not in normalized and not _AD_PATTERN.search(normalized):
        return text  # 快路径:没有可疑内容,原样返回

    # 慢路径:按行切,逐行判定
    kept = [line for line in normalized.split("\n") if not _AD_PATTERN.search(line)]
    cleaned = [re.sub(_REMOVE_PATTERN, "", line) for line in kept]

    return "".join(cleaned).strip()
