# Montaggio e collaudo

Questa guida copre la parte meccanica, il cablaggio e la messa in servizio. Per il progetto
elettrico completo (pin map, livelli RS-232, protocollo) vedi
[progetto-dialbox-sgi.md](progetto-dialbox-sgi.md).

---

## 0. Attrezzi e materiali

- Saldatore a stagno, stagno, guaina termorestringente
- Pinza tronchesina, spellafili, cacciavite PH1 e brugola 2 mm
- Multimetro (continuità e tensione)
- Adattatore **USB-RS232** per il collaudo senza SGI
- Opzionale: saldatore a 200 °C con punta larga per gli inserti termici M3

Materiale completo: [hardware/BOM.csv](../hardware/BOM.csv).

---

## 1. Stampa del guscio

Seguire [enclosure/README.md](../enclosure/README.md). Riassunto:

| Parte | Qtà | Materiale |
|---|---|---|
| `shell.stl` | 1 | PETG |
| `cap.stl` | 1 | PETG |
| `knob_boss.stl` | 8 | PETG translucido |
| `knob_grip.stl` | 8 | TPU 95A |

Il guscio è **108 × 180 × 33 mm**, con otto pozzetti e aperture laterali da 10 mm. Va stampato
con il **lato coperchio sul piatto**: i tubi encoder e il pozzetto crescono verso l'alto senza
supporti. Gli STL sono in **coordinate di assieme** (coperchio 0…4,8, guscio 2,4…35,4,
manopole da 18,4, a filo con la faccia frontale a 35,4).

La manopola del 3MF è un pezzo unico ed è stata divisa sul gradino originale a z = 10 mm:
`knob_boss` (mozzo Ø20, light guide) sotto e `knob_grip` (anello Ø40, presa) sopra. Il foro è
Ø8 su un perno PEC11R da 6 mm: serve una boccola 8→6 o un'alesatura a 6 mm.

Il guscio è profondo solo 33 mm e i tubi occupano i primi 23 mm: dietro restano **9,8 mm**.
Una ESP32-DevKitC con header non entra; usare un modulo WROOM nudo o una PCB custom. La
variante Mega 2560 richiede un case esterno.

---

## 2. Cablaggio degli encoder KY-040 (alternativa)

> Il build attuale usa i PEC11R: vedi §3.3. Questa sezione resta per i moduli KY-040.

Ogni KY-040 ha 5 pin: `CLK` (A), `DT` (B), `SW`, `+`, `GND`. I nomi sono serigrafati sul
modulo; l'ordine fisico può variare tra produttori, **verificare sempre**.

Schema di colore consigliato per il fascio:

| Segnale | Colore | Destinazione |
|---|---|---|
| 3V3 | rosso | pin `+` di tutti i moduli |
| GND | nero | pin `GND` di tutti i moduli |
| A / CLK | bianco | GPIO della tabella |
| B / DT | verde | GPIO della tabella |
| SW | giallo | GPIO del pulsante |

| Encoder | A | B | Pulsante |
|---|---|---|---|
| ENC1 | GPIO32 | GPIO33 | PCF P0 |
| ENC2 | GPIO25 | GPIO26 | PCF P1 |
| ENC3 | GPIO27 | GPIO14 | PCF P2 |
| ENC4 | GPIO13 | GPIO4  | PCF P3 |
| ENC5 | GPIO18 | GPIO19 | PCF P4 |
| ENC6 | GPIO34 | GPIO35 | PCF P5 |
| ENC7 | GPIO36 | GPIO39 | PCF P6 |
| ENC8 | GPIO23 | GPIO15 | PCF P7 |

Note pratiche:

- Disposizione fisica **2×4**: ENC1–ENC4 fila superiore, ENC5–ENC8 fila inferiore (o secondo
  `DIAL_MAP`).
- I pin **SW non vanno all'ESP32**: finiscono su P0…P7 del PCF8574.
- Tenere il fascio **3V3/GND** comune e portarlo ai moduli con derivazioni corte.
- Saldare un **100 nF** tra `+` e `GND` su ogni modulo (opzionale ma consigliato).
- Lunghezza filo ~20 cm dal modulo alla scheda; intrecciare A/B con GND se il cavo supera 30 cm.
- GPIO34–39 sono **solo input**: nessun pull-up interno, usano i 10 k del modulo.

---

## 3. Scheda RS-232 (MAX3232)

Montare su perfboard 50 × 35 mm:

| MAX3232 | Collegamento |
|---|---|
| pin 11 `T1IN` | GPIO17 (UART2 TXD) |
| pin 12 `R1OUT` | GPIO16 (UART2 RXD) |
| pin 14 `T1OUT` | 100 Ω → DE-9 pin 3 (TD) |
| pin 13 `R1IN` | DE-9 pin 2 (RD) |
| pin 10 `T2IN` | GND: il trasmettitore inverte e produce un livello RS-232 positivo per CTS/DCD |
| pin 7 `T2OUT` | 1 k → DE-9 pin 5 (CTS) e 1 k → pin 8 (DCD) |
| pin 15 `GND` | GND |
| pin 16 `VCC` | 3V3 |

