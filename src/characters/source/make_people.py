"""Mười lăm người của CASE-01: hình dáng, nét mặt, tóc, quần áo, biểu cảm và tư thế.

  python make_people.py <dữ liệu MakeHuman> portrait <thư mục ra> <người> <biểu cảm> [rộng cao mẫu]
  python make_people.py <dữ liệu MakeHuman> figure   <thư mục ra> <người> [rộng cao mẫu]     (ảnh cả người, để xem thử)

Ngoại hình theo tiểu thuyết: xem mục 4 và 6 của CASE-01.md. Harry, Stephen, Sugden và Simeon dùng chung
bộ nét LEE (sống mũi cao, quai hàm), đó là manh mối Q7.
"""
import json, math, os, sys
import numpy as np
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_kit as pk
from people_kit import SCALE, Cloth, Rig, aim_hand, base_vertices, curl, face_unit, macro, norm, reach, read_obj, read_target, rot, target
import hair, studio as st

LEE = {"nose/nose-hump-incr": .75, "nose/nose-scale-vert-incr": .35, "nose/nose-width2-decr": .4, "nose/nose-point-down": .25, "chin/chin-prominent-incr": .55, "chin/chin-width-incr": .45, "chin/chin-bones-incr": .5, "head/head-rectangular": .35, "cheek/cheek-bones-incr": .4}
# đầu đúng tỉ lệ người thật; đỉnh sọ tròn chứ không phẳng, gáy có khối. eyebrows-angle-down âm: đầu mày nâng lên, hết vẻ cau có
HEAD_M = {"head/head-oval": .45, "head/head-back-scale-depth-incr": .35, "forehead/forehead-temple-decr": .25, "torso/torso-scale-horiz-decr": .25, "torso/torso-vshape-decr": .2, "eyes/eye-height2-incr": .25, "neck/neck-scale-horiz-incr": .15, "eyebrows/eyebrows-angle-down": -.75}
HEAD_F = {"head/head-oval": .55, "head/head-back-scale-depth-incr": .30, "forehead/forehead-scale-vert-decr": .15, "torso/torso-scale-horiz-decr": .45, "torso/torso-vshape-decr": .35, "eyes/eye-height2-incr": .25, "breast/nipple-point-decr": 1, "breast/nipple-size-decr": 1, "eyebrows/eyebrows-angle-down": -.35}
BOW, TIE, SUIT3, DOUBLE, LADY = "toigo_suit_with_jacket_and_bowtie", "toigo_male_suit_tie_and_jacket", "toigo_male_suit_3", "toigo_male_double-breasted_suit", "toigo_female_suit"
SHOES = "shoes03"
# vùng áo sơ mi, cà vạt và phần giữ nguyên màu (own: trâm cài) trên ảnh của từng bộ (tỉ lệ x0, y0, x1, y1, gốc ở góc trên trái)
PARTS = {BOW: dict(shirt=[(.75, 0, 1, .22)], tie=[(.80, .225, .96, .43)]), TIE: dict(shirt=[(.75, 0, 1, .2155)], tie=[(.75, .2155, 1, .557)]),
         SUIT3: dict(shirt=[(.565, .19, .80, .52), (.66, .39, .92, .52)], tie=[(.84, .02, .945, .27)]), DOUBLE: dict(shirt=[(.43, .06, .77, .183), (.60, .10, .77, .20)], tie=[(.48, .184, .56, .305)]), LADY: dict(shirt=[(.63, 0, .97, .30)], own=[(.72, .31, 1, 1)])}
WHITE, CREAM, BLACK = (.80, .79, .76), (.78, .72, .60), (.018, .018, .02)

