"""Original line illustrations for the website (hand-drawn style: ink outlines,
muted fills). Generic objects only: no characters, no franchise assets."""

INK = "#292724"

HERO = f"""<svg viewBox="0 0 460 360" role="img" aria-labelledby="hero-t">
<title id="hero-t">Illustration: a tangle of cables on an old office desk straightens into three
tidy lines (bronze, silver, gold) that feed a vintage television showing a bar chart, beside a stack
of stamped papers and a cup of tea.</title>
<g fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <!-- desk -->
  <path d="M18 300 L442 300" /><path d="M40 300 L40 350 M420 300 L420 350" stroke-width="2" />
  <!-- tangled cable, left -->
  <path d="M22 220 C60 160, 10 140, 52 120 S110 170, 70 190 S30 240, 90 232 S130 180, 110 160
           S70 150, 96 205 S150 250, 160 226" stroke="#795B40" stroke-width="2" />
  <!-- three tidy lines: bronze, silver, gold -->
  <path d="M160 226 C180 220, 190 214, 214 214 L250 214" stroke="#9A6A3B" stroke-width="3" />
  <path d="M160 230 C182 228, 192 226, 214 226 L250 226" stroke="#8C8577" stroke-width="3" />
  <path d="M160 234 C184 236, 194 238, 214 238 L250 238" stroke="#C39B47" stroke-width="3" />
  <!-- television -->
  <rect x="250" y="150" width="170" height="140" rx="14" fill="#FAF6EC" />
  <rect x="266" y="166" width="118" height="100" rx="18" fill="#F4ECD8" />
  <circle cx="402" cy="190" r="7" /><circle cx="402" cy="214" r="7" />
  <path d="M398 240 L406 240 M398 250 L406 250 M398 260 L406 260" stroke-width="1.6" />
  <path d="M300 150 L280 112 M330 150 L352 108" stroke-width="1.8" />
  <path d="M270 290 L262 300 M400 290 L408 300" />
  <!-- bar chart on the screen -->
  <path d="M282 252 L370 252" stroke-width="1.5" />
  <rect x="288" y="226" width="12" height="26" fill="#52613D" stroke-width="1.4" />
  <rect x="306" y="210" width="12" height="42" fill="#A8B94E" stroke-width="1.4" />
  <rect x="324" y="196" width="12" height="56" fill="#793C35" stroke-width="1.4" />
  <rect x="342" y="216" width="12" height="36" fill="#C39B47" stroke-width="1.4" />
  <!-- paper stack with stamp -->
  <path d="M70 300 L76 262 L176 258 L172 300 Z" fill="#FAF6EC" />
  <path d="M74 282 L174 279 M75 271 L175 268" stroke-width="1.4" />
  <path d="M80 258 L84 246 L180 244 L176 258" fill="#F4ECD8" stroke-width="1.8" />
  <rect x="120" y="284" width="44" height="12" rx="1" stroke="#793C35" stroke-width="1.6" transform="rotate(-6 142 290)" />
  <!-- tea -->
  <path d="M196 268 L200 298 L228 298 L232 268 Z" fill="#FAF6EC" />
  <path d="M232 276 C244 276, 244 290, 230 290" />
  <path d="M206 258 C202 250, 212 246, 208 238 M220 258 C216 250, 226 246, 222 238" stroke="#795B40" stroke-width="1.4" />
</g>
<text x="300" y="342" font-family="IBM Plex Mono, monospace" font-size="10" fill="#795B40">bronze → silver → gold</text>
</svg>"""

CABINET = f"""<svg viewBox="0 0 160 190" role="img" aria-label="Illustration: a three-drawer filing cabinet with labelled drawers: bronze, silver, gold.">
<g fill="#FAF6EC" stroke="{INK}" stroke-width="2" stroke-linejoin="round">
  <rect x="20" y="10" width="120" height="170" rx="4" />
  <rect x="32" y="22" width="96" height="46" rx="2" /><rect x="32" y="76" width="96" height="46" rx="2" /><rect x="32" y="130" width="96" height="42" rx="2" />
  <rect x="62" y="30" width="36" height="12" fill="#F4ECD8" stroke-width="1.4" /><rect x="62" y="84" width="36" height="12" fill="#F4ECD8" stroke-width="1.4" />
  <rect x="62" y="138" width="36" height="12" fill="#F4ECD8" stroke-width="1.4" />
  <path d="M68 54 L92 54 M68 108 L92 108 M68 160 L92 160" stroke-width="3" stroke-linecap="round" />
</g>
<g font-family="IBM Plex Mono, monospace" font-size="7" fill="#795B40" text-anchor="middle">
  <text x="80" y="39">BRONZE</text><text x="80" y="93">SILVER</text><text x="80" y="147">GOLD</text></g>
<path d="M122 8 l10 -6 l6 12 l-10 4 z" fill="#A8B94E" stroke="{INK}" stroke-width="1.2" />
</svg>"""

