#!/usr/bin/env python3
"""Generate the schematic and block diagram (SVG) for the SGI dial box.

Run from this folder:  python3 gen_schematic.py
Outputs: schematic.svg, architettura.svg
"""

from xml.sax.saxutils import escape

INK = "#14202b"
MUTED = "#5b6b7a"
PAPER = "#ffffff"
BOX = "#f6f7f4"
ENC = "#1d6b4f"
ESP = "#1b4f72"
RS = "#8b3a13"
PWR = "#a61b1b"
GND = "#222222"
NETLINE = "#7d8b99"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


def t(x, y, s, size=13, weight="normal", anchor="start", color=INK):
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">'
        f"{escape(str(s))}</text>"
    )


def line(x1, y1, x2, y2, color=INK, w=1.4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{w}" stroke-linecap="round"{d}/>'
    )


def rect(x, y, w, h, fill=BOX, stroke=INK, rx=7, sw=1.4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def net(x, y, name, anchor="start"):
    if anchor == "start":
        lx1, lx2 = x - 12, x
    else:
        lx1, lx2 = x, x + 12
    return (
        line(lx1, y, lx2, y, NETLINE, 1.1)
        + t(x, y - 5, name, 10.5, "bold", anchor, "#20475f")
    )


def capplate(x, y, label_top, label_bot, ref):
    s = []
    s.append(line(x, y - 34, x, y - 12, INK))
    s.append(line(x - 13, y - 12, x + 13, y - 12, INK, 2.4))
    s.append(line(x - 13, y + 12, x + 13, y + 12, INK, 2.4))
    s.append(line(x, y + 12, x, y + 34, INK))
    s.append(t(x + 20, y - 6, ref, 10.5, "bold", "start", MUTED))
    s.append(t(x + 20, y + 10, "100n", 10, "normal", "start", MUTED))
    s.append(t(x, y - 42, label_top, 10, "bold", "middle", "#20475f"))
    s.append(t(x, y + 48, label_bot, 10, "bold", "middle", "#20475f"))
    return "".join(s)


# ---------------------------------------------------------------------------
# Schematic
# ---------------------------------------------------------------------------
def schematic():
    W, H = 1700, 1190
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}">',
         rect(0, 0, W, H, PAPER, PAPER, 0, 0)]

    s.append(t(34, 44, "SGI Dial Box Emulator — 6× KY-040 → RS-232", 27, "bold"))
    s.append(t(34, 68, "Schema elettrico · ESP32-WROOM-32 · MAX3232 (DCE) · DE-9 SGI EIA-232", 13, "normal", "start", MUTED))
    s.append(t(W - 34, 44, "Rev A", 14, "bold", "end", MUTED))
    s.append(t(W - 34, 66, "2026-12-07 · Foglio 1/1", 11, "normal", "end", MUTED))
    s.append(line(34, 84, W - 34, 84, "#c9d2d8", 1.2))

    # ---------------- Encoders -------------------------------------------
    s.append(t(34, 110, "INGRESSI — 6 encoder KY-040 (3.3 V)", 14, "bold", "start", ENC))
    enc_y = [128, 282, 436, 590, 744, 898]
    for i, y in enumerate(enc_y):
        bx, bw, bh = 70, 280, 132
        s.append(rect(bx, y, bw, bh, "#f2f7f4", ENC))
        s.append(t(bx + 14, y + 24, f"ENC{i+1}  ·  KY-040", 13.5, "bold", "start", ENC))
        s.append(t(bx + 14, y + 42, "CLK/DT + pulsante", 10.5, "normal", "start", MUTED))

        s.append(line(bx, y + 66, bx - 24, y + 66, ENC))
        s.append(t(bx - 30, y + 70, "3V3", 11, "bold", "end", PWR))
        s.append(line(bx, y + 96, bx - 24, y + 96, ENC))
        s.append(t(bx - 30, y + 100, "GND", 11, "bold", "end", GND))

        rows = [("A", "CLK", y + 62), ("B", "DT", y + 84), ("SW", "", y + 106)]
        for sig, sub, ry in rows:
            s.append(line(bx + bw, ry, bx + bw + 22, ry, ENC))
            s.append(t(bx + bw - 10, ry - 4, sig, 11, "bold", "end", INK))
            if sub:
                s.append(t(bx + bw - 10, ry + 10, sub, 8.5, "normal", "end", MUTED))
            name = f"ENC{i+1}_{sig}" if sig != "SW" else f"BTN{i+1}"
            s.append(net(bx + bw + 34, ry, name))

    # ---------------- ESP32 ----------------------------------------------
    ex, ey, ew, eh = 470, 104, 370, 944
    s.append(rect(ex, ey, ew, eh, "#f1f5f9", ESP, 10, 1.8))
    s.append(t(ex + 16, ey + 26, "U1 · ESP32-DevKitC v4", 14, "bold", "start", ESP))
    s.append(t(ex + 16, ey + 44, "ESP32-WROOM-32 · 38 pin", 10.5, "normal", "start", MUTED))

    pin_sets = [(32, 33, 21), (25, 26, 22), (27, 14, 23),
                (13, 4, 36), (18, 19, 39), (34, 35, 15)]
    for i, (a, b, sw) in enumerate(pin_sets):
        for k, pinname in enumerate((f"GPIO{a}", f"GPIO{b}", f"GPIO{sw}")):
            y = enc_y[0] + i * 154 + 62 + k * 22
            s.append(line(372, y, ex - 2, y, ENC, 1.3))
            s.append(line(ex - 2, y, ex + 10, y, ESP))
            s.append(t(ex + 18, y + 4, pinname, 11.5, "bold", "start", INK))
            s.append(t(ex + 92, y + 4, "INPUT", 9, "normal", "start", "#7a8b99"))

    right_rows = [
        (ey + 120, "3V3", "3V3", PWR, "out"),
        (ey + 164, "GND", "GND", GND, "out"),
        (ey + 232, "GPIO17", "SGI_TX", RS, "UART2 TXD"),
        (ey + 276, "GPIO16", "SGI_RX", RS, "UART2 RXD"),
        (ey + 344, "GPIO2", "LED", "#b7791f", "status"),
    ]
    for y, pinname, netname, color, note in right_rows:
        s.append(line(ex + ew - 10, y, ex + ew + 2, y, color))
        s.append(t(ex + ew - 20, y + 4, pinname, 11.5, "bold", "end", INK))
        s.append(t(ex + ew - 20, y + 18, note, 8.5, "normal", "end", MUTED))
        s.append(net(ex + ew + 14, y, netname))

    s.append(t(ex + 18, ey + eh - 18, "USB: debug + alimentazione", 10, "normal", "start", MUTED))

    # ---------------- MAX3232 --------------------------------------------
    mx, my, mw, mh = 1000, 190, 260, 300
    s.append(t(mx, my - 16, "U2 · MAX3232 (3.3 V)", 14, "bold", "start", RS))
    s.append(rect(mx, my, mw, mh, "#fbf3ee", RS))
    s.append(t(mx + 14, my + 24, "RS-232 transceiver", 11, "normal", "start", MUTED))

    left = [("11", "T1IN", my + 70), ("12", "R1OUT", my + 140), ("10", "T2IN", my + 210)]
    for num, name, y in left:
        s.append(line(mx, y, mx - 20, y, RS))
        s.append(t(mx + 10, y + 4, num, 9, "normal", "start", MUTED))
        s.append(t(mx + 30, y + 4, name, 11.5, "bold"))

    right = [("14", "T1OUT", my + 70), ("13", "R1IN", my + 140), ("7", "T2OUT", my + 210)]
    for num, name, y in right:
        s.append(line(mx + mw, y, mx + mw + 20, y, RS))
        s.append(t(mx + mw - 30, y + 4, name, 11.5, "bold", "end"))
        s.append(t(mx + mw - 10, y + 4, num, 9, "normal", "end", MUTED))

    bottom = [("1", "C1+"), ("3", "C1-"), ("4", "C2+"), ("5", "C2-"),
              ("2", "V+"), ("6", "V-"), ("16", "VCC"), ("15", "GND")]
    bx0 = mx + 24
    for i, (num, name) in enumerate(bottom):
        x = bx0 + i * 29
        s.append(line(x, my + mh, x, my + mh + 18, RS))
        s.append(t(x, my + mh + 33, num, 9, "normal", "middle", MUTED))
        s.append(t(x, my + mh + 48, name, 8.5, "bold", "middle", "#20475f"))

    s.append(net(mx - 34, my + 70, "SGI_TX", "end"))
    s.append(net(mx - 34, my + 140, "SGI_RX", "end"))
    s.append(net(mx - 34, my + 210, "3V3", "end"))

    s.append(t(mx, 570, "Condensatori charge-pump (ceramici 100 nF):", 11.5, "bold", "start", RS))
    cx = mx + 40
    s.append(capplate(cx, 640, "C1+", "C1-", "C1"))
    s.append(capplate(cx + 82, 640, "C2+", "C2-", "C2"))
    s.append(capplate(cx + 164, 640, "V+", "GND", "C3"))
    s.append(capplate(cx + 246, 640, "V-", "GND", "C4"))

    # ---------------- DE-9 ------------------------------------------------
    dx, dy, dw, dh = 1470, 176, 210, 430
    s.append(t(dx, dy - 16, "J1 · DE-9 femmina (DCE)", 14, "bold", "start", RS))
    s.append(rect(dx, dy, dw, dh, "#fbf3ee", RS))
    pins = [
        ("1", "NC", dy + 34, "#8a969f"),
        ("2", "RD", dy + 78, RS),
        ("3", "TD", dy + 122, RS),
        ("4", "RTS", dy + 166, "#8a969f"),
        ("5", "CTS", dy + 210, RS),
        ("6", "NC", dy + 254, "#8a969f"),
        ("7", "SG", dy + 298, GND),
        ("8", "DCD", dy + 342, RS),
        ("9", "DTR", dy + 386, "#8a969f"),
    ]
    for num, name, y, color in pins:
        s.append(line(dx, y, dx - 22, y, color))
        s.append(t(dx + 16, y + 4, num, 10, "bold", "start", MUTED))
        s.append(t(dx + 44, y + 4, name, 12, "bold", "start", color))
        if name == "NC":
            s.append(t(dx + 90, y + 4, "non connesso", 9.5, "normal", "start", MUTED))

    s.append(t(dx + dw / 2, dy + dh + 22, "vista frontale, numerazione pin", 9.5, "normal", "middle", MUTED))
    s.append(t(dx + dw / 2, dy + dh + 38, "cavo DE-9 diritto (NON null-modem)", 9.5, "bold", "middle", PWR))

    # T1OUT -> R1 -> pin 3
    y = my + 70
    s.append(line(mx + mw + 20, y, 1310, y, RS))
    s.append(rect(1310, y - 12, 44, 24, "#ffffff", INK, 3, 1.2))
    s.append(t(1332, y + 4, "100Ω", 9, "normal", "middle"))
    s.append(line(1354, y, 1354, dy + 122, RS))
    s.append(line(1354, dy + 122, dx - 22, dy + 122, RS))
    s.append(t(1362, y - 10, "R1", 9, "bold", "start", MUTED))

    # pin 2 -> R1IN
    s.append(line(dx - 22, dy + 78, 1390, dy + 78, RS))
    s.append(line(1390, dy + 78, 1390, my + 140, RS))
    s.append(line(1390, my + 140, mx + mw + 20, my + 140, RS))

    # T2OUT -> 1k -> CTS / DCD
    y2 = my + 210
    s.append(line(mx + mw + 20, y2, 1300, y2, RS))
    s.append(line(1300, y2, 1300, dy + 210, RS))
    s.append(line(1300, dy + 210, dx - 82, dy + 210, RS))
    s.append(rect(dx - 82, dy + 210 - 12, 36, 24, "#ffffff", INK, 3, 1.2))
    s.append(t(dx - 64, dy + 214, "1k", 9, "normal", "middle"))
    s.append(line(dx - 46, dy + 210, dx - 22, dy + 210, RS))

    s.append(line(1300, dy + 210, 1300, dy + 342, RS))
    s.append(line(1300, dy + 342, dx - 82, dy + 342, RS))
    s.append(rect(dx - 82, dy + 342 - 12, 36, 24, "#ffffff", INK, 3, 1.2))
    s.append(t(dx - 64, dy + 346, "1k", 9, "normal", "middle"))
    s.append(line(dx - 46, dy + 342, dx - 22, dy + 342, RS))

    # SG on the global GND net (same label used by the encoders)
    s.append(line(dx - 22, dy + 298, 1420, dy + 298, GND))
    s.append(net(1420, dy + 298, "GND", "end"))

    # ---------------- Power ----------------------------------------------
    px, py = 1000, 760
    s.append(t(px, py, "ALIMENTAZIONE", 13, "bold", "start", PWR))
    s.append(rect(px, py + 16, 430, 120, "#fdf4f4", PWR))
    s.append(t(px + 16, py + 40, "USB 5 V  →  U1 (5V/VIN)  →  3V3 onboard", 11.5, "normal"))
    s.append(t(px + 16, py + 62, "3V3: encoder (6×), U2 VCC", 11, "normal", "start", MUTED))
    s.append(t(px + 16, py + 84, "C5 100 nF + C6 10 µF su 3V3, vicino a U1/U2", 11, "normal", "start", MUTED))
    s.append(t(px + 16, py + 106, "Consumo stimato < 150 mA (Wi-Fi disattivato)", 11, "normal", "start", MUTED))

    # ---------------- Notes ----------------------------------------------
    nx, ny = 1000, 918
    s.append(rect(nx, ny, 660, 214, "#fffaf0", "#b7791f", 8, 1.4))
    s.append(t(nx + 16, ny + 26, "NOTE DI MONTAGGIO", 12.5, "bold", "start", "#8a5a12"))
    notes = [
        "• Etichette di rete: i pin con lo stesso nome sono collegati (nessun filo lungo).",
        "• GPIO34–39 sono solo input e senza pull-up interno: usano i 10 k dei moduli.",
        "• NON usare un modulo WROVER: GPIO16/17 sono occupati dalla PSRAM.",
        "• Cavo DE-9 diritto verso SGI (pin 2 TD, 3 RD, 7 SG). Mai un null-modem.",
        "• MAX3232 versione 3.3 V (MAX3232C): uscita ±5.5 V, compatibile EIA-232 SGI.",
        "• Non collegarsi alle vecchie porte SGI \"powered\": pin 1/3/9 portano ±12 V/+5 V.",
        "• GPIO15 (BTN6): se premuto all'accensione si perde solo il log di boot.",
    ]
    for i, n in enumerate(notes):
        s.append(t(nx + 16, ny + 52 + i * 21, n, 10.6, "normal", "start", INK))

    s.append(t(34, 1080, "LEGENDA", 11, "bold", "start", MUTED))
    s.append(line(34, 1098, 64, 1098, NETLINE, 1.1))
    s.append(t(72, 1102, "etichetta di rete (connessione per nome)", 10, "normal", "start", MUTED))
    s.append(line(34, 1122, 64, 1122, ENC, 2))
    s.append(t(72, 1126, "bus encoder / segnali digitali 3.3 V", 10, "normal", "start", MUTED))
    s.append(line(34, 1146, 64, 1146, RS, 2))
    s.append(t(72, 1150, "linea RS-232 (lato MAX3232/DE-9)", 10, "normal", "start", MUTED))

    s.append("</svg>")
    return "\n".join(s)


