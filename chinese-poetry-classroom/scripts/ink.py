"""Series artwork direction and typesetting for 1080p films and vertical covers."""
from functools import lru_cache
from pathlib import Path
from math import sin, cos, pi
from bisect import bisect_right
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from score import trim, require

W, H = 1920, 1080
INK = "#112D39"
TEAL = "#2D5158"
PAPER = "#FFF5DD"
RED = "#A33423"
GOLD = "#FFD080"
PALE = "#DEECEB"
from poetry_fonts import font, fonts, role_for, check_lesson


@lru_cache(800)
def fit(s, f, sz, width):
    return min(sz, int(sz * width / max(1, font(f, sz).getlength(s))))


def text(im, x, y, s, f="kai", sz=70, col=INK, anchor="lm", width=940, sh=False):
    if not s:
        return
    f = role_for(f, s)
    face = font(f, fit(s, f, sz, width))
    pen = ImageDraw.Draw(im)
    if sh:
        pen.text(
            (x + 1, y + 2),
            s,
            font=face,
            anchor=anchor,
            fill="#071424",
            stroke_width=2,
            stroke_fill="#11222D",
        )
    pen.text((x, y), s, font=face, anchor=anchor, fill=col)


@lru_cache(20)
def seal(chars, w=60):
    h = w if len(chars) == 1 else int(w * 1.62)
    m = Image.new("RGBA", (w * 3, h * 3))
    p = ImageDraw.Draw(m)
    for x, outline in [(0, RED), (9, "#FFD6A3")]:
        p.rounded_rectangle(
            (x, x, 3 * w - x - 1, 3 * h - x - 1), radius=13, fill=RED, outline=outline, width=3
        )
    for i, ch in enumerate(chars):
        text(m, w * 1.5, (i + 0.5) * 3 * h / len(chars), ch, sz=int(w * 2.13), col=PAPER, anchor="mm")
    return m.resize((w, h), Image.Resampling.LANCZOS)


def stroke(im, x, y, w, col):
    p = ImageDraw.Draw(im)
    r = random.Random(788)
    for n in range(12):
        a = x + r.randrange(0, 14)
        b = x + w - r.randrange(0, 21)
        h = y + r.randrange(-4, 4)
        p.line(
            [
                (int(a + (b - a) * j / 24), int(h + 2 * sin(j / 8) + r.uniform(-1.5, 1.5)))
                for j in range(25)
            ],
            fill=col,
            width=1,
        )


def badge(im, s, night=False):
    im.paste(seal(s[0], 54), (116, 90), seal(s[0], 54))
    text(im, 190, 117, s[1:], "sans", 39, PAPER if night else TEAL, sh=night)


def smooth(t):
    v = max(0.0, min(1.0, t))
    return v * v * (3 - 2 * v)


@lru_cache(10)
def tint(night, mode):
    if mode == "sub":
        a = np.linspace(0, 1, 287)
        mask = Image.fromarray((224 * a * a * (3 - 2 * a)).astype("uint8")[:, None]).resize((W, 287))
        return (Image.new("RGB", mask.size, "#031627"), mask, (0, H - 287))
    w = 1530 if mode == "read" else 1320
    a = np.linspace(1, 0, w)
    mask = Image.fromarray((225 * a * a * (3 - 2 * a)).astype("uint8")[None, :]).resize((w, H))
    return (Image.new("RGB", mask.size, "#041827" if night else "#FFF4DC"), mask, (0, 0))


def wash(im, night, mode):
    color, mask, point = tint(night, mode)
    im.paste(color, point, mask)


@lru_cache(10)
def art(path):
    with Image.open(path) as image:
        require(image.width >= 640 and image.width > image.height, f"请检查横版插画 {path.name}")
        return ImageOps.fit(image.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS)