STAMP = f"""<svg viewBox="0 0 150 150" role="img" aria-label="Illustration: a rubber stamp beside an ink pad.">
<g fill="#FAF6EC" stroke="{INK}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
  <path d="M56 20 C56 8, 84 8, 84 20 L80 58 L60 58 Z" fill="#795B40" fill-opacity=".25" />
  <rect x="48" y="58" width="44" height="14" rx="3" />
  <rect x="40" y="72" width="60" height="16" rx="2" fill="#793C35" fill-opacity=".85" />
  <rect x="18" y="108" width="110" height="28" rx="5" /><rect x="26" y="114" width="94" height="16" rx="3" fill="#793C35" fill-opacity=".6" />
</g></svg>"""


# ---------------------------------------------------------------- engraved plates
# Cream line work on the olive plate, in the manner of an old engraving: shading is
# built from hatching patterns, not fills. Generic subject: a British terraced street
# at night, TV aerials on the chimneys, and a rising line of stars over the roofs.
_C = "#F4ECD8"
_DEFS = f"""<defs>
  <pattern id="{{p}}-h1" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="5" stroke="{_C}" stroke-width=".7" opacity=".55"/></pattern>
  <pattern id="{{p}}-h2" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="8" stroke="{_C}" stroke-width=".6" opacity=".35"/></pattern>
  <pattern id="{{p}}-x" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(30)">
    <path d="M0 0 V5 M0 0 H5" stroke="{_C}" stroke-width=".6" opacity=".6"/></pattern>
  <pattern id="{{p}}-brick" width="12" height="6" patternUnits="userSpaceOnUse">
    <path d="M0 6 H12 M6 0 V3 M0 3 H12 M0 3 V6" stroke="{_C}" stroke-width=".45" opacity=".35" fill="none"/></pattern>
</defs>"""


def _house(x0, p, glow=False):
    """One terraced house, 105 wide, front from y=160 to 330."""
    g = [f'<path d="M{x0} 160 L{x0+52} 118 L{x0+105} 160 Z" fill="url(#{p}-x)"/>',
         f'<rect x="{x0}" y="160" width="105" height="170" fill="url(#{p}-brick)"/>',
         f'<path d="M{x0} 160 L{x0+52} 118 L{x0+105} 160 M{x0} 160 V330 M{x0+105} 160 V330 M{x0} 166 H{x0+105}"/>',
         # chimney, pots and a fishbone aerial
         f'<path d="M{x0+68} 146 V112 H{x0+86} V132"/><path d="M{x0+66} 112 H{x0+88}"/>',
         f'<path d="M{x0+71} 112 V104 H{x0+76} V112 M{x0+79} 112 V106 H{x0+84} V112"/>',
         f'<path d="M{x0+77} 104 V62 M{x0+66} 70 H{x0+88} M{x0+68} 78 H{x0+86} M{x0+70} 86 H{x0+84} M{x0+72} 94 H{x0+82}" stroke-width="1"/>']
    for wx in (x0 + 16, x0 + 62):  # sash windows upstairs
        g.append(f'<rect x="{wx}" y="180" width="26" height="34" fill="url(#{p}-h1)"/><path d="M{wx} 197 H{wx+26} M{wx+13} 180 V214 M{wx-3} 216 H{wx+29}"/>')
    # door with fanlight, and a bay window
    g.append(f'<path d="M{x0+14} 330 V266 A12 12 0 0 1 {x0+38} 266 V330"/><path d="M{x0+14} 266 H{x0+38}"/>'
             f'<rect x="{x0+18}" y="272" width="16" height="54" fill="url(#{p}-h2)"/>')
    bay = "#C39B47" if glow else f"url(#{p}-h1)"
    g.append(f'<path d="M{x0+50} 300 V252 H{x0+94} V300 Z" fill="{bay}"/><path d="M{x0+50} 300 V252 H{x0+94} V300 M{x0+65} 252 V300 M{x0+79} 252 V300 M{x0+47} 302 H{x0+97} M{x0+47} 249 H{x0+97}"/>')
    if glow:  # a television glowing in the bay window
        g.append(f'<rect x="{x0+60}" y="268" width="22" height="17" rx="3" fill="#52613D" stroke="#52613D"/><path d="M{x0+64} 285 L{x0+61} 292 M{x0+78} 285 L{x0+81} 292" stroke="#52613D"/>')
    return "".join(g)


