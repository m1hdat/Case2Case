"""Vẽ giấy tờ làm vật chứng: điện tín, phiếu tổng đài, hộ chiếu; cảnh cận điện tín trên bàn và bộ ria trên quầy hàng.
Chạy: python make_documents.py <thư mục ra giấy tờ> <thư mục ảnh cảnh cho make_story.py> <ảnh bộ ria nền trong>. Cần numpy, scipy, Pillow.
Bản tiếng Anh của các tờ có chữ: python make_documents.py <thư mục ra giấy tờ> <thư mục ảnh cảnh> en; ra ev_..._en.webp và telegram_en.png."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); UI = os.path.dirname(HERE); ROOT = os.path.dirname(UI); TEX = os.path.join(ROOT, "levels", "textures")
rng = np.random.default_rng(2712)
font = lambda name, size: ImageFont.truetype({"title": UI + "/fonts/playfair.ttf", "text": UI + "/fonts/lora.ttf", "italic": UI + "/fonts/lora_italic.ttf", "hand": UI + "/fonts/patrick_hand.ttf", "type": "C:/Windows/Fonts/courbd.ttf"}[name], size)


def noise(h, w, size): g = nd.zoom(rng.normal(size=(int(h / size) + 4, int(w / size) + 4)), size, order=3)[:h, :w]; return (g - g.mean()) / g.std()


def paper(h, w, base):
    """Giấy cũ có sợi, ố loang và vài nếp gấp mờ."""
    a = np.ones((h, w, 3)) * base * (1 + .022 * noise(h, w, 120) + .012 * noise(h, w, 30) + .010 * nd.gaussian_filter(rng.normal(size=(h, w)), (.5, 2.5)) * 2)[..., None]; stain = np.clip(noise(h, w, 170) - .8, 0, 1)[..., None]; return np.clip(a * (1 - stain * (.05, .10, .19)), 0, 1)


def crease(a, x=None, y=None):
    """Nếp gấp dọc (x) hoặc ngang (y)."""
    h, w = a.shape[:2]; d = (np.arange(w) - x)[None, :] if x is not None else (np.arange(h) - y)[:, None]; return np.clip(a * (1 - .16 * np.exp(-(d / 1.6) ** 2) + .07 * np.exp(-((d - 5) / 4) ** 2) - .05 * np.exp(-(np.abs(d) / 26)))[..., None], 0, 1)


def ink(a, draw, color, blur=.5, rough=.35):
    """In mực: chữ hơi loang, chỗ đậm chỗ nhạt."""
    h, w = a.shape[:2]; m = Image.new("L", (w * 2, h * 2), 0); draw(ImageDraw.Draw(m)); m = np.asarray(m.resize((w, h), Image.LANCZOS), float) / 255; m = nd.gaussian_filter(m, blur) * np.clip(1 - rough * .5 + rough * .5 * noise(h, w, 9) * .6, .3, 1); m = np.clip(m, 0, 1)[..., None]; return a * (1 - m) + np.array(color) * m


def save(a, path, edge=1.2):
    """Lưu tờ giấy với mép hơi sờn, nền trong."""
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + .9 * noise(h, w, 7) - 2; al = np.clip(d / edge, 0, 1); a = a * (1 - .20 * np.exp(-np.clip(d, 0, None) / 9))[..., None]; im = Image.fromarray((np.dstack((np.clip(a, 0, 1), al)) * 255 + .5).astype(np.uint8)); im.save(path, quality=90, method=6); return im


def postmark(d, cx, cy, r, top, middle, bottom):
    """Dấu bưu điện tròn. Toạ độ ở cỡ gấp đôi."""
    for k in (r, r - 9, r * .62): d.ellipse([cx - k, cy - k, cx + k, cy + k], outline=235, width=5)
    f = font("text", 30); n = len(top)
    for i, ch in enumerate(top):
        t = math.radians(-90 + (i - (n - 1) / 2) * 15.5); g = Image.new("L", (60, 60), 0); ImageDraw.Draw(g).text((30, 30), ch, fill=235, font=f, anchor="mm"); g = g.rotate(-math.degrees(t) - 90, resample=Image.BICUBIC); d.bitmap((cx + math.cos(t) * r * .80 - 30, cy + math.sin(t) * r * .80 - 30), g, fill=235)
    d.text((cx, cy - 14), middle, fill=235, font=font("text", 44), anchor="mm"); d.text((cx, cy + 32), bottom, fill=235, font=font("text", 28), anchor="mm")


# Chữ trên giấy tờ theo từng thứ tiếng. "reply": điện trả lời; "ask": bức điện Poirot nhờ gửi đi, vẽ trong tranh mở chương, chưa được lộ câu trả lời.
WORDS = {
    "vi": dict(
        reply=dict(origin="JOHANNESBURG", to="ĐẠI TÁ JOHNSON, CẢNH SÁT TRƯỞNG", lines=("CON TRAI DUY NHẤT CỦA", "EBENEZER FARR ĐÃ CHẾT", "CÁCH ĐÂY HAI NĂM ="), stamp=("JOHANNESBURG", "17:40")),
        ask=dict(origin="MIDDLESHIRE, ANH", to="CẢNH SÁT JOHANNESBURG, NAM PHI", lines=("XIN CHO BIẾT VỀ", "STEPHEN FARR CON CỦA", "EBENEZER FARR ="), stamp=("MIDDLESHIRE", "10:15")),
        telegram=dict(title="ĐIỆN TÍN", under="BƯU ĐIỆN HOÀNG GIA", origin="Nơi gửi", date="Ngày", to="Người nhận", day="26 THÁNG 12", mark="26 12"),
        exchange=dict(title="TỔNG ĐÀI ĐIỆN THOẠI", under="Phiếu ghi cuộc gọi đường dài", caller="Máy gọi:", date="Ngày:", heads=("Giờ nối máy", "Giờ dứt máy", "Nơi nhận"), note="Ghi chú:",
                      hand=[(290, 318, "Gorston Hall", 76), (1370, 318, "24 / 12, sau bữa tối", 72), (215, 562, "20:59", 88), (645, 562, "21:04", 88), (1140, 562, "Westeringham", 88), (270, 1176, "Tới lúc gọi cảnh sát, không còn cuộc nào khác.", 76)]),
        station=dict(title="TỔNG ĐÀI ĐIỆN THOẠI", under="Phiếu tra cứu cuộc gọi, theo yêu cầu của cảnh sát hạt", asked="Ngày gọi:", answered="Ngày trả lời:", heads=("Giờ nối máy", "Máy gọi đi", "Máy nhận"), note="Ghi chú:", clerk="Trực tổng đài:", mark=("27 12", "TỔNG ĐÀI"),
                     hand=[(330, 374, "24 / 12", 76), (1420, 374, "27 / 12", 76), (160, 656, "17:10", 92), (470, 656, "Đồn cảnh sát Addlesfield", 84), (1410, 656, "Gorston Hall", 88), (290, 1012, "Chiều ấy Gorston Hall không gọi tới đồn.", 76)])),
    "en": dict(
        reply=dict(origin="JOHANNESBURG", to="COLONEL JOHNSON CHIEF CONSTABLE", lines=("ONLY SON OF", "EBENEZER FARR DIED", "TWO YEARS AGO ="), stamp=("JOHANNESBURG", "5.40 PM")),
        ask=dict(origin="MIDDLESHIRE ENGLAND", to="POLICE JOHANNESBURG SOUTH AFRICA", lines=("PLEASE CABLE ALL KNOWN", "OF STEPHEN FARR SON OF", "EBENEZER FARR ="), stamp=("MIDDLESHIRE", "10.15 AM")),
        telegram=dict(title="TELEGRAM", under="POST OFFICE TELEGRAPHS", origin="From", date="Date", to="To", day="26 DECEMBER", mark="26 DEC"),
        exchange=dict(title="TELEPHONE EXCHANGE", under="Record of trunk calls", caller="Caller:", date="Date:", heads=("Connected", "Ended", "Place called"), note="Remarks:",
                      hand=[(250, 318, "Gorston Hall", 76), (1360, 318, "24 Dec., after dinner", 72), (150, 562, "8.59 p.m.", 84), (580, 562, "9.04 p.m.", 84), (1140, 562, "Westeringham", 88), (290, 1176, "No other call until the police were rung up.", 76)]),
        station=dict(title="TELEPHONE EXCHANGE", under="Inquiry slip, at the request of the County Police", asked="Call made:", answered="Answered:", heads=("Connected", "Call from", "Call to"), note="Remarks:", clerk="Operator:", mark=("27 DEC", "EXCHANGE"),
                     hand=[(330, 374, "24 Dec.", 76), (1420, 374, "27 Dec.", 76), (120, 656, "5.10 p.m.", 80), (455, 656, "Addlesfield Police Station", 82), (1410, 656, "Gorston Hall", 88), (290, 1012, "Gorston Hall did not ring the station that afternoon.", 76)])),
}


def telegram(m, words):
    w, h = 1040, 700; a = crease(paper(h, w, (.90, .80, .58)), y=352); dark = (.16, .11, .08)

    def form(d):
        d.rectangle([44, 44, 2 * w - 44, 2 * h - 44], outline=255, width=5); d.rectangle([58, 58, 2 * w - 58, 2 * h - 58], outline=255, width=2); d.text((w, 150), words["title"], fill=255, font=font("title", 128), anchor="mm"); d.text((w, 246), words["under"], fill=255, font=font("text", 40), anchor="mm")
        for y in (300, 306): d.line([110, y, 2 * w - 110, y], fill=255, width=3)
        for x, y, t, L in ((120, 352, words["origin"], 700), (1100, 352, words["date"], 520), (120, 432, words["to"], 1450)): d.text((x, y), t, fill=255, font=font("italic", 38), anchor="ls"); d.line([x + 210, y + 6, x + 210 + L, y + 6], fill=255, width=2)
        for y in range(620, 1180, 104): d.line([120, y, 2 * w - 120, y], fill=120, width=2)
    a = ink(a, form, dark, .4, .3)
    typed = lambda items: lambda d: [d.text((x, y + rng.integers(-2, 3)), t, fill=255, font=font("type", s), anchor="ls") for x, y, t, s in items]
    a = ink(a, typed([(342, 350, m["origin"], 42), (1300, 350, words["day"], 42), (350, 430, m["to"], 42)]), (.10, .09, .16), .6, .7)
    for i, t in enumerate(m["lines"]):      # dải giấy đánh máy dán lên tờ khai
        y = 262 + i * 88; x0, x1 = 66 + 6 * i, 66 + 6 * i + 20 + round(font("type", 74).getlength(t) / 2) + 24; strip = paper(58, x1 - x0, (.95, .90, .76)); a[y + 5:y + 63, x0 + 4:x1 + 4] *= .80; a[y:y + 58, x0:x1] = strip; a = ink(a, typed([(x0 * 2 + 40, y * 2 + 84, t, 74)]), (.08, .07, .13), .55, .6)
    a = ink(a, lambda d: postmark(d, 1770, 1090, 190, m["stamp"][0], words["mark"], m["stamp"][1]), (.35, .12, .14), .8, .9); return a


def exchange(words):
    w, h = 1040, 700; a = crease(paper(h, w, (.86, .87, .80)), x=520); dark = (.12, .16, .22)

    def form(d):
        d.text((90, 130), words["title"], fill=255, font=font("title", 84), anchor="ls"); d.text((94, 200), words["under"], fill=255, font=font("italic", 44), anchor="ls"); d.line([90, 236, 2 * w - 90, 236], fill=255, width=6); d.text((90, 316), words["caller"], fill=255, font=font("text", 42), anchor="ls"); d.text((1240, 316), words["date"], fill=255, font=font("text", 42), anchor="ls")
        X = (90, 520, 950, 1990); [d.line([x, 380, x, 1080], fill=255, width=4) for x in X]
        for y in (380, 470, 592, 714, 836, 958, 1080): d.line([90, y, 1990, y], fill=255, width=4 if y < 480 or y > 1000 else 2)
        for x, t in zip((305, 735, 1470), words["heads"]): d.text((x, 426), t, fill=255, font=font("text", 42), anchor="mm")
        d.text((90, 1170), words["note"], fill=255, font=font("italic", 42), anchor="ls")
    a = ink(a, form, dark, .4, .3); hand = lambda items: lambda d: [d.text((x, y), t, fill=255, font=font("hand", s), anchor="ls") for x, y, t, s in items]
    a = ink(a, hand(words["hand"]), (.10, .13, .42), .5, .6)
    return ink(a, lambda d: d.line([(130, 1050), (700, 900), (1240, 800), (1950, 622)], fill=255, width=5, joint="curve"), (.10, .13, .42), .7, .5)


def station_call(words):
    """Phiếu tra cứu cuộc gọi 17:10: ghi rõ máy nào gọi cho máy nào."""
    w, h = 1040, 700; a = crease(paper(h, w, (.93, .86, .70)), y=372); green = (.10, .22, .17)

    def form(d):
        d.rectangle([44, 44, 2 * w - 44, 2 * h - 44], outline=230, width=4); d.text((w, 140), words["title"], fill=255, font=font("title", 88), anchor="mm"); d.text((w, 222), words["under"], fill=255, font=font("italic", 44), anchor="mm")
        for y in (276, 284): d.line([90, y, 2 * w - 90, y], fill=255, width=3)
        d.text((90, 372), words["asked"], fill=255, font=font("text", 42), anchor="ls"); d.line([300, 382, 900, 382], fill=200, width=2); d.text((1120, 372), words["answered"], fill=255, font=font("text", 42), anchor="ls"); d.line([1390, 382, 1990, 382], fill=200, width=2)
        X = (90, 420, 1330, 1990); [d.line([x, 440, x, 900], fill=255, width=4) for x in X]
        for y in (440, 536, 718, 900): d.line([90, y, 1990, y], fill=255, width=4 if y != 718 else 2)
        for x, t in zip((255, 875, 1660), words["heads"]): d.text((x, 488), t, fill=255, font=font("text", 42), anchor="mm")
        d.text((90, 1010), words["note"], fill=255, font=font("italic", 42), anchor="ls"); d.line([270, 1022, 1990, 1022], fill=200, width=2); d.line([90, 1112, 1990, 1112], fill=200, width=2); d.text((1290, 1270), words["clerk"], fill=255, font=font("italic", 42), anchor="ls"); d.line([1580, 1282, 1990, 1282], fill=200, width=2)
    a = ink(a, form, green, .4, .3); hand = lambda items: lambda d: [d.text((x, y), t, fill=255, font=font("hand", s), anchor="ls") for x, y, t, s in items]
    a = ink(a, hand(words["hand"]), (.12, .12, .30), .5, .6)
    sign = [(1600, 1262), (1640, 1196), (1668, 1262), (1700, 1216), (1728, 1258), (1764, 1222), (1800, 1254), (1870, 1230), (1950, 1244)]; a = ink(a, lambda d: d.line(sign, fill=255, width=6, joint="curve"), (.12, .12, .30), .7, .5)
    return ink(a, lambda d: postmark(d, 640, 1210, 150, "ADDLESFIELD", *words["mark"]), (.42, .12, .12), .8, .9)


def passport():
    w, h = 1040, 700; a = paper(h, w, (.89, .84, .72)); dark = (.20, .12, .10); d0 = np.abs(np.arange(w) - w / 2); a *= (1 - .34 * np.exp(-(d0 / 12) ** 1.2) - .10 * np.exp(-(d0 / 60) ** 1.4))[None, :, None]
    y, x = np.mgrid[0:h, 0:w]; guilloche = sum(np.sin((x * math.cos(t) + y * math.sin(t)) / 5.2 + 3.0 * np.sin((x * math.sin(t) - y * math.cos(t)) / 44)) for t in (.4, 1.4, 2.5)); a *= (1 - .035 * np.clip(guilloche, 0, 3) * (x > w / 2))[..., None]

    def form(d):
        d.rectangle([90, 180, 920, 1220], outline=200, width=3); d.text((1560, 140), "PASAPORTE", fill=255, font=font("title", 104), anchor="mm"); d.line([1150, 210, 1970, 210], fill=255, width=4)
        for i, t in enumerate(("Nombre", "Apellidos", "Nacida en", "Sello")): d.text((1160, 330 + i * 190), t, fill=255, font=font("italic", 40), anchor="ls"); d.line([1160, 420 + i * 190, 1960, 420 + i * 190], fill=210, width=2)
        d.text((505, 130), "Fotografía", fill=255, font=font("italic", 40), anchor="mm")
    a = ink(a, form, dark, .4, .3); a = ink(a, lambda d: [d.text((1190, 408 + i * 190), t, fill=255, font=font("hand", 84), anchor="ls") for i, t in enumerate(("Pilar", "Estravados", "España"))], (.12, .10, .30), .6, .6)
    im = Image.open(os.path.join(ROOT, "characters", "portraits", "pilar_calm.webp")).convert("RGBA"); im = im.crop((70, 30, 530, 600)); bg = Image.new("RGBA", im.size, (188, 180, 164, 255)); bg.alpha_composite(im); g = np.asarray(bg.convert("L").resize((400, 496), Image.LANCZOS), float) / 255; g = nd.gaussian_filter(g, 1.1); g = np.clip(.16 + .80 * g ** .85 + .025 * noise(496, 400, 2), 0, 1); photo = g[..., None] * np.array((1.0, .90, .74)); f = np.ones((516, 420, 3)) * (.93, .89, .79); f[10:506, 10:410] = photo; a[104:620, 46:466] *= .72; a[98:614, 42:462] = f
    a = ink(a, lambda d: postmark(d, 830, 1130, 150, "SEVILLA", "PAS.", "1138"), (.16, .20, .42), .8, .9)
    mud = np.zeros((h, w))      # bùn: vài mảng khô bắn từ góc dưới
    for _ in range(90): cx, cy = w * (1 - abs(rng.normal(0, .26))), h * (1 - abs(rng.normal(0, .20))); r = rng.uniform(3, 34) ** 1.0; mud = np.maximum(mud, np.clip((r - np.hypot((x - cx) * rng.uniform(.7, 1.3), (y - cy) * rng.uniform(.7, 1.3))) / 5 + noise(h, w, 9) * .6, 0, 1))
    mud = np.clip(nd.gaussian_filter(mud, .8), 0, 1) * np.clip(.78 + .18 * noise(h, w, 14), .3, 1); smear = np.clip(noise(h, w, 60) - .3, 0, 1) * np.clip((x / w - .35) * 1.4, 0, 1) * np.clip(y / h * 1.3 - .35, 0, 1) * .5; m = np.maximum(mud, smear)[..., None]; return a * (1 - m) + np.array((.20, .13, .075)) * (1 + .22 * noise(h, w, 5))[..., None] * m


def tabletop(size, tex, scale, tint):
    """Mặt gỗ nhìn chéo xuống, sáng ấm từ đèn bên trái."""
    W, H = size; t = np.asarray(Image.open(os.path.join(TEX, tex)).convert("RGB"), float) / 255; h, w = t.shape[:2]; Y, X = np.mgrid[0:H, 0:W]; z = 1.0 / (.55 + .75 * Y / H); u = ((X - W / 2) * z * scale) % w; v = (z * 900 * scale) % h; a = np.stack([nd.map_coordinates(t[..., c], (u, v) if h == w else (v, u), order=1, mode="wrap") for c in range(3)], -1); return a * np.array(tint)


def lay(a, im, corners, shade=.55, drop=16):
    """Đặt một tờ giấy (RGBA) lên bàn theo bốn góc: trên trái, trên phải, dưới phải, dưới trái."""
    H, W = a.shape[:2]; w, h = im.size; src = [(0, 0), (w, 0), (w, h), (0, h)]; M = [];
    for (x, y), (u, v) in zip(corners, src): M += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    k = np.linalg.solve(np.array(M, float), np.array(src, float).ravel()); q = np.asarray(im.transform((W, H), Image.PERSPECTIVE, k, Image.BICUBIC), float) / 255; m = q[..., 3:]; s = nd.gaussian_filter(np.roll(np.roll(m[..., 0], drop, 1), drop // 2, 0), drop * .7)[..., None]; a = a * (1 - shade * s); return a * (1 - m) + q[..., :3] * m


def glow(a, cx, cy, r, warm=(1.0, .80, .52), low=.16, high=1.25):
    H, W = a.shape[:2]; Y, X = np.mgrid[0:H, 0:W]; d = np.hypot(X / W - cx, (Y / H - cy) * .62) / r; return np.clip(a * (low + (high - low) * np.exp(-d ** 2))[..., None] * np.array(warm), 0, 1)


def coin(a, x, y, r, tone):
    H, W = a.shape[:2]; Y, X = np.mgrid[0:H, 0:W]; u, v = (X - x) / r, (Y - y) / (r * .62); d = np.hypot(u, v); s = np.clip((1.35 - np.hypot((X - x - 8) / r, (Y - y - 8) / (r * .62))) / .3, 0, 1)[..., None]; a = a * (1 - .45 * s); m = np.clip((1 - d) * r / 1.5, 0, 1)[..., None]; rim = np.exp(-((d - .90) / .035) ** 2); head = np.clip((.50 - np.hypot(u + .05, v * 1.1 + .02)) / .06, 0, 1); f = .62 + .30 * (-u * .6 - v * .7) + .28 * rim - .12 * head + .14 * np.exp(-((np.hypot(u + .12, v * 1.1 + .10) - .46) / .05) ** 2); return a * (1 - m) + np.clip(np.array(tone) * f[..., None] * (1 + .05 * noise(H, W, 4))[..., None], 0, 1) * m


def on_the_desk(sheet, path, size=(1600, 900)):
    """Bức điện nằm trên mặt bàn, sáng đèn bên trái."""
    a = tabletop(size, "wood.png", .9, (.92, .74, .56)); a = lay(a, sheet, [(420, 92), (1262, 56), (1330, 700), (330, 742)]); a = glow(a, .40, .30, .46); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(path)


def translated(out, raw, language):
    """Các tờ có chữ, viết bằng thứ tiếng khác; mỗi tờ một mầm ngẫu nhiên riêng nên vẽ lại không đổi."""
    global rng
    t = WORDS[language]; put = lambda a, name: save(a, os.path.join(out, f"{name}_{language}.webp")); rng = np.random.default_rng(2713); put(telegram(t["reply"], t["telegram"]), "ev_telegram"); put(exchange(t["exchange"]), "ev_exchange"); put(station_call(t["station"]), "ev_station_call")
    on_the_desk(save(telegram(t["ask"], t["telegram"]), os.path.join(raw, f"telegram_sent_{language}.webp")), os.path.join(raw, f"telegram_{language}.png"))


if __name__ == "__main__":
    out, raw, ria = sys.argv[1:4]; os.makedirs(out, exist_ok=True); os.makedirs(raw, exist_ok=True); W, H = 1600, 900; vi = WORDS["vi"]
    if ria in WORDS: translated(out, raw, ria); sys.exit()
    save(telegram(vi["reply"], vi["telegram"]), os.path.join(out, "ev_telegram.webp")); tele = save(telegram(vi["ask"], vi["telegram"]), os.path.join(raw, "telegram_sent.webp")); save(exchange(vi["exchange"]), os.path.join(out, "ev_exchange.webp")); save(passport(), os.path.join(out, "ev_passport.webp"))
    on_the_desk(tele, os.path.join(raw, "telegram.png"), (W, H))
    b = tabletop((W, H), "wood.png", 1.1, (1.1, .92, .74)); bag = paper(560, 900, (.66, .50, .32)); folds = sum(np.abs(noise(560, 900, s)) * g for s, g in ((90, .10), (34, .05))); bag = np.clip(bag * (.92 + folds)[..., None], 0, 1); bag = crease(crease(bag, x=250), y=300); bagim = Image.fromarray((np.dstack((bag, np.ones((560, 900)))) * 255).astype(np.uint8)); b = lay(b, bagim, [(470, 130), (1190, 100), (1290, 660), (400, 690)], .6, 20)
    r = Image.open(ria).convert("RGBA"); r = r.crop(r.getbbox()); r = r.resize((620, round(r.height * 620 / r.width)), Image.LANCZOS); x0, y0 = 530, 268; q = np.asarray(r, float) / 255; m = np.zeros((H, W, 1)); c = np.zeros((H, W, 3)); m[y0:y0 + r.height, x0:x0 + r.width] = q[..., 3:]; c[y0:y0 + r.height, x0:x0 + r.width] = q[..., :3]; s = nd.gaussian_filter(np.roll(np.roll(m[..., 0], 10, 0), 8, 1), 8)[..., None]; b = b * (1 - .62 * s); b = b * (1 - m) + c * m
    for x, y, rr, t in ((1330, 520, 56, (.80, .62, .36)), (1420, 590, 48, (.74, .72, .68)), (1318, 640, 44, (.74, .72, .68))): b = coin(b, x, y, rr, t)
    b = glow(b, .52, .36, .55, (1.0, .92, .78), .25, 1.18); Image.fromarray((b * 255 + .5).astype(np.uint8)).save(os.path.join(raw, "village.png"))
    save(station_call(vi["station"]), os.path.join(out, "ev_station_call.webp")); print("xong")      # vẽ sau cùng để các tờ trên giữ nguyên vết giấy
