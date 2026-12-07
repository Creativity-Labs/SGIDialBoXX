# Dial box SGI su ESP32 — 6 encoder KY-040 → RS-232

**Stato:** progetto v0.1 (schema + firmware + guscio 3D, da validare su hardware)
**Data:** 2026-12-07

> Guscio stampabile: [enclosure/README.md](../enclosure/README.md) · Montaggio e collaudo:
> [assembly.md](assembly.md)

## 0. Obiettivo e assunzione

Costruire una periferica che un Silicon Graphics (Indy, Indigo2, O2, Octane, …) veda come un
**Dial Box SGI**: sei manopole con pulsante integrato (KY-040), lette da un ESP32, presentate su
una porta seriale RS-232 a **9600 8N1** con il protocollo originale SGI.

> Assunzione: "simulare una periferica RS-232 per Silicon Graphics" = emulare il *dial box*
> (Danaher DLS80 / SGI 9980992), non una generica seriale ASCII. Se serviva altro (terminal,
> stampante, Spaceball), l'impianto elettrico resta valido e cambia solo il firmware.

Con 6 encoder si popolano i dial 0–5 degli 8 previsti; i 6 pulsanti emulano i bottoni 0–5 del
button box. I dial 6–7 restano a zero.

---

## 1. Cosa emuliamo: il protocollo SGI

Il dial box SGI è lo stesso hardware del SunDials/IBM 6094-010 (Danaher DLS80-1022): otto
encoder ottici, DE-9 RS-232, 9600 8N1, nessun flow control. Il flusso è stato ricostruito da un
lettore funzionante (`eventio.py`, Coot) e combacia con la documentazione Sun `bd(7M)` per la
variante SunDials.

### 1.1 Frame sul filo

| Direzione | Byte | Significato |
|---|---|---|
| host → box | `20 50 00 FF` | inizializzazione |
| box → host | `0x30 + d` `HH` `LL` | dial `d` (0–7), **posizione assoluta** signed 16 bit **big-endian** |
| box → host | `0xC0 + n` | pulsante `n` premuto (0–31) |
| box → host | `0xE0 + n` | pulsante `n` rilasciato |

Esempi:

```
20 50 00 FF              init
30 00 00                 dial 0 = 0
30 00 01                 dial 0 = +1   (un detent in senso orario)
32 00 05                 dial 2 = +5
33 FF FF                 dial 3 = -1
35 FF FE                 dial 5 = -2
C3  E3                   pulsante 3 premuto / rilasciato
```

Punti importanti:

- **Non sono delta, sono posizioni assolute.** Il driver SGI calcola `delta = nuovo - vecchio`.
  Un report perso costa solo quel movimento, non desincronizza il flusso.
- La posizione è **signed 16 bit**: `FF FF` = −1, `FF FE` = −2.
- Il valore assoluto è clampato a ±32000 nel firmware: il driver non gestisce il wrap a 16 bit,
  quindi un overflow produrrebbe un salto enorme.
- `0x20` da solo è anche il byte di "initialized" in alcune varianti: per non rompere
  l'allineamento a 3 byte l'ACK è **disabilitato** di default (`SEND_INIT_ACK 0`).

### 1.2 Perché 9600 e non altro

Le porte SGI arrivano a 38400 baud, ma il dial box originale gira a 9600. A 9600 un report da
3 byte occupa 3,1 ms: sei manopole mossе insieme = 19 ms, ampiamente dentro il budget umano.

---

## 2. Architettura

![Architettura](../hardware/architettura.svg)

```
6× KY-040 ──18 segnali──> ESP32-WROOM-32 ──UART2──> MAX3232 ──DE-9 DCE──> SGI (DTE)
                              ▲
                           USB 5 V / debug
```

- **ESP32**: decodifica in quadratura via interrupt, debounce pulsanti, protocollo SGI.
- **MAX3232**: converte 3,3 V ↔ ±5,5 V RS-232; il box si presenta come **DCE**, così un cavo
  DE-9 **diritto** lo collega alla porta DTE del SGI.