def _stars(points, r=1.8):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{_C}"/>' for x, y in points)
    return f'<polyline points="{pts}" stroke-dasharray="2 3" stroke-width=".9"/>{dots}'


def engraved_hero(p="eh"):
    houses = "".join(_house(30 + i * 105, p, glow=(i == 1)) for i in range(4))
    return f"""<svg viewBox="0 0 480 380" role="img" aria-labelledby="{p}-t">
<title id="{p}-t">Engraved-style illustration: a row of four British terraced houses at night, each
chimney carrying a television aerial. One bay window glows with a television. Above the roofs, a line of
stars rises like a chart.</title>
{_DEFS.format(p=p)}
<rect x="0" y="0" width="480" height="150" fill="url(#{p}-h2)"/>
<rect x="0" y="0" width="480" height="60" fill="url(#{p}-h1)"/>
<g fill="none" stroke="{_C}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="410" cy="52" r="24" fill="#52613D"/><path d="M398 32 A24 24 0 0 0 398 72 A18 22 0 0 1 398 32 Z" fill="url(#{p}-x)"/>
  {_stars([(40, 104), (95, 92), (150, 96), (205, 70), (262, 78), (318, 40), (360, 26)])}
  <path d="M182 56 q6 -6 12 0 M178 50 q10 -11 20 0" stroke-width="1"/>
  {houses}
  <path d="M0 330 H480 M0 342 H480" /><path d="M10 354 H470" stroke-width=".8" stroke-dasharray="14 6"/>
  <path d="M462 330 V214 M452 214 H472 L468 196 H456 Z M462 196 V190"/>
  <path d="M454 214 L438 250 M470 214 L480 240" stroke-width=".7" stroke-dasharray="2 3"/>
</g></svg>"""


def engraved_strip(p):
    """Small rooftop vignette for page header plates."""
    houses = "".join(_house(30 + i * 105, p, glow=(i == 2)) for i in range(4))
    return f"""<svg viewBox="0 40 480 300" aria-hidden="true" focusable="false">
{_DEFS.format(p=p)}
<rect x="0" y="40" width="480" height="110" fill="url(#{p}-h2)"/>
<g fill="none" stroke="{_C}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
  {_stars([(40, 104), (120, 86), (205, 92), (300, 60), (380, 50)], r=2.2)}
  {houses}<path d="M0 330 H480"/>
</g></svg>"""


# ---------------------------------------------------------------- page vignettes
# One small engraving per page, same hand as the street: cream lines, hatched shade.
# Generic objects only.
import math as _m


def _ticks(cx, cy, r1, r2, n, a0=0, a1=360, w=1):
    out = []
    for i in range(n):
        a = _m.radians(a0 + (a1 - a0) * i / max(n - (0 if a1 - a0 < 360 else 0), 1))
        out.append(f"M{cx + r1 * _m.cos(a):.1f} {cy + r1 * _m.sin(a):.1f} L{cx + r2 * _m.cos(a):.1f} {cy + r2 * _m.sin(a):.1f}")
    return f'<path d="{" ".join(out)}" stroke-width="{w}"/>'


def _gear(cx, cy, r, teeth, p):
    pts = []
    for i in range(teeth * 4):
        a = 2 * _m.pi * i / (teeth * 4)
        rr = r + 7 if i % 4 in (1, 2) else r
        pts.append(f"{cx + rr * _m.cos(a):.1f},{cy + rr * _m.sin(a):.1f}")
    return (f'<polygon points="{" ".join(pts)}" fill="url(#{p}-h2)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * .55:.1f}" fill="url(#{p}-x)"/><circle cx="{cx}" cy="{cy}" r="{r * .18:.1f}" fill="#52613D"/>')


