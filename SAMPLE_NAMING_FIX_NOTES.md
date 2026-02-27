# Sample Naming Fix - Dokumentation

## Problem

Die Sample-Namen werden im Grid nicht korrekt angezeigt. Das visuelle Grid zeigt:
- Position 1 links oben, Position 2 rechts oben (nebeneinander)
- Aber es sollte sein: Position 1 links oben, Position 2 links darunter (untereinander)

## Gewuenschtes Layout

```
Chip 208646160007:

       COLUMN 01         COLUMN 02
ROW 01: LV8001076713    NG3F4M9935M1
ROW 02: LV8001128201    XH1M1Z5091B0_147
ROW 03: LV8001127664    LV8001078459
...
ROW 12: LV7007351560    NG3N4B2425X3

Positionen:
- Position 1-12: COLUMN 01 (R01C01 bis R12C01)
- Position 13-24: COLUMN 02 (R01C02 bis R12C02)
```

## Aktuelles Problem im Code

1. **CSS Grid** (`chip-sample-grid`): Hat `grid-template-columns: repeat(2, 1fr)`
   - Fuellt zeilenweise (row-first)
   - Element 1 → (0,0), Element 2 → (0,1), Element 3 → (1,0)...

2. **JavaScript Iteration**: `for (let pos = 1; pos <= 24; pos++)`
   - pos 1 → col=1, row=1 → R01C01
   - pos 2 → col=1, row=2 → R02C01
   - ...aber wird im Grid nebeneinander dargestellt!

## Loesung

### Option 1: CSS Grid Flow aendern (EMPFOHLEN)

```css
.chip-sample-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    grid-template-rows: repeat(12, 1fr);
    grid-auto-flow: column;  /* NEU: Fuellt spaltenweise */
    gap: 2px;
    margin-top: 10px;
}
```

Mit `grid-auto-flow: column`:
- Element 1 → (0,0) - Zeile 0, Spalte 0
- Element 2 → (1,0) - Zeile 1, Spalte 0
- ...
- Element 12 → (11,0) - Zeile 11, Spalte 0
- Element 13 → (0,1) - Zeile 0, Spalte 1
- ...

Das entspricht genau dem gewuenschten Layout!

### Option 2: JavaScript Iteration aendern

Statt `pos = 1 to 24`, iteriere ueber Spalten und dann Zeilen:

```javascript
for (let col = 1; col <= 2; col++) {
    for (let row = 1; row <= 12; row++) {
        const pos = (col - 1) * 12 + row;  // 1-24
        // ...rest of code
    }
}
```

## Implementierung (wenn User bereit ist)

In `webapp_working.py`, Zeile ~684-688:

```python
# ALT:
.chip-sample-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 2px;
    margin-top: 10px;
}

# NEU:
.chip-sample-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    grid-template-rows: repeat(12, 1fr);
    grid-auto-flow: column;
    gap: 2px;
    margin-top: 10px;
}
```

## Excel-Mapping Bestaetigung

Das Excel-Array wird korrekt gelesen:
- `samples[0]` = LV8001076713 (Position 1, R01C01)
- `samples[1]` = LV8001128201 (Position 2, R02C01)
- ...
- `samples[11]` = LV7007351560 (Position 12, R12C01)
- `samples[12]` = NG3F4M9935M1 (Position 13, R01C02)
- ...
- `samples[23]` = NG3N4B2425X3 (Position 24, R12C02)

Die JavaScript-Logik fuer `linearPos` ist korrekt - nur das CSS Grid-Flow muss geaendert werden.
