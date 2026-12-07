#!/usr/bin/env python3
"""Generate the schematic and block diagram (SVG) for the SGI dial box.

8x KY-040 (16 encoder lines) + 8 buttons on a PCF8574 + MAX3232.

Run from this folder:  python3 gen_schematic.py
"""

from xml.sax.saxutils import escape

INK = "#14202b"; MUTED = "#5b6b7a"; PAPER = "#ffffff"; BOX = "#f6f7f4"
ENC = "#1d6b4f"; ESP = "#1b4f72"; RS = "#8b3a13"; PWR = "#a61b1b"; GND = "#222222"
NETLINE = "#7d8b99"; FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


def t(x, y, s, size=13, weight="normal", anchor="start", color=INK):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">'
            f"{escape(str(s))}</text>")


def line(x1, y1, x2, y2, color=INK, w=1.4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{w}" stroke-linecap="round"{d}/>')


def rect(x, y, w, h, fill=BOX, stroke=INK, rx=7, sw=1.4):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def net(x, y, name, anchor="start"):
    lx1, lx2 = (x - 12, x) if anchor == "start" else (x, x + 12)
    return (line(lx1, y, lx2, y, NETLINE, 1.1) +
            t(x, y - 5, name, 10.5, "bold", anchor, "#20475f"))


def capplate(x, y, top, bot, ref, value="100n"):
    return "".join([
        line(x, y - 34, x, y - 12, INK), line(x - 13, y - 12, x + 13, y - 12, INK, 2.4),
        line(x - 13, y + 12, x + 13, y + 12, INK, 2.4), line(x, y + 12, x, y + 34, INK),
        t(x + 20, y - 6, ref, 10.5, "bold", "start", MUTED),
        t(x + 20, y + 10, value, 10, "normal", "start", MUTED),
        t(x, y - 42, top, 10, "bold", "middle", "#20475f"),
        t(x, y + 48, bot, 10, "bold", "middle", "#20475f")])


def schematic(variant="ky040"):
    W, H = 1700, (1620 if variant == "pec11r" else 1520)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         rect(0, 0, W, H, PAPER, PAPER, 0, 0)]

    if variant == "pec11r":
        s.append(t(34, 44, "SGI Dial Box Emulator — 8× PEC11R → RS-232", 27, "bold"))
        s.append(t(34, 68, "Variante PEC11R · A/B/C + SW1/SW2 · pull-up esterni · LED: led_chain.svg", 13, "normal", "start", MUTED))
        s.append(t(W - 34, 66, "2026-12-07 · Foglio 1/1", 11, "normal", "end", MUTED))
    else:
        s.append(t(34, 44, "SGI Dial Box Emulator — 8× KY-040 → RS-232", 27, "bold"))
        s.append(t(34, 68, "Schema elettrico · 8 dial + 8 pulsanti + 8 RGB · ESP32 · MAX3232 (DCE) · LED: foglio 2/2", 13, "normal", "start", MUTED))
        s.append(t(W - 34, 66, "2026-12-07 · Foglio 1/2", 11, "normal", "end", MUTED))
    s.append(t(W - 34, 44, "Rev B", 14, "bold", "end", MUTED))
    s.append(line(34, 84, W - 34, 84, "#c9d2d8", 1.2))

    # ---------------- encoders -------------------------------------------
    step = 160 if variant == "pec11r" else 150
    title = ("INGRESSI — 8 encoder PEC11R (passivi)" if variant == "pec11r"
             else "INGRESSI — 8 encoder KY-040 (3.3 V)")
    s.append(t(34, 110, title, 14, "bold", "start", ENC))

    for i in range(8):
        y = 128 + i * step
        bx, bw, bh = 70, 280, (150 if variant == "pec11r" else 132)
        s.append(rect(bx, y, bw, bh, "#f2f7f4", ENC))
        name = "PEC11R" if variant == "pec11r" else "KY-040"
        s.append(t(bx + 14, y + 24, f"ENC{i+1}  ·  {name}", 13.5, "bold", "start", ENC))
        s.append(t(bx + 14, y + 42,
                   "A/B/C + SW1/SW2" if variant == "pec11r" else "CLK/DT + pulsante",
                   10.5, "normal", "start", MUTED))

        if variant == "ky040":
            s.append(line(bx, y + 66, bx - 24, y + 66, ENC))
            s.append(t(bx - 30, y + 70, "3V3", 11, "bold", "end", PWR))
            s.append(line(bx, y + 96, bx - 24, y + 96, ENC))
            s.append(t(bx - 30, y + 100, "GND", 11, "bold", "end", GND))
            for sig, sub, ry in (("A", "CLK", y + 62), ("B", "DT", y + 84), ("SW", "", y + 106)):
                s.append(line(bx + bw, ry, bx + bw + 22, ry, ENC))
                s.append(t(bx + bw - 10, ry - 4, sig, 11, "bold", "end", INK))
                if sub:
                    s.append(t(bx + bw - 10, ry + 10, sub, 8.5, "normal", "end", MUTED))
                if sig == "SW":
                    s.append(net(bx + bw + 34, ry, f"BTN{i+1}"))
        else:
            for sig, ry in (("A", y + 62), ("B", y + 84)):
                s.append(line(bx + bw, ry, bx + bw + 22, ry, ENC))
                s.append(t(bx + bw - 10, ry - 4, sig, 10.5, "bold", "end", INK))
            for sig, ry, netname in (("C", y + 100, "GND"),
                                     ("SW1", y + 118, "GND"),
                                     ("SW2", y + 136, f"BTN{i+1}")):
                s.append(line(bx + bw, ry, bx + bw + 22, ry, ENC))
                s.append(t(bx + bw - 10, ry - 4, sig, 9.5, "bold", "end", INK))
                s.append(net(bx + bw + 34, ry, netname))

    # ---------------- ESP32 ----------------------------------------------
    ex, ey, ew, eh = 470, 104, 370, (1420 if variant == "pec11r" else 1220)
    s.append(rect(ex, ey, ew, eh, "#f1f5f9", ESP, 10, 1.8))
    s.append(t(ex + 16, ey + 26, "U1 · ESP32-DevKitC v4", 14, "bold", "start", ESP))
    s.append(t(ex + 16, ey + 44, "ESP32-WROOM-32 · 38 pin", 10.5, "normal", "start", MUTED))

    pins = [(32, 33), (25, 26), (27, 14), (13, 4),
            (18, 19), (34, 35), (36, 39), (23, 15)]
    for i, (a, b) in enumerate(pins):
        for k, name in enumerate((f"GPIO{a}", f"GPIO{b}")):
            y = 190 + i * step + k * 22
            s.append(line(372, y, ex - 2, y, ENC, 1.3))
            s.append(line(ex - 2, y, ex + 10, y, ESP))
            s.append(t(ex + 18, y + 4, name, 11.5, "bold", "start", INK))
            s.append(t(ex + 92, y + 4, "INPUT", 9, "normal", "start", "#7a8b99"))

    right_rows = [
        (200, "3V3", "3V3", PWR, "out"),
        (244, "GND", "GND", GND, "out"),
        (330, "GPIO21", "SDA", "#7b4bb7", "I2C SDA"),
        (374, "GPIO22", "SCL", "#7b4bb7", "I2C SCL"),
        (460, "GPIO17", "SGI_TX", RS, "UART2 TXD"),
        (504, "GPIO16", "SGI_RX", RS, "UART2 RXD"),
        (590, "GPIO2", "LED", "#b7791f", "status"),
        (634, "GPIO12", "LED_DATA", "#b7791f", "WS2812"),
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

    for num, name, y in (("11", "T1IN", my + 70), ("12", "R1OUT", my + 140), ("10", "T2IN", my + 210)):
        s.append(line(mx, y, mx - 20, y, RS))
        s.append(t(mx + 10, y + 4, num, 9, "normal", "start", MUTED))
        s.append(t(mx + 30, y + 4, name, 11.5, "bold"))

    for num, name, y in (("14", "T1OUT", my + 70), ("13", "R1IN", my + 140), ("7", "T2OUT", my + 210)):
        s.append(line(mx + mw, y, mx + mw + 20, y, RS))
        s.append(t(mx + mw - 30, y + 4, name, 11.5, "bold", "end"))
        s.append(t(mx + mw - 10, y + 4, num, 9, "normal", "end", MUTED))

    bottom = [("1", "C1+"), ("3", "C1-"), ("4", "C2+"), ("5", "C2-"),
              ("2", "V+"), ("6", "V-"), ("16", "VCC"), ("15", "GND")]
    for i, (num, name) in enumerate(bottom):
        x = mx + 24 + i * 29
        s.append(line(x, my + mh, x, my + mh + 18, RS))
        s.append(t(x, my + mh + 33, num, 9, "normal", "middle", MUTED))
        s.append(t(x, my + mh + 48, name, 8.5, "bold", "middle", "#20475f"))

    s.append(net(mx - 34, my + 70, "SGI_TX", "end"))
    s.append(net(mx - 34, my + 140, "SGI_RX", "end"))
    s.append(net(mx - 34, my + 210, "GND", "end"))

    s.append(t(mx, 570, "Condensatori charge-pump (ceramici 100 nF):", 11.5, "bold", "start", RS))
    cx = mx + 40
    s.append(capplate(cx, 640, "C1+", "C1-", "C1"))
    s.append(capplate(cx + 82, 640, "C2+", "C2-", "C2"))
    s.append(capplate(cx + 164, 640, "V+", "GND", "C3"))
    s.append(capplate(cx + 246, 640, "V-", "GND", "C4"))

    # ---------------- PCF8574 --------------------------------------------
    px, py, pw, ph = 1000, 780, 260, 270
    s.append(t(px, py - 16, "U3 · PCF8574 (0x20) — 8 pulsanti", 14, "bold", "start", "#7b4bb7"))
    s.append(rect(px, py, pw, ph, "#f7f2fb", "#7b4bb7"))
    s.append(t(px + 14, py + 24, "I2C I/O expander", 11, "normal", "start", MUTED))

    for i in range(8):
        y = py + 50 + i * 27
        s.append(line(px, y, px - 20, y, "#7b4bb7"))
        s.append(t(px + 12, y + 4, f"P{i}", 11, "bold"))
        s.append(net(px - 34, y, f"BTN{i+1}", "end"))

    for i, (num, name) in enumerate((("15", "SDA"), ("14", "SCL"), ("16", "VDD"), ("8", "GND"))):
        y = py + 55 + i * 38
        s.append(line(px + pw, y, px + pw + 20, y, "#7b4bb7"))
        s.append(t(px + pw - 12, y + 4, name, 11, "bold", "end"))
        s.append(t(px + pw - 50, y + 4, num, 8.5, "normal", "end", MUTED))

    s.append(net(px + pw + 34, py + 55, "SDA"))
    s.append(net(px + pw + 34, py + 93, "SCL"))
    s.append(net(px + pw + 34, py + 131, "3V3"))
    s.append(net(px + pw + 34, py + 169, "GND"))
    s.append(t(px + 14, py + ph - 16, "P0–P7 ← SW degli encoder (attivo basso)", 9.5, "normal", "start", MUTED))

    # ---------------- DE-9 ------------------------------------------------
    dx, dy, dw, dh = 1470, 176, 210, 430
    s.append(t(dx, dy - 16, "J1 · DE-9 femmina (DCE)", 14, "bold", "start", RS))
    s.append(rect(dx, dy, dw, dh, "#fbf3ee", RS))
    pins_db9 = [("1", "NC", dy + 34, "#8a969f"), ("2", "RD", dy + 78, RS),
                ("3", "TD", dy + 122, RS), ("4", "RTS", dy + 166, "#8a969f"),
                ("5", "CTS", dy + 210, RS), ("6", "NC", dy + 254, "#8a969f"),
                ("7", "SG", dy + 298, GND), ("8", "DCD", dy + 342, RS),
                ("9", "DTR", dy + 386, "#8a969f")]
    for num, name, y, color in pins_db9:
        s.append(line(dx, y, dx - 22, y, color))
        s.append(t(dx + 16, y + 4, num, 10, "bold", "start", MUTED))
        s.append(t(dx + 44, y + 4, name, 12, "bold", "start", color))
        if name == "NC":
            s.append(t(dx + 90, y + 4, "non connesso", 9.5, "normal", "start", MUTED))

    s.append(t(dx + dw / 2, dy + dh + 22, "vista frontale, numerazione pin", 9.5, "normal", "middle", MUTED))
    s.append(t(dx + dw / 2, dy + dh + 38, "cavo DE-9 diritto (NON null-modem)", 9.5, "bold", "middle", PWR))

    y = my + 70
    s.append(line(mx + mw + 20, y, 1310, y, RS))
    s.append(rect(1310, y - 12, 44, 24, "#ffffff", INK, 3, 1.2))
    s.append(t(1332, y + 4, "100Ω", 9, "normal", "middle"))
    s.append(line(1354, y, 1354, dy + 122, RS))
    s.append(line(1354, dy + 122, dx - 22, dy + 122, RS))
    s.append(t(1362, y - 10, "R1", 9, "bold", "start", MUTED))

    s.append(line(dx - 22, dy + 78, 1390, dy + 78, RS))
    s.append(line(1390, dy + 78, 1390, my + 140, RS))
    s.append(line(1390, my + 140, mx + mw + 20, my + 140, RS))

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

    s.append(line(dx - 22, dy + 298, 1420, dy + 298, GND))
    s.append(net(1420, dy + 298, "GND", "end"))

    # ---------------- power / notes --------------------------------------
    s.append(t(1000, 1100, "ALIMENTAZIONE", 13, "bold", "start", PWR))
    s.append(rect(1000, 1116, 430, 120, "#fdf4f4", PWR))
    for i, txt in enumerate((
            "USB 5 V  →  U1 (5V/VIN)  →  3V3 onboard",
            "3V3: encoder (8×), U2, U3 · 5V: 8× WS2812B", "C5 100 nF + C6 10 µF su 3V3",
            "Consumo < 450 mA con LED al 38 % (Wi-Fi off)")):
        s.append(t(1016, 1140 + i * 24, txt, 11, "normal", "start", MUTED if i else INK))

    nx, ny = 1000, 1260
    s.append(rect(nx, ny, 660, 214, "#fffaf0", "#b7791f", 8, 1.4))
    s.append(t(nx + 16, ny + 26, "NOTE DI MONTAGGIO", 12.5, "bold", "start", "#8a5a12"))
    notes = [
        "• Etichette di rete: i pin con lo stesso nome sono collegati.",
        ("• GPIO34–39 solo input: usano i 10 k esterni (vedi pull-up)." if variant == "pec11r"
         else "• GPIO34–39 solo input: usano i 10 k dei moduli KY-040."),
        "• PCF8574: SDA/SCL con pull-up 4,7 k; indirizzo 0x20 (A0–A2 a GND).",
        "• Cavo DE-9 diritto verso SGI (pin 2 TD, 3 RD, 7 SG). Mai null-modem.",
        "• WS2812B: 330 Ω sul dati, 470 µF sul 5 V; ESP32 con 74AHCT125.",
        "• MAX3232 3.3 V: uscita ±5.5 V, compatibile EIA-232/423 SGI.",
        "• Non usare un WROVER: GPIO16/17 sono PSRAM.",
        "• GPIO15 (ENC8_B): se basso all'avvio si perde solo il log di boot.",
        "• WS2812B sotto le manopole, dentro la cavità del corpo PETG.",
    ]
    for i, n in enumerate(notes):
        s.append(t(nx + 16, ny + 52 + i * 21, n, 10.6, "normal", "start", INK))

    if variant == "pec11r":
        s.append(rect(1000, 1480, 660, 120, "#eef7f1", ENC, 8, 1.4))
        s.append(t(1016, 1506, "PULL-UP PER OGNI ENCODER (PEC11R)", 12, "bold", "start", ENC))
        pull_lines = ("A → 10 kΩ → 3V3   ·   A → 100 nF → GND",
                      "B → 10 kΩ → 3V3   ·   B → 100 nF → GND",
                      "SW2 → 10 kΩ → 3V3   ·   C e SW1 → GND",
                      "Mega 2560: gli stessi pull-up a 5 V")
        for j, txt in enumerate(pull_lines):
            s.append(t(1016, 1532 + j * 20, txt, 10.5, "normal", "start", INK))

    ly = 1560 if variant == "pec11r" else 1370
    s.append(t(34, ly, "LEGENDA", 11, "bold", "start", MUTED))
    s.append(line(34, ly + 18, 64, ly + 18, NETLINE, 1.1))
    s.append(t(72, ly + 22, "etichetta di rete (connessione per nome)", 10, "normal", "start", MUTED))
    s.append(line(34, ly + 42, 64, ly + 42, ENC, 2))
    s.append(t(72, ly + 46, "bus encoder / segnali digitali 3.3 V", 10, "normal", "start", MUTED))
    s.append(line(34, ly + 66, 64, ly + 66, RS, 2))
    s.append(t(72, ly + 70, "linea RS-232 (lato MAX3232/DE-9)", 10, "normal", "start", MUTED))
    s.append("</svg>")
    return "\n".join(s)


def led_sheet():
    """Second sheet: 8x WS2812B chain."""
    W, H = 1520, 520
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         rect(0, 0, W, H, PAPER, PAPER, 0, 0)]
    s.append(t(34, 44, "LED RGB — catena WS2812B (8 pixel)", 24, "bold"))
    s.append(t(34, 66, "Una sola linea dati: GPIO12 sull'ESP32 (via 74AHCT125), D30 sul Mega 2560", 12, "normal", "start", MUTED))
    s.append(t(W - 34, 44, "Rev B", 14, "bold", "end", MUTED))
    s.append(t(W - 34, 66, "Foglio 2/2", 11, "normal", "end", MUTED))
    s.append(line(34, 84, W - 34, 84, "#c9d2d8", 1.2))

    # data input
    s.append(line(40, 176, 40, 160, "#b7791f"))
    s.append(t(46, 154, "LED_DATA", 10.5, "bold", "start", "#20475f"))
    s.append(line(40, 176, 110, 176, "#b7791f"))
    s.append(rect(110, 164, 44, 24, "#ffffff", INK, 3, 1.2))
    s.append(t(132, 180, "330Ω", 9, "normal", "middle"))
    s.append(line(154, 176, 165, 176, "#b7791f"))

    for i in range(8):
        x, y, w, h = 165 + i * 165, 110, 130, 140
        s.append(rect(x, y, w, h, "#fffaf0", "#b7791f"))
        s.append(t(x + 10, y + 22, f"D{i+1}", 12.5, "bold", "start", "#8a5a12"))
        s.append(t(x + 10, y + 40, "WS2812B", 10, "normal", "start", MUTED))
        # VDD / GND
        s.append(line(x + 30, y, x + 30, y - 16, "#b7791f"))
        s.append(t(x + 30, y - 22, "+5V", 9.5, "bold", "middle", PWR))
        s.append(line(x + 30, y + h, x + 30, y + h + 16, "#b7791f"))
        s.append(t(x + 30, y + h + 30, "GND", 9.5, "bold", "middle", GND))
        # DIN left, DOUT right
        s.append(line(x, y + 66, x - 20, y + 66, "#b7791f"))
        s.append(t(x + 10, y + 70, "DIN", 9.5, "bold", "start"))
        s.append(line(x + w, y + 100, x + w + 20, y + 100, "#b7791f"))
        s.append(t(x + w - 10, y + 96, "DOUT", 9.5, "bold", "end"))

        if i > 0:
            xp = x - 165
            s.append(line(xp + 130 + 20, y + 100, xp + 150, y + 100, "#b7791f"))
            s.append(line(xp + 150, y + 100, xp + 150, y + 66, "#b7791f"))
            s.append(line(xp + 150, y + 66, x - 20, y + 66, "#b7791f"))

    # last DOUT
    s.append(line(165 + 7 * 165 + 130 + 20, 210, 165 + 7 * 165 + 150, 210, "#b7791f"))
    s.append(t(165 + 7 * 165 + 150, 205, "NC", 9, "bold", "start", MUTED))

    # bulk capacitor
    s.append(capplate(40, 400, "+5V", "GND", "C13", value="470 µF"))

    s.append(t(40, 468, "ESP32: 74AHCT125 (3.3 V → 5 V) tra GPIO12 e il primo DIN. Mega 2560: collegamento diretto.",
               10, "normal", "start", MUTED))
    s.append(t(40, 486, "Assorbimento max 60 mA per LED a bianco pieno; il firmware limita la luminosità al 38 %.",
               10, "normal", "start", MUTED))
    s.append(t(40, 504, "Fisicamente: un LED sotto ogni manopola, dentro la cavità del corpo PETG.",
               10, "normal", "start", MUTED))
    s.append("</svg>")
    return "\n".join(s)


