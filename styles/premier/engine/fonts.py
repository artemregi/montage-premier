"""Шрифты стиля Premier. Пути не зависят от папки, из которой запущен движок.
Helvetica Neue Condensed Black есть только на Mac (HelveticaNeue.ttc, index 9).
На Windows и Linux вместо неё Oswald Bold из styles/premier/fonts: тоже узкий и жирный, разница видна только рядом."""
import os
from pathlib import Path
from PIL import ImageFont

def _fonts_dir():
    # движок лежит в styles/premier/engine или скопирован в папку проекта: ищем styles/premier/fonts выше
    here = Path(__file__).resolve()
    for d in here.parents:
        for c in (d / "fonts", d / "styles" / "premier" / "fonts"):
            if (c / "Manrope.ttf").exists():
                return c
    raise SystemExit("Не найден styles/premier/fonts/Manrope.ttf")


FONTS = _fonts_dir()
MAN = str(FONTS / "Manrope.ttf")
_HN_MAC = "/System/Library/Fonts/HelveticaNeue.ttc"
_SERIF_MAC = "/System/Library/Fonts/NewYork.ttf"
HN = _HN_MAC if os.path.exists(_HN_MAC) else str(FONTS / "Oswald.ttf")
SERIF = _SERIF_MAC if os.path.exists(_SERIF_MAC) else MAN


def hn(sz):
    if HN == _HN_MAC:
        return ImageFont.truetype(HN, sz, index=9)
    f = ImageFont.truetype(HN, sz)
    try:
        f.set_variation_by_name("Bold")
    except Exception:
        pass
    return f
