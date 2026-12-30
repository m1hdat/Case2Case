"""Logo Case2Case (bản A) bằng nét vector phẳng, và các hình cho app dựng từ nó.
  python make_logo.py <src/ui/fonts/playfair.ttf> <thư mục svg>      rồi đổi sang PNG:
  godot --headless -s <đường dẫn>/raster_svg.gd -- <thư mục svg> src/ui/app_icon
Android chỉ hiện 2/3 giữa của khung icon rồi tự cắt tròn hay vuông, nên mũ, mặt và ria nằm gọn trong phần giữa; vai áo tràn ra mép."""
import sys,math
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
FONT,OUT=sys.argv[1:3]
WINE,INK,GOLD,PAPER,CREAM,RED='#5A181B','#110E0E','#CE9E50','#E5CFA4','#F6E8CC','#D23A2A'
CROWN='M96 169L96 116C97 30 160-24 250-24C340-24 392 26 398 102C330 98 275 120 200 149C160 163 130 169 96 169Z'
BRIM='M50 178C105 186 160 183 215 163C275 141 310 117 385 114C445 116 472 142 472 170C472 202 446 222 420 230{under}C60 240 31 215 31 195C31 184 40 177 50 178Z'
BRIM_FACE=BRIM.format(under='L315 175C250 178 180 203 109 214L105 246')
BRIM_OPEN=BRIM.format(under='C380 196 340 184 300 186C235 190 180 226 105 246')
HAIR='M310 172L315 203C330 217 337 231 337 257L357 259C362 238 376 223 391 223C404 224 410 236 410 252C408 285 398 312 382 324L384 330L396 331C420 296 424 262 420 226Z'
FACE='M109 213L318 172L315 203C330 217 337 231 337 257L357 259C362 238 376 223 391 223C404 224 410 236 410 252C408 285 398 312 380 323L381 354C350 395 310 425 255 449L172 441C160 433 153 415 150 408L133 362C122 330 108 300 117 270L106 246Z'
SHADE='M109 213L318 172L315 198C265 192 215 212 156 233C162 241 167 246 165 256C160 285 152 300 150 320C152 332 165 335 182 333L183 365L139 384L133 362C122 330 108 300 117 270L106 246Z'
CHIN='M136 372L184 372C172 400 172 428 196 445L172 441C160 433 153 415 150 408Z'
JAW='M343 366C322 401 278 427 228 445L172 441L190 452L222 492L229 490L255 449C302 426 334 402 343 366Z'
TASH='M110 350C104 358 103 372 112 379C122 386 140 386 152 383C166 380 176 372 183 363C195 374 215 381 240 381C262 381 280 370 281 356C281 349 278 343 273 342C276 352 270 360 258 360C242 360 232 344 215 337C203 332 192 334 183 341C173 334 160 335 150 343C142 350 137 362 128 365C118 366 109 360 110 350Z'
COLLAR='M186 454L198 456L222 491L229 489L255 449C310 425 350 395 380 350L387 369C365 420 310 465 250 525C215 562 190 595 177 622C163 592 157 570 158 545C160 515 172 493 195 485L172 479Z'
COAT_R='M382 326L396 331C412 334 420 342 426 353L456 411L528 470C480 556 380 632 177 640L177 622C190 595 215 562 250 525C310 465 365 420 387 369L380 350Z'
COAT_L='M150 408C118 425 95 450 79 472L122 505L73 535C92 580 128 622 177 640L177 622C163 592 157 570 158 545C160 515 172 493 195 485L172 479L186 454L168 441Z'
LAPEL='M456 411L414 511L334 507'
def p(d,c): return f'<path d="{d}" fill="{c}"/>'
def bust(bg=WINE):
    return ''.join((p(COAT_L,INK),p(COAT_R,INK),p(HAIR,INK),p(FACE,PAPER),p(SHADE,GOLD),p(CHIN,GOLD),p(JAW,bg),p(COLLAR,CREAM),p(CROWN,INK),p(BRIM_FACE,INK),p(TASH,INK),f'<path d="{LAPEL}" fill="none" stroke="{bg}" stroke-width="11" stroke-linejoin="miter"/>'))
