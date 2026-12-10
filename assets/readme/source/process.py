from art import (MARGIN, SIZE_LABEL, SIZE_NOTE, SW_HAIR, SW_WALL, Doc, arrow_head)

W, H = 1200, 280
T = 144
NODE = 10
STATIONS = (("owner goal", ""), ("design note", "2 pages max"), ("rules frozen", "before any result"),
            ("build", "synthetic data"), ("QA", "full suite"), ("review", "1 or 2 seats"), ("merge", ""),
            ("records", ""))
X = (MARGIN + NODE / 2, 216, 392, 536, 672, 848, 1024, W - MARGIN - NODE / 2)
GATES = ((1, ("2 seats,", "2 model families")), (4, ("clean copy,", "exact head")), (5, ("0 material", "findings")))
XB, XR = X[3], X[5]
LANE = T + 64
XS = 272
TAG_Y = (52, 69)
GATE_TOP, GATE_BOT = 42, T + 16


def anchor(i: int) -> tuple[float, str]:
    if i == 0:
        return MARGIN, "start"
    if i == len(X) - 1:
        return W - MARGIN, "end"
    return X[i], "middle"


def build() -> Doc:
    d = Doc("process", W, H)
    d.line(X[0], T, X[-1], T, "ink", SW_HAIR)
    for i, (lab, note) in enumerate(STATIONS):
        d.rect(X[i] - NODE / 2, T - NODE / 2, NODE, NODE, "ink")
        x, anc = anchor(i)
        d.text(lab, x, T - 42, SIZE_LABEL, "ink", anchor=anc)
        if note:
            d.text(note, x, T - 20, SIZE_NOTE, "mute", anchor=anc)
    for i, lines in GATES:
        gx = (X[i] + X[i + 1]) / 2
        d.rect(gx - SW_WALL / 2, GATE_TOP, SW_WALL, GATE_BOT - GATE_TOP, "accent")
        for y, t in zip(TAG_Y, lines):
            d.text(t, gx + SW_WALL / 2 + 8, y, SIZE_NOTE, "mute")
    d.path(f"M{XR} {T + NODE / 2}V{LANE}H{XB}V{T + NODE / 2 + 2}", "mute", SW_HAIR)
    arrow_head(d, XB, T + NODE / 2 + 2, "up")
    d.text("fix, new head, review again", (XB + XR) / 2, LANE - 12, SIZE_NOTE, "mute", anchor="middle")
    d.line(XB, LANE, XS + NODE / 2 + 2, LANE, "mute", SW_HAIR)
    arrow_head(d, XS + NODE / 2 + 2, LANE, "left")
    d.text("after 2 failures", (XB + XS) / 2, LANE - 12, SIZE_NOTE, "mute", anchor="middle")
    d.rect(XS - NODE / 2, LANE - NODE / 2, NODE, NODE, "mute")
    d.text("stronger setup", XS, LANE + 26, SIZE_LABEL, "mute", anchor="middle")
    d.path(f"M{XS - NODE / 2} {LANE}H{X[0]}V{T + NODE / 2 + 2}", "mute", SW_HAIR)
    arrow_head(d, X[0], T + NODE / 2 + 2, "up")
    d.text("after 2 more", (XS + X[0]) / 2, LANE - 12, SIZE_NOTE, "mute", anchor="middle")
    return d


if __name__ == "__main__":
    build().write()
