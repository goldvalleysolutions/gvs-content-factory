#!/usr/bin/env python3
"""GVS diagram template. Renders a diagram (flow, swimlane, ladder, grid) from a JSON spec to PNG.

Uses the Gold Valley diagram tokens and CSS from the Claude training deck (family A, airy docs). The tokens and
CSS are inlined below, so the tool runs on its own. If GVS_DIAGRAM_DECK points at a local copy of the deck folder
(the one holding storyboard.py), its storyboard.py is executed up to its build loop instead, and its assets/icons
are used as a fallback icon source.

Usage:
  python3 gvsdiagram.py SPEC.json -o OUT.png [--width 1080] [--scale 2] [--html OUT.html] [--article-display 720]
--article-display (or "article_display" in the spec) is for article graphics: every font is capped so it shows
at or below 16px body text at that display width. Leave it off for slides.
--line-width (or "line_width" in the spec) sets the connector line weight in displayed px. Defaults follow the
style guidelines (Nov 15 2026): slides 2px with 8x9px heads; articles (--article-display) 1.25px with 6x7px heads.
Heads scale with the line, modestly: 6x7 at 1.25px, 8x9 at 2px.
Width is the CSS canvas width (blog 1080, website 1200, slide 1600). Scale 2 gives a retina PNG.
"""
import argparse, base64, html as H, json, os, pathlib, re, socket, struct, subprocess, sys, tempfile, time, urllib.request

import base64, os, shutil
HERE = pathlib.Path(__file__).resolve().parent
DECK = pathlib.Path(os.environ['GVS_DIAGRAM_DECK']) if os.environ.get('GVS_DIAGRAM_DECK') else None

def _deck_tokens(deck):
    src = (deck/'storyboard.py').read_text().split('# Build groups')[0].replace('pathlib.Path(__file__).parent', 'pathlib.Path(%r)' % str(deck), 1)
    t = {'__file__': str(deck/'storyboard.py')}
    exec(src, t)
    return t

def _builtin_tokens():
    """Deck family A tokens and CSS (build.py BASE + family A rules), with Inter embedded when a font file is found."""
    brand, bdark, ink = '#EDAA4B', '#945D17', '#0F172A'  # Antique gold for gold text (Mike, Dec 4 2026)
    sl7, sl6, sl3, sl2, sl1 = '#334155', '#475569', '#CBD5E1', '#E2E8F0', '#F1F5F9'
    font = ''
    cands = [os.environ.get('GVS_DIAGRAM_FONT', '')] + [str(p) for p in HERE.glob('fonts/Inter*.ttf')]
    cands += [f for f in ('/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf',) if pathlib.Path(f).exists()]
    for c in cands:
        if c and pathlib.Path(c).is_file():
            font = base64.b64encode(pathlib.Path(c).read_bytes()).decode(); break
    css = """*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#fff;overflow:hidden}
body{font-family:Inter,sans-serif;color:INK;-webkit-font-smoothing:antialiased}
h1{font-weight:700;letter-spacing:-.025em}
.pill{display:inline-flex;align-items:center;gap:6px;background:INK;color:#fff;font-size:14px;font-weight:600;padding:4px 10px;border-radius:9999px}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:14px;font-weight:600;padding:3px 10px;border-radius:9999px;border:1.5px solid}
.legend{position:absolute;left:96px;right:96px;bottom:72px;display:flex;gap:32px;align-items:center;font-size:16px;color:SL6}
.legend .k{display:flex;align-items:center;gap:10px}.sw{width:28px;height:20px;border-radius:6px;border:2px solid}
.box{position:absolute;border:2px solid;border-radius:12px;padding:14px 16px}
.box .t{font-size:21px;font-weight:700;line-height:1.15}.box .s{font-size:16px;margin-top:5px;line-height:1.3}
.lab{position:absolute;left:0;top:0;padding:22px 20px;border-right:2px solid SL2;height:100%}
.lab .n{font-size:24px;font-weight:700}.lab .d{font-size:15px;color:SL6;margin-top:4px}
.kick{font-size:16px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:BDARK}
.rule{height:4px;width:120px;background:BRAND;border-radius:9999px;margin:20px 0 0}
"""
    for k, v in dict(BRAND=brand, BDARK=bdark, INK=ink, SL7=sl7, SL6=sl6, SL3=sl3, SL2=sl2, SL1=sl1).items():
        css = css.replace(k, v)
    if font:  # added after token replacement so token names inside the base64 are never rewritten
        css = "@font-face{font-family:Inter;src:url(data:font/ttf;base64," + font + ") format('truetype');font-weight:100 900}\n" + css
    return dict(BRAND=brand, BDARK=bdark, INK=ink, SL7=sl7, SL6=sl6, SL3=sl3, SL2=sl2, SL1=sl1, LANE='#FFFBF3',
                GREEN='#059669', GTINT='#ECFDF5', RED='#DC2626', RTINT='#FEF2F2',
                SHADOW='0 10px 15px -3px rgba(0,0,0,.1),0 4px 6px -4px rgba(0,0,0,.1)', A_CSS=css)