def _ground(p, y=182):
    return f'<ellipse cx="150" cy="{y}" rx="118" ry="7" fill="url(#{p}-h1)" stroke="none"/><path d="M20 {y} H280"/>'


def _tv(p):
    return f"""{_ground(p)}
<path d="M110 62 L78 14 M190 62 L224 20" /><circle cx="78" cy="14" r="4" fill="#F4ECD8"/><circle cx="224" cy="20" r="4" fill="#F4ECD8"/>
<path d="M140 62 Q150 52 160 62"/>
<rect x="52" y="62" width="196" height="108" rx="12" fill="url(#{p}-h2)"/>
<rect x="68" y="76" width="122" height="82" rx="18" fill="#52613D"/><rect x="68" y="76" width="122" height="82" rx="18" fill="url(#{p}-h1)"/>
<polyline points="84,140 104,128 122,132 142,110 160,116 176,94" stroke-width="2"/>
<path d="M80 90 L92 82 M80 100 L100 86" stroke-width=".8"/>
{_ticks(220, 94, 9, 13, 10, w=.8)}<circle cx="220" cy="94" r="9"/><circle cx="220" cy="122" r="7"/>
<path d="M206 140 H234 M206 147 H234 M206 154 H234" stroke-width="1"/>
<path d="M76 170 L68 182 M224 170 L232 182"/>"""


def _globe(p):
    glyphs = [(56, 46, "A"), (246, 52, "Б"), (40, 128, "あ"), (262, 132, "ع"), (238, 176, "ñ"), (64, 172, "文")]
    g = "".join(f'<text x="{x}" y="{y}" fill="#F4ECD8" stroke="none" font-family="Georgia, serif" font-size="20" text-anchor="middle">{t}</text>' for x, y, t in glyphs)
    return f"""<path d="M150 30 A64 64 0 0 1 150 158 Z" fill="url(#{p}-h1)" stroke="none"/>
<circle cx="150" cy="94" r="64"/>
<ellipse cx="150" cy="94" rx="24" ry="64"/><ellipse cx="150" cy="94" rx="48" ry="64"/><path d="M150 30 V158"/>
<path d="M90 70 H210 M86 94 H214 M90 118 H210" stroke-width="1"/>
<path d="M150 20 A74 74 0 0 1 150 168" stroke-width="2.2"/><path d="M150 168 V180 M118 186 H182 M126 180 H174"/>
<path d="M104 58 q14 -8 22 4 q10 12 -6 22 q-10 8 -4 18" stroke-width="1.8"/><path d="M178 112 q14 -6 18 8 q-4 12 -16 8" stroke-width="1.8"/>
{g}"""


def _book(p):
    lines = "".join(f'<path d="M{166} {80 + i * 9} Q205 {72 + i * 9} 246 {80 + i * 9}" stroke-width=".8"/>' for i in range(7))
    return f"""{_ground(p, 176)}
<path d="M30 160 Q90 142 150 160 V74 Q90 56 30 74 Z" fill="url(#{p}-h2)"/>
<path d="M150 160 Q210 142 270 160 V74 Q210 56 150 74 Z"/>
<path d="M26 166 Q90 148 150 166 Q210 148 274 166"/>
<path d="M48 140 H132 M48 140 V84" stroke-width="1"/>
<rect x="56" y="118" width="12" height="22" fill="#F4ECD8"/><rect x="76" y="104" width="12" height="36" fill="#F4ECD8"/>
<rect x="96" y="112" width="12" height="28" fill="#C39B47"/><rect x="116" y="96" width="12" height="44" fill="#F4ECD8"/>
{lines}
<circle cx="218" cy="104" r="30" fill="#52613D"/><circle cx="218" cy="104" r="30" fill="url(#{p}-h1)"/><circle cx="218" cy="104" r="30" stroke-width="2.4"/>
<path d="M206 92 Q212 86 220 86" stroke-width="1.2"/>
<path d="M240 126 L266 156" stroke-width="7"/>"""


