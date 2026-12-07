# Guscio 3D — layout 2×4 verticale

Planner di montaggio: [Buildbook](https://creativity-labs.github.io/buildbook/planner.html?build=dialbox-sgi).

Riproduce la disposizione della foto di riferimento: **2 colonne × 4 righe** su un pannello
verticale, manopole grandi con spazio per le dita, LED sotto la lente centrale.

| | |
|---|---|
| ![Assemblato](renders_vertical/assembled.png) | ![Frontale](renders_vertical/front.png) |

## Parti da stampare

| File | Qtà | Descrizione |
|---|---|---|
| [`stl/panel_upper.stl`](stl/panel_upper.stl) | 1 | pannello superiore 182 × 119 × 4 mm · 4 encoder, 4 LED |
| [`stl/panel_lower.stl`](stl/panel_lower.stl) | 1 | pannello inferiore 182 × 186 × 4 mm · 4 encoder, 4 LED |
| [`stl/case_upper.stl`](stl/case_upper.stl) | 1 | case superiore 182 × 110 × 119 mm |
| [`stl/case_lower.stl`](stl/case_lower.stl) | 1 | case inferiore 182 × 110 × 186 mm · DE-9/USB |
| [`stl/stand.stl`](stl/stand.stl) | 1 | base 182 × 150 × 8 mm con risalto |
| [`stl/knob_petg.stl`](stl/knob_petg.stl) | 8 | corpo Ø44 + lente Ø30 · PETG translucido |
| [`stl/knob_tpu.stl`](stl/knob_tpu.stl) | 8 | anello Ø50/30 × 12 · TPU 95A |
| [`stl/fit_test.stl`](stl/fit_test.stl) | 1 | provino 40 × 30 × 5 |

**Assieme:** 182 × 305 × 110 mm (senza viti/manopole). I pannelli e il case sono divisi a metà
altezza per stare su un piatto **220 × 220 mm**.

## Perché questa disposizione

Le proporzioni vengono dalla foto: pannello ≈ 3,5× il diametro manopola, passo colonne ≈ 2×,
passo righe ≈ 1,1×. Con manopola Ø50:

- passo colonne **104 mm** → 54 mm tra i bordi (dita);
- passo righe **56 mm** → 6 mm tra i bordi;
- pannello **182 × 305 mm**, con l’area inferiore libera per l’elettronica.

## Stampa

| Parametro | Valore |
|---|---|
| Materiale | PETG per pannelli/case/base; **PETG translucido** per i corpi manopola; **TPU 95A** per gli anelli |
| Ugello / layer | 0,4 mm / 0,20 mm |
| Perimetri | 3 |
| Riempimento | 20 % gusci, **100 % corpi manopola** |
| Supporti | **nessuno** |
| Orientamento | pannelli: faccia frontale sul piatto · case: fondo/retro sul piatto · manopole: lente/anello frontale sul piatto |

Stima: **~250 g** e 18–22 h (pannelli/case/base ~180 g, 8 corpi PETG ~60 g, 8 anelli TPU ~10 g).

## Viti e inserti

| Qtà | Pezzo |
|---|---|
| 4 | inserto termico M3 × 5 (Ø4,2) |
| 4 | vite M3 × 12 svasata |
| 8 | grano M3 × 4–5 |
| 4 | piedino gomma Ø10 |

## Montaggio

1. **Provino.** `fit_test.stl`: cannotto M7 × 0,5 nel foro Ø7,5, inserto M3 nella sede Ø4,2.
2. **Inserti** nei 4 boss del frontale (pannello).
3. **Case.** Incolla `case_upper` e `case_lower` sul piano z = 186, allineando i bordi.
4. **Encoder.** 8 PEC11R: cannotto M7 × 0,5 attraverso il pannello, dado dal lato interno.
5. **LED.** 8 WS2812B negli incavi Ø5,8 davanti al pannello, a 8,5 mm dal centro; catena
   DOUT→DIN; 470 µF sul 5 V.
6. **Elettronica.** ESP32/Mega, MAX3232, PCF8574 sul fondo del case; DE-9 e USB sul retro.
7. **Cablaggio** encoder/LED/pulsanti; lascia 15 mm dietro il pannello per la piega dei fili.
8. **Chiusura.** Pannelli sul frontale, 4 viti M3 × 12.
9. **Manopole.** Corpo PETG sull’albero D a **1,5 mm** dal pannello, grano M3 a **6,5 mm** dal
   fondo; anello TPU premuto sul corpo.

## Pulsante (click)

Il PEC11R/KY-040 preme il **perno**, che scorre di ~0,5 mm. La manopola deve stare 1,5 mm
davanti al pannello e il grano deve mordere il perno, non il cannotto. La lente PETG passa la
luce del LED; l’anello TPU è la parte che si tocca.

## Modello parametrico

```bash
cd enclosure/vertical
python3 -m venv .venv
.venv/bin/pip install -r ../requirements-cad.txt
.venv/bin/python build_vertical.py     # STL + render
```

Dimensioni e passi sono in testa a [`vertical/build_vertical.py`](vertical/build_vertical.py):
`W, H, D`, `COL_X`, `ROW_Z`, `KNOB_D`, `SPLIT_Z`.

## Limiti noti

- Modello **non ancora stampato**: validare le tolleranze con `fit_test.stl`.
- Il pannello è diviso a metà altezza: il giunto resta visibile tra la 2ª e la 3ª fila.
- Il case da 110 mm serve anche per il Mega 2560; per l’ESP32 avanza spazio.
- STL in **coordinate di assieme**: in slicer ruotare i pezzi per appoggiare la faccia giusta.
