"""
凡人修仙传 · 修炼炉鼎  -  增强版
功能:
  - 计时(打坐/调息)+ 修仙境界系统 + 道言
  - 6 张背景图自动轮换(每 3 分钟)
  - 6 位人物画像横向滚动展示
  - 6 件法宝图标展柜
  - 6 种环境音(下雨/打雷/大风/鸟叫/虫鸣/轻音乐)独立开关 + 音量
  - 音乐播放器:上一首/播放/下一首 + 扫描 user_music/
  - 语音播报:voices/*.wav 优先,否则用 pyttsx3 TTS
  - 日历:本月,完成打坐的日子标金
  - 待办事项:添加/完成/删除/持久化

依赖:
  pip install pygame Pillow pyttsx3  (pyttsx3 可选)
"""
import os, sys, json, time, random, threading, datetime, calendar
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# 可选音频
try:
    import pygame
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    pygame.mixer.set_num_channels(16)
    AUDIO_OK = True
except Exception:
    AUDIO_OK = False

try:
    from PIL import Image, ImageTk, ImageFilter, ImageEnhance
    PIL_OK = True
except Exception:
    PIL_OK = False

try:
    import pyttsx3
    TTS_OK = True
except Exception:
    TTS_OK = False

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds")
BG_DIR = os.path.join(BASE_DIR, "backgrounds")
PORT_DIR = os.path.join(BASE_DIR, "portraits")
ITEM_DIR = os.path.join(BASE_DIR, "items")
VOICE_DIR = os.path.join(BASE_DIR, "voices")
USER_MUSIC_DIR = os.path.join(BASE_DIR, "user_music")
DATA_FILE = os.path.join(BASE_DIR, "cultivation_data.json")

for d in [VOICE_DIR, USER_MUSIC_DIR]:
    os.makedirs(d, exist_ok=True)


# ============== 数据 ==============
REALMS = [
    (0, "凡夫", "尚未踏入仙途,且观这红尘。"),
    (4, "练气一层", "灵气初引,经脉微动。"),
    (8, "练气五层", "气感渐生,可御微风。"),
    (16, "练气大圆满", "气满丹田,只待筑基。"),
    (24, "筑基初期", "灵根稳固,寿元渐延。"),
    (40, "筑基中期", "周天运转,法力如泉。"),
    (60, "筑基大圆满", "金丹有望,神识初成。"),
    (80, "结丹期", "凝结金丹,寿三百载。"),
    (120, "元婴期", "元婴出窍,可纵九州。"),
    (180, "化神期", "神识通天,移山倒海。"),
    (260, "炼虚期", "虚空可破,法则初窥。"),
    (360, "合体期", "天人合一,与道同行。"),
    (500, "大乘期", "举手投足,日月无光。"),
    (700, "渡劫飞升", "韩老魔已飞升仙界。"),
]

QUOTES = [
    "天道无情,大道有常。 —— 韩立",
    "宁折不弯,方为真修。",
    "修仙一途,如逆水行舟,不进则退。",
    "心若坚定,纵世间百劫,亦能从容渡之。",
    "凡夫俗子,谈何长生?唯持之以恒者得之。",
    "山中方七日,世上已千年。",
    "悟道之路漫漫,惟坐忘可解。",
    "灵根易固本元强,五气朝元岁月长。",
    "天材地宝,可遇不可求;勤勉打坐,日日可为。",
    "韩立曰:不要慌。",
]

ITEMS = [
    ("01_lvping.png", "小绿瓶", "可助修士疗伤续命之神物。"),
    ("02_zhujian.png", "青云蜂竹剑", "韩立成名法器,蜂群附剑,杀机暗藏。"),
    ("03_chuwudai.png", "储物袋", "纳须弥于芥子,行路必备。"),
    ("04_yujian.png", "玉简", "记载功法神识印记之载体。"),
    ("05_hufu.png", "护身符", "御敌一击,保命所用。"),
    ("06_jingangzhuo.png", "金刚镯", "佛门法器,刚柔并济。"),
]

VOICE_LINES = {
    "greet":       "道友请了,且看这一柱香的修炼。",
    "start_work":  "心猿归位,且去打坐修炼。",
    "end_work":    "一柱香已尽,金丹增辉。",
    "start_break": "调息片刻,可观山看云。",
    "end_break":   "调息已毕,灵台清明,可再入定。",
    "realm_up":    "恭喜道友突破新境!",
}