def _gears(p):
    """The pipeline: a tangle of pipes feeds a hopper and sorting box; three tidy pipes
    carry the result out to three jars (bronze, silver, gold)."""
    jars = ""
    for i, (y, fill) in enumerate(((74, f"url(#{p}-h1)"), (110, f"url(#{p}-h2)"), (146, "#C39B47"))):
        jars += (f'<path d="M196 {y} H244"/><path d="M196 {y + 8} H244"/>'
                 f'<path d="M246 {y - 12} H274 V{y + 20} H246 Z" fill="{fill}"/><path d="M246 {y - 12} H274 M250 {y - 16} H270"/>')
    return f"""{_ground(p)}
<path d="M14 40 C40 30, 60 70, 34 80 S20 120, 52 112 S78 70, 66 60 S40 96, 76 92" stroke-width="5" opacity=".9"/>
<path d="M14 40 C40 30, 60 70, 34 80 S20 120, 52 112 S78 70, 66 60 S40 96, 76 92" stroke="#52613D" stroke-width="2"/>
<path d="M76 92 C90 90, 92 70, 104 62" stroke-width="5"/><path d="M76 92 C90 90, 92 70, 104 62" stroke="#52613D" stroke-width="2"/>
<path d="M92 40 H152 L136 66 H108 Z" fill="url(#{p}-h1)"/>
<rect x="98" y="66" width="98" height="104" rx="4" fill="url(#{p}-h2)"/>
<rect x="112" y="82" width="70" height="40" rx="3" fill="#52613D"/>
<path d="M124 112 V100 M136 112 V94 M148 112 V104 M160 112 V90 M172 112 V98" stroke-width="2.4"/>
<circle cx="120" cy="146" r="9"/><path d="M120 146 L126 140" stroke-width="1.4"/><circle cx="148" cy="146" r="9"/><path d="M148 146 L142 140" stroke-width="1.4"/>
<path d="M168 140 H184 M168 148 H184 M168 156 H184" stroke-width="1"/>
<path d="M106 170 L102 182 M188 170 L192 182"/>
{jars}"""


def _gauges(p):
    g = ""
    for cx, ang in ((86, -150), (150, -70), (214, -30)):
        a = _m.radians(ang)
        g += (f'<circle cx="{cx}" cy="86" r="26" fill="#52613D"/>{_ticks(cx, 86, 20, 25, 9, 180, 360, .9)}<circle cx="{cx}" cy="86" r="26"/>'
              f'<path d="M{cx} 86 L{cx + 19 * _m.cos(a):.1f} {86 + 19 * _m.sin(a):.1f}" stroke-width="2"/><circle cx="{cx}" cy="86" r="3" fill="#F4ECD8"/>')
    sw = "".join(f'<rect x="{x}" y="136" width="14" height="22" rx="2"/><path d="M{x + 7} 147 L{x + 7 + (8 if i % 2 else -8)} 138" stroke-width="2.4"/>' for i, x in enumerate((70, 100, 130)))
    lights = "".join(f'<circle cx="{x}" cy="147" r="6" fill="{c}"/>' for x, c in ((186, "#F4ECD8"), (206, "#C39B47"), (226, f"url(#{p}-h1)")))
    return f"""{_ground(p)}
<rect x="40" y="48" width="220" height="126" rx="8" fill="url(#{p}-h2)"/><path d="M40 122 H260"/>
{g}{sw}{lights}<path d="M50 174 L46 182 M250 174 L254 182"/>
<path d="M150 48 V30 M136 30 H164" stroke-width="1.4"/>"""


def _stopwatch(p):
    return f"""{_ground(p)}
<path d="M150 104 m-64 0 a64 64 0 0 1 64 -64 V104 Z" fill="url(#{p}-h1)" stroke="none"/>
<circle cx="150" cy="104" r="64" stroke-width="2.4"/><circle cx="150" cy="104" r="56"/>
{_ticks(150, 104, 48, 55, 60, w=.6)}{_ticks(150, 104, 44, 55, 12, w=1.6)}
<rect x="140" y="26" width="20" height="14" rx="2"/><rect x="134" y="16" width="32" height="10" rx="3" fill="url(#{p}-x)"/>
<path d="M198 50 L210 38 M204 34 L216 46" stroke-width="2"/>
<path d="M150 104 L150 60" stroke-width="2.4"/><path d="M150 104 L184 122" stroke-width="1.6"/><circle cx="150" cy="104" r="4" fill="#F4ECD8"/>
<circle cx="150" cy="132" r="11"/>{_ticks(150, 132, 8, 11, 8, w=.6)}<path d="M150 132 L156 126" stroke-width="1"/>"""


