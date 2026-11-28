"""ЭТАЛОН ДЛЯ ЧТЕНИЯ, не для запуска. Так вручную собран ролик etalon/premier_etalon.mp4: каждая вставка
нарисована кодом под конкретную фразу. Для своих роликов есть styles/premier/reel.py + plan.json.
Личных файлов автора в репозитории нет: assets/ban_screen.png, new_profile.png, old_profile_now.png, avatar.jpg,
avatar_clip.mp4, library/, sfx/ и work/ подставь свои, если хочешь запустить. Отсюда удобно брать приёмы:
ig_ban, threads_post, shot+tag (ДО/ПОСЛЕ), Clip с просмотрами, typed_title, cloud_word.

06 «Claude реально убил мой Instagram». Часть 1. Стиль premier_kit (цифры/цвета/шрифты/тайминги из edit_20261126_3654).
   python3 build.py            -> final_premier.mp4
   СЕЙЧАС ЧЕРНОВИК: лицо = кадры IMG_3654 без звука (FACE), голос = macOS say (work/voice.wav, make_voice.py).
   Когда Артём запишет дубль: cut.py по его файлу -> work/cut.mov + work/words.json, FACE = VOICE = 'work/cut.mov'."""
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, 'engine'); import ui

FACE = VOICE = 'work/cut.mov'  # запись IMG_3665, нарезка cut.py
FPS = 25; W, H = 1080, 1920
D = json.load(open('work/words.json')); DUR = D['dur']; NF = int(DUR * FPS); WORDS = D['words']
SEG_T = np.cumsum([0] + [e - s for s, e in D['segs']])[:-1]
from fonts import HN, MAN, hn
CREAM = (239, 233, 221); BLUE = (11, 21, 168); RED = (226, 38, 43); INK = (17, 17, 17); GREY = (150, 150, 150)
def man(sz, wt='ExtraBold'):
    f = ImageFont.truetype(MAN, sz); f.set_variation_by_name(wt); return f
def T(word, n=1):
    k = 0
    for w in WORDS:
        if w['text'].lower().strip('.,?!:«»').startswith(word.lower()):
            k += 1
            if k == n: return w['start']
    raise KeyError(word)

# ---------- времена ----------
F_T = [0.0, 0.04, 0.08, 0.12, 0.16]  # формула собирается с первого кадра
# вставка после «все утверждают,»: Артём на паузе, сетка чужих роликов со своим звуком
INS_T = 4.38  # минимум громкости между «утверждают» и «что»
# (файл, начало звука, конец звука или None = без звука, когда появляется в сетке, просмотры)
INS_CL = [('dl/a/DeeXr98vJKw.mp4', 0.0, 1.63, 0.0, '236 тыс.'), ('dl/c/Da5v_ozAkBZ.mp4', 0.3, None, 0.35, '575 тыс.'),
          ('dl/c/DY7RcfYoMxa.mp4', 0.3, None, 0.7, '597 тыс.'), ('dl/b/Df7ya-SoAad.mp4', 3.80, 5.72, 1.72, '185 тыс.')]
INS_CAP = [(0.0, 1.72, 'Claude just killed Instagram'), (1.72, 3.64, 'он сам будет вести весь аккаунт')]
G = 3.64; GF = int(round(G * FPS)); INS_F = int(round(INS_T * FPS))
T_NESM = T('Несмотря'); T_UTV = T('утверждают'); T_KLASS = T('классная'); T_BLOK = T('блокировке'); T_20 = T('20')
T_KST = T('Кстати'); T_3 = T('3', 1); T_CHTO = T('Как')
TITLE = ['ЧТО ОН СДЕЛАЛ', 'ЗА 3 МИНУТЫ?']; TITLE_N = sum(len(l) for l in TITLE)
T_OTDAL = T('Сначала'); T_L1 = T('писать'); T_L2 = T('залетать'); T_L3 = T('монтаж')
T_ZAV = T('Затем', 1); T_LIC = T('лицом'); T_10 = T('10'); T_5 = T('5')
T_IVSE = [w['start'] for w in WORDS if w['start'] < T('шло')][-2]; T_MOM = T('момента'); T_VDRUG = T('Вдруг'); T_ROL = T('ролики', 1); T_NOL = T('ноль'); T_12 = T('12')
T_ZAT2 = T('Затем', 2); T_TRI = T('три', 1); T_PAUZ = T('паузы'); T_TRI2 = T('три', 2); T_VOT = T('вот', 2); T_UVED = T('уведомление')
T_KOR = T('Короче'); T_AKK = T('аккаунт', 2); T_VESTI = T('вести'); T_ZNAN = T('знаниями')
T_POSM = T('Посмотрим'); T_MES = T('месяц'); T_PODP = T('Подписывайся')

