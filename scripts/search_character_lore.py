"""
Full-Novel Character Appearance & Lore Extractor for 《大道争锋》
Searches `assets/full-books/大道争锋.txt` without loading everything into LLM context,
returning each character's first appearance + key age/appearance/robe/demeanor passages.

Usage:
  python scripts/search_character_lore.py 玄澈 罗湛 渺玉 陈稷梁 大潍
  python scripts/search_character_lore.py 张衍 --limit 10
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK_PATH = os.path.join(ROOT, "assets", "full-books", "大道争锋.txt")

APPEARANCE_RE = re.compile(
    r"身穿|身着|道袍|道衣|大袖|宽袖|发|须|眉|目|眼|脸|面容|面庞|年纪|年岁|"
    r"中年|青年|少年|老道|老者|老翁|童颜|鹤发|白发|青衣|玄袍|紫袍|金冠|玉冠|道冠|"
    r"身材|高大|魁梧|瘦削|清癯|儒雅|威严|冷峻|英挺|俊朗|美髯|长须|长身玉立|"
    r"容貌|模样|外观|看去|约莫|十五六|十七八|三十|四十|五十|六十|衣纹|背后|异象"
)


def load_paragraphs(book_path=BOOK_PATH):
    if not os.path.exists(book_path):
        raise FileNotFoundError(f"Full novel text not found: {book_path}")
    for enc in ("utf-8", "gb18030", "gbk", "utf-16"):
        try:
            with open(book_path, "r", encoding=enc) as f:
                raw = f.read()
            return [p.strip() for p in re.split(r"\r?\n+", raw) if p.strip()]
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Failed to decode {book_path}")


def search_character(paras, name, limit=8):
    first_idx = None
    hits = []
    for i, p in enumerate(paras):
        if name in p:
            if first_idx is None:
                first_idx = i
            if APPEARANCE_RE.search(p):
                # Rank passages with explicit visual/age keywords higher
                score = len(APPEARANCE_RE.findall(p))
                hits.append((score, i, p))
    hits.sort(key=lambda x: (-x[0], x[1]))
    return first_idx, hits[:limit]


def main():
    parser = argparse.ArgumentParser(description="Search 《大道争锋》 full text for character appearance lore.")
    parser.add_argument("names", nargs="+", help="One or more character names (e.g. 玄澈 罗湛 大潍)")
    parser.add_argument("--limit", type=int, default=6, help="Max appearance hits per character (default: 6)")
    parser.add_argument("--book", default=BOOK_PATH, help="Path to full novel .txt")
    args = parser.parse_args()

    paras = load_paragraphs(args.book)
    for name in args.names:
        first_idx, hits = search_character(paras, name, limit=args.limit)
        print(f"\n==================== {name} ====================")
        if first_idx is None:
            print("  (未在全文中检索到该名称)")
            continue
        print(f"【首次出场上下文 (段落 #{first_idx})】")
        for j in range(max(0, first_idx - 1), min(len(paras), first_idx + 4)):
            print(f"  [{j}] {paras[j]}")
        print(f"\n【外貌/年纪/服饰高相关段落 (Top {len(hits)})】")
        for score, idx, p in hits:
            print(f"  [#{idx} | 匹配词数:{score}] {p}")


if __name__ == "__main__":
    main()