T = _deck_tokens(DECK) if DECK and (DECK/'storyboard.py').is_file() else _builtin_tokens()
BRAND, BDARK, INK, SL7, SL6, SL3, SL2, SL1 = (T[k] for k in ('BRAND','BDARK','INK','SL7','SL6','SL3','SL2','SL1'))
LANE, GREEN, GTINT, RED, RTINT, SHADOW, A_CSS = (T[k] for k in ('LANE','GREEN','GTINT','RED','RTINT','SHADOW','A_CSS'))
# Brand gold at 10% (was cream #FFFBF3). Override the deck token so this tool
# follows the tints rule: one fill 10%. D2-safe hex form is #EDAA4B1A.
LANE = CREAM = '#EDAA4B1A'
# Gold text on white (was the deck token #9A6700). Override so new graphics use
# Antique gold #945D17 (Mike, Dec 4 2026). Existing rendered graphics are unchanged.
BDARK = '#945D17'
# The deck CSS bakes its own gold text color into rules such as .kick, so normalize it too
# (built-in and GVS_DIAGRAM_DECK modes alike). Only outside the embedded font data.
_old_gold = lambda chunk: re.sub(r'#9A6700', '#945D17', chunk, flags=re.I)
_out, _pos = [], 0
for _m in re.finditer(r'data:font/ttf;base64,[^)]*\)', A_CSS):
    _out.append(_old_gold(A_CSS[_pos:_m.start()])); _out.append(_m.group(0)); _pos = _m.end()
_out.append(_old_gold(A_CSS[_pos:]))
A_CSS = ''.join(_out)

def ic(name, color, size):
    """Bootstrap icon by name: tools/icons first, then the deck's assets/icons when GVS_DIAGRAM_DECK is set."""
    for d in [HERE/'icons'] + ([DECK/'assets/icons'] if DECK else []):
        p = d/f'{name}.svg'
        if p.exists():
            s = re.sub(r'width="16" height="16"', f'width="{size}" height="{size}"', p.read_text())
            return s.replace('fill="currentColor"', f'fill="{color}"')
    raise SystemExit(f'unknown icon: {name} (add the Bootstrap Icons SVG to {HERE/"icons"})')

e = lambda s: H.escape(str(s), quote=False).replace('&amp;nbsp;', '&nbsp;')
PAD = 48            # outer padding around the diagram
KIND = {  # fill, border, sub-text colour, icon colour (deck ybox kinds; 'mike' renamed 'you')
    'you': (BRAND, BRAND, INK, INK), 'ai': ('#fff', SL3, SL6, BRAND),
    'safe': (GTINT, GREEN, SL7, GREEN), 'risk': (RTINT, RED, SL7, RED), 'trigger': (CREAM, BRAND, SL7, BDARK)}
LEGEND_TXT = {'you': 'Your step', 'ai': 'AI step', 'safe': 'Safe', 'risk': 'Risk: ask first', 'trigger': 'Scheduled trigger'}

def you_pill(fs=16):
    return f'<span class="pill" style="font-size:{fs}px">{ic("person-fill","#fff",fs)}You</span>'
def chip(text, kind='ai', fs=16, icon=None):
    c, bd, bg, dic = {'safe': (GREEN, GREEN, '#fff', 'check-circle-fill'), 'risk': (RED, RED, '#fff', 'exclamation-triangle-fill'),
                      'gold': (BDARK, BRAND, CREAM, None), 'ink': (INK, INK, '#fff', None), 'ai': (SL6, SL3, '#fff', None)}[kind]
    i = icon or dic
    return f'<span class="chip" style="font-size:{fs}px;color:{c};border-color:{bd};background:{bg}">{ic(i,c,fs-1) if i else ""}{e(text)}</span>'
def chip_html(c, fs):
    if isinstance(c, str): return chip(c, 'ai', fs)
    return chip(c['text'], c.get('kind', 'ai'), fs, c.get('icon'))

def title_html(t):
    # [[word]] renders in brand gold, like the deck's title highlight.
    # Antique gold for the highlight word: brand gold is never text on white (Mike, Dec 4 2026).
    return re.sub(r'\[\[(.+?)\]\]', lambda m: f'<span style="color:{BDARK}">{m.group(1)}</span>', e(t))

def header(spec, W):
    if not spec.get('title'): return '', 0
    k = f'<div class="kick" style="font-size:18px">{e(spec["kicker"])}</div>' if spec.get('kicker') else ''
    s = f'<div style="font-size:23px;color:{SL6};margin-top:10px;line-height:1.35">{e(spec["subtitle"])}</div>' if spec.get('subtitle') else ''
    import math
    tl = math.ceil(len(re.sub(r'\[\[|\]\]', '', spec['title'])) * 24.5 / (W - 2*PAD)); sl = math.ceil(len(spec.get('subtitle', '')) * 11.8 / (W - 2*PAD))
    h = (30 if k else 0) + 52*tl + (10 + 31*sl if s else 0) + 24 + 40
    return f'<div style="position:absolute;left:{PAD}px;top:40px;right:{PAD}px">{k}<h1 style="font-size:46px;line-height:1.12;margin-top:8px">{title_html(spec["title"])}</h1>{s}<div class="rule"></div></div>', h