# man, age, muscle, weight, height, ideal: tham số dáng; tall: chiều cao (mét); hair: (kiểu, tham số, sắc tố, ánh đỏ, tỉ lệ bạc)
# collar: cổ áo rủ quanh đường khoét (width: bề rộng, n và amp: số nếp và độ nhún, color)
# bodice: lớp áo may thêm che vai và ngực (sleeve: độ dài tay 0..1, front/back: độ khoét cổ, width: bề ngang cổ)
# wear: (tên, {cloth: màu vải, shirt, tie: màu, pattern: hoạ tiết vải, stripe: hoạ tiết cà vạt, sheen...}); makeup: son, má, quầng mắt, râu lún phún; look: hướng đầu (quay, ngửa, nghiêng)
PEOPLE = {
    "alfred": dict(man=1, age=54, muscle=.55, weight=.70, height=.5, ideal=.3, tall=1.78, skin="middleage", eye="brownlight", brow=("eyebrow004", (.055, .036, .022)), face={"neck/neck-scale-vert-decr": .8, "head/head-square": .5, "nose/nose-width3-incr": .4, "nose/nose-point-width-incr": .3, "mouth/mouth-angles-down": .4, "eyes/eye-corner2-down": .5, "eyes/eye-bag-incr": .5, "cheek/cheek-volume-incr": .3, "eyebrows/eyebrows-angle-up": .7},
                   hair=("groomed", dict(part=.34, back=.9, line="RECEDED", body=.13, quiff=.08), .62, .35, .30), wear=[(BOW, dict(cloth=(.030, .030, .034), shirt=WHITE, tie=BLACK))], makeup=dict(shadow=.35, stubble=.25), look=(-8, -4, 0), mood={"browInnerUp": .55, "mouthPress": .15}),
    "lydia": dict(man=0, age=44, muscle=.5, weight=.22, height=.62, ideal=.7, tall=1.70, skin="middleage", eye="grey", brow=("eyebrow011", (.03, .021, .015)), face={"head/head-rectangular": .55, "nose/nose-scale-vert-incr": .35, "nose/nose-hump-incr": .25, "nose/nose-point-width-decr": .4, "cheek/cheek-volume-decr": .55, "cheek/cheek-bones-incr": .4, "neck/neck-scale-vert-incr": .7, "neck/neck-scale-horiz-decr": .3, "mouth/mouth-upperlip-height-decr": .2, "head/head-scale-horiz-incr": 0, "head/head-scale-horiz-decr": .35, "chin/chin-width-decr": .5, "eyebrows/eyebrows-angle-up": .3},
                  hair=("waved", dict(part=-.26, drop=-42, body=.15, wave=.095, face=60), .80, .35, .05), wear=[(LADY, dict(cloth=(.045, .062, .105), shirt=(.82, .78, .68), sheen=.7, sheen_tint=(.6, .75, 1), rough=.6))], makeup=dict(lips=(.50, .13, .13), lip=.6, blush=.2, shadow=.25), look=(14, 3, -3), mood={"browOuterUp": .2, "eyeSquint": .1}),
    "george": dict(man=1, age=47, muscle=.3, weight=.97, height=.45, ideal=.1, tall=1.74, skin="middleage", eye="ice", brow=("eyebrow007", (.2, .115, .055)), face={"neck/neck-double-incr": 1, "head/head-round": .6, "head/head-fat-incr": .8, "eyes/eye-scale-incr": .7, "eyes/eye-push1-out": .5, "eyes/eye-push2-out": .5, "eyes/eye-bag-incr": .8, "mouth/mouth-scale-horiz-decr": .4, "mouth/mouth-lowerlip-volume-incr": .5, "nose/nose-volume-incr": .3, "neck/neck-scale-vert-decr": .4, "eyebrows/eyebrows-angle-up": .6, "eyebrows/eyebrows-trans-up": .5},
                   hair=("groomed", dict(part=.42, back=.35, line="RECEDED", body=.07, quiff=.03, crown=(80, .5)), .40, .5, .15), wear=[(BOW, dict(cloth=(.026, .026, .030), shirt=WHITE, tie=BLACK))], makeup=dict(blush=.5, shadow=.3), look=(-4, 9, 0), mood={"mouthShrugLower": .35, "browOuterUp": .3}),
    "magdalene": dict(man=0, age=26, muscle=.5, weight=.34, height=.58, ideal=.9, tall=1.67, skin="young", eye="green", brow=("eyebrow006", (.085, .05, .028)), face={"head/head-oval": .9, "nose/nose-point-up": .3, "nose/nose-scale-horiz-decr": .3, "chin/chin-triangle": .4, "eyes/eye-scale-incr": .25, "eyes/eye-corner2-up": .4, "mouth/mouth-cupidsbow-incr": .6, "mouth/mouth-lowerlip-volume-incr": .3},
                      hair=("waved", dict(part=.30, drop=-46, body=.16, wave=.115, wavelength=.60, face=60), .075, .15, 0), wear=[("toigo_halter_dress_with_fluted_skirt", dict(cloth=(.010, .115, .052), sheen=1.0, sheen_tint=(.45, 1, .65), rough=.6, keep=.25))], bodice=dict(sleeve=.97, front=.80, back=.9, width=.85), collar=dict(width=.80, n=3, amp=.05), beads=dict(drop=.20, r=.026, color=(.75, .85, .80), metal=.6), makeup=dict(lips=(.42, .035, .05), lip=.8, blush=.35, lid=.5), look=(-16, 4, 5), mood={"mouthSmile": .15, "eyeSquint": .15}),
    "david": dict(man=1, age=36, muscle=.4, weight=.34, height=.55, ideal=.7, tall=1.77, skin="young", eye="blue", brow=("eyebrow007", (.17, .1, .048)), face={"head/head-oval": .5, "nose/nose-width2-decr": .4, "nose/nose-scale-horiz-decr": .2, "cheek/cheek-volume-decr": .3, "eyes/eye-scale-incr": .25, "mouth/mouth-lowerlip-volume-incr": .2, "neck/neck-scale-horiz-decr": .3},
                  hair=("groomed", dict(part=.30, back=.2, body=.22, quiff=.12, top=1.35, sides=.55, fall=1.0), .30, .42, 0), wear=[(BOW, dict(cloth=(.028, .032, .046), shirt=WHITE, tie=BLACK))], makeup=dict(shadow=.35), look=(12, -5, 3), mood={"browInnerUp": .5}),
    "hilda": dict(man=0, age=58, muscle=.45, weight=.88, height=.45, ideal=.2, tall=1.62, skin="middleage", eye="brownlight", brow=("eyebrow010", (.075, .052, .036)), face={"head/head-round": .6, "head/head-age-incr": .9, "eyes/eye-bag-incr": .7, "mouth/mouth-laugh-lines-in": .7, "cheek/cheek-volume-incr": .35, "nose/nose-point-width-incr": .3, "nose/nose-scale-vert-decr": .2, "mouth/mouth-angles-up": .3, "neck/neck-double-incr": .8, "eyes/eye-corner2-down": .3},
                  hair=("drawn_back", dict(part=.05, size=.44, body=.12, loose=.010, wave=.045), .46, .35, .55), wear=[(LADY, dict(cloth=(.120, .068, .060), shirt=CREAM, pattern="tweed"))], makeup=dict(blush=.25, shadow=.45), look=(6, 0, -2), mood={"mouthSmile": .12, "browInnerUp": .15}),
    "harry": dict(man=1, age=42, muscle=.62, weight=.5, height=.7, ideal=.6, tall=1.87, skin="middleage", eye="grey", brow=("eyebrow005", (.02, .014, .01)), face={**LEE, "mouth/mouth-scale-horiz-incr": .45, "mouth/mouth-angles-up": .5, "mouth/mouth-laugh-lines-in": .5, "eyebrows/eyebrows-angle-up": .4},
                  tone=((.97, .87, .78), .86), hair=("groomed", dict(part=.33, back=.55, body=.19, quiff=.15, top=1.2, sides=.46), .85, .4, .10), wear=[(TIE, dict(cloth=(.115, .090, .066), shirt=CREAM, tie=(.23, .022, .030), stripe="dots", pattern="flannel"))], makeup=dict(stubble=.45), look=(-12, 8, 4), mood={"mouthSmile": .35, "browOuterUpLeft": .4, "cheekSquint": .3}),
    "stephen": dict(man=1, age=32, muscle=.60, weight=.45, height=.68, ideal=.8, tall=1.85, skin="young", eye="bluegreen", brow=("eyebrow004", (.026, .017, .011)), face={**LEE, "eyes/eye-height2-decr": .2, "mouth/mouth-upperlip-height-decr": .2, "eyebrows/eyebrows-angle-up": .3},
                    tone=((.96, .86, .76), .84), hair=("groomed", dict(part=-.33, back=.6, body=.17, quiff=.12, top=1.15), .74, .5, 0), wear=[(SUIT3, dict(cloth=(.155, .150, .140), shirt=WHITE, tie=(.030, .075, .060), stripe="club", pattern="flannel"))], makeup=dict(stubble=.3), look=(10, 4, 0), mood={"browDown": .12}),
    "pilar": dict(man=0, age=25, muscle=.5, weight=.42, height=.55, ideal=.95, tall=1.65, skin="young", eye="brownlight+brown", eye_sat=1.15, brow=("eyebrow002", (.008, .006, .005)), face={"head/head-oval": .5, "cheek/cheek-bones-incr": .3, "eyes/eye-scale-incr": .35, "eyes/eye-corner2-up": .5, "mouth/mouth-lowerlip-volume-incr": .5, "mouth/mouth-upperlip-volume-incr": .4, "nose/nose-hump-incr": .12, "nose/nose-width3-decr": .2, "eyebrows/eyebrows-angle-up": 1.0, "eyebrows/eyebrows-trans-up": .4},
                  tone=((.95, .84, .72), 1.05), hair=("waved", dict(part=.04, drop=-60, body=.18, wave=.090, wavelength=.72, face=58, n=34000), .99, .15, 0), wear=[("toigo_camisole_dress_with_full_skirt", dict(cloth=(.66, .64, .59), sheen=.4, rough=.75, keep=.15))], bodice=dict(sleeve=.30, front=.52, back=.4, width=1.0), collar=dict(width=.46, n=21, amp=.075), beads=dict(drop=.42, r=.03, color=(.30, .012, .02)), makeup=dict(lips=(.40, .03, .045), lip=.75, blush=.25, lid=.4), look=(16, 5, 0), mood={"eyeSquint": .06, "browInnerUp": .12}),
    "tressilian": dict(man=1, age=80, muscle=.35, weight=.40, height=.45, ideal=.2, tall=1.70, skin="old", eye="lightblue", brow=("eyebrow012", (.55, .52, .47)), face={"head/head-rectangular": .5, "head/head-age-incr": .5, "nose/nose-scale-vert-incr": .3, "nose/nose-volume-incr": .3, "ears/ear-scale-incr": .5, "ears/ear-lobe-incr": .5, "eyes/eye-bag-incr": .8, "mouth/mouth-angles-down": .4, "eyes/eye-corner2-down": .7},
                       hair=("groomed", dict(line="BALD", n=13000, sides=.5, body=.08), .03, .2, 0), wear=[(BOW, dict(cloth=(.018, .018, .020), shirt=WHITE, tie=WHITE))], makeup=dict(shadow=.3), look=(8, -8, -2), mood={"browInnerUp": .7, "eyeSquint": .35}),
    "horbury": dict(man=1, age=37, muscle=.45, weight=.42, height=.5, ideal=.5, tall=1.75, skin="young", eye="grey", brow=("eyebrow011", (.014, .011, .01)), face={"head/head-invertedtriangular": .5, "nose/nose-point-width-decr": .5, "nose/nose-scale-depth-incr": .4, "eyes/eye-scale-decr": .4, "eyes/eye-trans-in": .3, "mouth/mouth-upperlip-height-decr": .5, "mouth/mouth-lowerlip-height-decr": .4, "mouth/mouth-scale-horiz-incr": .3, "cheek/cheek-volume-decr": .4},
                    tone=((1.0, .97, .94), .82), hair=("groomed", dict(part=None, line="RECEDED", body=.08, quiff=.02), .95, .2, 0), wear=[(TIE, dict(cloth=(.022, .022, .025), shirt=WHITE, tie=(.030, .030, .034)))], makeup=dict(shadow=.45), look=(-14, -6, 5), mood={"mouthSmile": .22, "browOuterUp": .3}),
    "sugden": dict(man=1, age=41, muscle=.68, weight=.6, height=.75, ideal=.5, tall=1.88, skin="middleage", eye="lightblue", brow=("eyebrow004", (.06, .034, .018)), face={**LEE, "chin/chin-width-incr": .75, "chin/chin-prominent-incr": .75, "neck/neck-scale-horiz-incr": .4, "nose/nose-hump-incr": .9, "head/head-square": .35},
                   hair=("groomed", dict(part=.33, back=.6, body=.14, quiff=.10, sides=.38), .74, .75, .06), stache=dict(n=4200, width=.27, thick=.042, long=.115, droop=.55), stache_hair=(.60, .85, .05), wear=[(DOUBLE, dict(cloth=(.040, .058, .120), shirt=(.62, .68, .76), tie=(.035, .035, .055), stripe="club"))], makeup=dict(stubble=.25), look=(-6, 4, 0), mood={"browDown": .15, "jawForward": .15}),
    "johnson": dict(man=1, age=63, muscle=.55, weight=.58, height=.55, ideal=.3, tall=1.79, skin="middleage", eye="blue", brow=("eyebrow008", (.24, .21, .18)), face={"head/head-square": .4, "nose/nose-volume-incr": .3, "cheek/cheek-bones-incr": .3, "neck/neck-double-incr": .3, "eyes/eye-bag-incr": .5, "head/head-age-incr": .3, "eyebrows/eyebrows-angle-up": .5},
                    tone=((1.0, .95, .91), .82), hair=("groomed", dict(part=.36, back=.5, line="RECEDED", body=.11, quiff=.05, crown=(84, .35)), .45, .4, .72), stache=dict(n=3000, width=.235, thick=.036, long=.095, droop=.55), stache_hair=(.40, .7, .70), wear=[(TIE, dict(cloth=(.165, .125, .075), shirt=CREAM, tie=(.030, .035, .110), stripe="regiment", pattern="tweed"))], makeup=dict(blush=.18), look=(6, 2, 0), mood={"browDown": .1}),
    "doctor": dict(man=1, age=70, muscle=.3, weight=.25, height=.5, ideal=.3, tall=1.74, skin="old", eye="grey", brow=("eyebrow012", (.38, .36, .33)), face={"head/head-triangular": .3, "cheek/cheek-volume-decr": .7, "cheek/cheek-bones-incr": .5, "nose/nose-scale-depth-incr": .4, "nose/nose-point-width-decr": .3, "mouth/mouth-scale-horiz-incr": .4, "mouth/mouth-angles-up": .4},
                   hair=("groomed", dict(part=None, line="RECEDED", body=.11, crown=(82, .5)), .05, .2, 0), glasses=True, wear=[(SUIT3, dict(cloth=(.050, .050, .052), shirt=WHITE, tie=(.045, .040, .075), stripe="dots"))], makeup=dict(shadow=.2), look=(-10, -3, 3), mood={"mouthSmile": .5, "cheekSquint": .3}),
    "simeon": dict(man=1, age=90, muscle=.25, weight=.22, height=.42, ideal=.2, tall=1.72, skin="old", eye="brown", brow=("eyebrow009", (.6, .57, .5)), face={**LEE, "nose/nose-hump-incr": 1, "nose/nose-point-down": .7, "cheek/cheek-volume-decr": 1, "cheek/cheek-bones-incr": .7, "head/head-age-incr": .9, "neck/neck-trans-forward": .4, "mouth/mouth-upperlip-height-decr": .5},
                   tone=((1.0, .93, .78), .9), hair=("groomed", dict(part=None, line="RECEDED", body=.17, quiff=.07, top=1.3, sides=.6), .02, .1, 0), wear=[("mindfront_kimono", dict(cloth=(.085, .120, .200), pattern="flannel", rough=.9))], makeup=dict(shadow=.5), look=(-8, -4, 6), mood={"mouthSmileLeft": .4, "browDown": .3, "eyeSquint": .2}),
}
PEOPLE["young_simeon"] = {**PEOPLE["sugden"], "age": 38, "weight": .5, "muscle": .7, "eye": "brown", "stache": None, "face": {**LEE, "nose/nose-hump-incr": .95, "chin/chin-width-incr": .65, "chin/chin-prominent-incr": .7, "head/head-square": .2, "eyebrows/eyebrows-angle-down": .42}, "hair": ("groomed", dict(part=.33, back=.6, body=.18, quiff=.13, top=1.2, sides=.6), .93, .3, 0), "wear": [(DOUBLE, dict(cloth=(.020, .020, .022), shirt=WHITE, tie=(.10, .010, .014)))], "look": (-6, 8, 0), "mood": {"mouthSmileLeft": .42, "browDown": .62, "browOuterUpLeft": .30, "noseSneer": .10, "eyeSquint": .12}, "makeup": dict(stubble=.3)}