- **USB**: solo alimentazione e debug (UART0); il link SGI usa UART2, quindi si può tenere il
  monitor seriale aperto mentre il box è connesso alla workstation.

---

## 3. Mappa pin

MCU: **ESP32-DevKitC v4 / ESP32-WROOM-32, 38 pin**. Non usare moduli WROVER: GPIO16/17 sono
occupati dalla PSRAM.

| Encoder | A / CLK | B / DT | SW / pulsante |
|---|---|---|---|
| ENC1 | GPIO32 | GPIO33 | GPIO21 |
| ENC2 | GPIO25 | GPIO26 | GPIO22 |
| ENC3 | GPIO27 | GPIO14 | GPIO23 |
| ENC4 | GPIO13 | GPIO4  | GPIO36 |
| ENC5 | GPIO18 | GPIO19 | GPIO39 |
| ENC6 | GPIO34 | GPIO35 | GPIO15 |

| Funzione | Pin | Note |
|---|---|---|
| UART2 TXD → MAX3232 T1IN | GPIO17 | 9600 8N1 |
| UART2 RXD ← MAX3232 R1OUT | GPIO16 | |
| LED di stato | GPIO2 | LED onboard del DevKitC |
| UART0 (USB) | GPIO1/3 | debug/flash, non usare per il SGI |

Scelte e vincoli:

- **GPIO34–39** sono solo input e senza pull-up interno: funzionano perché i moduli KY-040
  hanno i 10 k onboard. Prevedere comunque 10 k di riserva sulla PCB per ENC6_A/B e BTN4/5.
- Evitati i pin di strapping critici: GPIO0 (boot), GPIO2 (solo LED, non input), GPIO5 (SDIO),
  GPIO12 (tensione flash). **GPIO15** è usato solo per BTN6: se premuto all'accensione si perde
  il log di boot, niente di più.
- GPIO6–11 sono la flash SPI: mai usarli.
- Se in futuro servono 8 dial, i 4 pin mancanti si prendono con un expander I2C per i pulsanti
  (PCF8574) o passando a ESP32-S3.

---

## 4. Encoder KY-040

### 4.1 Elettrico

- Alimentare i moduli a **3,3 V**, non a 5 V: i pull-up da 10 k del modulo portano i segnali a
  3,3 V e sono direttamente compatibili con l'ESP32.
- Ogni modulo ha già 10 k su CLK/DT/SW e 100 nF su CLK/DT: il filtro RC (~1 ms) è sufficiente
  per la mano umana.
- Consigliato un **100 nF** locale su ogni modulo e una massa stellata verso l'ESP32.
- Cavi più lunghi di 30 cm: twistare A/B con GND e aggiungere 100 Ω in serie sul lato ESP32.

### 4.2 Decodifica

Il firmware usa una macchina a stati a 4 fasi (tabella `QDEC`), con interrupt su **entrambi** i
fronti di A e B. Ogni transizione valida vale ±1; le transizioni invalide (rimbalzo) valgono 0 ma
aggiornano lo stato, così il decoder non resta bloccato.

Il KY-040 ha **20 detent per giro** e **4 fronti per detent** (80 fronti/giro). Con
`EDGES_PER_DETENT 4` il driver SGI riceve **1 conteggio per scatto**, che è il comportamento
atteso da una manopola. Per una risoluzione più fine mettere 1 (4 conteggi per scatto).

### 4.3 Senso di rotazione

Con A=CLK e B=DT, in senso orario A precede B: la tabella incrementa. Se una manopola gira al
contrario, mettere `-1` nel relativo elemento di `DIAL_SIGN[]` in `config.h`.

### 4.4 Nota sul "feel"

I KY-040 hanno scatti meccanici; i dial SGI originali sono ottici, liberi e senza fine corsa.
Per un feeling fedele usare encoder **senza detent** (varianti ALPS/Bourns senza scatto) o
ottici/magnetici: l'elettronica e il firmware non cambiano.

---

## 5. Interfaccia RS-232

### 5.1 Lato SGI

