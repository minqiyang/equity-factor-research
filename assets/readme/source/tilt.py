import bm
from art import (DASH_LEADER, DASH_OPEN, MARGIN, SIZE_LABEL, SIZE_NOTE, SW_EMPH, SW_HAIR, Doc,
                 illustration_tag)

W, H = 1200, 368
N = 24
S = (W - 2 * MARGIN) / N
BASE = 272
PT = 26
BW, TW = 12, 24
CAP = 1.0
FOOT = BASE + 48
C = (0.5, -0.6, 0.9, -0.9, 0.4, -0.2, -0.4, 0.7, -0.3, 0.9, -0.7, 0.4,
     0.4, -0.5, -0.5, 0.4, -0.8, 0.4, -0.5, 0.5, -0.6, 0.6, -0.5, -0.7)
FORMULA = "w = b × (1 + 0.5 c)   |w − b| ≤ 1 point   tracking error ≤ 2% a year"


def xc(i: int) -> float:
    return MARGIN + i * S + S / 2


def y(pct: float) -> float:
    return BASE - pct * PT


def weights():
    out = []
    for i, c in enumerate(C):
        b = 21 / (i + 3)
        raw = b * (1 + 0.5 * c)
        w = min(max(raw, b - CAP), b + CAP)
        out.append((b, raw, w, abs(raw - w) > 1e-9))
    return out


def label(d: Doc, text: str, x: float, target_y: float, cls: str) -> None:
    base = round((target_y - 36) / 8) * 8
    d.text(text, x - 4, base, SIZE_LABEL, cls)
    d.line(x, base + 8, x, target_y - 5, "mute", SW_HAIR, DASH_LEADER)


def build():
    d = Doc("tilt", W, H)
    rows = weights()
    for i, (b, raw, w, binds) in enumerate(rows):
        x = xc(i)
        d.rect(x - BW / 2, y(b), BW, b * PT, "faint")
        if binds:
            d.rect(x - TW / 2, y(b + CAP), TW, 2 * CAP * PT, "s-mute", extra=f'stroke-width="{SW_HAIR}"')
            top, bot = sorted((y(raw), y(w)))
            d.rect(x - TW / 2, top, TW, bot - top, "s-mute", extra=f'stroke-width="{SW_HAIR}" {DASH_OPEN}')
        d.line(x - TW / 2, y(w), x + TW / 2, y(w), "ink", SW_EMPH)
    d.line(MARGIN, BASE + 0.5, W - MARGIN, BASE + 0.5, "mute", SW_HAIR)

    b0 = rows[0][0]
    ax = xc(0) + TW / 2 + 8
    d.line(ax, y(b0), ax, y(b0 + CAP), "accent", SW_HAIR)
    for v in (b0, b0 + CAP):
        d.line(ax - 3, y(v), ax + 3, y(v), "accent", SW_HAIR)
    d.text("cap: 1 point per stock", ax + 12, y(b0 + CAP / 2) + 5, SIZE_LABEL, "accent")

    b, raw, w, _ = rows[9]
    label(d, "tilted weight", xc(9), y(w) - 1, "ink")
    b, raw, w, _ = rows[16]
    label(d, "index weight", xc(16), y(b), "mute")

    illustration_tag(d)
    d.text(FORMULA, MARGIN, FOOT, SIZE_NOTE, "mute")
    return d


def check() -> None:
    rows = weights()
    net = sum(w for _, _, w, _ in rows) - sum(b for b, _, _, _ in rows)
    small = min(abs(w - b) * PT for b, _, w, _ in rows)
    print(f"net {net:+.3f} pt, smallest move {small:.1f} px, binds on {[i for i, r in enumerate(rows) if r[3]]}")
    print(f"top ink y {y(max(r[1] for r in rows)):.1f}, marks x {xc(0) - TW / 2:.0f}..{xc(N - 1) + TW / 2:.0f}")
    print(f"cap label box x {xc(0) + TW / 2 + 20:.0f}..{xc(0) + TW / 2 + 20 + bm.width('cap: 1 point per stock', 15):.0f}")


if __name__ == "__main__":
    check()
    build().write()
