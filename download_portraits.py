"""
下载番茄钟人物头像 (动漫风)
通过 Bing 图片搜索抓取 6 位人物的图片,保存到 portraits/<拼音名>.png
原图保留同名中文备份。运行需要 Pillow:
    pip install Pillow

仅用于个人学习,请勿商用。
"""
import os
import re
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Windows 控制台可能是 GBK,强制 stdout 用 utf-8 并替换无法编码的字符
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    from PIL import Image
except ImportError:
    print("缺少 Pillow,请先 pip install Pillow")
    sys.exit(1)

BASE = Path(__file__).resolve().parent
OUT = BASE / "portraits"
OUT.mkdir(exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0.0.0 Safari/537.36")

# 角色: (拼音文件名, 中文名, 搜索关键词)
CHARACTERS = [
    ("hanli",       "韩立",     "凡人修仙传 韩立 头像 单人 立绘 高清"),
    ("nangong_wan", "南宫婉",   "凡人修仙传 动画 南宫婉 立绘"),
    ("ziling",      "紫灵",     "凡人修仙传 紫灵 立绘"),
    ("yinyue",      "银月",     "凡人修仙传 银月 单人 特写 半身像 立绘 独照"),
    ("xuangu",      "玄骨",     "凡人修仙传 玄骨 真人 立绘"),
    ("fengxi",      "风希",     "凡人修仙传 风希 单人 半身像 立绘 高清 独照"),
]

TARGET_W, TARGET_H = 600, 800   # 统一裁剪后尺寸


def bing_image_urls(query: str, count: int = 10) -> list[str]:
    """从 Bing 中国版图片搜索抓取候选图片 URL"""
    q = urllib.parse.quote(query)
    url = (f"https://cn.bing.com/images/async?q={q}"
           f"&first=0&count={count}&relp={count}"
           f"&scenario=ImageBasicHover&datsrc=N_I"
           f"&layout=RowBased&mmasync=1")
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": "https://cn.bing.com/",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=15) as r:
        html = r.read().decode("utf-8", errors="ignore")

    urls = []
    # 形如 m="{...&quot;murl&quot;:&quot;https://...&quot;}" 的属性
    for m in re.finditer(r'm="({[^"]+?})"', html):
        raw = m.group(1).replace("&quot;", '"').replace("&amp;", "&")
        try:
            obj = json.loads(raw)
            murl = obj.get("murl")
            if murl and murl.startswith("http"):
                urls.append(murl)
        except Exception:
            continue
    # 兜底: 直接正则
    if not urls:
        for m in re.finditer(r'"murl":"(https?://[^"]+?)"', html):
            urls.append(m.group(1).replace("\\/", "/"))
    return urls


def download(url: str, timeout: int = 15) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Referer": "https://cn.bing.com/",
        })
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            if len(data) < 4000:  # 太小可能是占位图
                return None
            return data
    except Exception as e:
        return None


def smart_crop(img: Image.Image, tw: int, th: int) -> Image.Image:
    """按目标比例裁剪并缩放. 偏上裁剪以保留人物头部."""
    w, h = img.size
    target_ratio = tw / th
    cur_ratio = w / h
    if cur_ratio > target_ratio:
        # 太宽, 裁两边
        new_w = int(h * target_ratio)
        x = (w - new_w) // 2
        img = img.crop((x, 0, x + new_w, h))
    else:
        # 太高, 裁底部 (保留头部)
        new_h = int(w / target_ratio)
        y = max(0, int((h - new_h) * 0.18))  # 偏上一点
        img = img.crop((0, y, w, y + new_h))
    return img.resize((tw, th), Image.LANCZOS)


def fetch_one(name_en: str, name_cn: str, query: str) -> bool:
    print(f"\n[{name_cn}] search: {query}")
    candidates = bing_image_urls(query, count=15)
    if not candidates:
        print(f"  [X] no search results")
        return False
    print(f"  found {len(candidates)} candidates, trying each...")

    for i, url in enumerate(candidates, 1):
        print(f"  [{i}/{len(candidates)}] {url[:80]}...", end=" ", flush=True)
        data = download(url)
        if not data:
            print("[X] download failed / too small")
            continue

        try:
            from io import BytesIO
            img = Image.open(BytesIO(data)).convert("RGB")
        except Exception:
            print("[X] decode failed")
            continue

        # 太小的图片跳过
        if img.size[0] < 200 or img.size[1] < 200:
            print(f"[X] too small {img.size}")
            continue

        img = smart_crop(img, TARGET_W, TARGET_H)
        out_en = OUT / f"{name_en}.png"
        out_cn = OUT / f"{name_cn}.png"
        img.save(out_en, "PNG", optimize=True)
        img.save(out_cn, "PNG", optimize=True)
        print(f"[OK] saved -> {out_en.name}")
        return True

    print(f"  [X] all candidates unavailable")
    return False


def main():
    print("=" * 60)
    print("Pomodoro Portrait Downloader (anime)")
    print("=" * 60)
    ok = 0
    for name_en, name_cn, query in CHARACTERS:
        # 已经存在就跳过
        out_en = OUT / f"{name_en}.png"
        if out_en.exists() and out_en.stat().st_size > 50000:
            print(f"\n[{name_cn}] already exists, skip")
            ok += 1
            continue
        if fetch_one(name_en, name_cn, query):
            ok += 1
        time.sleep(0.5)

    print("\n" + "=" * 60)
    print(f"Done: {ok}/{len(CHARACTERS)}")
    print(f"Dir: {OUT}")
    print("\nIf any failed, re-run, or manually:")
    print("  1. Search browser for '<name> anime'")
    print("  2. Save image, rename to portraits/<pinyin>.png")
    print(f"     pinyin: {', '.join(c[0] for c in CHARACTERS)}")


if __name__ == "__main__":
    main()