La porta DE-9 SGI è **DTE** e ha un pinout diverso da quello PC (pin 2 = TD, pin 3 = RD).
Il nostro box è **DCE**, quindi un cavo **diritto** maschio-maschio funziona senza incroci.

| DE-9 | Segnale SGI (DTE) | Nostro box (DCE) | Collegamento |
|---|---|---|---|
| 1 | NC | — | — |
| 2 | TD (host → device) | RD (input) | MAX3232 R1IN |
| 3 | RD (device → host) | TD (output) | MAX3232 T1OUT via 100 Ω |
| 4 | RTS (host → device) | — | non usato |
| 5 | CTS (device → host) | CTS (output) | MAX3232 T2OUT via 1 k |
| 6 | NC | — | — |
| 7 | SG | GND | massa |
| 8 | DCD (device → host) | DCD (output) | MAX3232 T2OUT via 1 k |
| 9 | DTR (host → device) | — | non usato |

CTS e DCD sono tenuti alti (T2IN = 3V3 → T2OUT = +5,5 V): il driver vede la periferica "pronta".
RTS/DTR del host restano aperti: non servono al dial box.

> **Cavo:** DE-9 maschio-maschio **diritto**. Un null-modem (che scambia 2/3) non funziona.
> Etichettare il cavo.

### 5.2 Livelli elettrici

| Porta SGI | Livello | Compatibilità |
|---|---|---|
| EIA-232 (DB-9, R2300/IP4-6) | ±12 V | MAX3232 ±5,5 V ok (soglie ±3 V) |
| EIA-423 (Indy, Indigo2) | −9/+9 V | MAX3232 ±5,5 V ok (soglie ±3 V) |
| EIA-422 (differenziale) | 0/+5 V | **non** compatibile: usare il modo EIA-232/423 |

Non collegare il box alle vecchie porte "powered" IRIS 4D: lì i pin 1/3/9 portano ±12 V e +5 V.

### 5.3 Indy / Indigo2: adattatore Mini-DIN-8

Per le porte Mini-DIN-8 serve l'adattatore SGI (X5-9to8) o un cavo fatto così:

| Mini-DIN-8 | Segnale | DE-9 |
|---|---|---|
| 1 | DTR | 9 |
| 2 | CTS | 5 |
| 3 | TD | 2 |
| 4 | SG | 7 |
| 5 | RD | 3 |
| 6 | RTS | 4 |
| 7 | DCD | 8 |
| 8 | SG | 7 |

### 5.4 MAX3232

- Alimentato a **3,3 V**: ingressi TTL compatibili con l'ESP32, uscite ±5,5 V.
- Versioni consigliate: MAX3232C (condensatori 0,1 µF). Le versioni "E" vogliono 1 µF.
- Cinque condensatori: C1 tra pin 1–3, C2 tra 4–5, C3 da V+ a GND, C4 da V− a GND,
  C5 di decoupling su VCC. Aggiungere 10 µF di bulk sul 3V3.
- 100 Ω in serie su T1OUT e 1 k su CTS/DCD limitano le correnti verso il connettore.
- Opzionale: array TVS (es. PESD12VL1BA) su TD/RD per uso "da banco" con cavi lunghi.

---

## 6. Alimentazione

```
USB 5 V ──> U1 (5V/VIN) ──> 3V3 onboard ──> encoder, U2
```

- Consumo stimato: **< 150 mA** (Wi-Fi e Bluetooth disattivati nel firmware).
- Alimentatore USB 5 V/1 A dedicato: **non** alimentare dal SGI e dal PC contemporaneamente
  (loop di massa).
- Se si vuole isolamento galvanico: ISO7721 sul lato UART + DC-DC isolato 5V→5V (opzionale,
  utile solo con alimentazioni su prese diverse).

---

## 7. Protocollo: dettagli implementativi

### 7.1 Inizializzazione

All'accensione il box non trasmette nulla. Quando riceve il prefisso `20 50` (la
sequenza completa osservata è `20 50 00 FF`):