def step_box(s, x, y, w, h, fs):
    kind = s.get('kind', 'ai'); bg, bd, sc, icc = KIND[kind]
    i = f'<div class="ico" style="position:absolute;top:14px;right:14px">{ic(s["icon"],icc,fs["icon"])}</div>' if s.get('icon') else ''
    num = f'<span style="opacity:.7;margin-right:8px">{e(s["n"])}</span>' if s.get('n') else ''
    sub = f'<div style="font-size:{fs["sub"]}px;color:{sc};margin-top:6px;line-height:1.3">{e(s["sub"])}</div>' if s.get('sub') else ''
    items = ''
    if s.get('items'):
        cols = s.get('item_cols', 2)
        items = f'<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:8px 12px;margin-top:12px">' + ''.join(
            f'<div style="display:flex;gap:8px;align-items:center;font-size:{fs["item"]}px;font-weight:600;color:{INK};line-height:1.2">{ic(it.get("icon","check-circle-fill"),BDARK if kind!="safe" else GREEN,fs["item"]+2)}{e(it["text"])}</div>'
            for it in s['items']) + '</div>'
    tags = []
    if kind == 'you': tags.append(you_pill(fs['chip']))
    tags += [chip_html(c, fs['chip']) for c in s.get('chips', [])]
    tag = f'<div style="position:absolute;left:16px;right:16px;bottom:14px;display:flex;flex-wrap:wrap;gap:8px">{"".join(tags)}</div>' if tags else ''
    return (f'<div class="box" data-id="{e(s["id"])}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{bg};border-color:{bd}{';border-style:dashed' if kind == 'trigger' else ''};padding:16px 16px">'
            f'{i}<div class="bt" style="font-size:{fs["title"]}px;font-weight:700;line-height:1.15;padding-right:{(fs["icon"]+ICON_CLEAR+6) if s.get("icon") else 0}px">{num}{e(s["title"])}</div>{sub}{items}{tag}</div>')

# Connectors: O2 style (infographic style guidelines, November 15, 2026). Gold hairline 1.25px #EDAA4B (standard gold, Mike Nov 16 2026; was #D99A3A),
# horizontal and vertical segments only with ~3px rounded corners, small closed triangle head in real pixels
# (markerUnits userSpaceOnUse), no dots, never crossing. The old 10x10 filled triangle without markerUnits
# scaled with the 2.5px stroke (about 25px heads) and made the arrows look heavy.
LINE = '#EDAA4B'; CORNER_R = 3; GAP_END = 4
SLIDE_LINE_W, ARTICLE_LINE_W = 2.0, 1.25   # style guidelines, Nov 15 2026 19:02 ET
LINE_W = SLIDE_LINE_W  # set per render (slide default); see head_size()

def head_size(lw):
    """Arrowhead length x width in displayed px for a line weight: 6x7 at 1.25px, 8x9 at 2px, never smaller than 6x7."""
    t = max(0.0, (lw - ARTICLE_LINE_W) / (SLIDE_LINE_W - ARTICLE_LINE_W))
    return round(6 + 2*t, 2), round(7 + 2*t, 2)
ART = 1.0   # article mode: canvas px per displayed px, so lines and heads show at real size (set by render)

def chevron(id, color=LINE, L=6, Wd=7, sw=LINE_W):
    """Arrowhead marker. Since Nov 15 2026 10:04 ET a small closed, filled triangle (was an open chevron);
    name kept for compatibility. Real pixels via markerUnits userSpaceOnUse, so it never scales with the line."""
    return (f'<marker id="{id}" markerUnits="userSpaceOnUse" markerWidth="{L}" markerHeight="{Wd}" refX="{L-0.5}" refY="{Wd/2}" orient="auto" overflow="visible">'
            f'<path d="M0,0 L{L},{Wd/2} L0,{Wd} Z" fill="{color}"/></marker>')

def path_d(pts, r=CORNER_R):
    """Orthogonal polyline -> SVG path with corners rounded to radius r (quadratic corners)."""
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i-1]]
    if r == 0 or len(pts) < 3: return 'M' + ' L'.join(f'{x},{y}' for x, y in pts)
    d = f'M{pts[0][0]},{pts[0][1]}'
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i-1], pts[i], pts[i+1]
        def toward(ax, ay, bx, by):
            dx, dy = bx - ax, by - ay; L = abs(dx) + abs(dy); rr = min(r, L/2)
            return (ax + dx/L*rr, ay + dy/L*rr)
        a = toward(x1, y1, x0, y0); b = toward(x1, y1, x2, y2)
        d += f' L{a[0]},{a[1]} Q{x1},{y1} {b[0]},{b[1]}'
    return d + f' L{pts[-1][0]},{pts[-1][1]}'

