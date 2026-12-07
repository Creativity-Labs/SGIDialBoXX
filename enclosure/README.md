# Guscio 3D — dial box SGI

Guscio a cuneo con manopole in **2 file da 4**, 8 LED WS2812B sotto le manopole, MAX3232 e
scheda ESP32 o Arduino Mega. È diviso in due metà per essere stampato senza supporti su una
stampante **220 × 220 mm**.

![Assemblato](renders/assembled.png)

| | |
|---|---|
| ![Esploso](renders/exploded.png) | ![Retro](renders/connectors.png) |

---

## Parti da stampare

| File | Qtà | Descrizione |
|---|---|---|
| [`stl/body_left.stl`](stl/body_left.stl) | 1 | metà sinistra del corpo, con tenone a coda di rondine |
| [`stl/body_right.stl`](stl/body_right.stl) | 1 | metà destra, con mortasa |
| [`stl/lid_left.stl`](stl/lid_left.stl) | 1 | metà sinistra del pannello, 4 fori encoder + 2 tenoni |
| [`stl/lid_right.stl`](stl/lid_right.stl) | 1 | metà destra del pannello, 4 fori encoder |
| [`stl/knob_petg.stl`](stl/knob_petg.stl) | 8 | corpo manopola Ø28 × 14, PETG translucido, grano M3 |
| [`stl/knob_tpu.stl`](stl/knob_tpu.stl) | 8 | calotta Ø30 × 6,5, TPU 95A, da premere sul corpo |
| [`stl/fit_test.stl`](stl/fit_test.stl) | 1 | provino 40 × 30 × 5: foro encoder e foro inserto M3 |

Per il **Mega 2560** usare [`stl_mega/`](stl_mega/): corpo profondo 125 mm con 4 standoff
M3 e lid più profondo, con gli stessi 8 fori encoder e 8 fori LED.

Dimensioni di ingombro:

| Parte | X × Y × Z (mm) |
|---|---|
| body_left (con tenone) | 100,0 × 85,0 × 62,8 |
| body_right | 90,0 × 85,0 × 62,8 |
| lid_left (con perni) | 95,0 × 88,0 × 7,0 |
| lid_right | 90,0 × 88,0 × 7,0 |
| knob_petg | 28,0 × 28,0 × 14,0 |
| knob_tpu | 30,0 × 30,0 × 6,5 |
| **assieme ESP32** | **180 × 85 × 63** |
| **assieme Mega** | **180 × 125 × 78,5** |

---

## Settaggi di stampa

| Parametro | Valore consigliato |
|---|---|
| Materiale | PETG per corpo/lid; **PETG translucido** per i corpi manopola; **TPU 95A** per le calotte |
| Ugello | 0,4 mm |
| Altezza layer | 0,20 mm |
| Perimetri | 3 (2,4 mm di parete) |
| Riempimento | 20 % (body), 25 % (lid), **100 % (corpi PETG)**, 20 % (calotte TPU) |
| Supporti | **nessuno** |
| Brim | 5 mm sul body (impronta grande) |
| Orientamento | body: fondo sul piatto · lid: faccia esterna sul piatto · knob_petg: piano superiore sul piatto · knob_tpu: faccia superiore sul piatto |

Stima ESP32: **~140 g** e 14–18 h (8 corpi PETG + 8 calotte TPU). Versione Mega: **~190 g** e 18–22 h.
Stampare prima `fit_test.stl` (10 min) per verificare le tolleranze della propria macchina.

Per i corpi manopola in **PETG translucido** usare 100 % di riempimento, 0,2 mm di layer e
velocità bassa: le bolle d'aria e le pareti sottili diffondono meglio la luce del LED.

---

## Viti e inserti

| Qtà | Pezzo |
|---|---|
| 4 | inserto termico M3 × 5 mm (Ø 4,2 mm) |
| 4 | vite M3 × 12 a testa svasata |
| 8 | grano M3 × 4–5 (corpi PETG) |
| 4 | piedino in gomma Ø 10 mm |
| 1 | colla CA o epossidica (giunzione corpo) |
| 8 | WS2812B 5 mm sotto le manopole |

