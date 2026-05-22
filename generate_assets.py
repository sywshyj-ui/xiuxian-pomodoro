"""
凡人修仙传 番茄钟 - 视觉素材生成器
PIL 绘制:6 张背景、6 件法宝、6 位人物画像
全部为风格化原创画(避免版权问题)。运行一次即可。
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
BG_DIR = os.path.join(BASE, "backgrounds")
PORT_DIR = os.path.join(BASE, "portraits")
ITEM_DIR = os.path.join(BASE, "items")

for d in [BG_DIR, PORT_DIR, ITEM_DIR]:
    os.makedirs(d, exist_ok=True)

# 找中文字体
def find_cn_font(size):
    candidates = [
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "C:/Windows/Fonts/STKAITI.TTF",
        "C:/Windows/Fonts/simkai.ttf",
        "C:/Windows/Fonts/msyh.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


# ============= 背景图 =============
W, H = 700, 900


def gradient(top, bottom, w=W, h=H):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        a = y / h
        r = int(top[0] * (1 - a) + bottom[0] * a)
        g = int(top[1] * (1 - a) + bottom[1] * a)
        b = int(top[2] * (1 - a) + bottom[2] * a)
        d.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def draw_mountain(img, color, base_y, height_range, points=8, seed=None):
    if seed is not None:
        random.seed(seed)
    d = ImageDraw.Draw(img)
    w, _ = img.size
    pts = [(0, base_y)]
    step = w / points
    for i in range(points + 1):
        x = i * step
        y = base_y - random.randint(*height_range)
        pts.append((x, y))
    pts.append((w, base_y))
    pts.append((w, img.size[1]))
    pts.append((0, img.size[1]))
    d.polygon(pts, fill=color)


def add_clouds(img, n=5, color=(255, 255, 255, 80), y_range=(80, 300)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = random.randint(0, img.size[0])
        y = random.randint(*y_range)
        w = random.randint(120, 240)
        h = random.randint(20, 40)
        d.ellipse([x - w // 2, y - h // 2, x + w // 2, y + h // 2], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(8))
    img.paste(layer, (0, 0), layer)


def add_moon(img, x, y, r, color=(245, 235, 200)):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # 光晕
    for i in range(6, 0, -1):
        a = int(20 * (1 - i / 6))
        d.ellipse([x - r - i * 8, y - r - i * 8, x + r + i * 8, y + r + i * 8],
                  fill=(color[0], color[1], color[2], a))
    d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    img.paste(overlay, (0, 0), overlay)


def add_pine(img, x, base_y, height=120, color=(40, 60, 50)):
    d = ImageDraw.Draw(img)
    # 树干
    d.rectangle([x - 4, base_y - height * 0.3, x + 4, base_y], fill=(50, 40, 30))
    # 树冠三角层
    for i, h in enumerate([height * 0.5, height * 0.4, height * 0.3]):
        w = (3 - i) * 16
        cy = base_y - height * 0.3 - i * h * 0.7
        d.polygon([(x - w, cy), (x + w, cy), (x, cy - h)], fill=color)


def add_bamboo(img, x, height=200, color=(60, 110, 70)):
    d = ImageDraw.Draw(img)
    base = img.size[1]
    nodes = 8
    seg = height / nodes
    for i in range(nodes):
        y0 = base - i * seg
        y1 = y0 - seg + 4
        d.rectangle([x - 5, y1, x + 5, y0], fill=color)
        d.line([x - 5, y1, x + 5, y1], fill=(40, 80, 50), width=2)
    # 叶
    for i in range(6):
        ly = base - random.randint(int(seg * 2), int(height))
        for j in range(3):
            d.polygon([(x + 6, ly), (x + 30 + j * 5, ly - 8), (x + 30 + j * 5, ly + 2)],
                      fill=color)


def bg_sunrise_mountain():
    img = gradient((255, 180, 110), (255, 230, 170))
    add_moon(img, 540, 220, 70, (255, 220, 130))  # 朝阳
    draw_mountain(img, (90, 70, 60), 700, (120, 280), seed=1)
    draw_mountain(img, (50, 40, 35), 760, (100, 240), seed=2)
    draw_mountain(img, (20, 20, 25), 820, (60, 160), seed=3)
    return img


def bg_cloud_sea():
    img = gradient((40, 60, 100), (180, 200, 220))
    add_moon(img, 520, 180, 55, (240, 235, 220))
    draw_mountain(img, (60, 70, 90), 620, (180, 350), seed=10)
    # 云海
    cloud = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(cloud)
    for _ in range(40):
        x = random.randint(0, W)
        y = random.randint(560, 880)
        w = random.randint(100, 260)
        h = random.randint(30, 60)
        cd.ellipse([x - w // 2, y - h // 2, x + w // 2, y + h // 2],
                   fill=(255, 255, 255, 180))
    cloud = cloud.filter(ImageFilter.GaussianBlur(6))
    img.paste(cloud, (0, 0), cloud)
    return img


def bg_moon_night():
    img = gradient((10, 15, 40), (40, 50, 90))
    # 星
    d = ImageDraw.Draw(img)
    for _ in range(80):
        x = random.randint(0, W)
        y = random.randint(0, 500)
        s = random.choice([1, 1, 1, 2])
        d.ellipse([x, y, x + s, y + s], fill=(255, 255, 230))
    add_moon(img, 540, 200, 80, (240, 240, 220))
    draw_mountain(img, (15, 20, 40), 720, (140, 300), seed=20)
    draw_mountain(img, (5, 8, 20), 800, (100, 200), seed=21)
    # 远处灯火
    for x in [120, 180, 250]:
        d.ellipse([x, 700, x + 4, 704], fill=(255, 180, 80))
    return img


def bg_bamboo_rain():
    img = gradient((45, 60, 55), (90, 120, 100))
    # 雨丝
    d = ImageDraw.Draw(img)
    for _ in range(220):
        x = random.randint(0, W)
        y = random.randint(0, H)
        d.line([(x, y), (x - 4, y + 16)], fill=(200, 220, 220, 120), width=1)
    # 竹林
    random.seed(33)
    for x in range(20, W, 25):
        add_bamboo(img, x + random.randint(-5, 5), height=random.randint(400, 700),
                   color=(50, 100, 60) if x % 50 else (60, 120, 70))
    return img


def bg_snow_peak():
    img = gradient((180, 200, 220), (240, 245, 250))
    # 远山雪
    draw_mountain(img, (200, 210, 220), 600, (260, 420), seed=40)
    draw_mountain(img, (160, 170, 185), 700, (160, 320), seed=41)
    # 雪点
    d = ImageDraw.Draw(img)
    for _ in range(150):
        x = random.randint(0, W)
        y = random.randint(0, H)
        d.ellipse([x, y, x + 2, y + 2], fill=(255, 255, 255))
    # 松树
    random.seed(44)
    for x in [60, 120, 200, 340, 420, 540, 620]:
        add_pine(img, x, 800 + random.randint(-20, 20),
                 height=random.randint(80, 140))
    return img


def bg_peach_grove():
    img = gradient((255, 200, 210), (255, 240, 230))
    # 桃花瓣飘落
    d = ImageDraw.Draw(img)
    for _ in range(80):
        x = random.randint(0, W)
        y = random.randint(0, H)
        d.ellipse([x, y, x + 6, y + 4], fill=(255, 150, 170))
    # 远山淡红
    draw_mountain(img, (220, 160, 170), 720, (120, 280), seed=50)
    # 桃树轮廓
    random.seed(55)
    for x in [120, 320, 500, 620]:
        cy = 750
        # 干
        d.line([(x, 900), (x, cy)], fill=(80, 50, 40), width=8)
        # 花团
        for _ in range(8):
            cx = x + random.randint(-60, 60)
            ccy = cy - random.randint(-40, 80)
            d.ellipse([cx - 30, ccy - 25, cx + 30, ccy + 25],
                      fill=(255, 180, 200))
    return img


# ============= 法宝图标 =============
def item_canvas(size=160, bg=(30, 25, 20)):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 暗底圆框
    d.ellipse([6, 6, size - 6, size - 6], fill=bg, outline=(212, 160, 76), width=2)
    return img, d


def item_small_green_bottle():
    img, d = item_canvas()
    # 小绿瓶
    cx = 80
    # 瓶身
    d.ellipse([45, 65, 115, 140], fill=(80, 180, 100), outline=(40, 100, 60), width=2)
    # 颈
    d.rectangle([70, 40, 90, 70], fill=(80, 180, 100), outline=(40, 100, 60), width=2)
    # 塞
    d.rectangle([66, 30, 94, 45], fill=(140, 90, 50), outline=(60, 40, 20), width=2)
    # 高光
    d.ellipse([55, 75, 75, 100], fill=(200, 240, 210, 180))
    # 系绳
    d.line([(70, 38), (60, 30), (50, 38)], fill=(180, 60, 60), width=2)
    return img


def item_bamboo_sword():
    img, d = item_canvas()
    # 青云蜂竹剑(竹节剑身)
    # 剑柄
    d.rectangle([72, 110, 88, 145], fill=(60, 40, 30), outline=(30, 20, 10), width=2)
    # 护手
    d.rectangle([56, 102, 104, 114], fill=(212, 160, 76), outline=(120, 90, 30), width=2)
    # 剑身(竹身)
    d.polygon([(74, 102), (86, 102), (84, 25), (76, 25), (80, 18)], fill=(120, 200, 130),
              outline=(40, 100, 60))
    # 竹节线
    for y in [40, 55, 70, 85]:
        d.line([(76, y), (84, y)], fill=(40, 80, 50), width=1)
    # 蜂(剑尖小点光晕)
    d.ellipse([76, 20, 84, 28], fill=(255, 230, 100), outline=(180, 140, 50))
    return img


def item_storage_pouch():
    img, d = item_canvas()
    # 储物袋
    d.polygon([(45, 70), (115, 70), (125, 130), (35, 130)], fill=(120, 80, 50),
              outline=(60, 40, 20), width=2)
    d.rectangle([60, 55, 100, 75], fill=(80, 50, 30), outline=(40, 20, 10), width=2)
    # 束口绳
    d.line([(58, 60), (102, 60)], fill=(180, 60, 60), width=2)
    # 符纹
    d.text((70, 90), "符", fill=(212, 160, 76), font=find_cn_font(22))
    return img


def item_jade_slip():
    img, d = item_canvas()
    # 玉简
    d.rounded_rectangle([45, 35, 115, 130], radius=8, fill=(180, 220, 200),
                        outline=(80, 130, 110), width=2)
    # 高光
    d.line([(55, 45), (55, 120)], fill=(230, 255, 245), width=2)
    # 符文
    for y in [55, 75, 95]:
        d.line([(62, y), (105, y)], fill=(60, 100, 90), width=1)
        d.line([(62, y + 4), (98, y + 4)], fill=(60, 100, 90), width=1)
    return img


def item_talisman():
    img, d = item_canvas()
    # 黄符
    d.rectangle([55, 30, 105, 140], fill=(220, 180, 90), outline=(140, 100, 40), width=2)
    # 红色符纹
    d.line([(80, 40), (80, 130)], fill=(180, 30, 30), width=3)
    d.line([(65, 55), (95, 55)], fill=(180, 30, 30), width=2)
    d.line([(70, 75), (90, 75)], fill=(180, 30, 30), width=2)
    d.polygon([(70, 95), (90, 95), (80, 115)], fill=(180, 30, 30))
    return img


def item_vajra_ring():
    img, d = item_canvas()
    # 金刚镯
    d.ellipse([35, 50, 125, 130], outline=(212, 160, 76), width=12)
    d.ellipse([35, 50, 125, 130], outline=(255, 220, 120), width=4)
    # 内圈光
    d.ellipse([55, 70, 105, 110], outline=(255, 240, 180), width=2)
    return img


# ============= 人物画像(国风风格化) =============
def portrait(name, robe_color, skin=(245, 220, 195), hair=(20, 18, 20),
             accent=(212, 160, 76), bg_top=(40, 30, 25), bg_bot=(80, 60, 40)):
    pw, ph = 200, 260
    img = Image.new("RGB", (pw, ph), bg_top)
    d = ImageDraw.Draw(img)
    # 渐变背景
    for y in range(ph):
        a = y / ph
        r = int(bg_top[0] * (1 - a) + bg_bot[0] * a)
        g = int(bg_top[1] * (1 - a) + bg_bot[1] * a)
        b = int(bg_top[2] * (1 - a) + bg_bot[2] * a)
        d.line([(0, y), (pw, y)], fill=(r, g, b))

    cx = pw // 2

    # 身体轮廓:袍
    d.polygon([(cx - 90, ph), (cx - 60, 150), (cx - 35, 130),
               (cx + 35, 130), (cx + 60, 150), (cx + 90, ph)],
              fill=robe_color, outline=accent)
    # 领口
    d.polygon([(cx - 35, 130), (cx, 145), (cx + 35, 130), (cx + 20, 175),
               (cx, 180), (cx - 20, 175)], fill=accent)
    # 内衬
    d.polygon([(cx - 18, 178), (cx, 182), (cx + 18, 178), (cx, 220)],
              fill=(240, 230, 200))

    # 脖子
    d.rectangle([cx - 15, 110, cx + 15, 140], fill=skin)

    # 头
    d.ellipse([cx - 40, 50, cx + 40, 130], fill=skin, outline=hair)

    # 发顶
    d.chord([cx - 40, 45, cx + 40, 110], 180, 360, fill=hair)
    # 发髻
    d.ellipse([cx - 18, 30, cx + 18, 65], fill=hair)
    d.ellipse([cx - 8, 22, cx + 8, 42], fill=accent)  # 发冠

    # 眉 眼 嘴
    d.line([(cx - 22, 88), (cx - 10, 86)], fill=hair, width=2)
    d.line([(cx + 10, 86), (cx + 22, 88)], fill=hair, width=2)
    d.ellipse([cx - 20, 94, cx - 14, 100], fill=hair)
    d.ellipse([cx + 14, 94, cx + 20, 100], fill=hair)
    d.line([(cx - 5, 112), (cx + 5, 112)], fill=(140, 60, 60), width=2)

    # 名牌
    nf = find_cn_font(22)
    # 字底
    d.rectangle([cx - 50, ph - 38, cx + 50, ph - 8], fill=(30, 20, 15),
                outline=accent)
    bbox = d.textbbox((0, 0), name, font=nf)
    tw = bbox[2] - bbox[0]
    d.text((cx - tw // 2, ph - 36), name, fill=accent, font=nf)

    return img


CHARACTERS = [
    ("韩立",   (50, 90, 60)),    # 青色袍
    ("南宫婉", (180, 80, 100)),  # 红裙
    ("紫灵",   (110, 80, 150)),  # 紫袍
    ("银月",   (200, 200, 220)), # 银白
    ("厉飞雨", (130, 60, 40)),   # 褐袍
    ("墨大夫", (50, 50, 60)),    # 黑袍
]


# ============= 生成入口 =============
def main():
    backgrounds = {
        "01_sunrise.png": bg_sunrise_mountain,
        "02_cloudsea.png": bg_cloud_sea,
        "03_moonnight.png": bg_moon_night,
        "04_bamboorain.png": bg_bamboo_rain,
        "05_snowpeak.png": bg_snow_peak,
        "06_peach.png": bg_peach_grove,
    }
    print("==> 生成背景图")
    for fn, maker in backgrounds.items():
        path = os.path.join(BG_DIR, fn)
        if os.path.exists(path):
            print(f"  跳过 {fn}")
            continue
        random.seed(hash(fn) & 0xFFFF)
        maker().save(path)
        print(f"  ✓ {fn}")

    items = {
        "01_lvping.png": ("小绿瓶", item_small_green_bottle),
        "02_zhujian.png": ("青云蜂竹剑", item_bamboo_sword),
        "03_chuwudai.png": ("储物袋", item_storage_pouch),
        "04_yujian.png": ("玉简", item_jade_slip),
        "05_hufu.png": ("护身符", item_talisman),
        "06_jingangzhuo.png": ("金刚镯", item_vajra_ring),
    }
    print("==> 生成法宝")
    for fn, (label, maker) in items.items():
        path = os.path.join(ITEM_DIR, fn)
        if os.path.exists(path):
            print(f"  跳过 {fn}")
            continue
        maker().save(path)
        print(f"  ✓ {label}")

    print("==> 生成人物画像")
    for name, robe in CHARACTERS:
        path = os.path.join(PORT_DIR, f"{name}.png")
        if os.path.exists(path):
            print(f"  跳过 {name}")
            continue
        portrait(name, robe).save(path)
        print(f"  ✓ {name}")

    print("\n全部完成。")
    print(f"  背景 -> {BG_DIR}")
    print(f"  法宝 -> {ITEM_DIR}")
    print(f"  人物 -> {PORT_DIR}")
    print("\n想用真实剧照?把同名 PNG 文件丢进对应文件夹覆盖即可。")


if __name__ == "__main__":
    main()
