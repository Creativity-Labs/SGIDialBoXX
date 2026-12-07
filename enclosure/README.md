# Guscio 3D — dial box SGI

Guscio a cuneo per 6 encoder KY-040, ESP32-DevKitC e MAX3232, pensato per essere stampato
senza supporti su una stampante 220 × 220 mm.

![Assemblato](renders/assembled.png)

| | |
|---|---|
| ![Esploso](renders/exploded.png) | ![Retro](renders/connectors.png) |

---

## Parti da stampare

| File | Qtà | Descrizione |
|---|---|---|
| [`stl/body.stl`](stl/body.stl) | 1 | corpo a cuneo, fondo chiuso, 4 boss per inserti M3 |
| [`stl/lid.stl`](stl/lid.stl) | 1 | pannello inclinato con 6 fori encoder e 5 nervature anti-rotazione |
| [`stl/knob.stl`](stl/knob.stl) | 6 | manopola Ø28 × 15 mm per albero 6 mm D, grano M3 |
| [`stl/fit_test.stl`](stl/fit_test.stl) | 1 | provino 40 × 30 × 5: foro encoder e foro inserto M3 |

Dimensioni di ingombro:

| Parte | X × Y × Z (mm) |
|---|---|
| body | 215,0 × 85,0 × 62,8 |
| lid (orientamento di stampa) | 215,0 × 88,0 × 7,0 |
| knob | 28,0 × 28,0 × 15,0 |

---

## Settaggi di stampa

| Parametro | Valore consigliato |
|---|---|
| Materiale | PETG (consigliato) o PLA+ |
| Ugello | 0,4 mm |
| Altezza layer | 0,20 mm |
| Perimetri | 3 (2,4 mm di parete) |
| Riempimento | 20 % (body), 25 % (lid), 30 % (knob) |
| Supporti | **nessuno** |
| Brim | 5 mm sul body (impronta grande) |
| Orientamento | body: fondo sul piatto · lid: faccia esterna sul piatto · knob: asse verticale |

Stima: **~130 g** di filamento e **14–18 h** totali (body 10–13 h, lid 4–5 h, 6 knob ~1,5 h).
Stampare prima `fit_test.stl` (10 min) per verificare le tolleranze della propria macchina.

---

## Viti e inserti

| Qtà | Pezzo |
|---|---|
| 4 | inserto termico M3 × 5 mm (Ø 4,2 mm) |
| 4 | vite M3 × 12 a testa svasata |
| 6 | grano M3 × 4–5 (manopole) |
| 4 | piedino in gomma Ø 10 mm |

Gli inserti si montano nei 4 boss interni con saldatore a 200 °C, senza forzare.

---

## Montaggio

1. **Provino.** Stampare `fit_test.stl`: il bushing M7 dell'encoder deve entrare nel foro da
   7,5 mm e l'inserto M3 nel foro da 4,2 mm. Se è troppo stretto, allargare con punta da 7,6 mm.
2. **Inserti.** Inserire i 4 inserti M3 nei boss (lato interno del body), a filo con la sommità.
3. **Encoder sul coperchio.** Togliere il dado dal KY-040, infilare il bushing dal lato
   **esterno** del lid, avvitare il dado dal lato interno. Ruotare il PCB in modo che i due bordi
   entrino tra le nervature: le 5 nervature impediscono la rotazione. Ripetere per tutti e 6.
4. **Cablaggio.** Saldare 5 fili per encoder (3V3, GND, A, B, SW) seguendo la pin map del
   [progetto](../docs/progetto-dialbox-sgi.md#3-mappa-pin). Fascetta o guaina termorestringente
   sul fascio.
5. **Scheda RS-232.** Montare MAX3232 e passivi sulla perfboard 50 × 35 e fissarla nella baia
   posteriore (lato destro). Il connettore DE-9 va avvitato dal lato interno del pannello
   posteriore: taglio 17 × 9,8 mm, fori flangia a ±12,7 mm.
6. **ESP32.** Appoggiare la DevKitC nella culla a sinistra, con la micro-USB verso il foro sul
   retro. Fissarla con una fascetta (passante nei due intagli sul fondo) o nastro biadesivo spesso.
7. **Chiusura.** Appoggiare il lid sul bordo inclinato e avvitare le 4 viti M3 × 12.
8. **Manopole.** Infilare le manopole sull'albero D e serrare il grano M3 dal foro laterale.

> Il lid va montato **dopo** aver collegato e provato l'elettronica: una volta chiuso, l'unico
> accesso è dal foro USB.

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
.venv/bin/python build_enclosure.py            # STL + render
.venv/bin/python build_enclosure.py --stl-only # solo STL
```

Parametri principali in `P`:

| Parametro | Default | Cosa cambia |
|---|---|---|
| `W`, `D` | 215, 85 | larghezza e profondità |
| `HF` | 40 | altezza parete frontale |
| `TILT_DEG` | 15 | inclinazione pannello |
| `N`, `PITCH` | 6, 32 | numero e passo manopole |
| `KNOB_D`, `KNOB_H` | 28, 15 | manopola |
| `RIB_W` | 6,4 | nervatura anti-rotazione (gap PCB 7 mm) |
| `DB9_X`, `DB9_Z` | 122, 31 | posizione connettore |
| `USB_X`, `USB_Z` | 34, 5,5 | posizione USB |

Dopo una modifica rigenerare gli STL e controllare i bounding box stampati dal programma.

---

## Limiti noti

- Modello **non ancora stampato**: le tolleranze vanno validate con `fit_test.stl`.
- Le nervature assumono PCB encoder larghi 25 mm; moduli diversi richiedono `RIB_W` diverso.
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
| Interno / baie | [`renders/interior.png`](renders/interior.png) |