Condensatori: C1 tra 1–3, C2 tra 4–5, C3 da V+ a GND, C4 da V− a GND, C5 su VCC, C6 10 µF
di bulk sul 3V3.

> Usare la versione **MAX3232** (3,3 V) e condensatori da 0,1 µF. La versione "E" richiede 1 µF.

### 3.1 PCF8574 (8 pulsanti)

| PCF8574 | Collegamento |
|---|---|
| P0…P7 | SW di ENC1…ENC8 |
| SDA | GPIO21, pull-up 4,7 k a 3V3 |
| SCL | GPIO22, pull-up 4,7 k a 3V3 |
| VDD / GND | 3V3 / GND |
| A0–A2 | GND (indirizzo 0x20) |

I moduli KY-040 hanno già il pull-up da 10 k sul pin SW: il PCF legge 1 a pulsante aperto e 0
quando premuto. Il firmware configura i pin in ingresso scrivendo `0xFF` all'avvio.

### 3.2 LED RGB (8× WS2812B)

| Segnale | Collegamento |
|---|---|
| +5 V | tutti i LED, 470 µF vicino al primo |
| GND | tutti i LED |
| LED_DATA | 330 Ω → DIN del primo LED |
| catena | DOUT(i) → DIN(i+1) |

- I LED vanno **inseriti nei fori Ø5,6 del fondo del pozzetto**, a **16,5 mm** dal centro di
  ogni encoder, con la cupola verso il pozzetto: illuminano il mozzo PETG dal basso.
- **ESP32**: tra GPIO12 e il primo DIN mettere un **74AHCT125** alimentato a 5 V
  (1A = GPIO12, 1Y → 330 Ω → DIN, 1OE = GND; i 3,3 V del GPIO non sono affidabili per un
  WS2812 a 5 V).
- **Mega**: D30 diretto, logica già a 5 V.
- Assorbimento: 8 LED al 38 % ≈ 180 mA; usare un alimentatore 5 V/1,5 A.

### 3.3 Variante PEC11R

Il build attuale usa encoder **PEC11R-4215F-S0024** (24 detent,
pulsante momentaneo, 6 mm D, 15 mm, M7 × 0,5). Sono passivi: A/B/C + SW1/SW2.
C e SW1 a GND; A/B ai GPIO con 10 k a 3V3 (5 V sul Mega) e 100 nF a GND; SW2 al PCF8574
(o diretto su D22…D29 sul Mega) con 10 k di pull-up. I pin sono passo 2,0 mm: saldare fili
o usare una basetta dedicata. Dettagli e collaudo: [pec11r.md](pec11r.md).

Il connettore DE-9 è **femmina** ma in questa scatola non è avvitato al guscio: il guscio ha
aperture laterali da 19 × 10 mm, non un taglio da DE-9. Saldare un cavo a 4 fili sulla basetta
MAX3232, farlo uscire da una apertura laterale e terminarlo su un **adattatore DE-9 esterno**
(DCE). Il cavo verso la SGI resta diritto, non null-modem.

### Pinout DE-9 (DCE)

| Pin | Segnale | Note |
|---|---|---|
| 1 | NC | |
| 2 | RD | ingresso dal SGI (TD host) |
| 3 | TD | uscita verso il SGI (RD host) |
| 4 | RTS | non usato |
| 5 | CTS | tenuto alto |
| 6 | NC | |
| 7 | SG | GND |
| 8 | DCD | tenuto alto |
| 9 | DTR | non usato |

---

## 4. Alimentazione

```
USB 5 V ──> DevKitC (5V) ──> 3V3 ──> encoder + MAX3232
```

- Alimentatore USB 5 V / 1 A dedicato, oppure USB del PC **solo per banco**.
- Non alimentare contemporaneamente dal SGI e dal PC: loop di massa.
- Consumo misurato atteso: **< 150 mA** (Wi-Fi disattivato nel firmware).

---

## 5. Montaggio nel guscio

1. **Encoder.** Infilare gli 8 PEC11R nei tubi dal lato coperchio: cannotto M7 × 0,5 attraverso
   il foro Ø7,2 del fondo del tubo, dado all'interno. Il perno resta rivolto verso il pozzetto.
2. **LED.** Infilare gli 8 WS2812B nei fori Ø5,6 a **16,5 mm** dal centro di ogni encoder,
   cupola verso il pozzetto; catena 5V/GND/DIN→DOUT; 470 µF sul 5 V. Sull'ESP32 aggiungere il
   74AHCT125 tra GPIO12 e il primo DIN.