PEOPLE["young_simeon_moustache"] = {**PEOPLE["young_simeon"], "stache": PEOPLE["sugden"]["stache"], "stache_hair": (.80, .4, 0)}   # tranh ướm thử bộ ria giả, manh mối của Q7
# hai người chỉ có trong tranh treo ở hành lang cửa vườn: vợ Simeon và Jennifer, mẹ của Pilar
PEOPLE["adelaide"] = dict(man=0, age=38, muscle=.4, weight=.42, height=.5, ideal=.6, tall=1.66, skin="young", eye="blue", eye_sat=1.05, brow=("eyebrow007", (.20, .13, .06)), face={"head/head-rectangular": .55, "eyes/eye-corner2-down": .5, "nose/nose-width2-decr": .3, "cheek/cheek-volume-decr": .2, "mouth/mouth-angles-down": .15, "neck/neck-scale-horiz-decr": .2, "eyebrows/eyebrows-angle-up": .7, "mouth/mouth-angles-up": .2},
                          hair=("waved", dict(part=.03, drop=-44, body=.15, wave=.080, face=58), .20, .45, 0), wear=[("toigo_halter_dress_with_fluted_skirt", dict(cloth=(.24, .27, .33), sheen=.5, keep=.2))], bodice=dict(sleeve=.97, front=.42, back=.3, width=.80), collar=dict(width=.62, n=30, amp=.07, color=(.62, .59, .52)), beads=dict(drop=.24, r=.030), makeup=dict(blush=.25, shadow=.2), look=(12, -4, 4), mood={"browInnerUp": .6, "mouthSmile": .22})
