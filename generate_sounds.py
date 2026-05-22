"""
程序化生成修仙番茄钟所需的环境音效
运行一次即可,会在 sounds/ 文件夹下生成 6 个循环 WAV 文件
依赖:仅标准库 (wave, math, random, struct)
"""
import wave
import math
import random
import struct
import os

SAMPLE_RATE = 22050
DURATION = 10  # 每段循环 10 秒,无缝衔接


def write_wav(filename, samples):
    """将 -1.0~1.0 的浮点采样写为 16-bit 单声道 WAV"""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    with wave.open(filename, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            s = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(s * 32000))
        w.writeframes(bytes(frames))


def fade_loop(samples, fade=0.5):
    """首尾交叉淡化,消除循环爆点"""
    n = len(samples)
    fn = int(SAMPLE_RATE * fade)
    head = samples[:fn]
    tail = samples[-fn:]
    mid = samples[fn:-fn]
    cross = []
    for i in range(fn):
        a = i / fn
        cross.append(tail[i] * (1 - a) + head[i] * a)
    return cross + mid


# ---------- 下雨 ----------
def make_rain():
    n = SAMPLE_RATE * DURATION
    out = []
    # 低通白噪声 + 偶发雨滴
    prev = 0.0
    for i in range(n):
        white = random.uniform(-1, 1)
        prev = prev * 0.85 + white * 0.15
        v = prev * 0.55
        # 偶尔大雨滴
        if random.random() < 0.0008:
            v += random.uniform(-0.4, 0.4)
        out.append(v)
    return fade_loop(out)


# ---------- 打雷 ----------
def make_thunder():
    n = SAMPLE_RATE * DURATION
    out = [0.0] * n
    # 远处低沉雷声,间隔出现
    positions = [int(n * 0.15), int(n * 0.55), int(n * 0.85)]
    for p in positions:
        length = SAMPLE_RATE * random.randint(2, 3)
        for j in range(length):
            if p + j >= n:
                break
            t = j / SAMPLE_RATE
            env = math.exp(-t * 1.2)
            rumble = (
                math.sin(2 * math.pi * 40 * t)
                + 0.6 * math.sin(2 * math.pi * 70 * t)
                + 0.3 * random.uniform(-1, 1)
            ) / 2.5
            out[p + j] += rumble * env * 0.7
    # 叠加细雨打底
    rain = make_rain()
    rn = len(rain)
    for i in range(n):
        out[i] = out[i] * 0.8 + rain[i % rn] * 0.35
    return fade_loop(out)


# ---------- 大风 ----------
def make_wind():
    n = SAMPLE_RATE * DURATION
    out = []
    prev = 0.0
    prev2 = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        white = random.uniform(-1, 1)
        prev = prev * 0.97 + white * 0.03
        prev2 = prev2 * 0.92 + prev * 0.08
        # 缓慢起伏的强度
        gust = 0.5 + 0.45 * math.sin(2 * math.pi * 0.08 * t + math.sin(t * 0.3))
        out.append(prev2 * gust * 1.8)
    return fade_loop(out)


# ---------- 鸟叫 ----------
def make_birds():
    n = SAMPLE_RATE * DURATION
    out = [0.0] * n
    # 随机散布的鸟鸣 chirp
    i = 0
    while i < n:
        gap = random.randint(int(SAMPLE_RATE * 0.4), int(SAMPLE_RATE * 1.8))
        i += gap
        if i >= n:
            break
        # 一声鸟鸣:频率扫频
        chirp_len = random.randint(int(SAMPLE_RATE * 0.08), int(SAMPLE_RATE * 0.2))
        f0 = random.uniform(1800, 3200)
        f1 = f0 + random.uniform(-800, 1200)
        for j in range(chirp_len):
            if i + j >= n:
                break
            a = j / chirp_len
            f = f0 + (f1 - f0) * a
            env = math.sin(math.pi * a) ** 2
            out[i + j] += math.sin(2 * math.pi * f * j / SAMPLE_RATE) * env * 0.35
        # 有时叫两三声
        if random.random() < 0.5:
            i += random.randint(int(SAMPLE_RATE * 0.1), int(SAMPLE_RATE * 0.25))
    return fade_loop(out)


# ---------- 虫鸣 ----------
def make_insects():
    n = SAMPLE_RATE * DURATION
    out = []
    # 高频颤音 + 节奏脉冲
    for i in range(n):
        t = i / SAMPLE_RATE
        # 蟋蟀节奏
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 8 * t)
        pulse = pulse ** 4
        carrier = math.sin(2 * math.pi * 4500 * t + math.sin(2 * math.pi * 20 * t))
        # 背景纺织娘
        bg = math.sin(2 * math.pi * 3200 * t) * (0.5 + 0.5 * math.sin(2 * math.pi * 15 * t)) ** 3
        out.append((carrier * pulse * 0.18 + bg * 0.1))
    return fade_loop(out)


# ---------- 轻音乐(古风五声音阶) ----------
def make_music():
    # 五声音阶(C宫):C D E G A
    scale_freqs = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]
    n = SAMPLE_RATE * DURATION * 2  # 20 秒
    out = [0.0] * n
    pos = 0
    while pos < n:
        f = random.choice(scale_freqs)
        # 偶尔低八度
        if random.random() < 0.2:
            f /= 2
        note_len = random.choice([0.4, 0.5, 0.6, 0.8, 1.0])
        nl = int(SAMPLE_RATE * note_len)
        for j in range(nl):
            if pos + j >= n:
                break
            t = j / SAMPLE_RATE
            env = math.exp(-t * 2.2)  # 古筝衰减
            # 拨弦音色:基频 + 谐波
            s = (
                math.sin(2 * math.pi * f * t)
                + 0.5 * math.sin(2 * math.pi * f * 2 * t)
                + 0.25 * math.sin(2 * math.pi * f * 3 * t)
            ) / 1.75
            out[pos + j] += s * env * 0.35
        pos += int(nl * random.uniform(0.6, 0.9))
    return fade_loop(out, fade=1.0)


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
    print("生成中(约需10-30秒)...")
    tasks = [
        ("rain.wav", make_rain, "下雨"),
        ("thunder.wav", make_thunder, "打雷"),
        ("wind.wav", make_wind, "大风"),
        ("birds.wav", make_birds, "鸟叫"),
        ("insects.wav", make_insects, "虫鸣"),
        ("music.wav", make_music, "轻音乐"),
    ]
    for name, fn, label in tasks:
        path = os.path.join(base, name)
        if os.path.exists(path):
            print(f"  已存在 {label} -> 跳过")
            continue
        print(f"  生成 {label}...")
        write_wav(path, fn())
    print("完成! 文件位于:", base)


if __name__ == "__main__":
    main()
 "__main__":
    main()
