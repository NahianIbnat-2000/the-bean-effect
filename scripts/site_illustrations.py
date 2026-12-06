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
