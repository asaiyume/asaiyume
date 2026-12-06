"""Generate the animated profile banner (light and dark) as self-contained SVGs.

    python scripts/build_banner.py

Writes assets/banner-light.svg and assets/banner-dark.svg. The serif font is
embedded, so the SVGs render the same everywhere GitHub shows them.

Motion (CSS only, so reduced-motion users get a still image):
  - the dot field fills in from the left once
  - a soft light drifts slowly across the dots
  - the name and tagline rise in after the dots
"""

from base64 import b64encode
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets/fonts/instrument-serif-latin-400-normal.woff2"

W, H = 840, 250
NAME = "Zibin Li"
TAGLINE = "AI systems · security · open source"
DOMAIN = "asaiyu.me"

# GitHub's own text colors, so the banner sits naturally on either theme.
THEMES = {
    "light": {"ink": "#1f2328", "muted": "#59636e", "base": 0.13, "glow": 0.55},
    "dark": {"ink": "#f0f6fc", "muted": "#9198a1", "base": 0.16, "glow": 0.6},
}


def banner(theme: dict, font_b64: str) -> str:
    ink, muted = theme["ink"], theme["muted"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{NAME}: {TAGLINE}">
  <style>
    @font-face {{
      font-family: "Instrument Serif";
      src: url(data:font/woff2;base64,{font_b64}) format("woff2");
    }}
    .name {{ font: 76px "Instrument Serif", Georgia, serif; fill: {ink}; letter-spacing: -0.5px; }}
    .tag {{ font: 15px ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; fill: {muted}; }}
    .domain {{ font: 12px ui-monospace, "SF Mono", Menlo, Consolas, monospace; fill: {muted}; }}

    .sweep {{ transform-origin: 0 0; animation: sweep 1.8s cubic-bezier(0.23, 1, 0.32, 1) both; }}
    .spot {{ animation: drift 18s ease-in-out 0.6s infinite alternate both; }}
    .rise {{ animation: rise 0.9s cubic-bezier(0.23, 1, 0.32, 1) both; }}
    .d1 {{ animation-delay: 0.15s; }}
    .d2 {{ animation-delay: 0.27s; }}
    .d3 {{ animation-delay: 0.36s; }}

    @keyframes sweep {{ from {{ transform: scaleX(0); }} }}
    @keyframes drift {{
      0%   {{ transform: translate(-300px, 30px); }}
      50%  {{ transform: translate(60px, -20px); }}
      100% {{ transform: translate(340px, 40px); }}
    }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} }}

    @media (prefers-reduced-motion: reduce) {{
      .sweep, .spot, .rise {{ animation: none; }}
    }}
  </style>

  <defs>
    <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="8" cy="8" r="1" fill="{ink}" />
    </pattern>

    <!-- Fade the field toward the bottom and sides, densest at the top. -->
    <radialGradient id="fadeGrad" cx="50%" cy="0%" r="75%" fx="50%" fy="0%" gradientTransform="translate(0.5 0) scale(1.35 1) translate(-0.5 0)">
      <stop offset="0" stop-color="#fff" />
      <stop offset="0.45" stop-color="#fff" stop-opacity="0.85" />
      <stop offset="1" stop-color="#fff" stop-opacity="0" />
    </radialGradient>
    <mask id="fade" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
      <rect width="{W}" height="{H}" fill="url(#fadeGrad)" />
    </mask>

    <!-- One-time reveal from the left. -->
    <mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
      <rect class="sweep" width="{W}" height="{H}" fill="#fff" />
    </mask>

    <!-- The drifting light. -->
    <radialGradient id="spotGrad">
      <stop offset="0" stop-color="#fff" />
      <stop offset="1" stop-color="#fff" stop-opacity="0" />
    </radialGradient>
    <mask id="spot" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
      <circle class="spot" cx="{W // 2}" cy="70" r="150" fill="url(#spotGrad)" />
    </mask>
  </defs>

  <g mask="url(#reveal)">
    <g mask="url(#fade)">
      <rect width="{W}" height="{H}" fill="url(#dots)" opacity="{theme['base']}" />
      <rect width="{W}" height="{H}" fill="url(#dots)" opacity="{theme['glow']}" mask="url(#spot)" />
    </g>
  </g>

  <text class="domain rise" x="2" y="44">{DOMAIN}</text>
  <text class="name rise d1" x="-3" y="178">{NAME}</text>
  <text class="tag rise d2" x="2" y="214">{TAGLINE}</text>
</svg>
"""


def main() -> None:
    font_b64 = b64encode(FONT.read_bytes()).decode("ascii")
    for mode, theme in THEMES.items():
        out = ROOT / f"assets/banner-{mode}.svg"
        out.write_text(banner(theme, font_b64), encoding="utf-8", newline="\n")
        print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