def arrow_svg(w, h, segs):
    """segs: (path_d, dashed). O2 connectors: gold hairline, small closed triangle head, dashed 4 3 for optional or loop."""
    k = ART
    out = ''.join(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="{LINE_W*k:g}" stroke-linejoin="round" marker-end="url(#gah)" {f"stroke-dasharray=\"{4*k:g} {3*k:g}\"" if dash else ""}{" class=\"loop\"" if len(sg) > 2 else ""}/>' for sg in segs for d, dash in [sg[:2]])
    hl, hw = head_size(LINE_W)
    return (f'<svg width="{w}" height="{h}" style="position:absolute;left:0;top:0;overflow:visible"><defs>{chevron("gah", L=hl*k, Wd=hw*k)}</defs>{out}</svg>')

def connect(a, b, a_lane, b_lane, a_pos, b_pos, vertical):
    """Orthogonal connector between two boxes (x,y,w,h), edge midpoint to edge midpoint. Side to side when the
    boxes sit level. Horizontal lanes, b beside a: an L from a's facing side midpoint into b's facing
    top or bottom midpoint. Otherwise (and always across rows in vertical lanes, so side midpoints stay free
    for level handoffs): bottom (or top) midpoint, a jog halfway between the rows, then into b's facing edge. Returns an SVG path with rounded corners."""
    ax, ay, aw, ah = a; bx, by, bw, bh = b; G = GAP_END
    if (not vertical and a_lane == b_lane) or (vertical and a_pos == b_pos and a_lane != b_lane):
        if bx > ax: x1, x2 = ax + aw, bx - G
        else: x1, x2 = ax, bx + bw + G
        y1, y2 = ay + ah/2, by + bh/2
        if abs(y1 - y2) < 1: return path_d([(x1, y1), (x2, y2)])
        xm = (x1 + x2) / 2
        return path_d([(x1, y1), (xm, y1), (xm, y2), (x2, y2)])
    x2 = bx + bw/2
    y2 = by - G if by > ay else by + bh + G
    if not vertical and (x2 > ax + aw or x2 < ax):
        # L shape: leave the side facing b at its midpoint, run level to b's centre, turn into b's facing edge.
        x1 = ax + aw if x2 > ax + aw else ax; y1 = ay + ah/2
        return path_d([(x1, y1), (x2, y1), (x2, y2)])
    if by > ay: y1 = ay + ah
    else: y1 = ay
    x1 = ax + aw/2
    if abs(x1 - x2) < 1: return path_d([(x1, y1), (x2, y2)])
    ym = (y1 + y2) / 2
    return path_d([(x1, y1), (x1, ym), (x2, ym), (x2, y2)])

def loop_path(a, b, vertical, depth=56):
    """Dashed rework loop from box a back to box b, routed orthogonally below the flow."""
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    # leave a's bottom edge off centre, toward b, so the centre stays free for the main path
    x1, y1 = ax + aw*(0.8 if bx > ax else 0.2), ay + ah; x2, y2 = bx + bw/2, by + bh + GAP_END
    yb = max(ay + ah, by + bh) + depth
    return path_d([(x1, y1), (x1, yb), (x2, yb), (x2, y2)]), ((x1 + x2) / 2, yb)

def legend_html(items, fs=18):
    k = ''.join(f'<div class="k" style="font-size:{fs}px">{sw}{t}</div>' for sw, t in items)
    return f'<div class="legend" style="position:static;flex-wrap:wrap;gap:12px 28px;font-size:{fs}px"><b style="color:{INK}">Legend</b>{k}</div>'
SW = lambda bg, bd, dash=False: f'<div class="sw" style="background:{bg};border-color:{bd}{";border-style:dashed" if dash else ""}"></div>'
def dash_sample():
    return f'<svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" stroke="{LINE}" stroke-width="{LINE_W*ART:g}" stroke-dasharray="4 3"/></svg>'

def auto_legend(spec, steps):
    if spec.get('legend') is False: return []
    if spec.get('legend'): return [(SW(*{'you': (BRAND,BRAND), 'ai': ('#fff',SL3), 'safe': (GTINT,GREEN), 'risk': (RTINT,RED), 'trigger': (CREAM,BRAND,True)}[l['kind']]) if l['kind'] in KIND
                                   else (dash_sample() if l['kind']=='loop' else '<span style="font-size:20px">💲</span>'), (l['text'] + (' ' + you_pill() if l['kind']=='you' else ''))) for l in spec['legend']]
    used = []
    for s in steps:
        if s.get('kind', 'ai') not in used: used.append(s.get('kind', 'ai'))
    out = [(SW(*{'you': (BRAND,BRAND), 'ai': ('#fff',SL3), 'safe': (GTINT,GREEN), 'risk': (RTINT,RED), 'trigger': (CREAM,BRAND,True)}[k]), LEGEND_TXT[k] + (' ' + you_pill() if k=='you' else '')) for k in ['you','ai','safe','risk','trigger'] if k in used]
    if any(ed.get('loop') for ed in spec.get('edges', [])): out.append((dash_sample(), 'Rework loop'))
    if '💲' in json.dumps(spec, ensure_ascii=False): out.append(('<span style="font-size:20px">💲</span>', 'Paid plans only'))
    return out

FS = {'title': 26, 'sub': 20, 'chip': 16, 'icon': 28, 'item': 18}
ICON_CLEAR = 12     # minimum gap between a box title and the top-right icon
LOOP_LABEL_PAD = 18 # half the loop label pill, plus a gap, below the loop line
LOOP_GAP = 24       # gap between a rework loop (or its label) and the note or legend below

def render_swimlane(spec, W, top, ladder=False):
    vertical = spec.get('orientation', 'horizontal') == 'vertical'
    lanes = spec['lanes']; steps = spec['steps']; L = {l['id']: k for k, l in enumerate(lanes)}
    CW = W - 2*PAD; GAP = spec.get('gap', 64); pos = lambda s: s['pos']
    npos = max(pos(s) for s in steps) + 1
    defh = spec.get('box_h', 150)
    if vertical:
        HH = 84; wts = [l.get('weight', 1) for l in lanes]; lw = [CW * w / sum(wts) for w in wts]
        lx = [PAD + sum(lw[:k]) for k in range(len(lanes))]
        rowh = [max([s.get('h', defh) for s in steps if pos(s) == r] or [defh]) for r in range(npos)]
        ga = {int(k): v for k, v in spec.get('gap_after', {}).items()}
        ry = [top + HH + 28 + sum(rowh[:r]) + sum(ga.get(q, GAP) for q in range(r)) for r in range(npos)]
        BH = ry[-1] + rowh[-1] + 28 - top
        geo = {}
        for s in steps:
            k = L[s['lane']]; bw = lw[k] - 40
            geo[s['id']] = (lx[k] + 20, ry[pos(s)], bw, rowh[pos(s)])
        bg = ''.join(f'<div style="position:absolute;left:{lx[k]}px;top:{top}px;width:{lw[k]}px;height:{BH}px;background:{LANE if l.get("you") else "#fff"};border-left:2px solid {SL2};{"border-right:2px solid "+SL2 if k==len(lanes)-1 else ""}"></div>'
                     f'<div style="position:absolute;left:{lx[k]}px;top:{top}px;width:{lw[k]}px;height:{HH}px;border-bottom:2px solid {SL2};padding:16px 20px"><div style="font-size:24px;font-weight:700">{e(l["name"])}</div><div style="font-size:16px;color:{SL6};margin-top:3px">{e(l.get("sub",""))}</div></div>'
                     for k, l in enumerate(lanes))
        bg = f'<div style="position:absolute;left:{PAD}px;top:{top}px;width:{CW}px;height:{BH}px;border-top:2px solid {SL2};border-bottom:2px solid {SL2}"></div>' + bg
    else:
        LW = 190; HG = spec.get('col_gap', 22); colw = (CW - LW - 20 + HG) / npos; bw = colw - HG
        lh = []
        for k, l in enumerate(lanes):
            ins = [s for s in steps if L[s['lane']] == k]
            base = max([s.get('h', defh) for s in ins] or [defh]) + 48
            if ladder and k == len(lanes) - 1: base += spec.get('rise', 70) * (len(ins) - 1)
            lh.append(l.get('h', base))
        if not ladder and any(ed.get('loop') for ed in spec.get('edges', [])):
            # A rework loop runs depth px below the lowest box bottom. Make sure the lanes reach past it
            # (plus the loop label), so the loop never runs into the note or legend below.
            depth = max([ed.get('depth', 56) for ed in spec.get('edges', []) if ed.get('loop')])
            lowest = max(L[s['lane']] for s in steps)
            # Room between the bottom of the lowest box and the bottom of the lane stack.
            low_h = max(s.get('h', defh) for s in steps if L[s['lane']] == lowest)
            room = lh[lowest] - 24 - low_h + sum(lh[lowest+1:])
            need = depth + LOOP_LABEL_PAD + 12     # loop depth + label + padding above the lane bottom
            if room < need:
                lh[-1] += need - room
        ly = [top + sum(lh[:k]) for k in range(len(lanes))]
        BH = sum(lh); geo = {}
        for s in steps:
            k = L[s['lane']]; h = s.get('h', defh); x = PAD + LW + 20 + pos(s) * colw
            y = ly[k] + 24
            if ladder and k == len(lanes) - 1:
                ins = [t for t in steps if L[t['lane']] == k]; j = ins.index(s)
                y = ly[k] + lh[k] - 24 - h - spec.get('rise', 70) * j
            geo[s['id']] = (x, y, bw, h)
        bg = ''.join(f'<div style="position:absolute;left:{PAD}px;top:{ly[k]}px;width:{CW}px;height:{lh[k]}px;background:{LANE if l.get("you") else "#fff"};border-top:2px solid {SL2}">'
                     f'<div class="lab" style="width:{LW}px"><div class="n">{e(l["name"])}</div><div class="d" style="font-size:16px">{e(l.get("sub",""))}</div></div></div>' for k, l in enumerate(lanes))
        bg += f'<div style="position:absolute;left:{PAD}px;top:{top+BH}px;width:{CW}px;border-top:2px solid {SL2}"></div>'
    S = {s['id']: s for s in steps}; segs = []; labels = ''; loop_extent = []
    for ed in spec.get('edges', []):
        a, b = S[ed['from']], S[ed['to']]
        if ed.get('loop'):
            d, (lxp, lyp) = loop_path(geo[a['id']], geo[b['id']], vertical, ed.get('depth', 56)); segs.append((d, True, True))
            loop_extent.append(lyp + (LOOP_LABEL_PAD if ed.get('label') else 0))
            if ed.get('label'):
                labels += f'<div class="loop-label" style="position:absolute;left:{lxp}px;top:{lyp}px;transform:translate(-50%,-50%);background:#fff;border:1px solid {SL3};padding:2px 10px;border-radius:9999px;font-size:17px;font-weight:600;color:{SL7};white-space:nowrap">{e(ed["label"])}</div>'
        else:
            segs.append((connect(geo[a['id']], geo[b['id']], a['lane'], b['lane'], pos(a), pos(b), vertical), bool(ed.get('dash'))))
    boxes = ''.join(step_box(s, *geo[s['id']], FS) for s in steps)
    bottom = top + BH
    if loop_extent:  # never start the note or legend above a rework loop
        bottom = max(bottom, max(loop_extent) + LOOP_GAP - 24)
    return bg + arrow_svg(W, max(top + BH, bottom) + 80, segs) + boxes + labels, bottom, steps

def render_flow(spec, W, top):
    """Numbered path of steps in rows (snake when it wraps). Deck slide 2 top row style: gold numbered boxes, or kinds per step."""
    steps = spec['steps']; per = spec.get('per_row', 4); CW = W - 2*PAD; G = 56
    bw = (CW - G*(per-1)) / per; h = spec.get('box_h', 170); geo = {}; segs = []
    for k, s in enumerate(steps):
        s.setdefault('id', f's{k}'); s.setdefault('n', str(k+1)); r, c = divmod(k, per)
        if r % 2: c = per - 1 - c
        geo[s['id']] = (PAD + c*(bw+G), top + r*(h+G), bw, h, r)
    for a, b in zip(steps, steps[1:]):
        ax, ay, aw, ah, ar = geo[a['id']]; bx, by, bw_, bh, br = geo[b['id']]
        if ar == br:
            segs.append((path_d([(ax+aw if bx>ax else ax, ay+ah/2), (bx-GAP_END if bx>ax else bx+bw_+GAP_END, by+bh/2)]), False))
        else: segs.append((path_d([(ax+aw/2, ay+ah), (ax+aw/2, (ay+ah+by)/2), (bx+bw_/2, (ay+ah+by)/2), (bx+bw_/2, by-GAP_END)]), False))
    rows = (len(steps) - 1)//per + 1; bottom = top + rows*h + (rows-1)*G
    boxes = ''.join(step_box(s, *geo[s['id']][:4], FS) for s in steps)
    return arrow_svg(W, bottom + 40, segs) + boxes, bottom, steps

def render_grid(spec, W, top):
    """Icon card grid (deck slide 15 'More skills' style). Optional 'example': true adds the gold Example chip."""
    cards = spec['cards']; cols = spec.get('cols', 2); CW = W - 2*PAD
    ex = f'<span class="chip" style="position:absolute;top:16px;right:18px;font-size:15px;padding:3px 10px;color:{BDARK};border-color:{BRAND};background:{CREAM}">Example</span>' if spec.get('example') else ''
    lab = f'<div style="font-size:16px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:{BDARK};margin-bottom:14px">{e(spec["label"])}</div>' if spec.get('label') else ''
    card = lambda c: (f'<div style="background:#fff;border:{"2px solid "+BRAND if c.get("gold") else "1px solid "+SL2};border-radius:1rem;box-shadow:{SHADOW};padding:24px 22px;display:flex;gap:16px;align-items:flex-start">'
                      f'<div style="flex:none;width:52px;height:52px;border-radius:.75rem;background:{CREAM};border:1px solid {BRAND};display:flex;align-items:center;justify-content:center">{ic(c.get("icon","check-circle-fill"),BDARK,26)}</div>'
                      f'<div><div style="font-size:24px;font-weight:700;line-height:1.2">{e(c["title"])}{" 💲" if c.get("paid") else ""}</div><div style="font-size:19px;color:{SL6};margin-top:6px;line-height:1.35">{e(c.get("sub",""))}</div></div></div>')
    rows = (len(cards) + cols - 1)//cols; ch = spec.get('card_h', 150)
    inner = f'<div style="position:absolute;left:{PAD}px;top:{top}px;width:{CW}px;background:{SL1};border-radius:1rem;padding:26px 26px">{ex}{lab}<div style="display:grid;grid-template-columns:repeat({cols},1fr);grid-auto-rows:{ch}px;gap:20px">{"".join(card(c) for c in cards)}</div></div>'
    hgt = 52 + (30 if lab else 0) + rows*ch + (rows-1)*20
    return inner, top + hgt, []

def article_cap(doc, W, display, body=16):
    """Article use: the PNG shows at `display` CSS px wide in an article with `body` px text, so every
    font-size in the W-wide canvas is capped at body*W/display. Slides and decks do not pass this."""
    cap = body * W / display
    return re.sub(r'font-size:\s*([0-9.]+)px', lambda m: f'font-size:{min(float(m.group(1)), cap):g}px', doc)

def build_html(spec, W):
    head, hh = header(spec, W); top = 40 + hh if head else PAD
    t = spec['type']
    body, bottom, steps = {'swimlane': lambda: render_swimlane(spec, W, top), 'ladder': lambda: render_swimlane(spec, W, top, ladder=True),
                           'flow': lambda: render_flow(spec, W, top), 'grid': lambda: render_grid(spec, W, top)}[t]()
    y = bottom + 24
    if t == 'swimlane' and spec.get('orientation') == 'vertical': y += 0
    extra = ''
    if spec.get('note'):
        n = spec['note']
        extra += f'<div style="position:absolute;left:{PAD}px;right:{PAD}px;top:{y}px;display:flex;gap:12px;align-items:flex-start;font-size:21px;color:{SL7};line-height:1.4">{ic(n.get("icon","inbox"),BRAND,24)}<span><b style="color:{INK}">{e(n.get("lead",""))}</b> {e(n["text"])}</span></div>'
        y += 34 * (1 + len(n['text']) * 11 // (W - 2*PAD - 40)) + 16
    lg = auto_legend(spec, steps) if t != 'grid' else ([] if not spec.get('legend') else auto_legend(spec, steps))
    if lg:
        extra += f'<div style="position:absolute;left:{PAD}px;right:{PAD}px;top:{y}px;border-top:1px solid {SL2};padding-top:16px">{legend_html(lg)}</div>'
        y += 16 + 34 * (1 + len(lg) // max(1, W // 300)) + 8
    Hh = int(y + 36)
    check = """<script>document.fonts.ready.then(()=>{const bad=[];document.querySelectorAll('.box').forEach(b=>{if(b.scrollHeight>b.clientHeight+1||b.scrollWidth>b.clientWidth+1)bad.push(b.dataset.id);
const t=b.querySelector('.bt'),g=b.lastElementChild;if(g&&t&&g!==t&&g.style.position==='absolute'){const r1=b.children[b.children.length-1].getBoundingClientRect();
const kids=[...b.children].filter(c=>c.style.position!=='absolute');const last=kids[kids.length-1];if(last&&last.getBoundingClientRect().bottom>r1.top-4)bad.push(b.dataset.id+':tags')}});
document.querySelectorAll('.box').forEach(b=>{const ic=b.querySelector('.ico'),t=b.querySelector('.bt');if(!ic||!t)return;
const ir=ic.getBoundingClientRect(),rg=document.createRange();rg.selectNodeContents(t);
for(const r of rg.getClientRects()){if(r.width>0&&r.right>ir.left-6&&r.left<ir.right&&r.bottom>ir.top&&r.top<ir.bottom+6){bad.push(b.dataset.id+':icon');break}}});
const lp=[...document.querySelectorAll('path.loop')].map(p=>p.getBoundingClientRect());
const tx=[...document.querySelectorAll('body *')].filter(n=>!n.closest('svg')&&!n.closest('.box')&&n.children.length===0&&!n.closest('.loop-label')&&n.textContent.trim());
for(const l of lp){for(const n of tx){const r=n.getBoundingClientRect();if(r.width>0&&l.bottom>r.top&&l.top<r.bottom&&l.right>r.left&&l.left<r.right){bad.push('loop-overlap');break}}}
document.body.setAttribute('data-overflow',[...new Set(bad)].join(','));document.body.setAttribute('data-checked','1')});</script>"""
    css = A_CSS.replace('html,body{height:100%;background:#fff;overflow:hidden}', 'html,body{background:#fff;overflow:hidden}')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css}div,h1{{text-wrap:pretty}}</style></head>'
            f'<body style="width:{W}px;height:{Hh}px;position:relative">{head}{body}{extra}{check}</body></html>'), Hh

def chrome():
    """Headless Chromium: CHROME_BIN, then Playwright's cached headless shell, then Chrome or Chromium on PATH."""
    if os.environ.get('CHROME_BIN') and pathlib.Path(os.environ['CHROME_BIN']).exists():
        return os.environ['CHROME_BIN']
    hits = sorted(pathlib.Path.home().glob('.cache/ms-playwright/**/chrome-headless-shell'))
    hits = [h for h in hits if h.is_file()]
    if hits: return str(hits[0])
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        p = shutil.which(name)
        if p: return p
    raise SystemExit('No headless Chromium found. Set CHROME_BIN, or use --html to write the page and screenshot it yourself.')


def _recv_exact(sock, n):
    buf = b''
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError('closed')
        buf += chunk
    return buf


class _WS:
    """Minimal WebSocket client for the Chrome DevTools protocol (standard library only)."""
    def __init__(self, url):
        from urllib.parse import urlparse
        u = urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f'GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n'
                        f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        data = b''
        while b'\r\n\r\n' not in data:
            data += self.s.recv(4096)
        self.buf = data.split(b'\r\n\r\n', 1)[1]

    def send(self, text):
        payload = text.encode(); mask = os.urandom(4); n = len(payload)
        hdr = bytes([0x81])
        if n < 126: hdr += bytes([0x80 | n])
        elif n < 65536: hdr += bytes([0x80 | 126]) + struct.pack('!H', n)
        else: hdr += bytes([0x80 | 127]) + struct.pack('!Q', n)
        self.s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _read(self, n):
        if len(self.buf) >= n:
            out, self.buf = self.buf[:n], self.buf[n:]
            return out
        out, self.buf = self.buf, b''
        return out + _recv_exact(self.s, n - len(out))

    def recv(self):
        msg = b''
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126: n = struct.unpack('!H', self._read(2))[0]
            elif n == 127: n = struct.unpack('!Q', self._read(8))[0]
            data = self._read(n)
            if b2 & 0x80:
                mask = self._read(4)
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b1 & 0x0F
            if op == 8: raise ConnectionError('closed')
            if op in (9, 10): continue
            msg += data
            if b1 & 0x80: return msg.decode()


def cdp_capture(browser, hp, out, W, Hh, scale):
    """Screenshot and overlap check through the DevTools protocol. Used when headless Chrome writes the
    page but does not exit after --screenshot or --dump-dom. Returns the data-overflow value, or None.
    The scale is applied once, as deviceScaleFactor; the clip scale stays 1 so the two do not multiply."""
    port_sock = socket.socket(); port_sock.bind(('127.0.0.1', 0)); port = port_sock.getsockname()[1]; port_sock.close()
    profile = tempfile.mkdtemp(prefix='gvsdiagram-cdp-')
    proc = subprocess.Popen([browser, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-gpu-compositing',
                             '--hide-scrollbars', '--proxy-server=127.0.0.1:9', f'--remote-debugging-port={port}',
                             '--user-data-dir=' + profile, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        targets = None
        for _ in range(80):
            try:
                targets = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=1)); break
            except Exception:
                time.sleep(0.25)
        if not targets:
            return None
        page = next(t for t in targets if t.get('type') == 'page')
        ws = _WS(page['webSocketDebuggerUrl'])
        seq = [0]
        def send(method, params=None):
            seq[0] += 1; me = seq[0]
            ws.send(json.dumps({'id': me, 'method': method, 'params': params or {}}))
            while True:
                d = json.loads(ws.recv())
                if d.get('id') == me:
                    return d
        send('Page.enable')
        send('Emulation.setDeviceMetricsOverride', {'width': int(W), 'height': int(Hh), 'deviceScaleFactor': scale, 'mobile': False})
        send('Page.navigate', {'url': pathlib.Path(hp).resolve().as_uri()})
        for _ in range(40):
            time.sleep(0.25)
            r = send('Runtime.evaluate', {'expression': 'document.body.getAttribute("data-checked")', 'returnByValue': True})
            if r.get('result', {}).get('result', {}).get('value') == '1':
                break
        time.sleep(0.3)
        r = send('Runtime.evaluate', {'expression': 'document.body.getAttribute("data-overflow")', 'returnByValue': True})
        bad = r.get('result', {}).get('result', {}).get('value')
        shot = send('Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': True,
                                               'clip': {'x': 0, 'y': 0, 'width': int(W), 'height': int(Hh), 'scale': 1}})
        pathlib.Path(out).write_bytes(base64.b64decode(shot['result']['data']))
        return bad if bad is not None else ''
    finally:
        proc.kill()
        try: proc.wait(timeout=5)
        except Exception: pass
        shutil.rmtree(profile, ignore_errors=True)