F={}
def font(w):
    if w not in F: F[w]=instantiateVariableFont(TTFont(FONT),{'wght':w})
    return F[w]
def glyph(ch,size,x,y,w=700):
    f=font(w); gs=f.getGlyphSet(); n=f.getBestCmap()[ord(ch)]
    if ch.isdigit() and n+'.lf' in gs: n+='.lf'
    k=size/f['head'].unitsPerEm; pen=SVGPathPen(gs,lambda v:f'{v:.2f}'); gs[n].draw(TransformPen(pen,(k,0,0,-k,x,y))); b=BoundsPen(gs); gs[n].draw(b)
    return pen.getCommands(),gs[n].width*k,[v*k for v in b.bounds]
def ring(cx,cy,rx,ry,c,w):
    q=[]
    for i in range(82):
        t=i/72; a=t*math.tau-2.2; r=.94+.05*t+.012*math.sin(a*3+1); q.append(f'{cx+math.cos(a)*rx*r:.1f} {cy+math.sin(a)*ry*r:.1f}')
    return f'<path d="M{"L".join(q)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def word(cx,base,size,style,ink=PAPER,two=GOLD,track=.07):
    """style: ring = khoanh bút chì đỏ quanh số 2; plain = số 2 vàng; """
    parts=[];x=0
    for i,ch in enumerate('CASE2CASE'):
        s=size*(1.0 if ch!='2' else 1.0); gap=size*(.17 if style=='ring' else .05) if ch=='2' else 0
        x+=gap; d,adv,b=glyph(ch,s,x,base); parts.append((d,ch,x,b)); x+=adv+gap+(size*track if i<8 else 0)
    o=''; dx=cx-x/2
    for d,ch,gx,b in parts:
        o+=p(d,two if ch=='2' else ink)
        if ch=='2' and style=='ring': o+=ring(gx+(b[0]+b[2])/2,base-(b[1]+b[3])/2,size*.40,size*.53,RED,size*.05)
    return f'<g transform="translate({dx:.2f} 0)">{o}</g>',x
def rule(cx,y,half,c=GOLD): return f'<path d="M{cx-half} {y}H{cx-14}M{cx+14} {y}H{cx+half}" stroke="{c}" stroke-width="2.4"/><path d="M{cx} {y-7}L{cx+7} {y}L{cx} {y+7}L{cx-7} {y}Z" fill="{c}"/>'
def svg(n,w,h,body,bg=WINE,box=None):
    x,y,bw,bh=box or (0,0,w,h)
    open(f'{OUT}/{n}.svg','w',encoding='utf8').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {bw} {bh}" width="{w}" height="{h}">'+(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="{bg}"/>' if bg else '')+body+'</svg>')
def at(x,y,k,b): return f'<g transform="translate({x} {y}) scale({k})">{b}</g>'
ICON=at(512-250*1.2,512-222*1.2,1.2,bust()); FULL=(0,0,1024,1024); SEEN=(171,171,682,682)
if __name__=='__main__':
    svg('front',432,432,ICON,None,FULL); svg('back',432,432,'',WINE,FULL)
    solid=''.join(p(d,'#fff') for d in (COAT_L,COAT_R,HAIR,CROWN,BRIM_FACE,TASH))
    svg('mono',432,432,at(512-250*1.2,512-222*1.2,1.2,solid),None,FULL)
    rounded=f'<defs><clipPath id="r"><rect x="171" y="171" width="682" height="682" rx="150"/></clipPath></defs><g clip-path="url(#r)"><rect x="171" y="171" width="682" height="682" fill="{WINE}"/>{ICON}</g>'
    svg('main',512,512,rounded,None,SEEN); svg('main_192',192,192,rounded,None,SEEN)
    svg('splash',1280,720,at(640-280*.66,58,.66,bust())+word(640,618,82,'ring')[0])
