"""Стиль Premier: вертикальный рилс 1080×1920, 25 кадров/с. Правила и все цифры: STYLE.md рядом.

    python3 styles/premier/reel.py projects/<имя>/plan.json                  рендер → projects/<имя>/final.mp4
    python3 styles/premier/reel.py projects/<имя>/plan.json --frames 0.2,3,7  контрольные кадры → projects/<имя>/check/

Лицо и голос берутся из cut.mp4 (после cut.py и verify.py), слова из transcript_src.json + keep.json.
Время "at" / "from" / "until": секунды ролика (без вставок) или слово: "слово", "слово#2" (второе вхождение
от начала сцены). Пути к картинкам и клипам от папки плана; "src:12.5" это кадр лица на 12,5 с.

Сцены (type):
  full   лицо на весь кадр, плашка субтитров y 1150. Первая сцена full начинается с въезда: зум 1,10→1,00 и размытие.
  split  чёрный фон: сверху реальная картинка или клип (центр y 615), снизу лицо, плашка на шве y 960.
  card   белый фон, лицо карточкой 600×1067 влетает «парусом», вставки въезжают снизу.
  final  лицо на весь кадр + облако слов призыва (cloud).
Вставки в сцене (items): img, clip, row, grid, title, typed, stamp, flicker, caption. Поля: STYLE.md, раздел «План».
Пауза с чужими роликами (inserts): голос стоит, 2–4 ролика сеткой со своим звуком."""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

_VENV = Path(__file__).resolve().parents[2] / ".venv"
_VPY = _VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if _VPY.exists() and Path(sys.prefix).resolve() != _VENV.resolve():
    sys.exit(subprocess.run([str(_VPY), *sys.argv]).returncode)

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402
from scipy.ndimage import uniform_filter1d  # noqa: E402

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "engine"))
from fonts import MAN, hn  # noqa: E402

W, H, FPS = 1080, 1920, 25
CREAM, BLUE, RED = (239, 233, 221), (11, 21, 168), (226, 38, 43)
INK, WHITE = (17, 17, 17), (255, 255, 255)
YC = 615          # центр верхней зоны в сплите
SHW = 34          # поле под тень
PILL_Y = {"full": 1150, "split": 960}
CARD_X, CARD_Y, CARD_W, CARD_H = 70, 330, 600, 1067


# ---------- примитивы ----------
_fc = {}


def man(sz, wt="ExtraBold"):
    if (sz, wt) not in _fc:
        f = ImageFont.truetype(MAN, sz)
        f.set_variation_by_name(wt)
        _fc[(sz, wt)] = f
    return _fc[(sz, wt)]


def text_img(txt, font, fill, pad=0):
    b = font.getbbox(txt)
    im = Image.new("RGBA", (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), txt, font=font, fill=fill)
    return im