def render(spec, out, W=1080, scale=2, html_out=None, article_display=None, line_width=None):
    """line_width: connector weight in displayed px. Default: 2 for slides, 1.25 in article mode."""
    global ART, LINE_W
    article_display = article_display or spec.get('article_display')
    ART = W / article_display if article_display else 1.0
    LINE_W = float(line_width or spec.get('line_width') or (ARTICLE_LINE_W if article_display else SLIDE_LINE_W))
    doc, Hh = build_html(spec, W)
    if article_display: doc = article_cap(doc, W, article_display)
    hp = pathlib.Path(html_out) if html_out else pathlib.Path(tempfile.mkdtemp())/'d.html'
    hp.write_text(doc)
    B = chrome(); base = [B, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-gpu-compositing', '--hide-scrollbars',
                          '--proxy-server=127.0.0.1:9', '--user-data-dir=' + tempfile.mkdtemp()]
    outp = pathlib.Path(out)
    if outp.exists(): outp.unlink()
    try:
        subprocess.run(base + [f'--window-size={W},{Hh}', f'--force-device-scale-factor={scale}', f'--screenshot={out}', f'file://{hp.resolve()}'], capture_output=True, timeout=25)
    except subprocess.TimeoutExpired:
        pass
    dom = ''
    if outp.exists():
        try:
            dom = subprocess.run(base + [f'--window-size={W},{Hh}', '--virtual-time-budget=3000', '--dump-dom', f'file://{hp.resolve()}'], capture_output=True, text=True, timeout=25).stdout
        except subprocess.TimeoutExpired:
            dom = ''
    m = re.search(r'data-overflow="([^"]*)"', dom)
    if m and outp.exists():
        return Hh, m.group(1)
    bad = cdp_capture(B, hp, out, W, Hh, scale)
    return Hh, bad if bad is not None else 'check did not run'

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec'); ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--width', type=int, default=None); ap.add_argument('--scale', type=float, default=2); ap.add_argument('--html')
    ap.add_argument('--article-display', type=int, default=None, help='article mode: display width in CSS px (e.g. 720); caps every font at 16px as displayed')
    ap.add_argument('--line-width', type=float, default=None, help='connector line weight in displayed px (default 2 for slides, 1.25 for articles)')
    a = ap.parse_args(); spec = json.loads(pathlib.Path(a.spec).read_text())
    W = a.width or spec.get('width', 1080)
    Hh, bad = render(spec, a.out, W, a.scale, a.html, a.article_display, a.line_width)
    print(f'{a.out}: {int(W*a.scale)} x {int(Hh*a.scale)} px (canvas {W} x {Hh})')
    if bad: print(f'WARNING overlap or overflow in: {bad}  (":icon" = title meets the top-right icon; ":tags" = text meets the chip row; '
          f'"loop-overlap" = a rework loop crosses text; otherwise raise box_h or the step "h")'); sys.exit(2)

if __name__ == '__main__':
    main()