@lru_cache(1)
def wavefront():
    y, x = np.ogrid[:H, :W]
    u = x / W
    v = y / H
    surface = (
        (1 - u) * 0.87
        + v * 0.24
        + 0.062 * np.sin(8 * v + 6 * u)
        + 0.031 * np.sin(21 * v - 5 * u)
        + 0.035 * np.cos(v * 8 - u * 14)
    )
    rng = np.random.default_rng(312)
    for step, vol in [(62, 0.029), (26, 0.013), (9, 0.007), (3, 0.004)]:
        b = Image.fromarray(rng.normal(size=(H // step, W // step)).astype("f"))
        surface += np.asarray(b.resize((W, H), Image.Resampling.BICUBIC)) * vol
    return Image.fromarray(
        (225 * (surface - surface.min()) / (surface.max() - surface.min())).astype("uint8")
    )


@lru_cache(64)
def glint(size, flat):
    x = np.linspace(-1, 1, 2 * size + 1)[None, :]
    y = np.linspace(-1, 1, 2 * flat + 1)[:, None]
    return Image.fromarray((np.maximum(0, 1 - x * x - y * y) ** 2 * 255).astype("uint8"))


def shine(im, x, y, r, ry, amt):
    mask = glint(r, ry).point([int(amt * i) for i in range(256)])
    im.paste("#FFE4A1", (int(x) - r, int(y) - ry, int(x) + r + 1, int(y) + ry + 1), mask)


def enrich(im, s, now, z):
    def point(u, v):
        return (W * (u * z + 0.68 * (1 - z)), H * (v * z + 0.49 * (1 - z)))

    if "glow" in s:
        x, y = point(*s["glow"])
        shine(im, x, y, 173, 173, 0.14 + 0.048 * sin(2.21 * now))
    if "ripple" in s:
        u, v = s["ripple"]
        for j in range(30):
            q = now * (1.4 + 0.31 * (j % 4)) + j * 4.14
            x, y = point(
                u + 0.04 * cos(j * 4.939) + 0.008 * sin(q), v + 0.14 * (j / 30 - 0.5) + 0.0026 * cos(q)
            )
            shine(im, x, y, 13 + 5 * (j % 6), 2, 0.24 + 0.19 * sin(q))
    m = s.get("motion", "light")
    if m == "river":
        p = ImageDraw.Draw(im, "RGBA")
        for j in range(18):
            f = (now * 0.24 + j * 0.47) % 1
            x, y = point(0.55 + 0.38 * ((j * 0.318) % 1) + 0.014 * f, 0.58 + 0.18 * ((j * 0.78) % 1))
            p.arc(
                (x - 55 * f, y - 10 * f, x + 55 * f, y + 10 * f),
                4,
                148,
                fill=(255, 254, 231, round(142 * sin(pi * f))),
                width=2,
            )
    if m == "petals":
        p = ImageDraw.Draw(im, "RGBA")
        for j in range(7):
            q = (now / (9 + j * 0.55) + j * 0.283) % 1
            w = 12 * q + j * 3.13
            x, y = point(
                0.96 + 0.053 * cos(2.7 * j) - 0.44 * q + 0.038 * sin(w), q + 0.043 * cos(w * 0.75)
            )
            r = 7 + j % 4
            ang = sin(w * 0.62) * 1.7
            pts = [
                (
                    x + r * 1.34 * cos(ang) * cos(a) - r * 0.57 * sin(ang) * sin(a),
                    y + r * 1.34 * sin(ang) * cos(a) + r * 0.57 * cos(ang) * sin(a),
                )
                for a in np.arange(0, 6.29, 0.52)
            ]
            p.polygon(pts, fill=(245, 164 + 5 * j, 146 + 7 * j, int(201 * sin(pi * q))))
    if m == "light":
        for j in range(10):
            x, y = point(
                0.57 + 0.392 * ((j * 0.726) % 1) + 0.02 * cos(now * 0.57 + j),
                0.15 + 0.55 * ((j * 0.135) % 1) + 0.024 * sin(0.88 * now + j),
            )
            shine(im, x, y, 6, 6, 0.14 + 0.12 * sin(1.69 * now + 11 * j))


def focus_line(im, board, focus, x, y, sz, fg, accent, night):
    width = 929
    p = board.find(focus) if focus else -1
    sz = fit(board, "kai", sz, width)
    text(im, x, y, board, "kai", sz, fg, width=width, sh=night)
    if p >= 0:
        face = font("kai", sz)
        u = x + round(face.getlength(board[:p]))
        text(im, u, y, focus, "kai", sz, accent, sh=night)
        stroke(im, u, y + sz * 0.59, round(face.getlength(focus)), accent)


class Stage:
    def __init__(self, d, media, events):
        check_lesson(d)
        self.d, self.media, self.events = d, media, events
        self.starts = [v["start"] for v in events]
        self.byid = {v["id"]: v for v in events}
        self.read = next(i for i, e in enumerate(events) if e["kind"] == "read")
        self.after = self.read + 1 + len(d["lines"])
        self.short_bounds = (self.starts[self.read], self.events[self.after - 1]["stop"] - 0.25)
        self.credits = "〔" + d["era"] + "〕" + d["author"]

    def index(self, tm):
        return max(0, bisect_right(self.starts, tm) - 1)

    def duration(self, i):
        e = self.events[i]
        if e["kind"] in ("read", "follow"):
            first = self.byid["read" if e["kind"] == "read" else "follow_1"]
            last = self.byid[e["kind"] + "_" + str(len(self.d["lines"]))]
            return first["start"], last["stop"]
        return e["start"], e["stop"]

    def base(self, i, tm):
        e = self.events[i]
        s = e["scene"]
        begin, end = self.duration(i)
        p = max(0, min(1, (tm - begin) / (end - begin)))
        layer = art(self.media / s["art"])
        if "reveal" in s:
            b = (tm - e["t"] - s.get("delay", 0)) / s.get("duration", 1.7)
            if b >= 1:
                layer = art(self.media / s["reveal"])
            elif b > 0:
                mask = wavefront().point([int(255 * smooth((255 * b - j) / 30)) for j in range(256)])
                layer = Image.composite(art(self.media / s["reveal"]), layer, mask)
        q = 0.7 * p + 0.3 * smooth(p)
        z = 1.007 + 0.078 * (q if (s.get("zoom", "in") == "in") else 1 - q)
        w = W / z
        h = H / z
        left = (W - w) * 0.68
        top = (H - h) * 0.49
        im = layer.resize((W, H), Image.Resampling.BILINEAR, box=(left, top, left + w, top + h))
        enrich(im, s, tm, z)
        return im

    @lru_cache(64)
    def typography(self, i, group):
        e = self.events[i]
        s = e["scene"]
        kind = e["kind"]
        d = self.d
        dark = s.get("night", False)
        fg = PAPER if dark else INK
        accent = GOLD if dark else RED
        faint = PALE if dark else TEAL
        lay = Image.new("RGBA", (W, H))
        if kind == "title":
            text(lay, 118, 198, d["grade"] + "　·　古诗词诵读", "song", 47, faint, sh=dark)
            sz = fit(d["title"], "brush", 205, 802)
            text(lay, 110, 439, d["title"], "brush", sz, fg, sh=dark)
            stamp = seal(d["era"][-1] + "诗", 64)
            lay.paste(stamp, (139 + int(font("brush", sz).getlength(d["title"])), 386), stamp)
            text(lay, 119, 630, self.credits, "kai", 68, fg, sh=dark)
            text(lay, 125, 800, s.get("head", ""), "song", 53, faint, sh=dark)
        elif kind == "card":
            badge(lay, s.get("seal", "品")[:1] + s["head"], dark)
            num = len(s["board"])
            for j, val in enumerate(s["board"]):
                y = {1: [473], 2: [374, 614], 3: [305, 516, 710]}[num][j]
                focus_line(
                    lay,
                    val,
                    s.get("focus", ""),
                    118,
                    y,
                    120 if j == 0 else 80,
                    fg,
                    s.get("accent", accent),
                    dark,
                )
        elif kind == "quiz":
            idx = e["index"]
            words = d["lines"][idx]["text"]
            n = len(trim(words))
            x = W // 2 - ((n - 1) * 149) // 2
            text(lay, 116, 121, "看图背诵", "song", 49, PAPER, sh=True)
            text(lay, 1790, 121, "第" + "一二三四五六七八"[idx] + "句", "song", 47, PAPER, "rm", sh=True)
            for k in range(n):
                u = x + k * 149
                if k < 2:
                    text(lay, u, 863, words[k], sz=136, col=GOLD, anchor="mm", sh=True)
                else:
                    ImageDraw.Draw(lay).line((u - 48, 917, u + 48, 917), fill=PAPER, width=4)
            if len(words) > n:
                text(lay, u + 103, 885, words[-1], "song", 89, PAPER, "mm", sh=True)
        else:
            self.table(lay, e, group, dark, fg, accent, faint)
        box = lay.getbbox()
        return lay.crop(box), box[:2]

    def table(self, lay, e, group, dark, fg, accent, faint):
        kind = e["kind"]
        ruby = kind == "read"
        follow = kind == "follow"
        lines = self.d["lines"]
        n = len(trim(lines[0]["text"]))
        paired = len(lines) == 8
        width = 1550 if paired else 1040
        author_x = 880 if paired else 724
        text(lay, 117, 126, self.d["title"], "brush", 121, fg, width=author_x - 162, sh=dark)
        text(lay, author_x, 141, self.credits, "kai", 55, faint, width=420, sh=dark)
        ImageDraw.Draw(lay).line((122, 216, 125 + width, 216), fill=accent, width=2)
        if not ruby:
            text(lay, 1797, 125, "跟着节奏读" if follow else "对照原诗", "sans", 41, fg, "rm", sh=dark)
        dx = {5: 119, 7: 91}[n] if paired else {5: 149, 7: 127}[n]
        gap = (39 if paired else 59) if follow else 0
        if follow:
            dx -= 9
        fs = min(dx - 6, 110)
        for j, row in enumerate(lines):
            raw = row["text"]
            col = j % 2 if paired else 0
            line = j // 2 if paired else j
            y = 351 + 187 * line if ruby else 332 + 170 * line
            x = (163 if paired else 188) + col * 844
            stops = list(np.cumsum(row["groups"]))[:-1]
            if j == e["index"] and group >= 0:
                ImageDraw.Draw(lay).ellipse(
                    (x - dx // 2 - 21, y - 7, x - dx // 2 - 7, y + 7), fill=accent
                )
            for k, ch in enumerate(raw):
                g = bisect_right(stops, k)
                xx = x + k * dx + g * gap
                active = j == e["index"] and g <= group and k < n
                if k == n:
                    text(lay, xx - 0.19 * dx, y + 12, ch, "song", int(fs * 0.76), fg, "mm", sh=dark)
                    continue
                text(lay, xx, y, ch, "kai", fs, accent if active else fg, "mm", sh=dark)
                if ruby:
                    text(
                        lay,
                        xx,
                        y - 0.78 * fs - 5,
                        row["pinyin"].split()[k],
                        "latin",
                        min(38, int(dx * 0.32)),
                        accent if active else faint,
                        "mm",
                        width=dx - 6,
                        sh=dark,
                    )
                if follow and k + 1 in stops:
                    text(
                        lay, xx + (dx + gap) * 0.5, y, "/", "latin", int(0.6 * fs), accent, "mm", sh=dark
                    )

    def frame(self, tm, short=False):
        i = self.index(tm)
        e = self.events[i]
        kind = e["kind"]
        s = e["scene"]
        start, end = self.duration(i)
        im = self.base(i, tm)
        if not short and i > 0 and tm - start < 0.44 and self.events[i - 1]["scene"]["art"] != s["art"]:
            im = Image.blend(self.base(i - 1, tm), im, smooth((tm - start) / 0.44))
        if kind == "quiz":
            wash(im, True, "sub")
            im.paste(
                "#031627",
                (0, 0, W, 230),
                Image.linear_gradient("L").rotate(180).resize((W, 230)).point(lambda v: v * 0.72),
            )
            q = (tm - start) / (end - start)
            ImageDraw.Draw(im).line((420, 984, 420 + 1080 * q, 984), fill=GOLD, width=5)
        else:
            table = kind in ("read", "follow", "review")
            wash(im, s.get("night", False), "read" if table else "card")
            if table and len(self.d["lines"]) == 8:
                im = Image.blend(
                    im, Image.new("RGB", im.size, "#03182B" if s.get("night") else "#FFF5DE"), 0.45
                )
        group = (
            bisect_right(e["cuts"], tm - e["t"] + 0.04)
            if e["index"] != None and tm <= e["end"] + 0.28
            else -1
        )
        lay, xy = self.typography(i, group)
        a = (
            1
            if short or start == 0
            else min(
                smooth((tm - start) / 0.32),
                smooth((end - tm) / 0.27) if end != self.events[-1]["stop"] else 1,
            )
        )
        opacity = lay.getchannel("A")
        if a < 1:
            opacity = opacity.point(lambda v: v * a)
        im.paste(lay, xy, opacity)
        if kind in ("title", "card", "review") and e["t"] - 0.05 <= tm < e["end"] + 0.13:
            wash(im, True, "sub")
            text(im, W // 2, 990, e["text"], "sans", 48, "#FFFCF4", "mm", width=1710, sh=True)
        return im

    def covers(self, out):
        d = self.d
        social = d.get("social")
        if not social:
            return
        with Image.open(self.media / social["portrait"]) as p:
            require(p.height > p.width, "请提供独立竖构图底图")
            base = ImageOps.fit(p.convert("RGB"), (1080, 1920), method=Image.Resampling.LANCZOS)
        for key, name in [("red_cover", "小红书"), ("dy_cover", "抖音")]:
            im = base.copy()
            text(im, 540, 458, f"水 墨 古 诗 课　·　第 {d['number']:02d} 期", "song", 43, TEAL, "mm")
            text(im, 498, 622, d["title"], "brush", 220, INK, "mm", width=848)
            stamp = seal(d["era"][-1] + "诗", 66)
            im.paste(stamp, (937, 569), stamp)
            text(im, 540, 799, social[key], "kai", 81, INK, "mm", width=946)
            if key == "red_cover":
                im = im.crop((0, 202, 1080, 1642))
            im.save(out / (d["title"] + "_" + name + "封面.jpg"), quality=96, subsampling=0)