3. **Elettronica.** Fissare ESP32-WROOM (o PCB custom), PCF8574 e MAX3232 sul fondo, con uno
   spessore massimo di **9 mm**. Il cavo RS-232 esce da una apertura laterale verso l'adattatore
   DE-9 esterno.
4. Collegare encoder, pulsanti e LED secondo le tabelle.
5. **Prima di chiudere**, eseguire i test T1–T2 (sotto).
6. **Coperchio.** Far passare il cavo, appoggiare `cap.stl` e avvitare le 4 viti M3 × 10 nei boss
   angolari. Stringere a mano: il pilota Ø2,6 è in PETG.
7. **Manopole.** Infilare il mozzo PETG sull'albero (foro in basso) lasciando **1,5 mm** tra mozzo
   e fondo del pozzetto, poi incollare l'anello TPU sul mozzo. Con perno da 6 mm usare la boccola
   8→6 (o alesare a 6 mm); non incollare sul perno prima del test.
8. **Prova click:** premere il perno nudo con un cacciavite (deve scattare), poi con la manopola
   montata. Se non scatta, alzare la manopola di 0,5 mm.

---

## 6. Collaudo

### T1 — Encoder (senza RS-232)

1. `TEST_MODE 1` in `config.h`, caricare, aprire il monitor USB a **115200**.
2. Girare una manopola per volta.
3. Atteso: `raw` +4 per scatto, `detent` +1; senso orario = incremento. Se invertito,
   cambiare `DIAL_SIGN` per quel canale.
4. All'accensione i LED fanno uno sweep arcobaleno; girando una manopola il LED corrispondente
   cambia colore.

### T2 — RS-232 (senza SGI)

1. `TEST_MODE 2`, caricare.
2. Per il collaudo con un adattatore USB-RS232 **PC DTE**, cablare **TX box (3) → RX PC (2), RX box (2) ← TX PC (3), GND box (7) ↔ GND PC (5)**. Disattivare il controllo di flusso. Il pinout SGI di questo progetto non è quello PC. Verificare sempre il manuale del modello SGI prima di collegarlo.
3. Lanciare:

   ```bash
   python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX
   ```

4. Atteso: un report `dial 0` ogni 100 ms, con delta ±1 e posizione in rampa.
5. Multimetro su TD-GND: circa ±5 V (mark/space).

### T3 — Protocollo

```bash
python3 tools/sgi_dialbox_monitor.py --selftest
python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX --init
```

Il primo comando verifica il decoder senza hardware; il secondo invia `20 50 00 FF` e mostra i
report iniziali e i movimenti.

### T4 — SGI

1. `TEST_MODE 0`, cavo diritto sulla porta seriale SGI (DE-9 o Mini-DIN-8 + adattatore).
2. `showprods eoe.sw.optinput` → il driver deve risultare installato.
3. System Manager → Hardware and Devices → **Serial Devices** → Add → **Dial Box**.
4. Device: `/dev/dials`.
5. Aprire un'applicazione con supporto dial (o il demo IRIX) e girare le manopole.

### T5 — Stress

- Tutte e 8 le manopole insieme per 30 s: nessun conteggio perso.
- Tutti gli 8 pulsanti insieme: 8 eventi, nessuna raffica anomala.
- Scollegare/ricollegare il cavo a box acceso: il flusso riparte al prossimo init.

---

## 7. Troubleshooting

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| Nessun report sul monitor | TX/RX invertiti o cavo null-modem | verificare pin 2/3 e usare cavo diritto |
| Il monitor vede solo byte `0x00`/`0xFF` | baud errato o livello RS-232 assente | 9600 8N1, misurare TD-GND |
| Una manopola va al contrario | fase A/B invertita | `DIAL_SIGN = -1` per quel canale |
| Log: `PCF8574 ... NOT FOUND` | indirizzo o pull-up I2C | 0x20, 4,7 k su SDA/SCL, GND comune |
| LED spenti o colori casuali | dati 3,3 V / catena invertita | 74AHCT125 sull'ESP32, DIN→DOUT in ordine |
| Salta conteggi | rimbalzi o RC insufficiente | aggiungere 100 nF sul modulo, controllare GND |
| Pulsante sempre premuto | SW scambiato con GND | verificare il pin `SW` del modulo |
| La SGI non vede il dial box | driver/porta non configurati | `eoe.sw.optinput`, Serial Devices → Dial Box |
| La SGI riceve ma non si muove nulla | la SGI non invia l'init | controllare con un sniffer i byte in arrivo |
| USB non riconosciuta | cavo solo-carica o driver | usare cavo dati, controllare `/dev/tty.usbserial-*` |

---

## 8. Manutenzione

- Aggiornamento firmware: aprire il guscio (4 viti) e collegare la USB; in alternativa
  prevedere un foro per la USB sul fondo (non incluso).
- Pulizia manopole: aria compressa, senza solventi.
- Se una manopola si allenta: serrare il grano M3; non stringere su un albero in plastica.