1. azzera i contatori assoluti (`ZERO_ON_INIT`);
2. invia la posizione corrente di tutti i dial (0 per tutti), così il baseline del driver
   coincide con quello del box;
3. da quel momento invia un report **solo quando una posizione cambia**.

Se il driver SGI non inviasse l'init, il primo report sarebbe comunque assoluto: il baseline del
driver parte da 0 e coincide con il nostro contatore azzerato al boot, a patto di non girare le
manopole prima che il driver apra la porta.

### 7.2 Pulsanti

`0xC0 + n` alla pressione, `0xE0 + n` al rilascio, con debounce di 15 ms. I pulsanti non hanno
stato "ripetuto": solo transizioni.

### 7.3 Trasmissione

- `SgiSerial.write()` blocca solo se il buffer TX è pieno (256 byte): con 9600 baud e sei
  manopole non si arriva mai al limite.
- Il tick dei dial è di 3 ms, quello dei pulsanti di 2 ms.
- LED di stato: lampeggio a 1 Hz; nessun errore bloccante.

### 7.4 Configurazione

Tutto in `firmware/dialbox_sgi/config.h`:

| Macro | Default | Significato |
|---|---|---|
| `DIAL_MAP[6]` | 0…5 | encoder fisico → numero dial SGI |
| `DIAL_SIGN[6]` | +1 | inversione per manopola |
| `EDGES_PER_DETENT` | 4 | 4 = un conteggio per scatto |
| `ZERO_ON_INIT` | 1 | azzera i contatori all'init |
| `SEND_INIT_ACK` | 0 | invia `0x20` dopo l'init |
| `TEST_MODE` | 0 | 1 = console encoder, 2 = generatore RS-232 |

---

## 8. Test e messa in servizio (component-first)

### T1 — Encoder, da soli

1. Caricare il firmware con `TEST_MODE 1`.
2. Aprire il monitor USB a **115200**.
3. Girare una manopola per volta: la colonna `raw` deve cambiare di 4 unità per scatto e la
   colonna detent di 1. Verificare il senso di rotazione.

### T2 — UART + MAX3232, senza SGI

1. `TEST_MODE 2`: il firmware invia `dial 0` in rampa 0…20 e ritorno ogni 100 ms.
2. Collegare un adattatore USB-RS232 al DE-9 del box (cavo diritto).
3. `python3 tools/sgi_dialbox_monitor.py --port /dev/tty.usbserial-XXXX`
4. Devono comparire 10 report/s con `delta ±1` e `abs` crescente/decrescente.
5. Con un tester: su TD rispetto a GND devono esserci circa ±5 V (mark/space).

### T3 — Protocollo

```
python3 tools/sgi_dialbox_monitor.py --selftest
python3 tools/sgi_dialbox_monitor.py --port ... --init
```

Il primo comando verifica il decoder senza hardware; il secondo invia l'init e mostra i report
iniziali e i movimenti.

### T4 — Integrazione SGI

1. Cavo diritto sulla porta seriale SGI (DE-9 o Mini-DIN-8 + adattatore).
2. Su IRIX verificare il driver: `showprods eoe.sw.optinput`.
3. System Manager → Hardware and Devices → **Serial Devices** → Add → **Dial Box**
   (IRIX 6.3+); su versioni precedenti Port Setup → Connect.
4. Il device è `/dev/dials`.
5. Aprire un'applicazione che usa gli X Input dial (o `x_dialtest`/demo equivalente) e girare
   le manopole.

### T5 — Stress

- Girare tutte e sei le manopole insieme per 30 s: nessun conteggio perso, nessun blocco.
- Premere tutti i pulsanti insieme: sei eventi, nessuna raffica anomala.
- Scollegare/ricollegare il cavo a box acceso: il flusso riparte dopo il prossimo init.

---

## 9. BOM e costi indicativi

Vedi [`hardware/BOM.csv`](../hardware/BOM.csv). Totale indicativo: **35–60 €** (guscio
stampato in casa).