PEOPLE["jennifer"] = dict(man=0, age=23, muscle=.5, weight=.42, height=.55, ideal=.9, tall=1.66, skin="young", eye="blue", eye_sat=1.05, brow=("eyebrow006", (.22, .14, .06)), face={"head/head-oval": .6, "eyes/eye-scale-incr": .5, "nose/nose-point-up": .2, "mouth/mouth-scale-horiz-incr": .3, "mouth/mouth-angles-up": .3, "cheek/cheek-volume-incr": .2},
                          hair=("waved", dict(part=.24, drop=-50, body=.18, wave=.10, face=60), .13, .5, 0), wear=[("toigo_camisole_dress_with_full_skirt", dict(cloth=(.42, .40, .34), sheen=.4, keep=.22))], bodice=dict(sleeve=.62, front=.55, back=.4, width=1.0), collar=dict(width=.44, n=24, amp=.07), beads=dict(drop=.30, r=.026, color=(.8, .6, .3), metal=.8), makeup=dict(lips=(.45, .10, .10), lip=.4, blush=.4), look=(-10, 6, -3), mood={"mouthSmile": .6, "cheekSquint": .4, "browOuterUp": .25})

# biểu cảm: cộng thêm vào nét riêng (mood); 'gaze' là hướng mắt (ngang, dọc); 'look' thay hướng đầu (quay, ngửa, nghiêng) cho tranh kể chuyện
FACES = {
    "calm": {},
    "uneasy": {"browInnerUp": .75, "browDown": .15, "mouthPress": .45, "mouthStretch": .3, "eyeWide": .25, "gaze": (16, -4)},
    "angry": {"browDown": .95, "noseSneer": .5, "mouthPress": .35, "mouthFrown": .45, "eyeWide": .2, "jawForward": .25, "gaze": (0, 0)},
    "sad": {"browInnerUp": .95, "mouthFrown": .6, "eyeBlink": .22, "mouthShrugLower": .3, "gaze": (-6, -14)},
    "smile": {"mouthSmile": .65, "cheekSquint": .5, "eyeSquint": .25, "browOuterUp": .15, "gaze": (0, 0)},
    "shock": {"browInnerUp": .8, "browOuterUp": .7, "eyeWide": .85, "jawOpen": .28, "mouthFunnel": .2, "gaze": (0, 2)},
    "laugh": {"mouthSmile": .95, "cheekSquint": .8, "eyeSquint": .5, "browOuterUp": .25, "browInnerUp": .1, "jawOpen": .22, "mouthUpperUp": .5, "gaze": (0, 6), "look": (24, 20, 6), "teeth": True},
    "fond": {"mouthSmile": .6, "cheekSquint": .4, "browOuterUp": .3, "gaze": (0, 10), "look": (-26, 14, -4)},
}


UNEVEN = ("asym-brown-1", "asym-brown-2", "asym-mouth-1", "asym-mouth-2", "asym-nose-1", "asym-nose-3", "asym-eye-3", "asym-eye-5", "asym-cheek-1", "asym-jaw-1")


def uneven(B, name):
    """Hai nửa mặt lệch nhau chút ít, mỗi người một kiểu cố định: mặt đối xứng tuyệt đối trông như tượng."""
    r = np.random.default_rng(sum(ord(c) * (i + 3) for i, c in enumerate(name)))
    for t in r.choice(len(UNEVEN), 5, replace=False): target(B, "asym/" + UNEVEN[t] + ("-l" if r.random() < .5 else "-r"), r.uniform(.16, .34))


def express(B, person, face):
    """Cộng nét mặt riêng và biểu cảm vào lưới."""
    M = dict(person.get("mood", {}))
    for k, v in FACES[face].items():
        if k not in ("gaze", "look", "teeth"): M[k] = min(1.0, M.get(k, 0) * (.5 if face != "calm" else 1) + v)
    have = lambda n: os.path.exists(os.path.join(pk.ROOT, "a", "face", "targets", "faceunits", n + ".target"))
    for k, v in M.items():
        for n in ([k] if have(k) else [k + "Left", k + "Right"]): i, d = face_unit(n); B[i] += d * v


def halve(P, W, s, T, F):
    """Chia mỗi mặt bốn cạnh thành bốn, để đường cắt trên vải mượt hơn."""
    p, w, v, t, out, e1, e2 = [P], [W], [s], [T], [], {}, {}; n, m = len(P), len(T)

    def mid(d, a, b, base):
        q = (min(a, b), max(a, b))
        if q not in d: d[q] = base + len(d)
        return d[q]
    quads = [f for f in F if len(f[1]) == 4]
    for _, f, x in quads:
        for i in range(4): mid(e1, f[i], f[(i + 1) % 4], n); mid(e2, x[i], x[(i + 1) % 4], m)
    E1, E2 = np.array(list(e1)), np.array(list(e2)); c1, c2 = n + len(e1), m + len(e2); Q, X = np.array([f[1] for f in quads]), np.array([f[2] for f in quads])
    for a in (P, W, s): (p if a is P else w if a is W else v).extend((a[E1].mean(1), a[Q].mean(1)))
    t.extend((T[E2].mean(1), T[X].mean(1)))
    for k, (_, f, x) in enumerate(quads):
        for i in range(4): j = (i + 1) % 4; h = (i + 3) % 4; out.append(("", [f[i], mid(e1, f[i], f[j], n), c1 + k, mid(e1, f[h], f[i], n)], [x[i], mid(e2, x[i], x[j], m), c2 + k, mid(e2, x[h], x[i], m)]))
    return np.concatenate(p), np.concatenate(w), np.concatenate(v), np.concatenate(t), out