def load_data():
    default = {
        "total": 0, "today": 0, "today_date": "",
        "history": {}, "todos": [], "last_realm": 0,
    }
    if not os.path.exists(DATA_FILE):
        return default
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k, v in default.items():
            d.setdefault(k, v)
        return d
    except Exception:
        return default


def save_data(d):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("保存失败:", e)


def realm_for(total):
    cur = REALMS[0]
    nxt = None
    for i, r in enumerate(REALMS):
        if total >= r[0]:
            cur = r
            nxt = REALMS[i + 1] if i + 1 < len(REALMS) else None
        else:
            break
    return cur, nxt


# ============== 语音 ==============
class VoiceSystem:
    """优先播放 voices/{event}.wav,否则用 pyttsx3 TTS"""
    def __init__(self):
        self.tts_engine = None
        if TTS_OK:
            try:
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty("rate", 165)
                # 试着选中文女声
                voices = self.tts_engine.getProperty("voices")
                for v in voices:
                    n = (v.name or "").lower()
                    if "chinese" in n or "zh" in (v.id or "").lower() or "huihui" in n:
                        self.tts_engine.setProperty("voice", v.id)
                        break
            except Exception:
                self.tts_engine = None

    def speak(self, event):
        wav = os.path.join(VOICE_DIR, f"{event}.wav")
        if AUDIO_OK and os.path.exists(wav):
            threading.Thread(target=self._play_wav, args=(wav,), daemon=True).start()
            return
        text = VOICE_LINES.get(event)
        if text and self.tts_engine:
            threading.Thread(target=self._tts, args=(text,), daemon=True).start()

    def _play_wav(self, path):
        try:
            snd = pygame.mixer.Sound(path)
            ch = pygame.mixer.Channel(15)
            ch.set_volume(0.9)
            ch.play(snd)
        except Exception as e:
            print("voice wav 失败:", e)

    def _tts(self, text):
        try:
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
        except Exception as e:
            print("tts 失败:", e)


# ============== 环境音 ==============
class AmbientPlayer:
    SOUNDS = [
        ("rain", "下雨"), ("thunder", "打雷"), ("wind", "大风"),
        ("birds", "鸟叫"), ("insects", "虫鸣"), ("music", "古筝"),
    ]

    def __init__(self):
        self.channels = {}
        self.sounds = {}
        if not AUDIO_OK:
            return
        for i, (key, _) in enumerate(self.SOUNDS):
            path = os.path.join(SOUND_DIR, f"{key}.wav")
            if os.path.exists(path):
                try:
                    self.sounds[key] = pygame.mixer.Sound(path)
                    self.channels[key] = pygame.mixer.Channel(i)
                except Exception as e:
                    print(f"加载 {key} 失败:", e)

    def toggle(self, key, on, volume=0.5):
        if not AUDIO_OK or key not in self.sounds:
            return
        ch = self.channels[key]
        if on:
            ch.play(self.sounds[key], loops=-1, fade_ms=800)
            ch.set_volume(volume)
        else:
            ch.fadeout(600)

    def set_volume(self, key, volume):
        if not AUDIO_OK or key not in self.channels:
            return
        self.channels[key].set_volume(volume)

    def stop_all(self):
        if not AUDIO_OK:
            return
        for ch in self.channels.values():
            ch.fadeout(600)


# ============== 音乐播放器 ==============
class MusicPlayer:
    """扫描 user_music/ 和 sounds/music.wav 作为可切换曲目"""
    def __init__(self):
        self.tracks = []
        self.idx = 0
        self.playing = False
        self.channel = None
        if AUDIO_OK:
            self.channel = pygame.mixer.Channel(14)
        self._scan()

    def _scan(self):
        self.tracks = []
        if os.path.exists(USER_MUSIC_DIR):
            for f in sorted(os.listdir(USER_MUSIC_DIR)):
                if f.lower().endswith((".wav", ".ogg", ".mp3")):
                    self.tracks.append((f, os.path.join(USER_MUSIC_DIR, f)))
        # 内置古筝作为兜底
        default = os.path.join(SOUND_DIR, "music.wav")
        if os.path.exists(default) and not self.tracks:
            self.tracks.append(("古筝小曲 (内置).wav", default))

    def current_name(self):
        if not self.tracks:
            return "(将曲目放入 user_music 文件夹)"
        return self.tracks[self.idx][0]

    def _load_play(self):
        if not AUDIO_OK or not self.tracks:
            return
        path = self.tracks[self.idx][1]
        try:
            ext = path.lower()
            if ext.endswith(".mp3"):
                # pygame.mixer.music 更适合 MP3
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(0.6)
                pygame.mixer.music.play(loops=-1)
                self.playing = True
                return
            snd = pygame.mixer.Sound(path)
            self.channel.play(snd, loops=-1, fade_ms=400)
            self.channel.set_volume(0.5)
            self.playing = True
        except Exception as e:
            print("加载音乐失败:", e)
            self.playing = False

    def play_pause(self):
        if not AUDIO_OK or not self.tracks:
            return
        if self.playing:
            try: pygame.mixer.music.stop()
            except: pass
            if self.channel: self.channel.stop()
            self.playing = False
        else:
            self._load_play()

    def next(self):
        if not self.tracks: return
        self._stop_all()
        self.idx = (self.idx + 1) % len(self.tracks)
        self._load_play()

    def prev(self):
        if not self.tracks: return
        self._stop_all()
        self.idx = (self.idx - 1) % len(self.tracks)
        self._load_play()

    def _stop_all(self):
        try: pygame.mixer.music.stop()
        except: pass
        if self.channel: self.channel.stop()
        self.playing = False

    def stop(self):
        self._stop_all()