# ---------------------------------------------------------------------------
# Block diagram
# ---------------------------------------------------------------------------
def blockdiagram():
    W, H = 1340, 460
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}">',
         rect(0, 0, W, H, PAPER, PAPER, 0, 0)]
    s.append(t(28, 40, "Architettura — dial box SGI su ESP32", 22, "bold"))
    s.append(t(28, 62, "6 encoder + 6 pulsanti → protocollo seriale SGI 9600 8N1", 12, "normal", "start", MUTED))

    def box(x, y, w, h, title, sub, color, fill):
        out = rect(x, y, w, h, fill, color, 8, 1.6)
        out += t(x + 14, y + 26, title, 13, "bold", "start", color)
        out += t(x + 14, y + 45, sub, 9.8, "normal", "start", MUTED)
        return out

    s.append(box(28, 120, 190, 150, "6× KY-040", "encoder A/B + push", ENC, "#f2f7f4"))
    s.append(box(288, 120, 250, 150, "ESP32-WROOM-32", "decode 4× · debounce", ESP, "#f1f5f9"))
    s.append(box(618, 120, 220, 150, "MAX3232", "DCE · ±5.5 V", RS, "#fbf3ee"))
    s.append(box(908, 120, 170, 150, "DE-9 F", "EIA-232 / EIA-423", RS, "#fbf3ee"))
    s.append(box(1148, 120, 160, 150, "SGI", "IRIX / dials", "#20313f", "#eef2f4"))

    def arrow(x1, y1, x2, y2, label):
        out = f'<line x1="{x1}" y1="{y1}" x2="{x2 - 12}" y2="{y2}" stroke="{INK}" stroke-width="1.8"/>'
        out += f'<polygon points="{x2},{y2} {x2-13},{y2-5.5} {x2-13},{y2+5.5}" fill="{INK}"/>'
        out += t((x1 + x2) / 2, y1 - 12, label, 9.5, "bold", "middle", MUTED)
        return out

    s.append(arrow(218, 195, 288, 195, "18 segnali"))
    s.append(arrow(538, 195, 618, 195, "UART2 TX/RX"))
    s.append(arrow(838, 195, 908, 195, "TXD / RXD"))
    s.append(arrow(1078, 195, 1148, 195, "cavo diritto"))

    s.append(box(288, 320, 250, 80, "USB 5 V", "debug + alimentazione", PWR, "#fdf4f4"))
    s.append(line(413, 320, 413, 270, PWR, 1.8))
    s.append(t(420, 300, "5 V → 3V3", 9.5, "bold", "start", PWR))

    s.append(t(28, 432, "Il box è un DCE: cavo DE-9 maschio-maschio diritto verso la porta seriale SGI (DTE).", 10, "normal", "start", MUTED))
    s.append("</svg>")
    return "\n".join(s)


if __name__ == "__main__":
    with open("schematic.svg", "w", encoding="utf-8") as fh:
        fh.write(schematic())
    with open("architettura.svg", "w", encoding="utf-8") as fh:
        fh.write(blockdiagram())
    print("wrote schematic.svg and architettura.svg")