class Body:
    """Một người đã dựng xong hình dáng, chưa vào Blender."""

    def __init__(self, name, face="calm"):
        p = self.p = PEOPLE[name]; self.name = name; self.tag = f"{name}_{face}"; self.V0, self.T0, self.F0 = read_obj(os.path.join(pk.ROOT, "mh", "3dobjs", "base.obj")); B = base_vertices(); macro(B, p["man"], p["age"], p["muscle"], p["weight"], p["height"], p["ideal"])
        for k, v in {**(HEAD_M if p["man"] else HEAD_F), **p["face"]}.items(): target(B, k, v)
        uneven(B, name.removesuffix("_moustache"))
        self.skin_faces = [f for f in self.F0 if f[0] == "body"]; used = np.unique(np.concatenate([f[1] for f in self.skin_faces])); lo, hi = B[used, 1].min(), B[used, 1].max(); k = p["tall"] / SCALE / (hi - lo); B = (B - (0, lo, 0)) * k; self.k = k
        J = json.load(open(os.path.join(pk.ROOT, "mh", "rigs", "default.mhskel"), encoding="utf-8"))["joints"]; self.eye = B[J["eye.L____head"]].mean(0); self.plain = B.copy(); self.form = self.dress_form(); bare = np.abs(self.form - self.plain).max(1) > 1e-6; B[bare] = self.form[bare]; express(B, p, face); self.B = B; self.cover = np.zeros(len(B), bool)
        self.rig = Rig(self.plain); self.W = self.rig.weights(len(B)); self.clothes = [(Cloth("clothes/" + n), kw) for n, kw in p["wear"]] + ([(Cloth("clothes/" + SHOES), {})] if p["man"] else []); self.hidden = np.zeros(len(B), bool)
        for c, _ in self.clothes: self.hidden[c.deleted] = True
        g = FACES[face].get("gaze", (0, 0)); self.gaze = g; self.face = face; self.look = FACES[face].get("look", p["look"])

    def dress_form(self):
        """Thân đã làm mịn phần ngực để vải phủ êm như vải thật, không hằn chi tiết cơ thể."""
        V = self.plain.copy()
        if self.p["man"]: return V
        r = Rig(self.plain); W = r.weights(len(V)); m = W[:, [r.order.index("breast.L"), r.order.index("breast.R")]].sum(1); m[13380:] = 0; sel = np.where(m > .02)[0]; near = {i: set() for i in sel}
        for _, q, _t in self.skin_faces:
            for a, c in zip(q, q[1:] + q[:1]):
                if a in near: near[a].add(c)
                if c in near: near[c].add(a)
        D = max(len(q) for q in near.values()); L = np.array([(list(near[i]) + [i] * D)[:D] for i in sel]); g = np.minimum(1, m[sel] * 4)[:, None]
        for _ in range(420): V[sel] += (V[L].mean(1) - V[sel]) * .8 * g
        return V

    def waist(self): return self.rig.head["spine03"][1]

    def sew(self, V, s, lift, fine=True):
        """May một mảnh vải ôm mặt V ở những chỗ s > 0, cắt gọn theo đường s = 0. Trả về (đỉnh, trọng số, uv, mặt)."""
        k = self.k; s = np.where(np.abs(s) < .06 * k, np.sign(s) * .06 * k, s); P = V + pk.smooth_normals(V, [f[1] for f in self.skin_faces]) * lift * k; W, T, F = self.W, self.T0, [f for f in self.skin_faces if (s[f[1]] > -1.2 * k).any()]; idx, wt, uv, faces, seen = [], [], [], [], {}
        if fine: P, W, s, T, F = halve(P, W, s, T, F)

        def corner(a, c=None, t=0.0, ta=0, tc=0):
            key = (a, c, ta)
            if key not in seen: seen[key] = len(idx); idx.append((a, a if c is None else c)); wt.append(t); uv.append(T[ta] * (1 - t) + T[tc] * t if c is not None else T[ta])
            return seen[key]
        for _, f, tx in F:
            v = s[f]
            if (v <= 0).all(): continue
            out = []
            for i in range(len(f)):
                j = (i + 1) % len(f); a, c = f[i], f[j]
                if v[i] > 0: out.append(corner(a, None, 0, tx[i]))
                if (v[i] > 0) != (v[j] > 0): out.append(corner(a, c, v[i] / (v[i] - v[j]), tx[i], tx[j]))
            if len(out) >= 3: faces.append(("", out, out))
        I, t = np.array(idx), np.array(wt)[:, None]; return P[I[:, 0]] * (1 - t) + P[I[:, 1]] * t, W[I[:, 0]] * (1 - t) + W[I[:, 1]] * t, np.array(uv), faces

    def bodice(self, fine=True):
        """Thân áo dạ hội: khoét cổ, có tay. Ghi lại phần da bị che."""
        q = self.p["bodice"]; k = self.k; V = self.form; r = self.rig; arm = np.array([n.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal")) for n in r.order]); wa = self.W[:, arm].sum(1); neck = r.head["neck01"]
        lim = neck[1] + .20 * k - np.where(V[:, 2] > neck[2] - .15 * k, q["front"], q["back"]) * k * (1 - np.clip(np.abs(V[:, 0]) / (q["width"] * k), 0, 1) ** 2); s = lim - V[:, 1]
        for g in "LR":
            A, E, H = r.head["shoulder01." + g], r.head["lowerarm01." + g], r.head["wrist." + g]; l1, l2 = np.linalg.norm(E - A), np.linalg.norm(H - E); t = (np.clip((V - A) @ norm(E - A) / l1, 0, 1) * l1 + np.clip((V - E) @ norm(H - E) / l2, 0, 1.2) * l2) / (l1 + l2); s = np.where(((V[:, 0] > 0) == (g == "L")) & (wa > .5), (q["sleeve"] - t) * (l1 + l2), s)
        s = np.minimum(s, V[:, 1] - (r.head["upperleg01.L"][1] + .2 * k)); self.cover |= s > .10 * k; belt = np.where(wa > .3, -k, .16 * k - np.abs(V[:, 1] - self.waist())); return self.sew(V, s, .075, fine), self.sew(V, belt, .13, fine)

    def edges(self, sewn, samples=220):
        """Các mép của thân áo may thêm, đã làm mượt: [(điểm, trọng số)], đường cổ đứng đầu, rồi tới cửa tay và gấu."""
        V, W, T, F = sewn; key = {}; ids = np.array([key.setdefault(tuple(np.round(v, 4)), len(key)) for v in V]); first = np.zeros(len(key), int); first[ids[::-1]] = np.arange(len(V))[::-1]; E, near, seen, loops = {}, {}, set(), []
        for _, f, _t in F:
            q = ids[f]
            for a, c in zip(q, np.roll(q, -1)):
                if a != c: E[(min(a, c), max(a, c))] = E.get((min(a, c), max(a, c)), 0) + 1
        for (a, c), n in E.items():
            if n == 1: near.setdefault(a, []).append(c); near.setdefault(c, []).append(a)
        for s in near:
            if s in seen: continue
            L = [s]; seen.add(s)
            while True:
                nx = [c for c in near[L[-1]] if c not in seen]
                if not nx: break
                L.append(nx[0]); seen.add(nx[0])
            if len(L) < 16: continue
            P = V[first[L]]; Q = np.vstack((P, P[:1])); d = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1)))); P = np.stack([np.interp(np.linspace(0, d[-1], samples, endpoint=False), d, Q[:, i]) for i in range(3)], 1)
            for _ in range(int(60 * (samples / 220) ** 2 * (5.5 * self.k / d[-1]) ** 2) + 6): P = P * .5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * .25
            loops.append((P, W[[np.argmin(((V - q) ** 2).sum(1)) for q in P]]))
        return sorted(loops, key=lambda l: (abs(l[0][:, 0].mean()) > 1.0 * self.k, -l[0][:, 1].mean()))

    def finish(self, sewn):
        """Viền vải quanh cổ và cửa tay, thêm cổ áo rủ nếu có. Trả về [(tên, đỉnh, trọng số, uv, mặt)]."""
        k = self.k; tree = hair.BVHTree.FromPolygons(self.form.tolist(), [f[1] for f in self.skin_faces]); L = self.edges(sewn); out = []
        def ground(q): h = tree.find_nearest(q.tolist()); return np.array(h[0]), np.array(h[1])
        def frame(P): N = np.array([ground(q)[1] for q in P]); N = N + np.roll(N, 1, 0) + np.roll(N, -1, 0); N /= np.linalg.norm(N, axis=1, keepdims=True); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); return N, np.cross(T, N)
        def sheet(rows, w, closed): m, n = len(rows), len(rows[0]); V = np.concatenate(rows); uv = np.array([(j / n * 8, i / max(1, m - 1)) for i in range(m) for j in range(n)]); return V, np.tile(w, (m, 1)), uv, [("", q, q) for q in ([i * n + j, i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n, (i + 1) % m * n + j] for i in range(m if closed else m - 1) for j in range(n))]
        for i, (P, w) in enumerate(L[:3]):
            N, B = frame(P); base = np.array([ground(q)[0] for q in P]); r = .085 if i == 0 else .10; out.append(("trim", *sheet([base + N * (.085 + .040 * math.sin(a)) * k + B * r * math.cos(a) * k for a in np.linspace(0, 2 * math.pi, 11)[:-1]], w, True)))
        c = self.p.get("collar")
        if c:
            P, w = L[0]; N, B = frame(P); mid = P.mean(0); B *= np.sign(((P - mid) * B).sum(1).mean()) or 1; n = 9; q = np.array([ground(x)[0] for x in P]); u = np.linspace(0, 2 * math.pi, len(P), endpoint=False); rows, d = [], B
            for i in range(n):
                g = [ground(x) for x in q]; q = np.array([x[0] for x in g]); m = np.array([x[1] for x in g]); m = m + np.roll(m, 1, 0) + np.roll(m, -1, 0); m /= np.linalg.norm(m, axis=1, keepdims=True); t = i / (n - 1); rows.append(q + m * (.13 + .05 * math.sin(math.pi * t) + c["amp"] * t * (1 + np.sin(c["n"] * u + .7 * np.sin(3 * u))))[:, None] * k); d = d - m * (d * m).sum(1, keepdims=True); d = d + (np.roll(d, 1, 0) + np.roll(d, -1, 0)) * .5; d /= np.linalg.norm(d, axis=1, keepdims=True); q = q + d * c["width"] * k / (n - 1)
            out.append(("collar", *sheet(rows, w, False)))
        return out

    def pumps(self, fine=True):
        """Giày bít mũi của các bà."""
        k = self.k; r = self.rig; foot = np.array([n.startswith(("foot", "toe")) for n in r.order]); w = self.W[:, foot].sum(1); V = self.plain.copy(); z0, z1 = V[w > .5, 2].min(), V[w > .5, 2].max(); u = np.clip((V[:, 2] - z0) / (z1 - z0), 0, 1); sel = np.where((w > .3) & (u > .62) & (np.arange(len(V)) < 13380))[0]; near = {i: set() for i in sel}
        for _, q, _t in self.skin_faces:
            for a, c in zip(q, q[1:] + q[:1]):
                if a in near: near[a].add(c)
                if c in near: near[c].add(a)
        D = max(len(q) for q in near.values()); L = np.array([(list(near[i]) + [i] * D)[:D] for i in sel]); V0 = V[sel].copy()
        for _ in range(90): V[sel] += (V[L].mean(1) - V[sel]) * .7
        V[sel, 2] = V[sel, 2] * .75 + V0[:, 2] * .25; top = np.interp(u, (0, .25, .5, .7, 1), (.72, .50, .44, .60, .9)) * k; s = np.where(w > .3, top - V[:, 1], -k); self.cover |= s > .02 * k; return self.sew(V, s, .05, fine)

    def skull(self): return hair.Skull(self.plain / self.k, [f[1] for f in self.skin_faces if self.plain[f[1], 1].min() > self.eye[1] - 4.5 * self.k], self.eye / self.k)

    def hair_strands(self, seed=5, density=1.0):
        """[(sợi, sắc tố, ánh đỏ, tỉ lệ bạc)] ở tư thế nghỉ."""
        kind, kw, mel, red, grey = self.p["hair"]; kw = dict(kw); rng = np.random.default_rng(seed); sk = self.skull()
        if "line" in kw: kw["line"] = getattr(hair, kw["line"])
        if density != 1: kw["n"] = int(kw.get("n", 26000) * density)
        out = [(getattr(hair, kind)(sk, rng, **kw) * self.k, mel, red, grey)]
        if self.p.get("stache"): sk = hair.Skull(self.B / self.k, [f[1] for f in self.skin_faces if self.B[f[1], 1].min() > self.eye[1] - 2.2 * self.k], self.eye / self.k); P = self.B / self.k; i, d = read_target(os.path.join(pk.ROOT, "mh", "targets", "mouth", "mouth-upperlip-volume-incr.target")); m = np.linalg.norm(d, axis=1); lip = P[i[(m > m.max() * .3) & (np.abs(P[i, 0]) < .12)], 1].max(); ys = np.arange(lip + .03, lip + .45, .01); z = np.array([sk.surface(0, y)[2] for y in ys]); nose = ys[np.argmax(z > z[:12].min() + .12)]; out.append((hair.moustache(sk, rng, (nose - .02, lip + .0), **self.p["stache"]) * self.k, *self.p.get("stache_hair", (mel, red, grey))))
        return out

    def on_head(self, P): self.rig.solve(); R, t = self.rig.G["head"]; return (P - self.rig.head["head"]) @ R.T + t