def _cabinet(p):
    drawers = ""
    for y in (36, 86):
        drawers += (f'<rect x="96" y="{y}" width="108" height="44" rx="2"/><rect x="134" y="{y + 10}" width="32" height="10" fill="url(#{p}-h1)"/>'
                    f'<path d="M136 {y + 30} H164" stroke-width="3"/>')
    tabs = "".join(f'<path d="M{x} 136 V126 H{x + 22} V136" fill="#52613D"/>' for x in (112, 138, 164))
    return f"""{_ground(p)}
<rect x="88" y="28" width="124" height="154" rx="3" fill="url(#{p}-h2)"/>{drawers}
<path d="M210 28 L226 20 V170 L212 182" fill="url(#{p}-h1)"/>
{tabs}<path d="M90 136 H210 L224 170 H76 Z" fill="#52613D"/><path d="M90 136 H210 L224 170 H76 Z M124 156 H176" />
<path d="M56 182 L62 150 L100 146 L92 182" fill="url(#{p}-h1)"/><path d="M64 160 L94 157 M63 168 L93 165" stroke-width=".8"/>"""


def _stamp(p):
    lines = "".join(f'<path d="M64 {58 + i * 12} H{176 - (i % 3) * 20}" stroke-width=".9"/>' for i in range(7))
    return f"""{_ground(p)}
<path d="M48 40 L192 40 L192 176 L48 176 Z" fill="url(#{p}-h2)"/><path d="M180 40 V52 H192"/>
{lines}
<g transform="rotate(-8 120 150)"><rect x="76" y="136" width="96" height="26" rx="2" stroke-width="2"/>
<text x="124" y="154" fill="#F4ECD8" stroke="none" font-family="'IBM Plex Mono', Consolas, monospace" font-size="13" font-weight="700" text-anchor="middle" letter-spacing="2">PERMITTED</text></g>
<ellipse cx="232" cy="40" rx="18" ry="16" fill="url(#{p}-x)"/><ellipse cx="232" cy="40" rx="18" ry="16"/>
<path d="M224 54 L222 92 H242 L240 54"/><rect x="204" y="92" width="56" height="16" rx="2" fill="url(#{p}-h1)"/><rect x="200" y="108" width="64" height="10" fill="#C39B47"/>
<path d="M210 126 q22 6 44 0" stroke-width=".8" stroke-dasharray="3 3"/>"""


def _teacup(p):
    return f"""{_ground(p, 170)}
<ellipse cx="150" cy="166" rx="74" ry="12"/><ellipse cx="150" cy="164" rx="50" ry="7" stroke-width=".8"/>
<g transform="rotate(68 150 140)"><path d="M108 100 L116 150 Q150 166 184 150 L192 100 Z" fill="url(#{p}-h2)"/>
<ellipse cx="150" cy="100" rx="42" ry="9" fill="#52613D"/><path d="M192 110 C214 110, 214 138, 188 138" stroke-width="2"/></g>
<path d="M188 168 C210 172, 232 160, 262 170 C246 178, 214 182, 190 176" fill="url(#{p}-h1)"/>
<path d="M240 140 q4 -10 0 -20 M256 142 q4 -10 0 -20" stroke-width="1"/>
<text x="76" y="68" fill="#F4ECD8" stroke="none" font-family="Georgia, serif" font-size="40" font-style="italic">404</text>"""


VIGNETTES = {"universe": _tv, "borders": _globe, "research": _book, "workshop": _gears,
             "mission-control": _gauges, "benchmarks": _stopwatch, "archive": _cabinet,
             "rulebook": _stamp, "404": _teacup}


def vignette(name):
    """Engraved vignette for a page, or None if the page has none."""
    f = VIGNETTES.get(name)
    if not f:
        return None
    p = "v" + _m.floor(sum(map(ord, name))).__str__()
    return f"""<svg viewBox="0 0 300 200" aria-hidden="true" focusable="false">
{_DEFS.format(p=p)}
<g fill="none" stroke="{_C}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{f(p)}</g></svg>"""
