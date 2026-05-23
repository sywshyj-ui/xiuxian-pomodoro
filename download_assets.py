"""
下载法宝图片 + 道音音频 (Bing 抓取)
- 法宝 -> assets/treasures/<key>.png  (600x600)
- 音频 -> assets/sfx/<key>.mp3
依赖: pip install Pillow
"""
import os, re, json, sys, time, io
import urllib.parse, urllib.request
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
try:
    from PIL import Image
except ImportError:
    print("缺少 Pillow,先 pip install Pillow")
    sys.exit(1)

BASE = Path(__file__).resolve().parent
TR_DIR  = BASE / "assets" / "treasures"
SFX_DIR = BASE / "assets" / "sfx"
TR_DIR.mkdir(parents=True, exist_ok=True)
SFX_DIR.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

TREASURES = [
    ("qingzhu_fengjian", "青竹蜂剑", "玄幻 飞剑 青竹色 蜂群 道具 单品 高清 特写"),
    ("xiaolv_ping",      "小绿瓶",   "玄幻 翠绿玉瓶 法器 道具 特写 单品"),
    ("xuantian_jian",    "玄天斩灵剑", "玄幻 黑色长剑 邪剑 道具 黑刃 单品 特写"),
    ("ziluo_yan",        "紫罗极焰", "紫色火焰 特写 抽象 紫色火苗 高清 桌面壁纸"),
    ("leiyun_fan",       "雷云幡",   "玄幻 蓝色法幡 幡旗 雷电纹 法宝道具 单品 特写"),
    ("xuanyin_qi",       "玄阴罡气", "黑色雾气 漩涡 黑烟 特写 抽象 桌面壁纸"),
]

# 道音: (key, 显示名, 搜索词)
SFX = [
    ("rain",     "山雨",   "rain ambient loop site:pixabay.com"),
    ("thunder",  "惊雷",   "thunder sound effect mp3"),
    ("wind",     "松风",   "wind ambient mp3 forest"),
    ("birds",    "幽鸟",   "forest birds ambient mp3"),
    ("insects",  "夜虫",   "crickets night ambient mp3"),
    ("guzheng",  "古筝",   "guzheng instrumental short mp3"),
]


def bing_search(query, count=15, scope="images"):
    """scope: images | videos"""
    q = urllib.parse.quote(query)
    if scope == "images":
        url = (f"https://cn.bing.com/images/async?q={q}&first=0&count={count}"
               f"&relp={count}&scenario=ImageBasicHover&datsrc=N_I"
               f"&layout=RowBased&mmasync=1")
    else:
        url = f"https://cn.bing.com/search?q={q}&count={count}"
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": "https://cn.bing.com/",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="ignore")


def get_image_urls(query, count=15):
    html = bing_search(query, count, "images")
    urls = []
    for m in re.finditer(r'm="({[^"]+?})"', html):
        raw = m.group(1).replace("&quot;", '"').replace("&amp;", "&")
        try:
            obj = json.loads(raw)
            u = obj.get("murl")
            if u and u.startswith("http"):
                urls.append(u)
        except Exception:
            pass
    return urls


def get_audio_urls(query):
    html = bing_search(query, scope="search")
    urls = []
    for m in re.finditer(r'(https?://[^\s"\'<>]+\.mp3)', html):
        u = m.group(1)
        if u not in urls:
            urls.append(u)
    for m in re.finditer(r'(https?://[^\s"\'<>]+\.ogg)', html):
        u = m.group(1)
        if u not in urls:
            urls.append(u)
    return urls


def fetch(url, timeout=20, min_size=2000):
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Referer": "https://cn.bing.com/",
            "Accept": "*/*",
        })
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            if len(data) < min_size:
                return None
            return data
    except Exception:
        return None


def crop_square(img, size=600):
    w, h = img.size
    s = min(w, h)
    x = (w - s) // 2
    y = max(0, int((h - s) * 0.15))
    img = img.crop((x, y, x + s, y + s))
    return img.resize((size, size), Image.LANCZOS)


def fetch_treasure(key, name, query):
    out = TR_DIR / f"{key}.png"
    if out.exists() and out.stat().st_size > 30000:
        print(f"[{name}] exists, skip")
        return True
    print(f"\n[{name}] search: {query}")
    urls = get_image_urls(query)
    if not urls:
        print("  [X] no results")
        return False
    for i, u in enumerate(urls, 1):
        print(f"  [{i}/{len(urls)}] {u[:75]}...", end=" ", flush=True)
        data = fetch(u, min_size=4000)
        if not data:
            print("[X]"); continue
        try:
            img = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:
            print("[X] decode"); continue
        if img.size[0] < 200 or img.size[1] < 200:
            print(f"[X] small {img.size}"); continue
        img = crop_square(img, 600)
        img.save(out, "PNG", optimize=True)
        # 中文备份
        img.save(TR_DIR / f"{name}.png", "PNG", optimize=True)
        print(f"[OK] -> {out.name}")
        return True
    print("  [X] all failed")
    return False


def fetch_audio(key, name, query):
    out_mp3 = SFX_DIR / f"{key}.mp3"
    out_ogg = SFX_DIR / f"{key}.ogg"
    for existing in (out_mp3, out_ogg):
        if existing.exists() and existing.stat().st_size > 20000:
            print(f"[{name}] audio exists, skip")
            return True
    print(f"\n[{name}] audio search: {query}")
    urls = get_audio_urls(query)
    if not urls:
        print("  [X] no audio urls found in search results")
        return False
    print(f"  found {len(urls)} candidate audio urls")
    for i, u in enumerate(urls[:10], 1):
        print(f"  [{i}] {u[:75]}...", end=" ", flush=True)
        data = fetch(u, min_size=20000, timeout=25)
        if not data:
            print("[X]"); continue
        ext = ".ogg" if u.lower().endswith(".ogg") else ".mp3"
        outf = SFX_DIR / f"{key}{ext}"
        with open(outf, "wb") as f:
            f.write(data)
        print(f"[OK] -> {outf.name} ({len(data)//1024}KB)")
        return True
    print("  [X] all failed")
    return False


def main():
    print("=" * 60)
    print("Treasures + SFX downloader")
    print("=" * 60)
    print("\n--- Treasures (anime images) ---")
    ok_tr = 0
    for k, n, q in TREASURES:
        if fetch_treasure(k, n, q):
            ok_tr += 1
        time.sleep(0.4)

    print("\n--- SFX (ambient audio) ---")
    ok_sx = 0
    for k, n, q in SFX:
        if fetch_audio(k, n, q):
            ok_sx += 1
        time.sleep(0.4)

    print("\n" + "=" * 60)
    print(f"Treasures: {ok_tr}/{len(TREASURES)}  ->  {TR_DIR}")
    print(f"SFX:       {ok_sx}/{len(SFX)}  ->  {SFX_DIR}")


if __name__ == "__main__":
    main()