def blockdiagram():
    W, H = 1560, 480
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         rect(0, 0, W, H, PAPER, PAPER, 0, 0)]
    s.append(t(28, 40, "Architettura — dial box SGI a 8 manopole", 22, "bold"))
    s.append(t(28, 62, "8 encoder + 8 pulsanti (PCF8574) → protocollo seriale SGI 9600 8N1", 12, "normal", "start", MUTED))

    def box(x, y, w, h, title, sub, color, fill):
        return (rect(x, y, w, h, fill, color, 8, 1.6) +
                t(x + 14, y + 26, title, 13, "bold", "start", color) +
                t(x + 14, y + 45, sub, 9.8, "normal", "start", MUTED))

    s.append(box(28, 120, 190, 150, "8× KY-040", "encoder A/B + push", ENC, "#f2f7f4"))
    s.append(box(28, 320, 190, 100, "U3 PCF8574", "8 pulsanti · I2C", "#7b4bb7", "#f7f2fb"))
    s.append(box(288, 120, 230, 150, "ESP32-WROOM-32", "16 linee A/B · I2C", ESP, "#f1f5f9"))
    s.append(box(588, 120, 210, 150, "MAX3232", "DCE · ±5.5 V", RS, "#fbf3ee"))
    s.append(box(868, 120, 170, 150, "DE-9 F", "EIA-232 / EIA-423", RS, "#fbf3ee"))
    s.append(box(1108, 120, 160, 150, "SGI", "IRIX / dials", "#20313f", "#eef2f4"))

    def arrow(x1, y1, x2, y2, label, dy=-10):
        out = f'<line x1="{x1}" y1="{y1}" x2="{x2 - 12}" y2="{y2}" stroke="{INK}" stroke-width="1.8"/>'
        out += f'<polygon points="{x2},{y2} {x2-13},{y2-5.5} {x2-13},{y2+5.5}" fill="{INK}"/>'
        out += t((x1 + x2) / 2, y1 + dy, label, 9.5, "bold", "middle", MUTED)
        return out

    s.append(arrow(218, 180, 288, 180, "16 segnali A/B"))
    s.append(line(218, 370, 250, 370, INK, 1.8))
    s.append(line(250, 370, 250, 245, INK, 1.8))
    s.append(line(250, 245, 276, 245, INK, 1.8))
    s.append('<polygon points="288,245 275,239.5 275,250.5" fill="#14202b"/>')
    s.append(t(256, 305, "2 fili I2C", 9.5, "bold", "start", MUTED))
    s.append(arrow(518, 195, 588, 195, "UART2"))
    s.append(arrow(798, 195, 868, 195, "TXD/RXD"))
    s.append(arrow(1038, 195, 1108, 195, "cavo diritto"))

    s.append(box(288, 330, 230, 70, "USB 5 V", "debug + alimentazione", PWR, "#fdf4f4"))
    s.append(line(403, 330, 403, 280, PWR, 1.8))
    s.append(t(410, 310, "5 V → 3V3", 9.5, "bold", "start", PWR))
    s.append(t(28, 452, "Il box è un DCE: cavo DE-9 maschio-maschio diritto verso la porta seriale SGI (DTE).", 10, "normal", "start", MUTED))
    s.append("</svg>")
    return "\n".join(s)


if __name__ == "__main__":
    with open("schematic.svg", "w", encoding="utf-8") as fh:
        fh.write(schematic())
    with open("schematic_pec11r.svg", "w", encoding="utf-8") as fh:
        fh.write(schematic("pec11r"))
    with open("architettura.svg", "w", encoding="utf-8") as fh:
        fh.write(blockdiagram())
    with open("led_chain.svg", "w", encoding="utf-8") as fh:
        fh.write(led_sheet())
    print("wrote schematic.svg, schematic_pec11r.svg, architettura.svg and led_chain.svg")