Gli inserti si montano nei 4 boss interni con saldatore a 200 °C, senza forzare.

---

## Montaggio

1. **Provino.** Stampare `fit_test.stl`: il bushing M7 dell'encoder deve entrare nel foro da
   7,5 mm e l'inserto M3 nel foro da 4,2 mm. Se è troppo stretto, allargare con punta da 7,6 mm.
2. **Inserti.** Inserire i 4 inserti M3 nei boss (2 per metà), a filo con la sommità.
3. **Giunzione corpo.** Mettere la colla sulle facce di taglio, infilare il tenone della metà
   sinistra nella mortasa della destra, allineare il bordo inferiore e lasciar asciugare.
4. **Encoder sul coperchio** (2×4: ENC1–4 sopra, ENC5–8 sotto). Togliere il dado dal KY-040, infilare il bushing dal lato
   **esterno** del lid, avvitare il dado dal lato interno. Ruotare il PCB in modo che i due bordi
   entrino tra le nervature: la griglia di nervature impedisce la rotazione. Ripetere per tutti e 8.
5. **LED.** Incollare gli 8 WS2812B **nell'incavo Ø5,8 del lid, sotto ogni manopola** (a 8,5 mm dal centro),
   con la catena DOUT→DIN; 470 µF tra 5 V e GND vicino al primo LED. I fili passano sotto il
   bordo della manopola.
6. **Unione lid.** Infilare i due tenoni ciechi della metà sinistra nelle sedi della destra:
   la faccia esterna resta continua.