| Voce | Costo |
|---|---|
| 6× KY-040 | 8–12 € |
| ESP32-DevKitC | 6–10 € |
| MAX3232 + passivi | 2–3 € |
| DE-9 + cavo | 4–6 € |
| Alimentatore USB | 4–6 € |
| Filamento guscio + manopole | 3–5 € |

---

## 10. Meccanica e guscio 3D

Il guscio è un cuneo stampabile **senza supporti**, con pannello inclinato di 15° e sei fori
per gli encoder. File e istruzioni: [enclosure/README.md](../enclosure/README.md).

| Parte | Dimensioni (mm) | Note |
|---|---|---|
| body | 215 × 85 × 62,8 | fondo chiuso, 4 boss M3, baie per DevKitC e MAX3232 |
| lid | 215 × 88 × 3 (+7 in stampa) | 6 fori Ø7,5, 5 nervature anti-rotazione, 4 viti |
| knob | Ø28 × 15 | albero 6 mm D, grano M3 |

- Gli encoder si fissano **al coperchio**: bushing dal lato esterno, dado dal lato interno; il
  PCB resta tra le nervature, che ne impediscono la rotazione.
- La DevKitC non ha fori di montaggio: appoggia in una culla da 28,6 mm e si fissa con una
  fascetta o nastro biadesivo spesso.
- DE-9: taglio 17 × 9,8 mm con fori flangia a ±12,7 mm, montaggio dal lato interno.
- Schermo del DE-9 collegato al GND **da un solo lato** (evitare loop).
- Prima di stampare il guscio completo, stampare `fit_test.stl` e verificare le tolleranze.

---

## 11. Rischi e verifiche aperte

| Rischio | Verifica / mitigazione |
|---|---|
| Il driver IRIX usa un formato leggermente diverso | Il monitor mostra i byte grezzi: rifare il decode sul campo; il firmware isola la mappatura in `sendDial()` |
| L'host non manda l'init | Il primo report è assoluto e il contatore parte da 0: allineati se non si gira prima dell'apertura |
| Senso di rotazione invertito | `DIAL_SIGN` per canale, senza ricompilare tutto |
| Rimbalzi sui KY-040 | RC del modulo + debounce software; eventualmente 100 nF aggiuntivo |
| Rumorosità su cavi lunghi | twist A/B/GND, 100 Ω in serie, TVS opzionale |
| Alimentazioni diverse SGI/PC | usare un alimentatore USB dedicato o isolamento |

---

## 12. Possibili estensioni

- **8 dial**: due encoder in più + pulsanti su PCF8574 (I2C) o ESP32-S3.
- **OLED 128×64** sul box per mostrare dial/posizioni (I2C, 2 pin).
- **Modalità USB HID**: lo stesso hardware diventa un controller per PC/Mac (6 knob + 6 tasti).
- **Doppia uscita**: RS-232 per SGI + USB CDC per debug contemporaneo.
- **Bridge verso l'emulatore IRIS** del workspace: la stessa trama può essere iniettata nella
  UART emulata, per provare il dial box senza una macchina SGI fisica.

---

## Riferimenti

- Protocollo SGI dial box (lettore funzionante): <https://web.archive.org/web/20071001121945/http://www.ysbl.york.ac.uk/~emsley/coot/mbox-2004-2005/att-0547/eventio.py>
- Sun `bd(7M)` — SunDials/SunButtons, stessa famiglia DLS80: <https://docs.oracle.com/cd/E19455-01/816-3330/6m9kamh4n/index.html>
- Pinout dial box DLS80-1022 / SN-921: <https://yehar.com/blog/?p=3471>
- SGI Serial Ports (pinout DB-9/Mini-DIN-8, livelli): <https://erikarn.github.io/sgi/hardware/doc/serial_ports.pdf>
- Indy Owner's Guide, tabella adattatore SGI: <http://www.sgistuff.net/hardware/systems/documents/007-9804-060-indy.pdf>
- Dial Box Installation Guide (IRIX): <https://bukosek.si/hardware/collection/sgi-dials-and-buttons/sgi-dial-and-button-box-installation-guide.pdf>
