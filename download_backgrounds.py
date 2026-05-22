"""
下载公有版权的中国古代山水画作为修炼番茄钟背景图。
依赖: 仅 Python 标准库 (urllib, PIL 可选用于裁剪)
在你的 Windows 电脑上运行: python download_backgrounds.py
"""
import os
import urllib.request
import urllib.parse
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
BG_DIR = os.path.join(BASE, "backgrounds")
os.makedirs(BG_DIR, exist_ok=True)

# Wikimedia Commons 公有版权(PD-Art / PD-old-100)中国古代山水画
# 用 Special:FilePath 自动重定向到 upload.wikimedia.org 的实际文件,稳定可靠
PAINTINGS = [
    # (本地保存文件名, 朝代作者, Commons 文件名)
    ("01_fankuan_travelers.jpg",
     "北宋·范宽《溪山行旅图》",
     "Fan Kuan - Travelers Among Mountains and Streams - Google Art Project.jpg"),

    ("02_guoxi_earlyspring.jpg",
     "北宋·郭熙《早春图》",
     "Guo Xi - Early Spring (large).jpg"),

    ("03_wangximeng_thousandli.jpg",
     "北宋·王希孟《千里江山图》(片段)",
     "Along the River During Qingming Festival (detail of original).jpg"),

    ("04_xiagui_pureremote.jpg",
     "南宋·夏圭《溪山清远图》(片段)",
     "Xia Gui-Pure and Remote View of Streams and Mountains.jpg"),

    ("05_huanggongwang_fuchun.jpg",
     "元·黄公望《富春山居图》(片段)",
     "Dwelling in the Fuchun Mountains (first half).jpg"),

    ("06_mayuan_dancinging.jpg",
     "南宋·马远《踏歌图》",
     "Ma Yuan - Dancing and Singing- Peasants Returning from Work.jpg"),

    ("07_nizan_rongxi.jpg",
     "元·倪瓒《容膝斋图》",
     "Ni Zan-Rongxi Studio.jpg"),

    ("08_litang_winddrum.jpg",
     "南宋·李唐《万壑松风图》",
     "Li Tang - Wind in Pines Among a Myriad Valleys.jpg"),
]


def download(filename, title, commons_name):
    out = os.path.join(BG_DIR, filename)
    if os.path.exists(out):
        print(f"  [skip] {title}")
        return True

    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + \
        urllib.parse.quote(commons_name) + "?width=1400"
    print(f"  下载 {title} ...", end=" ", flush=True)
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Pomodoro-Cultivation-App; +https://example.com) Python-urllib"
        })
        with urllib.request.urlopen(req, timeout=30) as resp, open(out, "wb") as f:
            f.write(resp.read())
        size = os.path.getsize(out) // 1024
        print(f"✓ ({size} KB)")
        return True
    except Exception as e:
        print(f"✗ ({e})")
        if os.path.exists(out):
            os.remove(out)
        return False


def post_process():
    """可选: 用 PIL 把图统一裁剪/缩放到 700x900 适配窗口"""
    try:
        from PIL import Image
    except ImportError:
        print("\n提示: 已下载原图。安装 Pillow 后重跑可自动裁剪为 700x900:")
        print("    pip install Pillow")
        return
    target = (700, 900)
    print("\n正在统一裁剪到 700x900...")
    for fn in os.listdir(BG_DIR):
        if not fn.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        p = os.path.join(BG_DIR, fn)
        try:
            img = Image.open(p).convert("RGB")
            # 居中裁剪到目标比例,再缩放
            tw, th = target
            sw, sh = img.size
            target_ratio = tw / th
            cur_ratio = sw / sh
            if cur_ratio > target_ratio:
                # 太宽,裁两侧
                new_w = int(sh * target_ratio)
                left = (sw - new_w) // 2
                img = img.crop((left, 0, left + new_w, sh))
            else:
                # 太高,裁两端(画往上多看天空)
                new_h = int(sw / target_ratio)
                top = (sh - new_h) // 4  # 顶 1/4 处取景,避免落款
                img = img.crop((0, top, sw, top + new_h))
            img = img.resize(target, Image.LANCZOS)
            img.save(p, quality=85)
            print(f"  ✓ {fn}")
        except Exception as e:
            print(f"  ✗ {fn}: {e}")


def main():
    print("=" * 60)
    print("下载公有版权古代山水画作为番茄钟背景")
    print("=" * 60)
    success = 0
    for fn, title, cn in PAINTINGS:
        if download(fn, title, cn):
            success += 1
    print(f"\n完成: {success}/{len(PAINTINGS)} 张")
    if success > 0:
        post_process()
    print(f"\n文件目录: {BG_DIR}")
    print("启动番茄钟即可看到自动轮换效果。")


if __name__ == "__main__":
    main()