7. **Cablaggio.** Saldare 5 fili per encoder (3V3, GND, A, B, SW) seguendo la pin map del
   [progetto](../docs/progetto-dialbox-sgi.md#3-mappa-pin). Gli SW vanno a P0…P7 del PCF8574.
   Fascetta o guaina termorestringente sul fascio.
5. **Scheda RS-232.** Montare MAX3232 e passivi sulla perfboard 50 × 35 e fissarla nella baia
   posteriore (lato destro). Il connettore DE-9 va avvitato dal lato interno del pannello
   posteriore: taglio 17 × 9,8 mm, fori flangia a ±12,7 mm.
6. **ESP32.** Appoggiare la DevKitC nella culla a sinistra, con la micro-USB verso il foro sul
   retro. Fissarla con una fascetta (passante nei due intagli sul fondo) o nastro biadesivo spesso.
7. **Chiusura.** Appoggiare il lid sul bordo inclinato e avvitare le 4 viti M3 × 12.
8. **Manopole.**
   - Infilare il corpo **PETG translucido** sull'albero D e serrare il grano M3 dal foro laterale
     (accessibile sotto la gonna).
   - Premere la calotta **TPU** sul corpo PETG fino in battuta: la parte morbida è quella che si
     tocca, la fascia PETG sotto resta libera e lascia passare la luce del LED.

> Il lid va montato **dopo** aver collegato e provato l'elettronica: una volta chiuso, l'unico
> accesso è dal foro USB.

---

## Pulsante (click)

Il KY-040 non ha un pulsante separato: si preme il **perno**, che scorre assialmente di circa
0,5 mm dentro il cannotto filettato. Perché il click arrivi:

- infilare il corpo PETG lasciando **1,5 mm** tra il bordo inferiore e il lid;
- la **svasatura Ø8,6 × 4,7 mm** sul fondo del mozzo deve accogliere il cannotto M7;
- serrare il grano M3 a **~6,5 mm dal fondo** (sopra la svasatura): deve mordere il perno, non
  il cannotto;
- la calotta TPU ha il recesso a **3,9 mm**, quindi tocca il piano del corpo PETG e trasmette
  subito la pressione (niente gioco di 0,4 mm).

Prova rapida: togliere la manopola e premere il perno nudo con un cacciavite. Se il click c'è,
il problema è solo la quota della manopola; se non c'è, l'encoder è difettoso o il perno è
grippato nel cannotto.

---

## Tolleranze e varianti

- Foro encoder: **7,5 mm** (bushing M7 + 0,5 mm). Se il dado originale è più largo di 10 mm,
  limare le nervature o allargare il foro.
- Culla DevKitC: **28,6 mm** interni. Le clone possono variare di 1–2 mm: misurare la propria
  scheda e, se serve, limare le due pareti.
- Taglio DE-9: **17 × 9,8 mm** per un D-sub da pannello con flangia 30,8 × 12,5. Per un
  passaparete DE-9 femmina-femmina usare un foro Ø22 (modificare `DB9_*` nel sorgente).
- USB: foro **14 × 7 mm** a 5,5 mm dal fondo; verificare l'altezza del connettore della propria
  scheda prima di forare.

---

## Modello parametrico

Tutto nasce da [`build_enclosure.py`](build_enclosure.py):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-cad.txt
.venv/bin/python build_enclosure.py              # ESP32: STL + render
.venv/bin/python build_enclosure.py --board mega # Mega: corpo profondo
.venv/bin/python build_enclosure.py --stl-only   # solo STL
```

Parametri principali in `P`:

| Parametro | Default | Cosa cambia |
|---|---|---|
| `W`, `D` | 180, 85 | larghezza e profondità (Mega: 180, 125) |
| `HF` | 40 | altezza parete frontale |
| `TILT_DEG` | 15 | inclinazione pannello |
| `COLS`, `ROWS`, `PITCH` | 4, 2, 32 | disposizione 2×4 e passo |
| `KNOB_D`, `KNOB_H` | 28, 15 | manopola |
| `RIB_W` | 6,4 | nervatura anti-rotazione (gap PCB 7 mm) |
| `DB9_X`, `DB9_Z` | 122, 31 | posizione connettore |
| `USB_X`, `USB_Z` | 34, 5,5 | posizione USB |

Dopo una modifica rigenerare gli STL e controllare i bounding box stampati dal programma.

---

## Limiti noti

- Modello **non ancora stampato**: le tolleranze vanno validate con `fit_test.stl`.
- Le due metà del corpo vanno **incollate**; il coperchio si incastra e si avvita.
- Il corpo manopola va stampato **con il piano superiore sul piatto**, la calotta TPU con la
  faccia superiore sul piatto: nessun supporto.
- **PEC11R**: compatibile senza modifiche agli STL (boccola M7 × 0,5, foro 7,5 mm, dado in
  dotazione); la manopola e la quota di 1,5 mm per il click restano le stesse.
- Le nervature assumono PCB encoder larghi 25 mm; moduli diversi richiedono `RIB_W` diverso.
- Con `N=8` il corpo è 264 mm: se il piatto è più piccolo, ridurre `PITCH` o stampare in due metà
  più corte modificando il punto di taglio nel sorgente.
- La versione Mega usa 4 standoff M3 e un'apertura posteriore per USB + jack; misurare la
  propria scheda (le clone possono variare di qualche mm).
- La culla assume la DevKitC V4 (48,26 × 27,94 mm, **senza fori di montaggio**): le clone
  possono differire.
- Il grano M3 della manopola richiede un cacciavite a brugola dal foro laterale: non serrare
  a morte su un albero in plastica.

---

## Galleria

| Vista | File |
|---|---|
| Assemblato | [`renders/assembled.png`](renders/assembled.png) |
| Esploso | [`renders/exploded.png`](renders/exploded.png) |
| Retro / connettori | [`renders/connectors.png`](renders/connectors.png) |
| Interno / baie (ESP32) | [`renders/interior.png`](renders/interior.png) |
| Mega assemblato | [`renders_mega/assembled.png`](renders_mega/assembled.png) |
| Mega interno | [`renders_mega/interior.png`](renders_mega/interior.png) |
