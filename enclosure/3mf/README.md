# Sorgente 3MF

`SGI-DialBox-10mm-aperture-laterali.3mf` è il modello del guscio fornito dall'autore del
progetto. Contiene tre oggetti:

| Oggetto | Bounding box locale | Note |
|---|---|---|
| `Guscio superiore` | 108 × 180 × 33 mm | pozzetto manopole, 8 tubi encoder, aperture laterali |
| `Tappo inferiore` | 108 × 180 × 4,8 mm | piastra 2,4 mm + bordo 2,4 mm |
| `Manopola 0…7` | Ø40 × 17 mm | 8 copie identiche |

Nessun materiale è assegnato nel 3MF: la scelta PETG/TPU è documentata in
[`../README.md`](../README.md).

## Da 3MF a STL

Gli STL in [`../stl/`](../stl/) sono ricavati da questi oggetti e portati in coordinate di
assieme:

- **guscio**: 180° attorno a Y, poi z → 33 − z; il bordo superiore finisce a z = 33;
- **coperchio**: traslato di −2,4 mm; la piastra sta da −2,4 a 0, il bordo entra nel guscio;
- **manopola**: tagliata a z = 10 mm; il mozzo (10…17) diventa 0…7, l'anello (0…10) diventa
  7…17. Il taglio è un piano orizzontale sullo spigolo già presente nel modello.

I tre oggetti del 3MF sono watertight; anche i due pezzi della manopola lo sono dopo il taglio
(volume 1.995 mm³ + 12.160 mm³ = 14.155 mm³, pari all'originale).

## Riprodurre gli STL

Il 3MF è la sorgente; se serve rigenerare gli STL, usare `trimesh`:

```python
import trimesh
scene = trimesh.load("SGI-DialBox-10mm-aperture-laterali.3mf")
# scene.geometry: Guscio superiore, Tappo inferiore, Manopola 0…7
```

Le trasformazioni di cui sopra sono le uniche necessarie. Non usare i transform del `<build>`
del 3MF: sono la distinta di stampa (guscio a 55/91, coperchio a 167/91, manopole in griglia),
non la posizione di assieme.