# 提示磬声
def play_bell():
    def _ring():
        if HAS_WINSOUND:
            try:
                winsound.Beep(880, 220)
                winsound.Beep(660, 220)
                winsound.Beep(990, 380)
                return
            except Exception:
                pass
    threading.Thread(target=_ring, daemon=True).start()


# ============== UI 主程序 ==============
class PomodoroApp:
    BG = "#1a1410"
    BG2 = "#241a14"
    FG = "#e8d9b8"
    GOLD = "#d4a04c"
    GREEN = "#6e8b3d"
    RED = "#a23b2e"

    BG_ROTATE_MS = 180_000   # 背景图轮换 3 分钟
    PORTRAIT_ROTATE_MS = 45_000  # 人物轮换 45 秒

    def __init__(self, root):
        self.root = root
        root.title("凡人修仙传 · 修炼炉鼎")
        root.geometry("760x980")
        root.configure(bg=self.BG)
        root.minsize(720, 900)

        self.data = load_data()
        self._roll_day()

        self.ambient = AmbientPlayer()
        self.music = MusicPlayer()
        self.voice = VoiceSystem()

        # 状态
        self.work_min = tk.IntVar(value=25)
        self.break_min = tk.IntVar(value=5)
        self.phase = "idle"
        self.remaining = 0
        self.timer_id = None

        # 图像资源
        self.bg_files = self._list_bg()
        self.bg_idx = 0
        self.bg_image_tk = None  # 防 GC
        self.portrait_files = self._list_files(PORT_DIR, (".png", ".jpg"))
        self.portrait_idx = 0
        self.portrait_tk = None
        self.item_tk_refs = []  # 防 GC

        self._build_ui()
        self._tick_bg_rotate()
        self._tick_portrait_rotate()
        self._update_realm_display()
        self._render_time(self.work_min.get() * 60)
        self._refresh_quote()
        self.voice.speak("greet")

    # ---------- 工具 ----------
    def _list_bg(self):
        if not os.path.exists(BG_DIR): return []
        files = []
        for f in sorted(os.listdir(BG_DIR)):
            if f.lower().endswith((".png", ".jpg", ".jpeg")):
                files.append(os.path.join(BG_DIR, f))
        random.shuffle(files)
        return files

    def _list_files(self, d, exts):
        if not os.path.exists(d): return []
        return [os.path.join(d, f) for f in sorted(os.listdir(d))
                if f.lower().endswith(exts)]

    def _roll_day(self):
        today = datetime.date.today().isoformat()
        if self.data.get("today_date") != today:
            if self.data.get("today_date") and self.data.get("today", 0) > 0:
                self.data.setdefault("history", {})[self.data["today_date"]] = self.data["today"]
            self.data["today_date"] = today
            self.data["today"] = 0
            save_data(self.data)

    # ---------- 滚动容器 ----------
    def _build_scrollable(self):
        outer = tk.Frame(self.root, bg=self.BG)
        outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg=self.BG, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=self.BG)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_inner_cfg(_e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_canvas_cfg(e):
            canvas.itemconfig(win_id, width=e.width)
        inner.bind("<Configure>", _on_inner_cfg)
        canvas.bind("<Configure>", _on_canvas_cfg)

        # 鼠标滚轮
        def _on_wheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_wheel)
        return inner

    # ---------- UI 主体 ----------
    def _build_ui(self):
        root_frame = self._build_scrollable()

        # 顶栏:背景图作为横幅
        self.banner = tk.Label(root_frame, bg=self.BG, bd=0)
        self.banner.pack(fill="x", padx=0, pady=0)
        self._set_banner()

        # 标题(覆盖在 banner 下方,使用副标题区)
        title_wrap = tk.Frame(root_frame, bg=self.BG)
        title_wrap.pack(fill="x", pady=(10, 0))
        tk.Label(title_wrap, text="✦ 修 炼 炉 鼎 ✦",
                 font=("STKaiti", 22, "bold"),
                 fg=self.GOLD, bg=self.BG).pack()
        self.realm_lbl = tk.Label(title_wrap, text="",
                                  font=("STKaiti", 14),
                                  fg=self.FG, bg=self.BG)
        self.realm_lbl.pack(pady=(4, 6))

        # 计时器面板
        timer_frame = tk.Frame(root_frame, bg=self.BG2,
                               highlightbackground=self.GOLD, highlightthickness=2)
        timer_frame.pack(padx=28, pady=8, fill="x")
        self.time_lbl = tk.Label(timer_frame, text="25:00",
                                 font=("Consolas", 64, "bold"),
                                 fg=self.GOLD, bg=self.BG2)
        self.time_lbl.pack(pady=(16, 4))
        self.phase_lbl = tk.Label(timer_frame, text="待 命 中",
                                  font=("STKaiti", 15),
                                  fg=self.FG, bg=self.BG2)
        self.phase_lbl.pack(pady=(0, 14))

        # 时长设置
        cfg = tk.Frame(root_frame, bg=self.BG)
        cfg.pack(pady=4)
        tk.Label(cfg, text="打坐(分)", fg=self.FG, bg=self.BG,
                 font=("STKaiti", 11)).grid(row=0, column=0, padx=6)
        tk.Spinbox(cfg, from_=1, to=120, width=5, textvariable=self.work_min,
                   font=("Consolas", 11), command=self._on_work_change
                   ).grid(row=0, column=1)
        tk.Label(cfg, text="  调息(分)", fg=self.FG, bg=self.BG,
                 font=("STKaiti", 11)).grid(row=0, column=2, padx=6)
        tk.Spinbox(cfg, from_=1, to=60, width=5, textvariable=self.break_min,
                   font=("Consolas", 11)).grid(row=0, column=3)

        # 控制按钮
        btns = tk.Frame(root_frame, bg=self.BG)
        btns.pack(pady=10)
        self.start_btn = tk.Button(btns, text="入  定", width=10,
                                   font=("STKaiti", 12, "bold"),
                                   bg=self.GREEN, fg="white", relief="flat",
                                   activebackground="#809a4d",
                                   command=self.start)
        self.start_btn.grid(row=0, column=0, padx=6)
        self.pause_btn = tk.Button(btns, text="止  念", width=10,
                                   font=("STKaiti", 12),
                                   bg="#7a6240", fg="white", relief="flat",
                                   activebackground="#9a8060",
                                   command=self.pause, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=6)
        self.reset_btn = tk.Button(btns, text="出  关", width=10,
                                   font=("STKaiti", 12),
                                   bg=self.RED, fg="white", relief="flat",
                                   activebackground="#c25a4a",
                                   command=self.reset)
        self.reset_btn.grid(row=0, column=2, padx=6)

        # 人物画像 + 法宝
        ch_section = tk.LabelFrame(root_frame, text=" 道 友 录 / 法 宝 阁 ",
                                   font=("STKaiti", 12, "bold"),
                                   fg=self.GOLD, bg=self.BG, bd=1)
        ch_section.pack(padx=24, pady=8, fill="x")

        inner = tk.Frame(ch_section, bg=self.BG)
        inner.pack(fill="x", pady=8)

        # 左:人物
        self.portrait_lbl = tk.Label(inner, bg=self.BG, bd=2,
                                     relief="ridge", highlightbackground=self.GOLD)
        self.portrait_lbl.grid(row=0, column=0, rowspan=2, padx=12, pady=4)
        self.portrait_name_lbl = tk.Label(inner, text="",
                                          fg=self.GOLD, bg=self.BG,
                                          font=("STKaiti", 13, "bold"))
        self.portrait_name_lbl.grid(row=2, column=0, pady=(2, 4))

        # 右:法宝横排(每行 3 个)
        items_wrap = tk.Frame(inner, bg=self.BG)
        items_wrap.grid(row=0, column=1, sticky="nsew", padx=4)
        inner.grid_columnconfigure(1, weight=1)

        for i, (fn, name, desc) in enumerate(ITEMS):
            p = os.path.join(ITEM_DIR, fn)
            row, col = divmod(i, 3)
            cell = tk.Frame(items_wrap, bg=self.BG)
            cell.grid(row=row, column=col, padx=6, pady=4)
            if PIL_OK and os.path.exists(p):
                try:
                    img = Image.open(p).convert("RGBA").resize((64, 64), Image.LANCZOS)
                    tk_img = ImageTk.PhotoImage(img)
                    self.item_tk_refs.append(tk_img)
                    lbl = tk.Label(cell, image=tk_img, bg=self.BG)
                    lbl.pack()
                    self._tooltip(lbl, f"{name}\n{desc}")
                except Exception:
                    tk.Label(cell, text="?", fg=self.FG, bg=self.BG2,
                             width=4, height=2).pack()
            else:
                tk.Label(cell, text="?", fg=self.FG, bg=self.BG2,
                         width=4, height=2).pack()
            tk.Label(cell, text=name, fg=self.FG, bg=self.BG,
                     font=("STKaiti", 10)).pack()

        self._set_portrait()

        # 道音
        snd_frame = tk.LabelFrame(root_frame, text=" 道 音 ",
                                  font=("STKaiti", 12, "bold"),
                                  fg=self.GOLD, bg=self.BG, bd=1)
        snd_frame.pack(padx=24, pady=8, fill="x")
        self.sound_vars = {}
        self.sound_vols = {}
        for idx, (key, name) in enumerate(AmbientPlayer.SOUNDS):
            row = idx // 2
            col = idx % 2
            sub = tk.Frame(snd_frame, bg=self.BG)
            sub.grid(row=row, column=col, sticky="ew", padx=8, pady=3)
            snd_frame.grid_columnconfigure(col, weight=1)
            v = tk.BooleanVar(value=False)
            vol = tk.DoubleVar(value=0.5)
            self.sound_vars[key] = v
            self.sound_vols[key] = vol
            cb = tk.Checkbutton(sub, text=name, variable=v, fg=self.FG, bg=self.BG,
                                selectcolor=self.BG2, activebackground=self.BG,
                                activeforeground=self.GOLD, font=("STKaiti", 11),
                                command=lambda k=key: self._toggle_sound(k))
            cb.pack(side="left")
            sc = tk.Scale(sub, from_=0, to=1, resolution=0.05, orient="horizontal",
                          variable=vol, length=110, showvalue=0,
                          bg=self.BG, fg=self.FG, troughcolor=self.BG2,
                          highlightthickness=0, sliderrelief="flat",
                          command=lambda _v, k=key: self.ambient.set_volume(k, self.sound_vols[k].get()))
            sc.pack(side="right")

        # 音乐播放器
        mp = tk.LabelFrame(root_frame, text=" 道 音 阁(音乐) ",
                          font=("STKaiti", 12, "bold"),
                          fg=self.GOLD, bg=self.BG, bd=1)
        mp.pack(padx=24, pady=8, fill="x")
        self.track_lbl = tk.Label(mp, text="", fg=self.FG, bg=self.BG,
                                  font=("STKaiti", 11), wraplength=600)
        self.track_lbl.pack(pady=4)
        ctrls = tk.Frame(mp, bg=self.BG)
        ctrls.pack(pady=6)
        for txt, cmd in [("⏮  上一首", self._music_prev),
                         ("▶  播放/暂停", self._music_toggle),
                         ("⏭  下一首", self._music_next),
                         ("🔄 重扫", self._music_rescan)]:
            tk.Button(ctrls, text=txt, command=cmd, bg=self.BG2, fg=self.GOLD,
                      relief="flat", font=("STKaiti", 11), width=12).pack(side="left", padx=4)
        self._refresh_track_label()

        # 日历 + 待办横向
        cal_todo = tk.Frame(root_frame, bg=self.BG)
        cal_todo.pack(padx=24, pady=8, fill="x")

        # 日历
        cal_frame = tk.LabelFrame(cal_todo, text=" 修 炼 日 历 ",
                                  font=("STKaiti", 12, "bold"),
                                  fg=self.GOLD, bg=self.BG, bd=1)
        cal_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self._build_calendar(cal_frame)

        # 待办
        todo_frame = tk.LabelFrame(cal_todo, text=" 待 办 之 事 ",
                                   font=("STKaiti", 12, "bold"),
                                   fg=self.GOLD, bg=self.BG, bd=1)
        todo_frame.pack(side="right", fill="both", expand=True)
        self._build_todo(todo_frame)

        # 统计 + 道言
        stat = tk.Frame(root_frame, bg=self.BG)
        stat.pack(pady=6)
        self.stat_lbl = tk.Label(stat, text="", fg=self.FG, bg=self.BG,
                                 font=("STKaiti", 12))
        self.stat_lbl.pack()

        self.quote_lbl = tk.Label(root_frame, text="", fg="#a8956c", bg=self.BG,
                                  font=("STKaiti", 11, "italic"),
                                  wraplength=680, justify="center")
        self.quote_lbl.pack(pady=(6, 18))

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _tooltip(self, widget, text):
        tip = {"win": None}
        def on_enter(_e):
            if tip["win"] is not None: return
            x = widget.winfo_rootx() + 70
            y = widget.winfo_rooty() + 10
            t = tk.Toplevel(widget)
            t.overrideredirect(True)
            t.geometry(f"+{x}+{y}")
            t.configure(bg=self.GOLD)
            tk.Label(t, text=text, bg=self.GOLD, fg=self.BG,
                     font=("STKaiti", 10), padx=8, pady=4,
                     justify="left", wraplength=180).pack()
            tip["win"] = t
        def on_leave(_e):
            if tip["win"]:
                tip["win"].destroy(); tip["win"] = None
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    # ---------- 背景图 ----------
    def _set_banner(self):
        if not (PIL_OK and self.bg_files):
            self.banner.config(text=" ", height=2)
            return
        path = self.bg_files[self.bg_idx]
        try:
            img = Image.open(path).convert("RGB")
            # 裁成横幅
            target_w = 720
            target_h = 220
            sw, sh = img.size
            tr = target_w / target_h
            cr = sw / sh
            if cr > tr:
                new_w = int(sh * tr)
                left = (sw - new_w) // 2
                img = img.crop((left, 0, left + new_w, sh))
            else:
                new_h = int(sw / tr)
                top = (sh - new_h) // 4
                img = img.crop((0, top, sw, top + new_h))
            img = img.resize((target_w, target_h), Image.LANCZOS)
            # 渐暗
            enh = ImageEnhance.Brightness(img).enhance(0.7)
            self.bg_image_tk = ImageTk.PhotoImage(enh)
            self.banner.config(image=self.bg_image_tk)
        except Exception as e:
            print("加载背景失败:", e)

    def _tick_bg_rotate(self):
        if self.bg_files:
            self.bg_idx = (self.bg_idx + 1) % len(self.bg_files)
            self._set_banner()
        self.root.after(self.BG_ROTATE_MS, self._tick_bg_rotate)

    # ---------- 人物 ----------
    def _set_portrait(self):
        if not (PIL_OK and self.portrait_files):
            self.portrait_lbl.config(text="(无人物图)", fg=self.FG,
                                     width=18, height=12)
            return
        path = self.portrait_files[self.portrait_idx]
        try:
            img = Image.open(path).convert("RGB").resize((160, 210), Image.LANCZOS)
            self.portrait_tk = ImageTk.PhotoImage(img)
            self.portrait_lbl.config(image=self.portrait_tk)
            name = os.path.splitext(os.path.basename(path))[0]
            self.portrait_name_lbl.config(text=name)
        except Exception as e:
            print("加载人物失败:", e)

    def _tick_portrait_rotate(self):
        if self.portrait_files:
            self.portrait_idx = (self.portrait_idx + 1) % len(self.portrait_files)
            self._set_portrait()
        self.root.after(self.PORTRAIT_ROTATE_MS, self._tick_portrait_rotate)

    # ---------- 日历 ----------
    def _build_calendar(self, parent):
        self.cal_header = tk.Label(parent, text="", fg=self.GOLD, bg=self.BG,
                                   font=("STKaiti", 13, "bold"))
        self.cal_header.pack(pady=(6, 4))
        grid = tk.Frame(parent, bg=self.BG)
        grid.pack(padx=8, pady=4)
        self.cal_grid = grid
        self._refresh_calendar()

    def _refresh_calendar(self):
        for w in self.cal_grid.winfo_children():
            w.destroy()
        now = datetime.date.today()
        self.cal_header.config(text=f"{now.year} 年 {now.month} 月")
        # 周
        for i, wd in enumerate("一二三四五六日"):
            tk.Label(self.cal_grid, text=wd, fg=self.GOLD, bg=self.BG,
                     font=("STKaiti", 10), width=4).grid(row=0, column=i, padx=1, pady=1)
        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(now.year, now.month)
        history = self.data.get("history", {})
        today_count = self.data.get("today", 0)
        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                if day == 0:
                    tk.Label(self.cal_grid, text="", bg=self.BG, width=4
                             ).grid(row=r + 1, column=c, padx=1, pady=1)
                    continue
                date_str = f"{now.year}-{now.month:02d}-{day:02d}"
                count = history.get(date_str, 0)
                if date_str == now.isoformat():
                    count = today_count
                is_today = (date_str == now.isoformat())
                color = self.GOLD if count > 0 else self.FG
                bg = self.BG2 if is_today else self.BG
                txt = f"{day}\n{'●' * min(count, 4)}" if count > 0 else f"{day}"
                tk.Label(self.cal_grid, text=txt, fg=color, bg=bg,
                         font=("STKaiti", 9), width=4
                         ).grid(row=r + 1, column=c, padx=1, pady=1)

    # ---------- 待办 ----------
    def _build_todo(self, parent):
        ctrl = tk.Frame(parent, bg=self.BG)
        ctrl.pack(fill="x", padx=8, pady=4)
        self.todo_entry = tk.Entry(ctrl, font=("STKaiti", 11),
                                   bg=self.BG2, fg=self.FG, insertbackground=self.GOLD,
                                   relief="flat")
        self.todo_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.todo_entry.bind("<Return>", lambda _e: self._add_todo())
        tk.Button(ctrl, text="加", command=self._add_todo,
                  bg=self.GOLD, fg=self.BG, relief="flat",
                  font=("STKaiti", 10, "bold"), width=4).pack(side="right")

        list_wrap = tk.Frame(parent, bg=self.BG)
        list_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.todo_canvas = tk.Canvas(list_wrap, bg=self.BG, highlightthickness=0,
                                     height=160)
        sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.todo_canvas.yview)
        self.todo_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.todo_canvas.pack(side="left", fill="both", expand=True)
        self.todo_inner = tk.Frame(self.todo_canvas, bg=self.BG)
        self.todo_canvas.create_window((0, 0), window=self.todo_inner, anchor="nw")
        self.todo_inner.bind("<Configure>",
                             lambda e: self.todo_canvas.configure(scrollregion=self.todo_canvas.bbox("all")))
        self._refresh_todos()

    def _refresh_todos(self):
        for w in self.todo_inner.winfo_children():
            w.destroy()
        for i, t in enumerate(self.data.get("todos", [])):
            row = tk.Frame(self.todo_inner, bg=self.BG)
            row.pack(fill="x", padx=2, pady=2)
            v = tk.BooleanVar(value=t.get("done", False))
            def _toggle(idx=i, var=v):
                self.data["todos"][idx]["done"] = var.get()
                save_data(self.data)
                self._refresh_todos()
            cb = tk.Checkbutton(row, variable=v, bg=self.BG, activebackground=self.BG,
                                fg=self.FG, selectcolor=self.BG2, command=_toggle)
            cb.pack(side="left")
            text = t.get("text", "")
            fg = "#7a6f5a" if t.get("done") else self.FG
            font_style = ("STKaiti", 10, "overstrike") if t.get("done") else ("STKaiti", 11)
            tk.Label(row, text=text, fg=fg, bg=self.BG, font=font_style,
                     anchor="w", wraplength=240, justify="left"
                     ).pack(side="left", fill="x", expand=True, padx=4)
            def _del(idx=i):
                del self.data["todos"][idx]
                save_data(self.data)
                self._refresh_todos()
            tk.Button(row, text="✕", command=_del, bg=self.BG, fg=self.RED,
                      relief="flat", font=("Arial", 9)).pack(side="right")

    def _add_todo(self):
        text = self.todo_entry.get().strip()
        if not text:
            return
        self.data.setdefault("todos", []).append({"text": text, "done": False})
        save_data(self.data)
        self.todo_entry.delete(0, "end")
        self._refresh_todos()

    # ---------- 音乐播放器 UI 控制 ----------
    def _refresh_track_label(self):
        self.track_lbl.config(text="♪ " + self.music.current_name())

    def _music_prev(self):
        self.music.prev(); self._refresh_track_label()

    def _music_toggle(self):
        self.music.play_pause(); self._refresh_track_label()

    def _music_next(self):
        self.music.next(); self._refresh_track_label()

    def _music_rescan(self):
        self.music._scan(); self._refresh_track_label()

    # ---------- 计时 ----------
    def _refresh_quote(self):
        self.quote_lbl.config(text="—— " + random.choice(QUOTES) + " ——")

    def _toggle_sound(self, key):
        on = self.sound_vars[key].get()
        self.ambient.toggle(key, on, self.sound_vols[key].get())

    def _on_work_change(self):
        if self.phase == "idle":
            self._render_time(self.work_min.get() * 60)

    def start(self):
        if self.phase == "idle":
            self.phase = "work"
            self.remaining = self.work_min.get() * 60
            self.phase_lbl.config(text="✦ 打 坐 修 炼 ✦", fg=self.GOLD)
            self.voice.speak("start_work")
        self.start_btn.config(state="disabled")
        self.pause_btn.config(state="normal", text="止  念")
        self._tick()

    def pause(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.start_btn.config(state="normal", text="续  道")
        self.pause_btn.config(state="disabled")

    def reset(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.phase = "idle"
        self.remaining = 0
        self._render_time(self.work_min.get() * 60)
        self.phase_lbl.config(text="待 命 中", fg=self.FG)
        self.start_btn.config(state="normal", text="入  定")
        self.pause_btn.config(state="disabled")

    def _tick(self):
        if self.remaining <= 0:
            self._phase_end(); return
        self._render_time(self.remaining)
        self.remaining -= 1
        self.timer_id = self.root.after(1000, self._tick)

    def _render_time(self, sec):
        m, s = divmod(int(sec), 60)
        self.time_lbl.config(text=f"{m:02d}:{s:02d}")

    def _phase_end(self):
        play_bell()
        if self.phase == "work":
            prev_total = self.data.get("total", 0)
            self.data["total"] = prev_total + 1
            self.data["today"] = self.data.get("today", 0) + 1
            save_data(self.data)
            # 境界提升检测
            old_realm, _ = realm_for(prev_total)
            new_realm, _ = realm_for(self.data["total"])
            self._update_realm_display()
            self._refresh_calendar()
            self._refresh_quote()
            self.voice.speak("end_work")
            if new_realm[1] != old_realm[1]:
                self.voice.speak("realm_up")
                self._notify("突 破!", f"道友已晋升 {new_realm[1]}")
            self.phase = "break"
            self.remaining = self.break_min.get() * 60
            self.phase_lbl.config(text="✧ 调 息 悟 道 ✧", fg=self.GREEN)
            self._notify("一柱香已尽", "金丹增辉,且去调息片刻。")
            self.voice.speak("start_break")
            self._tick()
        elif self.phase == "break":
            self.phase = "idle"
            self.start_btn.config(state="normal", text="入  定")
            self.pause_btn.config(state="disabled")
            self.phase_lbl.config(text="待 命 中", fg=self.FG)
            self._render_time(self.work_min.get() * 60)
            self.voice.speak("end_break")
            self._notify("调息已毕", "灵台清明,可再入定。")

    def _notify(self, title, body):
        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.configure(bg=self.GOLD)
        x = self.root.winfo_x() + self.root.winfo_width() - 280
        y = self.root.winfo_y() + 80
        toast.geometry(f"260x80+{x}+{y}")
        tk.Label(toast, text=title, font=("STKaiti", 13, "bold"),
                 fg=self.BG, bg=self.GOLD).pack(pady=(8, 2))
        tk.Label(toast, text=body, font=("STKaiti", 10),
                 fg=self.BG, bg=self.GOLD, wraplength=240).pack()
        toast.after(3500, toast.destroy)
        toast.lift()

    def _update_realm_display(self):
        total = self.data.get("total", 0)
        today = self.data.get("today", 0)
        cur, nxt = realm_for(total)
        if nxt:
            need = nxt[0] - total
            self.realm_lbl.config(text=f"当前境界:{cur[1]}   距「{nxt[1]}」还需 {need} 次")
        else:
            self.realm_lbl.config(text=f"当前境界:{cur[1]}   已臻至境")
        self.stat_lbl.config(text=f"今日修炼:{today} 次   累计:{total} 次")

    def _on_close(self):
        try: self.ambient.stop_all()
        except: pass
        try: self.music.stop()
        except: pass
        if self.timer_id:
            try: self.root.after_cancel(self.timer_id)
            except: pass
        save_data(self.data)
        self.root.destroy()


def main():
    if not PIL_OK:
        print("[警告] 未安装 Pillow,图像功能受限。pip install Pillow")
    if not AUDIO_OK:
        print("[警告] 未安装 pygame,音频功能不可用。pip install pygame")
    if not TTS_OK:
        print("[提示] 未安装 pyttsx3,语音将仅用 voices/*.wav。pip install pyttsx3")
    root = tk.Tk()
    app = PomodoroApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