# ---------------------------------------------------------------- tư thế

def arms_down(b, spread=.55, front=.35, hand=(.10, -1, .16)):
    """Hai tay buông tự nhiên bên hông."""
    r = b.rig
    for s, g in (("L", 1), ("R", -1)):
        S = b.rig.head["upperarm01." + s]; hip = r.head["upperleg01." + s]; goal = np.array((g * (abs(hip[0]) + .95 * b.k + spread * b.k * .8), hip[1] - .1 * b.k, hip[2] + front * b.k * 1.2)); reach(r, ("upperarm01." + s, "lowerarm01." + s, "wrist." + s), goal, (g * .35, -.1, -1)); aim_hand(r, s, (g * hand[0], hand[1], hand[2]), (-g, 0, .12)); curl(r, s)


def attitude(b, look, twist=0, lean=0):
    """Quay, ngửa, nghiêng đầu; chia cho các đốt cổ."""
    r = b.rig; y, p, t = look
    if twist or lean:
        for k in ("spine04", "spine03", "spine02"): r.turn_world(k, rot(1, twist / 3) @ rot(0, lean / 3))
    for k, f in (("neck01", .2), ("neck02", .2), ("neck03", .2), ("head", .4)): r.turn_world(k, rot(1, y * f) @ rot(0, -p * f) @ rot(2, t * f))
    for s in "LR": r.turn_world("eye." + s, rot(1, b.gaze[0] - y * .75) @ rot(0, -b.gaze[1] + p * .6))


# ---------------------------------------------------------------- da: son, má hồng, quầng mắt, râu lún phún

def iris(eye, assets, out):
    """Ảnh mắt. "a+b" là trộn đều hai màu mắt có sẵn, dùng cho Pilar: mắt nâu là một manh mối nên phải nhìn ra ngay."""
    path = lambda e: assets + f"eyes/materials/{e}_eye.png"
    if "+" not in eye: return path(eye)
    from PIL import Image
    a, b = (Image.open(path(e)).convert("RGB") for e in eye.split("+")); Image.blend(a, b, .42).save(out); return out