# ---------- примитивы (как в 3654) ----------
SHW = 34
def text_img(txt, font, fill, pad=0, stroke=0, sfill=None):
    b = font.getbbox(txt, stroke_width=stroke)
    im = Image.new('RGBA', (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im
def shadow_box(w, h, r=26, op=60):
    im = Image.new('RGBA', (w + 2 * SHW, h + 2 * SHW), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((SHW, SHW + 10, SHW + w, SHW + h + 10), radius=r, fill=(0, 0, 0, op))
    return im.filter(ImageFilter.GaussianBlur(16))
def card(w, h, r=30, fill=(255, 255, 255)):
    im = shadow_box(w, h, r); ImageDraw.Draw(im).rounded_rectangle((SHW, SHW, SHW + w, SHW + h), radius=r, fill=fill + (255,))
    return im
def put(fr, im, x, y, al=1.0):
    if al < 1:
        im = im.copy(); a = im.getchannel('A').point(lambda v: int(v * al)); im.putalpha(a)
    fr.alpha_composite(im, (int(round(x)), int(round(y)))) if x >= 0 and y >= 0 and x + im.width <= fr.width and y + im.height <= fr.height \
        else fr.paste(im, (int(round(x)), int(round(y))), im)
def pop(fr, im, cx, cy, t0, t, t1=None):
    if t < t0 or (t1 is not None and t >= t1): return
    fi = int((t - t0) * FPS + 1e-6); al = 1.0
    if t1 is not None:
        fo = int((t1 - t) * FPS + 1e-6)
        if fo < 3: al = (fo + 1) / 4
    if fi < 5:
        sc = 0.86 + 0.028 * fi; j = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        if fi < 2: j = j.filter(ImageFilter.GaussianBlur(3))
        al *= min(1, 0.4 + fi * 0.2); im = j
    put(fr, im, cx - im.width / 2, cy - im.height / 2, al)
def rmask(im, r):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    im = im.convert('RGBA'); im.putalpha(m); return im

# ---------- иконки ----------
def ig_glyph(sz, col=INK):
    s = sz * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(s * 0.09)
    d.rounded_rectangle((w // 2, w // 2, s - w // 2, s - w // 2), radius=int(s * 0.28), outline=col, width=w)
    r = s * 0.22; d.ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), outline=col, width=w)
    q = s * 0.06; d.ellipse((s * 0.74 - q, s * 0.26 - q, s * 0.74 + q, s * 0.26 + q), fill=col)
    return im.resize((sz, sz), Image.LANCZOS)
def threads_glyph(sz, col=INK):
    s = sz * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(s * 0.1)
    d.arc((s * 0.1, s * 0.06, s * 0.9, s * 0.94), 300, 230, fill=col, width=w)
    d.ellipse((s * 0.33, s * 0.4, s * 0.67, s * 0.66), outline=col, width=w)
    return im.resize((sz, sz), Image.LANCZOS)
def tile(glyph, sz=200):
    im = card(sz, sz, r=44); im.alpha_composite(glyph, (SHW + (sz - glyph.width) // 2, SHW + (sz - glyph.height) // 2)); return im
POOP = Image.open('assets/poop.png').crop((10, 10, 170, 170))
def round_av(sz):
    c = Image.open('assets/avatar.jpg').convert('RGB').resize((sz, sz), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (sz * 4, sz * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255); c.putalpha(m.resize((sz, sz), Image.LANCZOS)); return c
def grey_av(sz):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((0, 0, sz - 1, sz - 1), fill=(200, 200, 200)); return im

# ---------- вставки ----------
def formula(t):
    """Claude + Instagram = 💩 в один ряд, три одинаковые плитки (W x 900)"""
    fr = Image.new('RGBA', (W, 900), (0, 0, 0, 0)); C = (255, 255, 255); y = 470
    items = [(F_T[0], tile(ui.spark(120), 180), 225, y), (F_T[1], text_img('+', man(96), C), 383, y),
             (F_T[2], tile(ig_glyph(116), 180), 540, y), (F_T[3], text_img('=', man(96), C), 697, y),
             (F_T[4], tile(POOP.resize((128, 128), Image.LANCZOS), 180), 855, y)]
    for t0, im, x, y in items: pop(fr, im, x, y, t0, t)
    return fr
def ig_ban(w=860, handle='tyomavtemu', note='Ваш аккаунт заблокирован', sub='Аккаунт и все публикации скрыты.'):
    h = 470; im = card(w, h, r=30); d = ImageDraw.Draw(im); ox, oy = SHW, SHW
    g = ig_glyph(86); im.alpha_composite(g, (ox + (w - 86) // 2, oy + 44))
    f = man(50); d.text((ox + (w - d.textlength(note, font=f)) / 2, oy + 160), note, font=f, fill=INK)
    f2 = man(30, 'Medium'); d.text((ox + (w - d.textlength(sub, font=f2)) / 2, oy + 236), sub, font=f2, fill=(110, 110, 110))
    f3 = man(30, 'Bold'); s = '@' + handle; d.text((ox + (w - d.textlength(s, font=f3)) / 2, oy + 290), s, font=f3, fill=INK)
    ui.button(d, (ox + w // 2 - 230, oy + 360, ox + w // 2 + 230, oy + 434), 'Обжаловать', dark=False, f=man(30, 'SemiBold'))
    return im
def stamp(txt, sz=64, col=RED, rot=-8):
    x = text_img(txt, man(sz), col)
    b = Image.new('RGBA', (x.width + 40, x.height + 30), (0, 0, 0, 0)); ImageDraw.Draw(b).rounded_rectangle((0, 0, b.width - 1, b.height - 1), radius=12, outline=col, width=7)
    b.alpha_composite(x, (20, 15)); return b.rotate(rot, expand=True, resample=Image.BICUBIC)
def stamp_at(fr, st, cx, cy, t0, t):
    if t < t0: return
    fi = int((t - t0) * FPS); s = max(1.0, 1.6 - 0.15 * fi)
    im = st.resize((int(st.width * s), int(st.height * s)), Image.BILINEAR) if s > 1 else st
    put(fr, im, cx - im.width / 2, cy - im.height / 2)
def checklist(t):
    """окно Claude: что я ему отдал"""
    w, h = 900, 470; im, d, ox, oy = ui.window(w, h, title='Claude')
    rows = [(T_L1, 'Пишет сценарии'), (T_L2, 'Видео залетают'), (T_L3, 'Монтирует')]
    d.text((ox + 50, oy + 34), 'Instagram: веду сам', font=man(40), fill=INK)
    for i, (t0, s) in enumerate(rows):
        if t < t0: continue
        y = oy + 120 + i * 92; k = min(1, (t - t0) * FPS / 4)
        d.rounded_rectangle((ox + 40, y, ox + w - 40, y + 76), radius=16, fill=(255, 255, 255), outline=ui.LINE, width=2)
        ui.check(d, ox + 84, y + 38, 20) if k >= 1 else d.ellipse((ox + 64, y + 18, ox + 104, y + 58), outline=ui.LINE, width=3)
        d.text((ox + 124, y + 17), s, font=man(36, 'SemiBold'), fill=INK)
    return im
def reels_grid(t):
    """12 пробных роликов, под каждым 0"""
    cols, rows, tw, th, g = 4, 3, 190, 250, 16; w = cols * tw + (cols - 1) * g + 80; h = rows * th + (rows - 1) * g + 190
    im = card(w, h, r=30); d = ImageDraw.Draw(im); ox, oy = SHW + 40, SHW + 40
    d.text((ox, oy), 'Пробные ролики', font=man(42), fill=INK)
    n12 = '12 подряд'; f = man(42); d.text((SHW + w - 40 - d.textlength(n12, font=f), oy), n12, font=f, fill=RED if t >= T_12 else INK)
    for i in range(12):
        st = T_ROL - 0.2 + i * 0.05
        if t < st: continue
        x = ox + (i % cols) * (tw + g); y = oy + 90 + (i // cols) * (th + g)
        d.rounded_rectangle((x, y, x + tw, y + th), radius=14, fill=(60 + (i * 7) % 30, 60 + (i * 7) % 30, 62 + (i * 7) % 30))
        tri = [(x + 22, y + th - 52), (x + 22, y + th - 22), (x + 48, y + th - 37)]; zc = RED if t >= T_NOL + i * 0.03 else (255, 255, 255)
        d.polygon(tri, fill=(255, 255, 255)); d.text((x + 60, y + th - 62), '0', font=man(40), fill=zc)
    return im
def threads_post(handle='tyomavtemu', ago='1 мин'):
    w, h = 860, 210; im = card(w, h, r=26); d = ImageDraw.Draw(im); ox, oy = SHW + 30, SHW + 28
    im.alpha_composite(grey_av(64), (ox, oy)); d.text((ox + 84, oy + 4), handle, font=man(30, 'Bold'), fill=INK)
    d.text((ox + 84 + d.textlength(handle, font=man(30, 'Bold')) + 16, oy + 6), ago, font=man(28, 'Medium'), fill=GREY)
    im.alpha_composite(threads_glyph(40), (SHW + w - 70, oy + 6))
    for i, L in enumerate((640, 700, 420)):
        d.rounded_rectangle((ox + 84, oy + 64 + i * 34, ox + 84 + L, oy + 84 + i * 34), radius=10, fill=(222, 222, 222))
    return im
def views_19():
    """ролик старого аккаунта. ЗАГЛУШКА: заменить скриншотом ролика 1,9 млн, нет скрина - фразу убрать"""
    w, h = 620, 200; im = card(w, h); d = ImageDraw.Draw(im); x0, y0 = SHW + 50, SHW + 50
    d.polygon([(x0, y0), (x0, y0 + 96), (x0 + 82, y0 + 48)], fill=INK)
    d.text((x0 + 120, y0 - 20), '1,9 млн', font=man(92), fill=INK)
    d.text((x0 + 124, y0 + 88), 'просмотров', font=man(32, 'SemiBold'), fill=(110, 110, 110))
    return im
def chip(txt, ok=None, dark=False):
    f = man(46, 'Bold'); tx = text_img(txt, f, (255, 255, 255) if dark else INK); pad = 64 if ok is not None else 0
    w, h = tx.width + 70 + pad, 96; im = card(w, h, r=48, fill=INK if dark else (255, 255, 255)); d = ImageDraw.Draw(im)
    im.alpha_composite(tx, (SHW + 35 + pad, SHW + (h - tx.height) // 2))
    if ok is True: ui.check(d, SHW + 58, SHW + h // 2, 22)
    if ok is False:
        c = (SHW + 58, SHW + h // 2); d.ellipse((c[0] - 22, c[1] - 22, c[0] + 22, c[1] + 22), fill=RED)
        d.line((c[0] - 9, c[1] - 9, c[0] + 9, c[1] + 9), fill=(255, 255, 255), width=5); d.line((c[0] - 9, c[1] + 9, c[0] + 9, c[1] - 9), fill=(255, 255, 255), width=5)
    return im
def publish_btn(press):
    w, h = 620, 130; im = shadow_box(w, h, r=30, op=80); d = ImageDraw.Draw(im)
    d.rounded_rectangle((SHW, SHW, SHW + w, SHW + h), radius=30, fill=(40, 40, 40) if press else INK)
    f = man(52); s = 'Опубликовать'; d.text((SHW + (w - d.textlength(s, font=f)) / 2, SHW + 30), s, font=f, fill=(255, 255, 255))
    return im
def new_profile(t):
    w, h = 900, 520; im = card(w, h, r=30); d = ImageDraw.Draw(im); ox, oy = SHW + 50, SHW + 50
    im.alpha_composite(round_av(150), (ox, oy + 10))
    d.text((ox + 190, oy + 20), 'artyom_novikov__', font=man(40), fill=INK)
    for i, (n, lab) in enumerate([('0', 'публикаций'), ('0', 'подписчиков'), ('0', 'подписок')]):
        x = ox + 190 + i * 210; col = RED if (i == 1 and t >= T_AKK) else INK
        d.text((x, oy + 80), n, font=man(64), fill=col); d.text((x, oy + 160), lab, font=man(26, 'Medium'), fill=(110, 110, 110))
    d.text((ox, oy + 230), 'Артем Новиков', font=man(32, 'Bold'), fill=INK)
    d.rounded_rectangle((ox, oy + 300, ox + w - 100, oy + 380), radius=16, fill=(239, 239, 239)); s = 'Редактировать профиль'; f = man(30, 'SemiBold')
    d.text((ox + (w - 100 - d.textlength(s, font=f)) / 2, oy + 322), s, font=f, fill=INK)
    return im
def made_by_claude():
    tx = text_img('Claude + мои знания', man(44, 'Bold'), INK); w, h = tx.width + 130, 96
    im = card(w, h, r=48); im.alpha_composite(ui.spark(52), (SHW + 34, SHW + 22)); im.alpha_composite(tx, (SHW + 100, SHW + (h - tx.height) // 2)); return im

# ---------- отрезки трендовых рилсов ----------
RW, RH = 400, 711
def load_clip(p, ss, n):
    a = ['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', p, '-frames:v', str(n), '-vf', f'fps={FPS},scale={RW}:{RH}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    b = subprocess.run(a, capture_output=True, check=True).stdout; k = RW * RH * 3
    return [rmask(Image.frombytes('RGB', (RW, RH), b[i * k:(i + 1) * k]), 28) for i in range(len(b) // k)]
def reel_card(fr_img, views):
    im = shadow_box(RW, RH, r=28, op=90); im.alpha_composite(fr_img, (SHW, SHW)); d = ImageDraw.Draw(im)
    f = man(30, 'Bold'); s = views; x, y = SHW + 22, SHW + RH - 64
    d.polygon([(x, y + 6), (x, y + 34), (x + 24, y + 20)], fill=(255, 255, 255)); d.text((x + 36, y), s, font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return im

# ---------- субтитры ----------
def chunks():
    out = []; i = 0
    ws = [(w['start'], w['end'], w['text'].strip('.,?!—-:«»')) for w in WORDS]
    while i < len(ws):
        a, b, s = ws[i]
        if i + 1 < len(ws) and len(s) + 1 + len(ws[i + 1][2]) <= 13 and not WORDS[i]['text'][-1] in '.,?!:':
            b = ws[i + 1][1]; s = s + ' ' + ws[i + 1][2]; i += 1
        out.append([a, b, s]); i += 1
    for k in range(len(out)):
        nxt = out[k + 1][0] if k + 1 < len(out) else DUR
        out[k][1] = min(max(out[k][1] + 0.25, out[k][0] + 0.3), nxt)
    return out
CAPS = chunks()
def cap_at(t):
    for a, b, s in CAPS:
        if a <= t < b: return s
_capc = {}
def cap_pill(s):
    if s not in _capc:
        t = text_img(s, man(50), (255, 255, 255)); im = Image.new('RGBA', (t.width + 30, t.height + 22), BLUE + (255,))
        im.alpha_composite(t, (15, 11)); _capc[s] = im
    return _capc[s]

# ---------- кадры лица ----------
class Src:
    def __init__(self):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', FACE, '-vf', f'fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        self.last = None
    def read(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.last = Image.frombytes('RGB', (W, H), b)
        return self.last
def zoom(im, z, cx=455, cy=900):
    if abs(z - 1) < 1e-3: return im
    cw, ch = W / z, H / z; x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
def enc(out):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                             '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                             '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)


# ---------- реальные кадры ----------
BIB = 'assets/library/'
def framed(im, r=26, op=110):
    b = shadow_box(im.width, im.height, r, op=op); b.alpha_composite(im.convert('RGBA'), (SHW, SHW)); return b
def shot(path, box=None, w=None, h=None, rings=(), rw=7, r=26):
    im = Image.open(path).convert('RGB')
    if box: im = im.crop(box)
    s = min((w or 99999) / im.width, (h or 99999) / im.height)
    d = ImageDraw.Draw(im)
    for q in rings: d.rounded_rectangle(q, radius=int(14 / s), outline=RED, width=max(2, int(rw / s)))
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    return framed(rmask(im, r), r)
def tag(im, txt):
    """подпись ДО/ПОСЛЕ на угол карточки"""
    im = im.copy(); t = text_img(txt, man(40), (255, 255, 255)); p = Image.new('RGBA', (t.width + 44, t.height + 28), INK + (255,))
    p.alpha_composite(t, (22, 14)); p = rmask(p, 14); im.alpha_composite(p, (SHW + 24, SHW + 24)); return im
class Clip:
    def __init__(s, p, ss, w, h, post=None):
        s.a = (p, ss, w, h); s.p = None; s.last = None; s.post = post
    def get(s):
        p, ss, w, h = s.a
        if s.p is None:
            s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', p, '-vf', f'fps={FPS},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        b = s.p.stdout.read(w * h * 3)
        if len(b) == w * h * 3:
            im = rmask(Image.frombytes('RGB', (w, h), b), 26); s.last = s.post(im) if s.post else framed(im)
        return s.last
def views_on(views):
    def f(im):
        d = ImageDraw.Draw(im); x, y = 22, im.height - 64
        d.polygon([(x, y + 6), (x, y + 34), (x + 24, y + 20)], fill=(255, 255, 255))
        d.text((x + 36, y), views, font=man(32, 'Bold'), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0)); return framed(im)
    return f
def cover(name, w, h, zero=None):
    im = Image.open(BIB + 'мои_ролики/' + name + '.jpg').convert('RGB'); s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS); x0 = (im.width - w) // 2; y0 = (im.height - h) // 2
    im = im.crop((x0, y0, x0 + w, y0 + h))
    if zero is not None:
        d = ImageDraw.Draw(im); d.rectangle((0, h - 70, w, h), fill=(0, 0, 0)); x, y = 16, h - 52
        d.polygon([(x, y), (x, y + 30), (x + 24, y + 15)], fill=(255, 255, 255)); d.text((x + 36, y - 12), '0', font=man(46), fill=RED if zero else (255, 255, 255))
    return framed(rmask(im, 16), 16, op=90)
THR_TXT = ['Нашёл сайт с безлимитом на Seedance 2.5, Wan 3 и Kling 4, главное забрать до 2 декабря. Кому надо – пишите, скину',
           'Безлимитные видео в Kling 4 и Seedance 2.5. Кому скинуть сайт? до 2 декабря',
           'Наткнулся на безлимит на Kling 4, Wan 3 и Seedance 2.5 в одном месте. Пишите + в комменты, скину. до 2 декабря']
def wrap(txt, f, mw):
    out, cur = [], ''
    for w in txt.split():
        if cur and f.getlength(cur + ' ' + w) > mw: out.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out + [cur]
def threads_real(txt, ring=False):
    w = 940; f = man(30, 'Medium'); L = wrap(txt, f, w - 150); h = 96 + len(L) * 40 + 24
    im = card(w, h, r=26); d = ImageDraw.Draw(im); ox, oy = SHW + 30, SHW + 24
    im.alpha_composite(round_av(62), (ox, oy)); fb = man(30, 'Bold'); d.text((ox + 82, oy + 2), 'tyomavtemu', font=fb, fill=INK)
    tx = ox + 82 + d.textlength('tyomavtemu', font=fb) + 16; tm = '24 ноя, 09:28'; d.text((tx, oy + 4), tm, font=man(28, 'Medium'), fill=GREY)
    if ring: d.rounded_rectangle((tx - 12, oy - 6, tx + d.textlength(tm, font=man(28, 'Medium')) + 12, oy + 44), radius=12, outline=RED, width=5)
    im.alpha_composite(threads_glyph(40), (SHW + w - 70, oy + 6))
    for i, s in enumerate(L): d.text((ox + 82, oy + 58 + i * 40), s, font=f, fill=INK)
    return im

# ---------- сцены: каждая фраза = реальный кадр ----------
T_AKK1 = T('аккаунт', 1); T_AFTER = T('подписчиков')
SC = [('F', 0, T_NESM - 0.1), ('TR', T_NESM - 0.1, T_BLOK - 0.1), ('BAN', T_BLOK - 0.1, T_3 - 0.1), ('A2', T_3 - 0.1, T_OTDAL - 0.1),
      ('JOB', T_OTDAL - 0.1, T_ZAV - 0.1), ('ZAV', T_ZAV - 0.1, T_IVSE - 0.1), ('A3', T_IVSE - 0.1, T_ZAT2 - 0.1),
      ('THR', T_ZAT2 - 0.1, T_VOT - 0.1), ('UV', T_VOT - 0.1, T_KOR - 0.1), ('NEW', T_KOR - 0.1, T_POSM - 0.1), ('E', T_POSM - 0.1, DUR + 1)]
TOP = ('F', 'TR', 'BAN', 'JOB', 'ZAV', 'THR', 'NEW')
def scene(t):
    for k, a, b in SC:
        if a <= t < b: return k, a
HY = 160; PW = 340; PX, PY = (W - PW) // 2, 37
def header(theme, av):
    im = Image.new('RGBA', (W, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fg = (255, 255, 255) if theme == 'dark' else INK; f = man(24, 'Medium')
    d.text((68, 42), '©2026', font=f, fill=fg); d.text((68, 70), 'reels', font=f, fill=fg)
    for i, s in enumerate(['tyoma', 'studio']):
        w = d.textlength(s, font=f); d.text((1012 - w, 42 + 28 * i), s, font=f, fill=fg)
    d.rounded_rectangle((PX, PY, PX + PW, PY + 66), radius=33, fill=(28, 26, 24, 235) if theme == 'dark' else (222, 222, 222, 255))
    f1 = man(21, 'Bold'); f2 = man(17, 'Regular'); tc = (255, 255, 255) if theme == 'dark' else INK
    d.text((PX + 72, PY + 12), 'artyom_novikov__', font=f1, fill=tc)
    tw = d.textlength('artyom_novikov__', font=f1); cx = PX + 72 + tw + 14; cy = PY + 24
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=tc); bg = (28, 26, 24) if theme == 'dark' else (222, 222, 222)
    d.line([(cx - 4, cy), (cx - 1, cy + 4), (cx + 5, cy - 4)], fill=bg, width=3)
    d.text((PX + 72, PY + 38), 'Артем Новиков', font=f2, fill=(170, 166, 160) if theme == 'dark' else (90, 90, 90))
    im.paste(av, (PX + 8, PY + 7), av); return im
def face_card(f, w=600, h=1067):
    c = f.crop((5, 150, 905, 1750)).resize((w, h), Image.BILINEAR).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=255); c.putalpha(m)
    im = shadow_box(w, h, op=70); im.alpha_composite(c, (SHW, SHW)); return im
def typed_title(t, lines):
    f = hn(150); total = sum(len(l) for l in lines); n = int(t * FPS / 2) + 1
    im = Image.new('RGBA', (W, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 20; k = n
    for l in lines:
        s = l[:max(0, min(len(l), k))]; k -= len(l)
        if s:
            tx = text_img(s, f, (255, 255, 255)); full = text_img(l, f, (255, 255, 255)); sc = min(1, 960 / full.width)
            if sc < 1: tx = tx.resize((int(tx.width * sc), int(tx.height * sc)), Image.LANCZOS)
            x0 = (W - int(full.width * sc)) // 2; im.alpha_composite(tx, (x0, y))
            if n < total or (int(t * FPS / 2) - total) in (1, 3, 5): d.rectangle((x0 - 14, y - 10, x0 + tx.width + 14, y + tx.height + 10), outline=RED, width=4)
        y += int(f.getbbox('Й')[3]) + 16
    return im
def whip(fr, d):
    a = np.asarray(fr.convert('RGB')).astype(np.float32); s = (d + 4) / 3 if d < 0 else (3 - d) / 3
    from scipy.ndimage import uniform_filter1d
    a = np.roll(uniform_filter1d(a, int(8 + s * 260), axis=1), int(s * 220 * (1 if d < 0 else -1)), axis=1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
SCRIM = Image.new('L', (1, H)); SCRIM.putdata([int(255 * 0.8 * min(1, max(0, (y - 950) / 450)) ** 1.1) for y in range(H)])
SCRIM = Image.merge('RGBA', [Image.new('L', (W, H), 0)] * 3 + [SCRIM.resize((W, H))])
def cloud_word(txt, big):
    if big:
        b = text_img(txt, hn(260), CREAM)
        if b.width > 860: b = b.resize((860, int(b.height * 860 / b.width)), Image.LANCZOS)
        return b
    return text_img(txt, man(54, 'SemiBold'), CREAM)

PREM_EV = [(F_T[0], 'pop'), (F_T[1], 'click'), (F_T[2], 'pop'), (F_T[3], 'click'), (F_T[4], 'impact')]
PREM_EV += [(a - 0.1, 'whip') for k, a, b in SC[1:]]
PREM_EV += [(T_UTV, 'pop'), (T_AKK1 - 0.1, 'pop'), (T_20, 'click'), (T_AFTER, 'stamp')]
PREM_EV += [(T_3, 'impact')] + [(T_CHTO + i * 2 / FPS, 'tick') for i in range(0, TITLE_N, 3)]
PREM_EV += [(T_L2 - 0.1, 'pop'), (T_L3 - 0.1, 'pop'), (T_L3, 'gridpop'), (T_L3 + 0.1, 'gridpop')]
PREM_EV += [(T_LIC - 0.35, 'pop')] + [(T_10 - 0.1 + i * 0.1, 'gridpop') for i in range(5)] + [(T_5, 'impact')]
PREM_EV += [(T_MOM, 'whoosh')] + [(T_VDRUG + i * 0.1, 'gridpop') for i in range(6)] + [(T_NOL, 'impact'), (T_12, 'click')]
PREM_EV += [(T_TRI, 'pop'), (T_TRI + 0.3, 'pop'), (T_PAUZ, 'stamp'), (T_TRI2, 'click')]
PREM_EV += [(T_AKK, 'click'), (T_POSM, 'pop'), (T_MES, 'impact'), (T_PODP, 'ding')]
PREM_EV = [(a + G if a >= INS_T else a, k) for a, k in PREM_EV]
PREM_EV += [(INS_T - 0.05, 'whip'), (INS_T + G - 0.05, 'whip')] + [(INS_T + c[3], 'gridpop') for c in INS_CL[1:]]

def build():
    src = Src(); e = enc('work/premier_video.mp4')
    av = round_av(52); HD = header('dark', av)
    BIG3 = text_img('3 МИНУТЫ', hn(190), (255, 255, 255)); MOM = text_img('ДО ОДНОГО МОМЕНТА', hn(118), (255, 255, 255))
    ST_PAUZ = stamp('БЕЗ ПАУЗ', 60); X5 = text_img('×5', hn(330), (255, 255, 255))
    # реальные кадры
    TCA = Clip('dl/a/DeeXr98vJKw.mp4', 0.0, 360, 640, views_on('236 тыс.')); TCB = Clip('dl/b/Df7ya-SoAad.mp4', 0.2, 360, 640, views_on('185 тыс.'))
    BANC = shot('assets/ban_screen.png', (0, 820, 1179, 1760), h=660)
    DO = tag(shot(BIB + 'мои_площадки/ig_profile_real.png', (0, 0, 1080, 700), w=980), 'ДО')
    DOZ = (shot(BIB + 'мои_площадки/ig_profile_real.png', (340, 40, 920, 200), w=980, rings=[(140, 60, 336, 108)]))
    POSLE = tag(shot('assets/old_profile_now.png', (0, 640, 860, 1120), w=980), 'ПОСЛЕ: instagram.com/tyomavtemu')
    DASH = Clip(BIB + 'видео/dash_script400.mp4', 2.0, 960, 600)
    P19 = shot(BIB + 'мои_площадки/proof_19m.png', h=660)
    TL = shot(BIB + 'моя_система/timeline.png', w=980); RL = [cover(n, 220, 380) for n in ('01', '04', '13')]
    TG = Clip(BIB + 'видео/tg_rec.mp4', 1.0, 810, 656)
    AVC = Clip('assets/avatar_clip.mp4', 2.0, 360, 640)
    C10 = [cover(n, 170, 300) for n in ('01', '02', '04', '05', '13', '18', '19', '20', '25', '27')]
    C12 = [(cover(n, 190, 250, False), cover(n, 190, 250, True)) for n in ('28', '31', '36', '37', '39', '40', '41', '42', '43', '15', '16', '22')]
    TP = [threads_real(s) for s in THR_TXT]; TPR = [threads_real(s, True) for s in THR_TXT]
    UVI = Image.open('assets/ban_screen.png').convert('RGB'); UVI = UVI.resize((W, int(UVI.height * W / UVI.width)), Image.LANCZOS).crop((0, 170, W, 170 + H))
    NEWP = shot('assets/new_profile.png', (0, 250, 860, 950), h=660)
    NEWZ = shot('assets/new_profile.png', (360, 290, 860, 460), w=980, rings=[(134, 72, 284, 152)])
    bounds = [int(round(a * FPS)) + (GF if a >= INS_T else 0) for k, a, b in SC[1:]] + [INS_F, INS_F + GF]
    CW_, CH_ = 500, 888
    ICL = [Clip(pth, a0, CW_, CH_, views_on(vw)) for pth, a0, a1, ap, vw in INS_CL]
    IPOS = [(W / 4 + 5, 488), (3 * W / 4 - 5, 488), (W / 4 + 5, 1432), (3 * W / 4 - 5, 1432)]
    CW = {'tl': cloud_word('сколько наберу', False), 'big': cloud_word('ЗА МЕСЯЦ', True), 'bl': cloud_word('подпишись', False)}
    CT = {'tl': T_POSM, 'big': T_MES, 'bl': T_PODP}
    YC = 615  # центр верхней зоны
    for fi in range(NF + GF):
        ins = INS_F <= fi < INS_F + GF
        if ins:
            ti = (fi - INS_F) / FPS; fr = Image.new('RGBA', (W, H), (12, 12, 12, 255))
            for (pth, a0, a1, ap, vw), c, (cx, cy) in zip(INS_CL, ICL, IPOS):
                if ti >= ap: pop(fr, c.get(), cx, cy, ap, ti)
            for a, b, txt in INS_CAP:
                if a <= ti < b: pp = cap_pill(txt); put(fr, pp, (W - pp.width) // 2, 960 - pp.height // 2)
            for bf in bounds:
                d = fi - bf
                if -3 <= d < 3: fr = whip(fr, d)
            e.stdin.write(fr.convert('RGB').tobytes()); continue
        t = (fi - GF if fi >= INS_F + GF else fi) / FPS
        f = src.read(); k, t0 = scene(t); pill = None
        if k in ('A2', 'A3'):
            z = 1.0 if int((t - t0) / 1.6) % 2 == 0 else 1.08
            fr = zoom(f, z).convert('RGBA')
            if k == 'A2':
                fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 90))); pill = ('c', 1250)
                if t < T_CHTO: pop(fr, BIG3, W / 2, 520, T_3, t)
                else: fr.alpha_composite(typed_title(t - T_CHTO, TITLE), (0, 330))
            else:  # до одного момента -> 12 реальных роликов по 0
                if t < T_VDRUG:
                    pill = ('c', 1250)
                    if t >= T_MOM:
                        fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 90))); m = MOM if MOM.width <= 960 else MOM.resize((960, int(MOM.height * 960 / MOM.width)), Image.LANCZOS)
                        pop(fr, m, W / 2, 520, T_MOM, t)
                else:
                    fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 150))); pill = ('c', 1330)
                    for i, (c0, c1) in enumerate(C12):
                        x = 168 + (i % 4) * 248; y = 400 + (i // 4) * 290
                        pop(fr, c1 if t >= T_NOL + i * 0.03 else c0, x, y, T_VDRUG + i * 0.05, t)
        elif k == 'UV':  # уведомление о бане на весь экран, медленный наезд
            fr = zoom(UVI, 1 + 0.05 * (t - t0) / max(0.1, T_KOR - T_VOT), 540, 760).convert('RGBA'); pill = ('c', 1760)
        elif k in TOP:
            fr = Image.new('RGBA', (W, H), (0, 0, 0, 255)); fr.paste(f.crop((0, 470, W, 1430)), (0, 960)); pill = ('c', 960)
            if k == 'F':
                fr.alpha_composite(formula(t), (0, 80))
            elif k == 'TR':
                pop(fr, TCA.get(), W / 2 - 220, YC, t0, t)
                if t >= T_UTV: pop(fr, TCB.get(), W / 2 + 220, YC, T_UTV, t)
            elif k == 'BAN':
                if t < T_AKK1 - 0.1: pop(fr, BANC, W / 2, YC, t0, t)
                elif t < T_20: pop(fr, DO, W / 2, YC, T_AKK1 - 0.1, t)
                elif t < T_AFTER: put(fr, DO, W / 2 - DO.width / 2, YC - DO.height / 2, 0.35); pop(fr, DOZ, W / 2, YC, T_20, t)
                else: pop(fr, POSLE, W / 2, YC, T_AFTER, t)
            elif k == 'JOB':
                if t < T_L2 - 0.1: pop(fr, DASH.get(), W / 2, YC, t0, t)
                elif t < T_L3 - 0.1: pop(fr, P19, W / 2, YC, T_L2 - 0.1, t)
                else:
                    for i, r in enumerate(RL): pop(fr, r, W / 2 + (i - 1) * 300, 470, T_L3 - 0.1 + i * 0.1, t)
                    pop(fr, TL, W / 2, 790, T_L3 - 0.1, t)
            elif k == 'ZAV':
                if t < T_LIC - 0.35: pop(fr, TG.get(), W / 2, YC, t0, t)
                elif t < T_10 - 0.1: pop(fr, AVC.get(), W / 2, YC, T_LIC - 0.35, t)
                else:
                    for i, c in enumerate(C10): pop(fr, c, 140 + (i % 5) * 200, 445 + (i // 5) * 330, T_10 - 0.1 + i * 0.05, t)
                    if t >= T_5: fr.alpha_composite(Image.new('RGBA', (W, 960), (0, 0, 0, 150)), (0, 0)); pop(fr, X5, W / 2, YC, T_5, t)
            elif k == 'THR':
                ys = [370, 615, 860]; st = [t0, T_TRI, T_TRI + 0.3]
                for i in range(3):
                    im = TPR[i] if t >= T_TRI2 else TP[i]; pop(fr, im, W / 2, ys[i] - 30, st[i], t)
                stamp_at(fr, ST_PAUZ, 800, 300, T_PAUZ, t)
            elif k == 'NEW':
                if t < T_AKK: pop(fr, NEWP, W / 2, YC, t0, t)
                else: put(fr, NEWP, W / 2 - NEWP.width / 2, YC - NEWP.height / 2, 0.35); pop(fr, NEWZ, W / 2, YC, T_AKK, t)
        else:  # E
            fr = f.convert('RGBA'); fr.alpha_composite(SCRIM)
            bx = (W - CW['big'].width) // 2; by = 1300
            pos = {'tl': (bx, by - CW['tl'].height - 22), 'big': (bx, by), 'bl': (bx, by + CW['big'].height + 20)}
            for key, im in CW.items():
                dt = t - CT[key]
                if dt < 0: continue
                j = int(dt * FPS)
                if key == 'big' and j < 6:
                    if j in (1, 3): continue
                    put(fr, im.filter(ImageFilter.GaussianBlur(max(0, 10 - j * 2))), *pos[key], 0.55 if j < 2 else 1)
                else: put(fr, im.filter(ImageFilter.GaussianBlur(4)) if j < 2 else im, *pos[key])
        if pill:
            s = cap_at(t)
            if s:
                p = cap_pill(s); put(fr, p, (W - p.width) // 2, pill[1] - p.height // 2)
        fr.alpha_composite(HD, (0, HY - 37))
        for bf in bounds:
            d = fi - bf
            if -3 <= d < 3: fr = whip(fr, d)
        e.stdin.write(fr.convert('RGB').tobytes())
        if fi % 100 == 0: print('premier', fi, '/', NF, flush=True)
    e.stdin.close(); e.wait(); src.p.kill()

# ---------- звук (как в 3654) ----------
SR = 48000; FX = 'assets/sfx/'
SFX = {'whoosh': ('01 Whooshes & Transitions/Small & Short Whooshes/Short Whoosh.wav', 0.30),
       'whip': ('01 Whooshes & Transitions/Whips/whip3.wav', 0.32),
       'pop': ('04 UI & Interface/Pops/pop2.wav', 0.30), 'gridpop': ('04 UI & Interface/Pops/pop4.wav', 0.22),
       'click': ('04 UI & Interface/Clicks & Buttons/Click2.wav', 0.40), 'tick': ('04 UI & Interface/Beeps & Digital Icons/icon_03.wav', 0.18),
       'ding': ('04 UI & Interface/Success & Confirm/ui-complete-243461.mp3', 0.25), 'impact': ('02 Risers & Impacts/Impacts & Hits/Impact.wav', 0.38),
       'stamp': ('02 Risers & Impacts/Impacts & Hits/Thud-2.MP3', 0.45)}
def rd(p):
    a = ['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-']
    return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def music(N):
    rng = np.random.default_rng(7); beat = 60 / 96; mus = np.zeros(N, np.float32); dur = N / SR
    for i in range(int(dur / beat) + 1):
        st = int(i * beat * SR); L = min(int(0.35 * SR), N - st)
        if L <= 0: break
        tt = np.arange(L) / SR; mus[st:st + L] += np.sin(2 * np.pi * (48 + 70 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9) * 0.9
        hs = int((i * beat + beat / 2) * SR); HLn = int(0.05 * SR)
        if hs + HLn < N: mus[hs:hs + HLn] += rng.standard_normal(HLn) * np.exp(-np.arange(HLn) / SR * 90) * 0.12
    from scipy.signal import butter, sosfilt
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]; pad = np.zeros(N, np.float32); bar = beat * 4
    for i in range(int(dur / bar) + 1):
        st = int(i * bar * SR); en = min(N, int((i + 1) * bar * SR)); tt = np.arange(en - st) / SR
        if en <= st: break
        for m in chords[i % 4]:
            fq = 440 * 2 ** ((m - 69) / 12); pad[st:en] += (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(4 * np.pi * fq * tt)) * 0.18
        pad[st:en] *= np.minimum(1, np.minimum(tt / 0.4, (tt[-1] - tt + 1e-3) / 0.4))
    pad = sosfilt(butter(2, 1200, 'lp', fs=SR, output='sos'), pad); mus = mus + pad; mus /= np.abs(mus).max()
    m = np.repeat(mus[:, None], 2, 1) * 0.085; fd = int(0.6 * SR); m[-fd:] *= np.linspace(1, 0, fd)[:, None]; return m
def audio():
    v = rd(VOICE); N = int((DUR + G) * SR); ci = int(INS_T * SR); fd = int(0.01 * SR)
    v = np.pad(v, ((0, max(0, int(DUR * SR) - len(v))), (0, 0)))[:int(DUR * SR)]
    v1, v2 = v[:ci].copy(), v[ci:].copy(); v1[-fd:] *= np.linspace(1, 0, fd)[:, None]; v2[:fd] *= np.linspace(0, 1, fd)[:, None]
    v = np.concatenate([v1, np.zeros((int(G * SR), 2), np.float32), v2])[:N]; v = np.pad(v, ((0, N - len(v)), (0, 0))); v *= 0.9 / np.abs(v).max()
    for pth, a0, a1, ap, vw in INS_CL:  # чужие ролики своим голосом, громкость под голос Артёма
        if a1 is None: continue
        x = rd(pth)[int(a0 * SR):int(a1 * SR)]; x *= 0.8 / max(1e-6, np.abs(x).max()); f2 = int(0.015 * SR)
        x[:f2] *= np.linspace(0, 1, f2)[:, None]; x[-f2:] *= np.linspace(1, 0, f2)[:, None]
        s0 = int((INS_T + ap) * SR); v[s0:s0 + len(x)] += x[:N - s0]
    mix = v + music(N); sfx = np.zeros((N, 2), np.float32); cache = {}
    for tm, k in PREM_EV:
        if k not in cache:
            x = rd(FX + SFX[k][0])[:int(1.5 * SR)]; cache[k] = x / max(1e-6, np.abs(x).max()) * SFX[k][1]
        x = cache[k]; s = max(0, int(tm * SR)); e = min(N, s + len(x)); sfx[s:e] += x[:e - s]
    mix = mix + sfx; mix *= min(1, 0.94 / np.abs(mix).max())
    raw = 'work/premier_mix_raw.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', raw], input=mix.astype(np.float32).tobytes(), check=True)
    m = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), 'work/premier_mix.wav'], check=True)
def mux():
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'work/premier_video.mp4', '-i', 'work/premier_mix.wav', '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', 'final_premier.mp4'], check=True)
    print('final_premier.mp4')

if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what == 'still':  # контрольные кадры без рендера: python3 build.py still 1.0 5.5 ...
        pass
    if what in ('video', 'all'): build()
    if what in ('audio', 'all'): audio()
    if what in ('audio', 'all', 'mux'): mux()
