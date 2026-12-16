# Wiring diagram (wiring.json → wiring.svg)

`scripts/wiring_diagram.py` draws a wiring diagram from a small JSON file. It uses only the Python standard library.

```bash
python3 <skill-dir>/scripts/wiring_diagram.py PlantWaterer/wiring.json -o PlantWaterer/wiring.svg
```

`<skill-dir>` is the folder holding the skill's SKILL.md; use `python` instead of `python3` where that's the command (usual on Windows). It exits with an error message (status 1) on unknown part ids or malformed connections; fix the JSON and rerun.

The board is drawn on the left with only the pins that are used. Every other part (sensors, modules, resistors, transistors, power supplies) is stacked on the right. Each connection gets its own colour-coded line and a number that matches the legend underneath, which also prints each connection's note.

## Format

```json
{
  "title": "Plant Waterer",
  "board": {"name": "Arduino Uno", "pins": ["5V", "GND", "A0", "D7"]},
  "parts": [
    {"id": "soil", "name": "Capacitive soil sensor v1.2", "pins": ["VCC", "GND", "AOUT"]},
    {"id": "relay", "name": "1-channel relay module (5 V)", "pins": ["VCC", "GND", "IN"]},
    {"id": "psu", "name": "12 V 1 A supply", "pins": ["+12V", "GND"], "note": "Powers the pump only"},
    {"id": "pump", "name": "12 V pump", "pins": ["+", "-"]}
  ],
  "connections": [
    {"from": "soil.VCC", "to": "board.5V"},
    {"from": "soil.GND", "to": "board.GND"},
    {"from": "soil.AOUT", "to": "board.A0"},
    {"from": "relay.VCC", "to": "board.5V"},
    {"from": "relay.GND", "to": "board.GND"},
    {"from": "relay.IN", "to": "board.D7"},
    {"from": "psu.+12V", "to": "relay.COM", "type": "power", "note": "through relay contacts"},
    {"from": "relay.NO", "to": "pump.+", "type": "power"},
    {"from": "pump.-", "to": "psu.GND", "type": "ground"}
  ],
  "notes": ["Never power the pump from the Uno's 5V pin."]
}
```

- **Endpoints** are `"partId.PIN"`; the board's id is always `board`. Pin names must match the board's silkscreen or the code's pin names (`GPIO4`, `D7`, `A0`), so the user can find them.
- **`pins`** sets the drawing order. Pins used in connections but not listed are added automatically, in order of use; listed board pins that aren't used are left out of the drawing.
- **`type`** (optional): `power`, `ground` or `signal`. It is guessed from pin names (GND → ground; VCC, 5V, 3V3, VIN, +… → power; everything else signal), so set it when a name doesn't say, like relay contacts or the leg of a pull-up resistor tied to 3V3.
- **`note`** on a connection: resistor values, "level shifter", "common ground". Shows in the legend.
- **`note`** on a part and top-level **`notes`**: shown under the legend.
- **`color`** (optional, any SVG colour) overrides the automatic colour.

## Tips

- Draw a resistor, capacitor or transistor as its own part with pins `A`/`B` (or `G`/`D`/`S`, `B`/`C`/`E`) so its position in the circuit is explicit. A pull-up is two connections: one leg to 3V3/5V, the other to the signal pin.
- Put every connection from the README's wiring table in the JSON and nothing extra, so the picture and the table match exactly.
- After generating, open the SVG (or read it) to confirm it was written. In the README, embed it with `![Wiring](wiring.svg)`.