def shadow_box(w, h, r=26, op=60):
    im = Image.new("RGBA", (w + 2 * SHW, h + 2 * SHW), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((SHW, SHW + 10, SHW + w, SHW + h + 10), radius=r, fill=(0, 0, 0, op))
    return im.filter(ImageFilter.GaussianBlur(16))


def rmask(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    im = im.convert("RGBA")
    im.putalpha(m)
    return im


def framed(im, r=26, op=110):
    b = shadow_box(im.width, im.height, r, op=op)
    b.alpha_composite(im.convert("RGBA"), (SHW, SHW))
    return b


def put(fr, im, x, y, al=1.0):
    if al < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
    fr.paste(im, (int(round(x)), int(round(y))), im)


def pop(fr, im, cx, cy, t0, t):
    """Появление: 5 кадров, масштаб 0,86 + 0,028 на кадр, первые 2 кадра размыты."""
    if t < t0:
        return
    fi = int((t - t0) * FPS + 1e-6)
    al = 1.0
    if fi < 5:
        sc = 0.86 + 0.028 * fi
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        if fi < 2:
            im = im.filter(ImageFilter.GaussianBlur(3))
        al = min(1, 0.4 + fi * 0.2)
    put(fr, im, cx - im.width / 2, cy - im.height / 2, al)


def sail(fr, im, x, y, t0, t, frm=-1300, amp=140, drift=6, dur=0.32):
    """Въезд «парусом»: 0,32 с, ease-out cubic, изгиб по синусу высоты, потом лёгкий дрейф."""
    if t < t0:
        return
    p = min(1, (t - t0) / dur)
    e = 1 - (1 - p) ** 3
    bend = amp * (1 - e)
    if abs(bend) >= 0.5:
        a = np.asarray(im)
        h, w = a.shape[:2]
        pad = int(abs(bend)) + 2
        out = np.zeros((h, w + pad, 4), np.uint8)
        sh = (abs(bend) * np.sin(np.pi * np.arange(h) / h)).astype(int)
        if bend < 0:
            sh = pad - 2 - sh
        for yy in range(h):
            out[yy, sh[yy]:sh[yy] + w] = a[yy]
        im = Image.fromarray(out)
    put(fr, im, x, y + frm * (1 - e) + drift * math.sin(t * 1.3))


def fit(im, w, h, up=True):
    s = min(w / im.width, h / im.height)
    if not up:
        s = min(1, s)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def whip(fr, d):
    """Хлыст: 3 кадра до стыка и 3 после, смазывание 8 + s·260, сдвиг s·220."""
    a = np.asarray(fr.convert("RGB")).astype(np.float32)
    s = (d + 4) / 3 if d < 0 else (3 - d) / 3
    a = np.roll(uniform_filter1d(a, int(8 + s * 260), axis=1, mode="nearest"), int(s * 220 * (1 if d < 0 else -1)), axis=1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def zoom(im, z, cx=540, cy=900):
    if abs(z - 1) < 1e-3:
        return im
    cw, ch = W / z, H / z
    x0 = min(max(cx - cw / 2, 0), W - cw)
    y0 = min(max(cy - ch / 2, 0), H - ch)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def norm(s):
    return re.sub(r"[^\wё-]", "", s.lower())


# ---------- план ----------
if len(sys.argv) < 2:
    sys.exit(__doc__)
PLAN = Path(sys.argv[1]).resolve()
ROOT = PLAN.parent
plan = json.loads(PLAN.read_text(encoding="utf-8"))
FRAMES = None
if "--frames" in sys.argv:
    FRAMES = [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]


def P(x):
    return str(x if os.path.isabs(x) else (ROOT / x).resolve())


VIDEO = P(plan.get("video", "cut.mp4"))
if not os.path.exists(VIDEO):
    sys.exit(f"Нет {VIDEO}: сначала tools/cut.py и tools/verify.py")
keep = plan.get("keep") or json.loads((ROOT / plan.get("keep_file", "keep.json")).read_text(encoding="utf-8"))
_tr = json.loads((ROOT / plan.get("transcript", "transcript_src.json")).read_text(encoding="utf-8"))["words"]
FIX = plan.get("fix", {})
WORDS, _off = [], 0.0
for a, b in keep:
    for w in _tr:
        if a <= w["start"] < b:
            t = w["text"].strip()
            WORDS.append({"t": FIX.get(t, t), "o": t, "s": round(w["start"] - a + _off, 3), "e": round(min(w["end"], b) - a + _off, 3)})
    _off += b - a
DUR = _off


def resolve(at, t0=0.0):
    if at is None:
        return None
    if isinstance(at, (int, float)):
        return float(at)
    key, n = (str(at).split("#") + ["1"])[:2]
    key, n = norm(key), int(n)
    for w in WORDS:
        if w["s"] >= t0 - 0.05 and (norm(w["t"]).startswith(key) or norm(w["o"]).startswith(key)):
            n -= 1
            if not n:
                return w["s"]
    raise SystemExit(f"plan.json: слово «{at}» не найдено после {t0:.2f} с. Смотри phrases.md")


# ---------- кадры лица ----------
def _probe_wh(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", p], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


SW, SH = _probe_wh(VIDEO)
if plan.get("face_crop"):
    FX, FY, FW, FH = plan["face_crop"]
elif SW / SH > 9 / 16:
    FH, FW = SH, int(SH * 9 / 16) // 2 * 2
    FX, FY = (SW - FW) // 2, 0
else:
    FW, FH = SW, int(SW * 16 / 9) // 2 * 2
    FX, FY = 0, (SH - FH) // 2
VF = f"fps={FPS},crop={FW}:{FH}:{FX}:{FY},scale={W}:{H}:flags=lanczos"


def face_at(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", VIDEO, "-frames:v", "1", "-vf", VF,
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (W, H), b[:W * H * 3])


class Face:
    def __init__(self):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", VIDEO, "-vf", VF, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.last = None

    def read(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            self.last = Image.frombytes("RGB", (W, H), b)
        return self.last


def load_img(src):
    if str(src).startswith("src:"):
        return face_at(float(src.split(":")[1]))
    return Image.open(P(src)).convert("RGBA")


class Clip:
    """Реальный клип внутри кадра: кадры по порядку, при прыжке во времени ffmpeg перезапускается с нужного места."""

    def __init__(self, path, ss, w, h, views=None, r=26):
        self.path, self.ss, self.views, self.r = P(path), float(ss), views, r
        cw, ch = _probe_wh(self.path)
        s = min(w / cw, h / ch)
        self.w, self.h = int(cw * s) // 2 * 2, int(ch * s) // 2 * 2
        self.p, self.next, self.last = None, None, None

    def frame(self, trel):
        if self.p is None or self.next is None or abs(trel - self.next) > 0.5 / FPS:
            if self.p:
                self.p.kill()
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{self.ss + max(0, trel):.3f}", "-i", self.path,
                                       "-vf", f"fps={FPS},scale={self.w}:{self.h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        b = self.p.stdout.read(self.w * self.h * 3)
        self.next = trel + 1 / FPS
        if len(b) == self.w * self.h * 3:
            im = rmask(Image.frombytes("RGB", (self.w, self.h), b), self.r)
            if self.views:
                d = ImageDraw.Draw(im)
                x, y = 22, im.height - 64
                d.polygon([(x, y + 6), (x, y + 34), (x + 24, y + 20)], fill=WHITE)
                d.text((x + 36, y), self.views, font=man(32, "Bold"), fill=WHITE, stroke_width=2, stroke_fill=(0, 0, 0))
            self.last = framed(im)
        return self.last


# ---------- вставки ----------
def shot(it, mw, mh):
    """Реальный скриншот: кроп box, красные кольца rings (координаты внутри кропа), подпись-тег ДО/ПОСЛЕ.
    Пропорции не меняются никогда: только равномерный масштаб."""
    im = load_img(it["img"]).convert("RGB")
    if it.get("box"):
        im = im.crop(tuple(it["box"]))
    s = min(it.get("w", mw) / im.width, it.get("h", mh) / im.height)
    plain = None
    if it.get("rings"):
        if it.get("ring_at") is not None:
            plain = im.copy()
        d = ImageDraw.Draw(im)
        for q in it["rings"]:
            d.rounded_rectangle(tuple(q), radius=max(4, int(14 / s)), outline=RED, width=max(2, int(7 / s)))

    def fin(x):
        x = x.resize((max(1, int(x.width * s)), max(1, int(x.height * s))), Image.LANCZOS)
        x = framed(rmask(x, 26))
        if it.get("tag"):
            t = text_img(it["tag"], man(40), WHITE)
            p = Image.new("RGBA", (t.width + 44, t.height + 28), INK + (255,))
            p.alpha_composite(t, (22, 14))
            x.alpha_composite(rmask(p, 14), (SHW + 24, SHW + 24))
        return x

    return fin(im), (fin(plain) if plain is not None else None)


def tile(im, sz):
    c = shadow_box(sz, sz, 44)
    ImageDraw.Draw(c).rounded_rectangle((SHW, SHW, SHW + sz, SHW + sz), radius=44, fill=WHITE + (255,))
    g = fit(im, int(sz * 0.7), int(sz * 0.7))
    c.alpha_composite(g, (SHW + (sz - g.width) // 2, SHW + (sz - g.height) // 2))
    return c


EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"


def emoji(ch, sz=None):
    """Эмодзи картинкой (шрифт Apple на Mac). Без Mac – положи PNG эмодзи в assets/ и укажи путь."""
    if not any(ord(c) > 0x2100 for c in ch) or not os.path.exists(EMOJI_FONT):
        return None
    if sz is None:
        return True
    f = ImageFont.truetype(EMOJI_FONT, 160)
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((100, 100), ch, font=f, embedded_color=True, anchor="mm")
    return fit(im.crop(im.getbbox()), sz, sz)


def stamp(txt, sz=64, rot=-8):
    t = text_img(txt, hn(sz), RED, pad=18)
    ImageDraw.Draw(t).rectangle((3, 3, t.width - 4, t.height - 4), outline=RED, width=6)
    return t.rotate(rot, expand=True, resample=Image.BICUBIC)


def big_text(txt, sz=190, mw=960, col=WHITE):
    im = text_img(txt, hn(sz), col)
    return fit(im, mw, 99999) if im.width > mw else im


def typed(lines, t, ink=WHITE):
    """Печатный заголовок: буква каждые 2 кадра, красная рамка во время печати, потом мигает."""
    f = hn(150)
    total = sum(len(s) for s in lines)
    n = int(t * FPS / 2) + 1
    im = Image.new("RGBA", (W, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y, k = 20, n
    for line in lines:
        s = line[:max(0, min(len(line), k))]
        k -= len(line)
        if s:
            tx, full = text_img(s, f, ink), text_img(line, f, ink)
            sc = min(1, 960 / full.width)
            if sc < 1:
                tx = tx.resize((max(1, int(tx.width * sc)), max(1, int(tx.height * sc))), Image.LANCZOS)
            x0 = (W - int(full.width * sc)) // 2
            im.alpha_composite(tx, (x0, y))
            if n < total or (int(t * FPS / 2) - total) in (1, 3, 5):
                d.rectangle((x0 - 14, y - 10, x0 + tx.width + 14, y + tx.height + 10), outline=RED, width=4)
        y += int(f.getbbox("Й")[3]) + 16
    return im


# ---------- шапка ----------
HD = plan.get("header", {})


def round_av(sz):
    src = HD.get("avatar", "src:0.5")
    if str(src).startswith("src:"):
        x, y, s = HD.get("avatar_box", [220, 380, 640])
        im = face_at(float(src.split(":")[1])).crop((x, y, x + s, y + s))
    else:
        im = Image.open(P(src)).convert("RGB")
        s = min(im.size)
        im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
    c = im.convert("RGB").resize((sz, sz), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (sz * 4, sz * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255)
    c.putalpha(m.resize((sz, sz), Image.LANCZOS))
    return c


def header(theme, av):
    im = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fg = WHITE if theme == "dark" else INK
    f = man(24, "Medium")
    for i, s in enumerate(HD.get("left", ["©2026", "reels"])[:2]):
        d.text((68, 42 + 28 * i), s, font=f, fill=fg)
    for i, s in enumerate(HD.get("right", ["my", "studio"])[:2]):
        d.text((1012 - d.textlength(s, font=f), 42 + 28 * i), s, font=f, fill=fg)
    handle, name = HD.get("handle", "username"), HD.get("name", "")
    f1, f2 = man(21, "Bold"), man(17, "Regular")
    tw = d.textlength(handle, font=f1)
    pw = max(290, int(72 + tw + 14 + 9 + 26))
    px, py = (W - pw) // 2, 37
    d.rounded_rectangle((px, py, px + pw, py + 66), radius=33, fill=(28, 26, 24, 235) if theme == "dark" else (222, 222, 222, 255))
    tc = WHITE if theme == "dark" else INK
    d.text((px + 72, py + (12 if name else 22)), handle, font=f1, fill=tc)
    if HD.get("verified", True):
        cx, cy = px + 72 + tw + 14, py + (24 if name else 34)
        bg = (28, 26, 24) if theme == "dark" else (222, 222, 222)
        d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=tc)
        d.line([(cx - 4, cy), (cx - 1, cy + 4), (cx + 5, cy - 4)], fill=bg, width=3)
    if name:
        d.text((px + 72, py + 38), name, font=f2, fill=(170, 166, 160) if theme == "dark" else (90, 90, 90))
    im.paste(av, (px + 8, py + 7), av)
    return im


# ---------- субтитры ----------
def chunks():
    out, i = [], 0
    ws = [(w["s"], w["e"], w["t"].strip(".,?!—–-:;«»\"")) for w in WORDS]
    while i < len(ws):
        a, b, s = ws[i]
        if i + 1 < len(ws) and len(s) + 1 + len(ws[i + 1][2]) <= 13 and WORDS[i]["t"][-1:] not in ".,?!:;—–":
            b, s = ws[i + 1][1], s + " " + ws[i + 1][2]
            i += 1
        out.append([a, b, s])
        i += 1
    for k in range(len(out)):
        nxt = out[k + 1][0] if k + 1 < len(out) else DUR
        out[k][1] = min(max(out[k][1] + 0.25, out[k][0] + 0.3), nxt)
    return [c for c in out if c[2]]


CAPS = chunks()
_pc = {}


def pill(s):
    if s not in _pc:
        t = text_img(s, man(50), WHITE)
        im = Image.new("RGBA", (t.width + 30, t.height + 22), BLUE + (255,))
        im.alpha_composite(t, (15, 11))
        _pc[s] = im
    return _pc[s]


def cap_at(t):
    for a, b, s in CAPS:
        if a <= t < b:
            return s


# ---------- сцены, вставки, события звука ----------
EV = []   # (время ролика без пауз-вставок, звук)


def ev(t, k):
    if k and k != "none":
        EV.append((round(t, 3), k))


SC = []
_prev = 0.0
for i, s in enumerate(plan["scenes"]):
    t0 = 0.0 if i == 0 else resolve(s["from"], _prev)
    if i and isinstance(s["from"], str):
        t0 -= 0.1   # смена сцены за 0,1 с до слова: хлыст попадает на стык, слово уже в новой сцене
    SC.append(dict(s, t0=t0))
    _prev = t0 + 0.1
for i, s in enumerate(SC):
    s["t1"] = SC[i + 1]["t0"] if i + 1 < len(SC) else DUR + 1
    if i:
        ev(s["t0"] - 0.1, "whip")
    if s["type"] == "card":
        ev(s["t0"], "whoosh")

MAXWH = {"split": (980, 760), "full": (960, 700), "card": (960, 560)}
CENTER = {"split": (540, YC), "full": (540, 560), "card": (540, 1580)}
SLOTLESS = ("stamp", "caption", "flicker")


def kind(it):
    for k in ("img", "clip", "row", "grid", "title", "typed", "stamp", "flicker", "caption"):
        if k in it:
            return k
    raise SystemExit(f"plan.json: непонятная вставка {it}")


for s in SC:
    its = []
    for it in s.get("items", []):
        it = dict(it)
        it["k"] = kind(it)
        it["a"] = resolve(it.get("at"), s["t0"] + 0.1) if it.get("at") is not None else s["t0"]
        if it["k"] in ("img", "clip") and it.get("at") is not None and isinstance(it["at"], str):
            it["a"] -= 0.1   # картинка появляется за 0,1 с до слова
        it["slot"] = it.get("slot", it["k"] + str(len(its)) if it["k"] in SLOTLESS else "main")
        its.append(it)
    for j, it in enumerate(its):
        nxt = [x["a"] for x in its[j + 1:] if x["slot"] == it["slot"] and x["a"] > it["a"]]
        it["b"] = resolve(it["until"], s["t0"]) if it.get("until") is not None else (nxt[0] if nxt else s["t1"])
        it["prev"] = next((x for x in reversed(its[:j]) if x["slot"] == it["slot"]), None)
        mw, mh = MAXWH.get(s["type"], (960, 700))
        cx, cy = CENTER.get(s["type"], (540, 560))
        it["cx"], it["cy"] = it.get("x", cx), it.get("y", cy)
        k = it["k"]
        if k == "img":
            it["im"], it["plain"] = shot(it, mw, mh)
            it["ra"] = resolve(it["ring_at"], s["t0"]) if it.get("ring_at") is not None else None
            ev(it["a"], it.get("sfx", "pop"))
            if it.get("rings"):
                ev(it["ra"] if it["ra"] is not None else it["a"] + 0.2, "click")
        elif k == "clip":
            it["c"] = Clip(it["clip"], it.get("ss", 0), it.get("w", 540 if s["type"] == "split" else mw), it.get("h", 760 if s["type"] == "split" else mh), it.get("views"))
            ev(it["a"], it.get("sfx", "pop"))
        elif k == "row":
            sz, step = it.get("size", 180), it.get("step", 0.04)
            el = []
            for e in it["row"]:
                if re.search(r"\.(png|jpe?g|webp)$", e, re.I) or e.startswith("src:"):
                    el.append(tile(load_img(e), sz))
                elif emoji(e):
                    el.append(emoji(e, sz))
                else:
                    el.append(text_img(e, man(96), INK if s["type"] == "card" else WHITE))
            gap = it.get("gap", 0)
            tw = sum(x.width - (2 * SHW if x.width > sz else 0) for x in el) + gap * (len(el) - 1)
            if tw > 1000:
                gap -= (tw - 1000) / max(1, len(el) - 1)
                tw = 1000
            x, pos = it["cx"] - tw / 2, []
            for j2, x_ in enumerate(el):
                ww = x_.width - (2 * SHW if x_.width > sz else 0)
                pos.append((x + ww / 2, it["a"] + j2 * step))
                x += ww + gap
                ev(it["a"] + j2 * step, "impact" if j2 == len(el) - 1 else ("pop" if j2 % 2 == 0 else "click"))
            it["el"], it["pos"] = el, pos
        elif k == "grid":
            cw, ch = it.get("cell", [220, 380])
            cols, step = it.get("cols", 4), it.get("step", 0.05)
            cells = []
            for e in it["grid"]:
                im = load_img(e).convert("RGB")
                sc = max(cw / im.width, ch / im.height)
                im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
                x0, y0 = (im.width - cw) // 2, (im.height - ch) // 2
                cells.append(framed(rmask(im.crop((x0, y0, x0 + cw, y0 + ch)), 16), 16, op=90))
            rows = math.ceil(len(cells) / cols)
            gx, gy = cw + it.get("gap", 28), ch + it.get("gap", 28)
            it["cells"] = [(c, it["cx"] + (j2 % cols - (min(cols, len(cells)) - 1) / 2) * gx, it["cy"] + (j2 // cols - (rows - 1) / 2) * gy,
                            it["a"] + j2 * step) for j2, c in enumerate(cells)]
            for c in it["cells"]:
                ev(c[3], "gridpop")
        elif k == "title":
            it["im"] = big_text(it["title"], it.get("size", 190), col=INK if s["type"] == "card" else WHITE)
            ev(it["a"], it.get("sfx", "impact"))
        elif k == "typed":
            n = sum(len(x) for x in it["typed"])
            for c in range(0, n, 3):
                ev(it["a"] + c * 2 / FPS, "tick")
        elif k == "stamp":
            it["im"] = stamp(it["stamp"], it.get("size", 64))
            it["cx"], it["cy"] = it.get("x", 800), it.get("y", 300)
            ev(it["a"], it.get("sfx", "stamp"))
        elif k == "flicker":
            fw, fh = it.get("w", 620), it.get("h", 620)
            it["ims"] = [fit(load_img(e), fw, fh) for e in it["flicker"]]
            if s["type"] == "split" and "y" not in it:
                it["cy"] = YC
    s["its"] = its
    if s["type"] == "final":
        cl = s.get("cloud", {})
        s["cw"] = {}
        for key, v in cl.items():
            big = key == "big"
            im = big_text(v["text"], 260, 860, CREAM) if big else text_img(v["text"], man(54, "SemiBold"), CREAM)
            ta = resolve(v.get("at"), s["t0"]) if v.get("at") is not None else s["t0"]
            s["cw"][key] = (im, ta)
            ev(ta, v.get("sfx", "impact" if big else "pop"))

# паузы-вставки с чужими роликами: голос стоит, ролики идут со своим звуком
INS = []
for g in plan.get("inserts", []):
    at = resolve(g["at"])
    clips = g["clips"][:4]
    n = len(clips)
    cw, ch = (500, 888) if n > 2 else (480, 852)
    pos = [(W / 4 + 5, 488), (3 * W / 4 - 5, 488), (W / 4 + 5, 1432), (3 * W / 4 - 5, 1432)] if n > 2 else [(W / 4 + 5, 960), (3 * W / 4 - 5, 960)]
    INS.append(dict(at=at, dur=float(g["dur"]), caps=g.get("caps", []),
                    clips=[dict(c, show=float(c.get("show", 0)), C=Clip(c["path"], c.get("ss", 0), cw, ch, c.get("views")), xy=pos[i])
                           for i, c in enumerate(clips)]))
INS.sort(key=lambda g: g["at"])


def out_t(t):
    return t + sum(g["dur"] for g in INS if g["at"] <= t + 1e-6)


TOTAL = DUR + sum(g["dur"] for g in INS)
NOUT = int(round(TOTAL * FPS))
BOUNDS = [int(round(out_t(s["t0"]) * FPS)) for s in SC[1:]]
for g in INS:
    o = int(round(out_t(g["at"] - 1e-3) * FPS))
    BOUNDS += [o, o + int(round(g["dur"] * FPS))]

SCRIM = Image.new("L", (1, H))
SCRIM.putdata([int(255 * 0.8 * min(1, max(0, (y - 950) / 450)) ** 1.1) for y in range(H)])
SCRIM = Image.merge("RGBA", [Image.new("L", (W, H), 0)] * 3 + [SCRIM.resize((W, H))])
DARK = Image.new("RGBA", (W, H), (0, 0, 0, 90))


def scene_at(t):
    for s in SC:
        if s["t0"] <= t < s["t1"]:
            return s
    return SC[-1]


def face_card(f):
    x, y, w, h = plan.get("card_box", [5, 150, 900, 1600])
    c = f.crop((x, y, x + w, y + h)).resize((CARD_W, CARD_H), Image.BILINEAR)
    return framed(rmask(c, 26), 26, op=70)


def draw_items(fr, s, t):
    cap = None
    for it in s["its"]:
        if not (it["a"] <= t < it["b"]):
            continue
        k, cx, cy = it["k"], it["cx"], it["cy"]
        pv = it["prev"]
        if it.get("over") and pv is not None and pv.get("im") is not None:
            put(fr, pv["im"], cx - pv["im"].width / 2, cy - pv["im"].height / 2, 0.35)
        if k == "img":
            im = it["plain"] if (it["plain"] is not None and t < it["ra"]) else it["im"]
            if s["type"] == "card":
                sail(fr, im, cx - im.width / 2, cy - im.height / 2, it["a"], t, frm=900, amp=-90, drift=4)
            else:
                pop(fr, im, cx, cy, it["a"], t)
        elif k == "clip":
            im = it["c"].frame(t - it["a"])
            if im is not None:
                pop(fr, im, cx, cy, it["a"], t)
        elif k == "row":
            for im, (x, ta) in zip(it["el"], it["pos"]):
                pop(fr, im, x, cy, ta, t)
        elif k == "grid":
            for im, x, y, ta in it["cells"]:
                pop(fr, im, x, y, ta, t)
        elif k == "title":
            pop(fr, it["im"], cx, cy, it["a"], t)
        elif k == "typed":
            fr.alpha_composite(typed(it["typed"], t - it["a"]), (0, int(cy) - 230))
        elif k == "stamp":
            fi = int((t - it["a"]) * FPS)
            sc = max(1.0, 1.6 - 0.2 * fi)
            im = it["im"] if sc == 1 else it["im"].resize((int(it["im"].width * sc), int(it["im"].height * sc)), Image.BILINEAR)
            put(fr, im, cx - im.width / 2, cy - im.height / 2)
        elif k == "flicker":
            im = it["ims"][int((t - it["a"]) * FPS) // it.get("every", 3) % len(it["ims"])]
            put(fr, im, cx - im.width / 2, cy - im.height / 2, it.get("alpha", 1.0))
        elif k == "caption":
            cap = it["caption"]
    return cap


def compose(t, f, av):
    """Кадр в момент t (время ролика без вставок), f – кадр лица 1080×1920."""
    s = scene_at(t)
    typ = s["type"]
    if typ in ("full", "final"):
        if s is SC[0] and plan.get("intro", True) and t < 12 / FPS:
            fi = int(t * FPS)
            fr = zoom(f, 1.10 - 0.10 * fi / 12).filter(ImageFilter.GaussianBlur(36 * (1 - fi / 12))).convert("RGBA")
        else:
            z = 1.0 if typ == "final" or not s.get("punch", True) or int((t - s["t0"]) / 1.6) % 2 == 0 else 1.08
            fr = zoom(f, z).convert("RGBA")
        if typ == "full" and any(it["k"] in ("title", "typed", "img", "clip", "row", "grid") and it["a"] <= t < it["b"] for it in s["its"]):
            fr.alpha_composite(DARK)
        theme = "dark"
    elif typ == "split":
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        y0 = plan.get("split_y0", 470)
        fr.paste(f.crop((0, y0, W, y0 + 960)), (0, 960))
        theme = "dark"
    elif typ == "card":
        fr = Image.new("RGBA", (W, H), WHITE + (255,))
        sail(fr, face_card(f), CARD_X - SHW, CARD_Y - SHW, s["t0"], t)
        theme = "light"
    else:
        raise SystemExit(f"plan.json: неизвестный тип сцены {typ}")
    cap = draw_items(fr, s, t)
    if typ == "final":
        fr.alpha_composite(SCRIM)
        cw = s["cw"]
        if "big" in cw:
            big = cw["big"][0]
            bx, by = (W - big.width) // 2, s.get("cloud_y", 1300)
            pos = {"big": (bx, by)}
            for key in ("tl", "tr", "bl", "br"):
                if key in cw:
                    im = cw[key][0]
                    x = bx if key[1] == "l" else bx + big.width - im.width
                    y = by - im.height - 22 if key[0] == "t" else by + big.height + 20
                    pos[key] = (x, y)
            for key, (im, ta) in cw.items():
                j = int((t - ta) * FPS + 1e-6)
                if t < ta:
                    continue
                if key == "big" and j < 6:
                    if j in (1, 3):
                        continue
                    put(fr, im.filter(ImageFilter.GaussianBlur(max(0, 10 - j * 2))), *pos[key], 0.55 if j < 2 else 1)
                else:
                    put(fr, im.filter(ImageFilter.GaussianBlur(4)) if j < 2 else im, *pos[key])
    else:
        txt = cap or cap_at(t)
        if txt and not s.get("no_subs"):
            p = pill(txt)
            if typ == "card":
                if t >= s["t0"] + 8 / FPS:
                    put(fr, p, 370 - p.width // 2, CARD_Y + CARD_H - p.height // 2)
            else:
                put(fr, p, (W - p.width) // 2, PILL_Y[typ] - p.height // 2)
    fr.alpha_composite(HEADERS[theme][0] if av is None else header(theme, av), (0, 160 - 37))
    return fr


def insert_frame(g, ti):
    fr = Image.new("RGBA", (W, H), (12, 12, 12, 255))
    for c in g["clips"]:
        if ti >= c["show"]:
            pop(fr, c["C"].frame(ti - c["show"]), c["xy"][0], c["xy"][1], c["show"], ti)
    for a, b, txt in g["caps"]:
        if a <= ti < b:
            p = pill(txt)
            put(fr, p, (W - p.width) // 2, 960 - p.height // 2)
    return fr


def frame_at(fi, src_frame):
    """Кадр номер fi готового ролика. src_frame(t) отдаёт кадр лица на время t."""
    to = fi / FPS
    acc = 0.0
    for g in INS:
        o = g["at"] + acc
        if o <= to < o + g["dur"]:
            fr = insert_frame(g, to - o)
            break
        if to >= o + g["dur"]:
            acc += g["dur"]
    else:
        t = to - acc
        fr = compose(t, src_frame(t), None)
    for bf in BOUNDS:
        d = fi - bf
        if -3 <= d < 3:
            fr = whip(fr, d)
    return fr.convert("RGB")


AV = round_av(52)
HEADERS = {th: (header(th, AV),) for th in ("dark", "light")}


# ---------- звук ----------
SR = 48000
_rng = np.random.default_rng(7)


def _rd(p, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"]
    if a is not None:
        cmd += ["-ss", f"{a:.3f}"]
    if b is not None:
        cmd += ["-t", f"{b - (a or 0):.3f}"]
    cmd += ["-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "bp", fs=SR, output="sos"), x)


def _sfx(k):
    L = lambda s: int(s * SR)
    tt = lambda n: np.arange(n) / SR
    if k in ("whoosh", "whip"):
        n = L(0.38 if k == "whoosh" else 0.24)
        x = _bp(_rng.standard_normal(n), 400 if k == "whoosh" else 900, 2600 if k == "whoosh" else 5000)
        x *= np.sin(np.pi * np.arange(n) / n) ** (1.5 if k == "whoosh" else 3)
    elif k in ("pop", "gridpop"):
        n = L(0.12)
        f0 = 900 if k == "pop" else 1300
        x = np.sin(2 * np.pi * (f0 - 500 * tt(n) / 0.12) * tt(n)) * np.exp(-tt(n) * 35)
    elif k in ("click", "tick"):
        n = L(0.03 if k == "click" else 0.02)
        x = _bp(_rng.standard_normal(n), 2000, 9000) * np.exp(-tt(n) * (250 if k == "click" else 400))
    elif k == "impact":
        n = L(0.6)
        x = np.sin(2 * np.pi * (50 + 60 * np.exp(-tt(n) * 20)) * tt(n)) * np.exp(-tt(n) * 6) + _bp(_rng.standard_normal(n), 80, 800) * np.exp(-tt(n) * 25) * 0.5
    elif k == "stamp":
        n = L(0.35)
        x = np.sin(2 * np.pi * 90 * tt(n)) * np.exp(-tt(n) * 14) + _bp(_rng.standard_normal(n), 100, 1500) * np.exp(-tt(n) * 40)
    elif k == "ding":
        n = L(0.9)
        x = (np.sin(2 * np.pi * 1320 * tt(n)) + 0.6 * np.sin(2 * np.pi * 1760 * tt(n))) * np.exp(-tt(n) * 5)
    else:
        raise SystemExit(f"неизвестный звук {k}")
    x = np.repeat(x[:, None], 2, 1).astype(np.float32)
    return x / max(1e-6, np.abs(x).max())


VOL = {"whoosh": 0.30, "whip": 0.32, "pop": 0.30, "gridpop": 0.22, "click": 0.40, "tick": 0.18, "ding": 0.25, "impact": 0.38, "stamp": 0.45}


def sfx(k):
    own = plan.get("sfx", {}).get(k)
    x = _rd(P(own))[:int(1.5 * SR)] if own else _sfx(k)
    return x / max(1e-6, np.abs(x).max()) * VOL[k]


def music(N):
    from scipy.signal import butter, sosfilt
    beat = 60 / 96
    mus = np.zeros(N, np.float32)
    dur = N / SR
    for i in range(int(dur / beat) + 1):
        st = int(i * beat * SR)
        n = min(int(0.35 * SR), N - st)
        if n <= 0:
            break
        tt = np.arange(n) / SR
        mus[st:st + n] += np.sin(2 * np.pi * (48 + 70 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9) * 0.9
        hs, hl = int((i * beat + beat / 2) * SR), int(0.05 * SR)
        if hs + hl < N:
            mus[hs:hs + hl] += _rng.standard_normal(hl) * np.exp(-np.arange(hl) / SR * 90) * 0.12
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    pad = np.zeros(N, np.float32)
    bar = beat * 4
    for i in range(int(dur / bar) + 1):
        st, en = int(i * bar * SR), min(N, int((i + 1) * bar * SR))
        if en <= st:
            break
        tt = np.arange(en - st) / SR
        for m in chords[i % 4]:
            fq = 440 * 2 ** ((m - 69) / 12)
            pad[st:en] += (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(4 * np.pi * fq * tt)) * 0.18
        pad[st:en] *= np.minimum(1, np.minimum(tt / 0.4, (tt[-1] - tt + 1e-3) / 0.4))
    pad = sosfilt(butter(2, 1200, "lp", fs=SR, output="sos"), pad)
    mus = mus + pad
    mus /= np.abs(mus).max()
    m = np.repeat(mus[:, None], 2, 1) * 0.085
    fd = int(0.6 * SR)
    m[-fd:] *= np.linspace(1, 0, fd)[:, None]
    return m


def audio(out_wav):
    v = _rd(VIDEO)
    v = np.pad(v, ((0, max(0, int(DUR * SR) - len(v))), (0, 0)))[:int(DUR * SR)]
    v *= 0.9 / max(1e-6, np.abs(v).max())
    fd = int(0.01 * SR)
    parts, last = [], 0
    for g in INS:   # голос встаёт на паузу на время вставки
        ci = int(g["at"] * SR)
        a = v[last:ci].copy()
        if len(a) > fd:
            a[-fd:] *= np.linspace(1, 0, fd)[:, None]
        parts += [a, np.zeros((int(g["dur"] * SR), 2), np.float32)]
        last = ci
    b = v[last:].copy()
    if last and len(b) > fd:
        b[:fd] *= np.linspace(0, 1, fd)[:, None]
    parts.append(b)
    N = int(TOTAL * SR)
    v = np.concatenate(parts)[:N]
    v = np.pad(v, ((0, N - len(v)), (0, 0)))
    acc = 0.0
    for g in INS:   # чужие ролики своим звуком, по громкости как голос
        o = g["at"] + acc
        for c in g["clips"]:
            if not c.get("sound"):
                continue
            a0, a1 = c["sound"]
            x = _rd(P(c["path"]), a0, a1)
            x *= 0.8 / max(1e-6, np.abs(x).max())
            f2 = min(len(x) // 2, int(0.015 * SR))
            x[:f2] *= np.linspace(0, 1, f2)[:, None]
            x[-f2:] *= np.linspace(1, 0, f2)[:, None]
            s0 = int((o + c["show"]) * SR)
            v[s0:s0 + len(x)] += x[:max(0, N - s0)]
        EV.extend([(round(g["at"] - 0.05, 3), "whip")])
        for c in g["clips"][1:]:
            EV.append(("ins", o + c["show"], "gridpop"))
        acc += g["dur"]
    mix = v + (music(N) if plan.get("music", True) else 0)
    sx = np.zeros((N, 2), np.float32)
    cache = {}
    for e in EV:
        if e[0] == "ins":
            tm, k = e[1], e[2]
        else:
            tm, k = out_t(e[0]), e[1]
        if k not in cache:
            cache[k] = sfx(k)
        x = cache[k]
        s0 = max(0, int(tm * SR))
        e0 = min(N, s0 + len(x))
        if e0 > s0:
            sx[s0:e0] += x[:e0 - s0]
    acc = 0.0
    for g in INS:   # хлыст на выходе из вставки
        o = g["at"] + acc + g["dur"]
        x = cache.get("whip") if "whip" in cache else sfx("whip")
        s0 = int((o - 0.05) * SR)
        e0 = min(N, s0 + len(x))
        sx[s0:e0] += x[:e0 - s0]
        acc += g["dur"]
    mix = mix + sx
    mix *= min(1, 0.94 / np.abs(mix).max())
    raw = str(ROOT / "premier_mix_raw.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", raw],
                   input=mix.astype(np.float32).tobytes(), check=True)
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", str(SR), out_wav], check=True)
    os.remove(raw)


# ---------- запуск ----------
def main():
    if FRAMES:
        d = ROOT / "check"
        d.mkdir(exist_ok=True)
        for t in FRAMES:
            fi = min(NOUT - 1, int(round(t * FPS)))
            im = frame_at(fi, face_at)
            p = d / f"premier_{t:05.2f}.jpg"
            im.save(p, quality=88)
            print(p)
        return
    vid = str(ROOT / "premier_video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", vid], stdin=subprocess.PIPE)
    face = Face()
    st = {"n": -1, "f": None}

    def src(t):   # лицо читается по порядку: кадр с номером round(t·25)
        k = int(round(t * FPS))
        while st["n"] < k:
            st["f"] = face.read()
            st["n"] += 1
        return st["f"]

    for fi in range(NOUT):
        enc.stdin.write(frame_at(fi, src).tobytes())
        if fi % 125 == 0:
            print(f"кадр {fi}/{NOUT}", flush=True)
    enc.stdin.close()
    enc.wait()
    face.p.kill()
    wav = str(ROOT / "premier_mix.wav")
    audio(wav)
    out = str(ROOT / plan.get("out", "final.mp4"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(vid)
    os.remove(wav)
    print(f"Готово: {out}, {TOTAL:.1f} с")


if __name__ == "__main__":
    main()
