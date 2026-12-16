---
name: arduino
description: Builds, wires, debugs, compiles and uploads Arduino projects on any board (Uno, Nano, Mega, Uno R4, ESP32, ESP8266, RP2040 and more). Use it whenever the user wants a new sketch or .ino file, asks how to wire a sensor, motor, display, relay or LED strip, needs a pin plan, parts list or power budget, has a sketch that won't compile, misbehaves, resets or runs out of memory, or wants to compile, upload or read the serial monitor with arduino-cli. Also use it for microcontroller hobby projects that don't say "Arduino" outright, like "make my ESP32 read a DHT22 and show it on an OLED".
license: MIT
---

# Arduino

Help an intermediate maker get a working Arduino project: code that compiles, wiring that won't damage parts, and a clear path to upload it. Keep explanations short and practical. The user knows what a pin and a library are; they want working results and the gotchas that would otherwise cost them an evening.

## 1. Pin down the board first

Pins, voltage, RAM and even library APIs differ between boards, so almost every answer depends on the board. Before writing code or a wiring plan:

- If the user named the board, use it.
- If `arduino-cli` is available and a board is plugged in, `arduino-cli board list` can identify it.
- Otherwise ask. If they want you to just get on with it, pick the most likely board from context, say which one you assumed, and keep board-specific choices easy to change (pin constants at the top).

Then read the board's section in `references/boards.md`. It lists the logic voltage, memory, unsafe pins and per-pin current that wiring and code must respect. Don't rely on memory for pin facts: a wrong pin on a strapping or input-only pin is the classic way an otherwise fine project fails to boot.

## 2. Pick the task

The request usually falls into one or more of these. Mixed requests are common ("build X and tell me how to wire it"); do each part.

### New sketch / project

Deliver a sketch folder the Arduino IDE can open. The folder name must match the `.ino` name or the IDE refuses to open it:

```
PlantWaterer/
├── PlantWaterer.ino
├── README.md
├── wiring.json
└── wiring.svg
```

Use `assets/project-README-template.md` for the README: what it does, board, parts list, wiring diagram, wiring table, libraries (exact Library Manager names), settings to change, and how to compile and upload. Generate the wiring diagram as described under "Wiring and parts" below.

Code guidelines, each because it prevents a common failure:

- **Pins and settings as named constants at the top** (`const uint8_t RELAY_PIN = 7;`), so the user can rewire without hunting through code.
- **Non-blocking `loop()` with `millis()`** when the sketch does more than one thing (reads a sensor *and* watches a button, serves Wi-Fi *and* blinks). `delay()` is fine only for trivial single-task sketches; elsewhere it makes buttons feel dead and Wi-Fi drop.
- **No `String` concatenation in `loop()` on AVR boards** (2 KB RAM): it fragments the heap and causes random resets after hours. Use `char` buffers, `snprintf` and `F("...")` for constant strings. On ESP32 it's tolerable but still avoid it in hot paths.
- **Debounce buttons**, and use `INPUT_PULLUP` with the button to GND unless there's a reason not to.
- **Serial output at 115200** with a short startup line, so the user can see the sketch is alive.
- **Check sensor reads for failure** (`isnan()` for DHT, `begin()` return values for I2C devices) and print a useful message instead of silently showing garbage.
- **Use well-known libraries from Library Manager** (Adafruit, SparkFun, the board vendor's own). Name the exact library and note any dependency (e.g. Adafruit SSD1306 needs Adafruit GFX).
- Comment the *why* and the hardware assumptions, not every line.

### Wiring and parts

Give a wiring table, one row per connection:

| From (part, pin) | To (board pin) | Notes |
|---|---|---|
| DHT22 DATA | GPIO 4 | 10 kΩ pull-up to 3V3 |

Then check and call out, briefly:

- **Logic levels:** 5 V parts on a 3.3 V board (ESP32, ESP8266, RP2040) need a level shifter or divider on lines going *into* the board.
- **Current:** GPIO pins drive LEDs and logic, not motors, relay coils, solenoids or long LED strips. Those need a transistor/MOSFET or a driver module, a flyback diode on inductive loads, and their own supply.
- **Power budget:** add up the load. Servos, motors, LED strips (~60 mA per WS2812 at full white) and Wi-Fi bursts often exceed what USB or the onboard regulator can supply. Recommend a separate supply sized with margin, and **connect all grounds together**.
- **Pull-ups** for I2C (most breakout boards have them) and buttons.
- **Pins to avoid** on this board, from `references/boards.md`.

Add a parts list with values (resistor ohms, capacitor µF and voltage, MOSFET part number like IRLZ44N for logic-level switching).

**Wiring diagram.** A picture is much easier to check against the parts on the desk than a table. Write the same connections as the table into `wiring.json` and render it with the bundled script:

```bash
python3 <skill-dir>/scripts/wiring_diagram.py <Project>/wiring.json -o <Project>/wiring.svg
```

`<skill-dir>` is this skill's base directory, the folder that contains this SKILL.md. Use `python` instead of `python3` if that's what the machine has (usual on Windows).

The JSON format is in `references/wiring-diagram.md`. Generating the picture from the same data as the table means the two can't disagree; never hand-draw the SVG. Embed it in the README with `![Wiring](wiring.svg)`. The SVG opens in any browser and can be printed to PDF from there. Do this for new projects and for wiring questions alike; for a wiring-only question with no project folder, write the files to a folder named after the project. Skip it only for a trivial one- or two-wire answer, or if Python isn't available (then say so).

### Debugging existing code

Read the whole sketch before changing anything. Common culprits, roughly in order of how often they bite:

1. Board/pin mismatch (wrong pin numbering, strapping or input-only pin, ADC2 with Wi-Fi on ESP32).
2. Blocking code (`delay()`, `while` waits, `pulseIn` without timeout) starving other tasks or the Wi-Fi stack/watchdog.
3. RAM exhaustion on AVR: `String` churn, large arrays, string literals not wrapped in `F()`. The compile output's "Global variables use X bytes" helps; above ~75% on AVR expect trouble.
4. Power: brownout resets when a motor, servo or Wi-Fi starts.
5. Missing debounce, floating inputs (no pull-up/down).
6. `volatile` missing on variables shared with an ISR; doing Serial or `delay()` inside an ISR.
7. Library API changes between versions (e.g. ESP32 core 3.x replaced `ledcSetup`/`ledcAttachPin` with `ledcAttach`).

Explain the cause in a sentence or two, then fix it. Write the corrected sketch back to the file (or a fixed copy if the user wants to keep the original), and list what changed and why. Fix what's broken and anything that will clearly break next; don't rewrite working code to taste.

See `references/debugging.md` for symptom → cause tables and serial-output tricks.

### Compile and upload

Use `arduino-cli`; recipes are in `references/arduino-cli.md`.

- Check whether it's installed (`arduino-cli version`).
- **If it's missing, ask the user before installing it**: installing software and board cores is their call, and some prefer the Arduino IDE. If they decline, hand over the code with IDE steps instead.
- If it's available, **compile every sketch you write or change before handing it over**, and fix errors and warnings that matter. Report the flash and RAM usage lines from the output.
- Upload only when the user asks and a board is connected. `arduino-cli monitor` runs until stopped, so run it in the background or with a timeout, and read what it printed.

If you couldn't compile, say so plainly ("not compiled: arduino-cli isn't installed"), so the user knows the code is unverified.

## 3. Hand-over

End with a short summary: what you made or changed, where the files are, anything you assumed (board, pins, library), and the one or two things the user must do or check on the hardware (e.g. "set the soil sensor threshold after reading dry and wet values in the Serial Monitor").