def paint_skin(b, path):
    """Tô màu lên ảnh da theo vùng của các biến dạng MakeHuman, lưu ra path."""
    from PIL import Image, ImageDraw, ImageFilter
    p = b.p; sex = "male" if p["man"] else "female"; src = os.path.join(pk.ROOT, "a", "skins", f"{p['skin']}_caucasian_{sex}", f"{p['skin']}_lightskinned_{sex}_diffuse.png"); im = Image.open(src).convert("RGB"); N = im.width; A = np.asarray(im, float) / 255; mk = p.get("makeup", {}); tint, sat = p.get("tone", ((1, 1, 1), .90)); g = A.mean(2, keepdims=True); A = np.clip((g + (A - g) * sat) * np.array(tint), 0, 1)

    def mask(w, blur):
        m = Image.new("L", (N, N)); d = ImageDraw.Draw(m)
        for _, q, t in b.skin_faces:
            v = w[q].mean()
            if v > .02: d.polygon([(b.T0[i][0] * N, (1 - b.T0[i][1]) * N) for i in t], fill=int(min(1, v) * 255), outline=int(min(1, v) * 255))
        return np.asarray(m.filter(ImageFilter.GaussianBlur(blur * N / 2048)), float)[..., None] / 255

    def region(*names, gain=1.0):
        w = np.zeros(len(b.B))
        for n in names:
            for f in (n, "l-" + n.split("/")[1], "r-" + n.split("/")[1]):
                q = os.path.join(pk.ROOT, "mh", "targets", *(f if "/" in f else n.split("/")[0] + "/" + f).split("/")) + ".target"
                if os.path.exists(q): i, d = read_target(q); m = np.linalg.norm(d, axis=1); w[i] = np.maximum(w[i], m / m.max())
        return np.clip(w * gain, 0, 1)
    if mk.get("lip"): m = mask((region("mouth/mouth-upperlip-volume-incr", "mouth/mouth-lowerlip-volume-incr") > .22) * 1.0, 5) * mk["lip"]; lum = A.mean(2, keepdims=True); A = A * (1 - m) + np.array(mk["lips"]) * (.45 + 1.1 * lum) * m
    if mk.get("blush"): m = mask(region("cheek/cheek-volume-incr"), 40) * mk["blush"]; A = A * (1 - m * np.array((.02, .22, .20)))
    if mk.get("shadow"): m = mask(region("eyes/eye-bag-incr"), 14) * mk["shadow"]; A = A * (1 - m * np.array((.28, .36, .28)))
    if mk.get("lid"): m = mask(region("eyes/eye-eyefold-up"), 12) * mk["lid"]; A = A * (1 - m * np.array((.45, .52, .50)))
    if mk.get("stubble"):
        P = b.plain / b.k; e = b.eye / b.k; y = P[:, 1] - e[1]; w = np.clip((-.55 - y) / .25, 0, 1) * np.clip((y + 1.75) / .3, 0, 1) * np.clip((P[:, 2] - e[2] + 1.0) / .5, 0, 1); m = mask(w * (np.abs(P[:, 0]) < 1.1), 22) * mk["stubble"]; noise = np.random.default_rng(1).random((N, N, 1)); A = A * (1 - m * (.35 + .5 * noise) * np.array((.55, .48, .40)))
    Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)).save(path); return path


def paint_cloth(name, c, kw, path):
    """Nhuộm lại ảnh vải: giữ nếp và sợi vải của ảnh gốc, đổi màu thân áo, sơ mi, cà vạt. Màu cho ở không gian tuyến tính."""
    from PIL import Image
    if not kw: return c.texture()
    im = Image.open(c.texture()).convert("RGB"); W, H = im.size; A = (np.asarray(im, float) / 255) ** 2.2; lum = A.mean(2, keepdims=True); y, x = np.mgrid[0:H, 0:W]; u, v = x / W, y / H; g = np.random.default_rng(3); fine = g.random((H, W, 1)); O = A.copy()

    def inside(L): m = np.zeros((H, W), bool); [m.__setitem__((slice(int(r[1] * H), int(r[3] * H)), slice(int(r[0] * W), int(r[2] * W))), True) for r in L]; return m
    parts = PARTS.get(name, {}); shirt, tie = inside(parts.get("shirt", [])), inside(parts.get("tie", [])); body = ~(shirt | tie | inside(parts.get("own", [])))
    if "cloth" in kw:
        q = lum[body]; ref = np.median(q[(q > .004) & (q < .9)]) if len(q) else .1; rel = np.clip(lum / ref, .25, 2.5); keep = kw.get("keep", .55); rel = rel ** keep; pat = np.ones((H, W, 1)); kind = kw.get("pattern")
        if kind == "tweed": h = 14; k = np.where((x // h) % 2 == 0, (x + y) % h, (x - y) % h) < h * .45; pat = (np.where(k, 1.16, .84)[..., None]) * (.72 + .56 * fine); speck = fine > .988; O[body] = 0
        elif kind == "flannel": pat = .86 + .28 * fine
        C = rel * pat * np.array(kw["cloth"])
        if kind == "tweed": C = np.where(speck, C * 2.2 + (.04, .02, 0), C)
        O[body] = C[body]
    if shirt.any() and "shirt" in kw: O[shirt] = (np.array(kw["shirt"]) * (.95 + .07 * fine))[shirt]
    if tie.any() and "tie" in kw:
        t = np.array(kw["tie"]) * (.88 + .24 * fine); s = kw.get("stripe"); d = (x + y) % 74
        if s == "club": t = np.where((d < 7)[..., None], t * 1.5 + .10, t)
        elif s == "regiment": t = np.where((d < 20)[..., None], np.array((.24, .02, .025)), np.where(((d > 24) & (d < 29))[..., None], np.array((.55, .42, .18)), t))
        elif s == "dots": t = np.where((((x % 34) - 17) ** 2 + ((y % 34) - 17 + 0) ** 2 < 14)[..., None], t * 1.4 + .30, t)
        O[tie] = t[tie]
    Image.fromarray((np.clip(O, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(path); return path


def plain_cloth(color, path):
    from PIL import Image
    g = np.random.default_rng(2).random((512, 512, 1)); Image.fromarray((np.clip(np.array(color) * (.9 + .2 * g), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(path); return path


# ---------------------------------------------------------------- đưa vào Blender

def spectacle_frame(b, sides=6, steps=40):
    """Lưới của kính gọng tròn ở tư thế hiện tại: (đỉnh gọng, mặt gọng, hai vòng tròn mắt kính)."""
    e = b.eye; k = b.k; V, F = [], []
    def tube(P, r, close=False):
        P = np.array(P, float); n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if close else np.gradient(P, axis=0); at = len(V)
        for a, t in zip(P, T):
            t = norm(t); u = norm(np.cross(t, (.3, 1, .2))); w = np.cross(t, u); V.extend(a + r * (math.cos(q) * u + math.sin(q) * w) for q in np.linspace(0, 2 * math.pi, sides + 1)[:-1])
        for i in range(n if close else n - 1):
            for j in range(sides): F.append([at + i * sides + j, at + i * sides + (j + 1) % sides, at + (i + 1) % n * sides + (j + 1) % sides, at + (i + 1) % n * sides + j])
    z = e[2] + .30 * k; x = e[0] + .01 * k; y = e[1] - .04 * k; R = .235 * k; round_ = lambda s, n: [(s * x + R * math.cos(a), y + R * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    for s in (1, -1): tube(round_(s, steps), .010 * k, True); tube([(s * (x + R), y + .06 * k, z), (s * (x + R + .10 * k), y + .07 * k, z - .10 * k), (s * (x + R + .22 * k), y + .05 * k, z - 1.25 * k)], .009 * k)
    tube([(-x + R, y + .05 * k, z), (-.03 * k, y + .10 * k, z + .05 * k), (.03 * k, y + .10 * k, z + .05 * k), (x - R, y + .05 * k, z)], .010 * k); return b.on_head(np.array(V)), F, [b.on_head(np.array(round_(s, 32))) for s in (1, -1)]


def spectacles(b, mat, glass):
    """Kính gọng tròn, kim loại."""
    V, F, lenses = spectacle_frame(b); st.mesh("rim", V, np.zeros((1, 2)), [("", f, [0] * 4) for f in F], mat)
    for D in lenses: st.mesh("lens", D, np.zeros((1, 2)), [("", list(range(32)), [0] * 32)], glass)


def bead_centres(b, drop, r, gap=.07):
    """Tâm từng hạt của chuỗi đeo cổ, nằm trên da hoặc trên áo, ở tư thế hiện tại."""
    k = b.k; nk = b.rig.head["neck01"]; tree = hair.BVHTree.FromPolygons(b.form.tolist(), [f[1] for f in b.skin_faces]); C = np.array((0, nk[1] + .28 * k, nk[2] + .05 * k)); P = []
    for a in np.linspace(0, 2 * math.pi, 400): d = np.array((math.sin(a), 0, math.cos(a))); o = C - (0, drop * k * max(0, math.cos(a)) ** 1.5 - .1 * k * min(0, math.cos(a)), 0); h = tree.ray_cast((o + d * 4 * k).tolist(), (-d).tolist(), 8 * k); P.append(np.array(h[0]) + d * (r + gap) * k if h[0] else o)
    P = np.array(P); L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)))); n = int(L[-1] / (2 * r * k)); Q = np.stack([np.interp(np.linspace(0, L[-1], n, endpoint=False), L, P[:, i]) for i in range(3)], 1)
    return b.rig.skin(Q, b.W[[np.argmin(((b.form[:13380] - q) ** 2).sum(1)) for q in Q]])


def beads(b, drop, r, color=(.80, .76, .68), metal=0.0):
    """Chuỗi hạt đeo cổ."""
    k = b.k; Q = bead_centres(b, drop, r); n = len(Q); m = st.Nodes("bead"); m.p.inputs["Base Color"].default_value = (*color, 1); m.p.inputs["Roughness"].default_value = .18; m.p.inputs["Coat Weight"].default_value = .6; m.p.inputs["Metallic"].default_value = metal
    U = [(math.sin(i * math.pi / 8) * math.cos(j * math.pi / 6), math.cos(i * math.pi / 8), math.sin(i * math.pi / 8) * math.sin(j * math.pi / 6)) for i in range(9) for j in range(12)]; F1 = [[i * 12 + j, i * 12 + (j + 1) % 12, i * 12 + 12 + (j + 1) % 12, i * 12 + 12 + j] for i in range(8) for j in range(12)]; V = (np.array(U)[None] * r * k + Q[:, None]).reshape(-1, 3)
    st.mesh("beads", V, np.zeros((1, 2)), [("", [x + 108 * t for x in f], [0] * 4) for t in range(n) for f in F1], m.m)


def assemble(b, tmp, subdiv=1, only_top=None):
    """Tạo mọi vật thể Blender của một người đang ở tư thế hiện tại."""
    rig, A = b.rig, pk.ROOT + "/a/"; P = rig.skin(b.B, b.W); p = b.p; sewn = b.bodice() if p.get("bodice") else None; pumps = None if p["man"] else b.pumps(); cover = b.hidden | b.cover; faces = [f for f in b.skin_faces if not cover[f[1]].all()]
    st.mesh("skin", P, b.T0, faces, st.skin_material(paint_skin(b, os.path.join(tmp, b.tag + "_skin.png"))), subdiv); c = Cloth("eyes/high-poly"); st.eyes(rig.skin(c.fit(b.B), c.weights(b.W)), c, iris(p["eye"], A, os.path.join(tmp, b.tag + "_eye.png")), sat=p.get("eye_sat", .55))
    for n, tint in ((p["brow"][0], p["brow"][1]), ("eyelashes02" if p["man"] else "eyelashes03", (1, 1, 1))): c = Cloth(("eyebrows/" if "brow" in n else "eyelashes/") + n); st.mesh(n, rig.skin(c.fit(b.B), c.weights(b.W)), c.T, c.F, st.card_material(c.texture(), tint, flat="brow" in n))
    for c, kw in b.clothes: R = c.fit(b.form); Q = rig.skin(R, c.weights(b.W)); st.mesh(c.name, Q, c.T, [f for f in c.F if not p.get("bodice") or R[f[1], 1].min() < b.waist()], st.cloth_material(paint_cloth(c.name, c, kw, os.path.join(tmp, f"{b.tag}_{c.name}.png")), c.texture("bumpTexture"), c.texture("normalmapTexture"), **{k: v for k, v in kw.items() if k in ("rough", "sheen", "sheen_tint")}), subdiv)
    if sewn:
        kw = p["wear"][0][1]; keep = {k: v for k, v in kw.items() if k in ("rough", "sheen", "sheen_tint")}
        for n, (V, W, T, F), m in zip(("bodice", "belt"), sewn, (st.cloth_material(plain_cloth(kw["cloth"], os.path.join(tmp, b.tag + "_bodice.png")), folds=.5, **keep), st.cloth_material(plain_cloth(np.array(kw["cloth"]) * .5, os.path.join(tmp, b.tag + "_belt.png")), rough=.35))): st.mesh(n, rig.skin(V, W), T, F, m, subdiv, crease=True)
        c = p.get("collar", {}); trims = {"trim": st.cloth_material(plain_cloth(np.array(kw["cloth"]) * .8, os.path.join(tmp, b.tag + "_trim.png")), **keep), "collar": st.cloth_material(plain_cloth(c.get("color", np.minimum(1, np.array(kw["cloth"]) * 1.12)), os.path.join(tmp, b.tag + "_collar.png")), **keep)}
        for n, V, W, T, F in b.finish(sewn[0]): st.mesh(n, rig.skin(V, W), T, F, trims[n], subdiv)
    if FACES[b.face].get("teeth"): c = Cloth("teeth/teeth_base"); st.mesh("teeth", rig.skin(c.fit(b.B), c.weights(b.W)), c.T, c.F, st.cloth_material(A + "teeth/teeth_base/teeth.png", None, None, rough=.3, sheen=0), 1)
    if pumps: V, W, T, F = pumps; st.mesh("pumps", rig.skin(V, W), T, F, st.cloth_material(plain_cloth((.02, .018, .018), os.path.join(tmp, b.tag + "_leather.png")), rough=.25, sheen=0), subdiv, crease=True)
    for i, (S, mel, red, grey) in enumerate(b.hair_strands()): st_ = b.on_head(S.reshape(-1, 3)).reshape(S.shape); hair.hair_object(st_, f"hair{i}", hair.hair_material(f"hair{i}", mel, red, grey), .000115)
    if p.get("beads"): beads(b, **p["beads"])
    if p.get("glasses"): m = st.Nodes("rim"); m.p.inputs["Metallic"].default_value = 1; m.p.inputs["Roughness"].default_value = .25; m.p.inputs["Base Color"].default_value = (.75, .60, .35, 1); spectacles(b, m.m, st.cornea_material())
    return P


def portrait(name, face, out, size=(600, 750), samples=40):
    st.reset(); b = Body(name, face); arms_down(b); attitude(b, b.look, twist=b.look[0] * .5); assemble(b, out, 2 if size[0] > 500 else 1); b.rig.solve(); H = b.on_head(b.eye[None] * (0, 1, 1))[0] * SCALE; h = H[1]; sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 112; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36
    st.aim(cam, (H[0] * .6 + .20, -1.75, h - .02), (H[0] * .6, 0, h - .112)); st.lights(h); st.shoot(os.path.join(out, f"{name}_{face}.png"), size, samples)


def figure(name, out, size=(420, 860), samples=24, pose=arms_down):
    st.reset(); b = Body(name); pose(b); attitude(b, b.p["look"]); assemble(b, out, 1); sc = bpy.context.scene; h = b.p["tall"]; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36
    st.aim(cam, (1.2, -2.9, h * .62), (0, 0, h * .5)); st.lights(h - .5, 1.6); st.shoot(os.path.join(out, f"{name}_fig.png"), size, samples, transparent=False)


if __name__ == "__main__":
    pk.ROOT, mode, out, who = sys.argv[1:5]; num = [int(x) for x in sys.argv[5:] if x.isdigit()]; os.makedirs(out, exist_ok=True)
    if mode == "portrait": portrait(who, sys.argv[5], out, *(((num[0], num[1]), num[2]) if num else ()))
    else: figure(who, out, *(((num[0], num[1]), num[2]) if num else ()))
