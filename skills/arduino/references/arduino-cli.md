# arduino-cli recipes

## Install (only after the user agrees)

| OS | Command |
|---|---|
| Windows | `winget install ArduinoSA.CLI` |
| macOS | `brew install arduino-cli` |
| Linux | `curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh \| sh` (installs to `./bin`; move it onto PATH) |

Then create a config once:

```bash
arduino-cli config init
arduino-cli core update-index
```

On Windows, a fresh winget install may not be on PATH in an already-open shell; open a new one or call it by full path.

## Board cores

AVR (Uno, Nano, Mega):

```bash
arduino-cli core install arduino:avr
```

Uno R4: `arduino-cli core install arduino:renesas_uno`

Third-party cores need their board-manager URL. Add it to the config once, then install:

```bash
arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32
```

The ESP32 core is a large download (several hundred MB); warn the user before installing it. URLs for other cores are in `boards.md`.

`arduino-cli core list` shows what's installed and which version (matters for API changes like ESP32 core 3.x).

## Libraries

```bash
arduino-cli lib search "ssd1306"          # find the exact name
arduino-cli lib install "Adafruit SSD1306" # installs dependencies too
arduino-cli lib list                       # what's installed
```

Use the exact Library Manager name, in quotes. Pin a version with `"Name@1.2.3"` when an API change matters.

## Compile

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all PlantWaterer
```

The argument is the sketch **folder**, whose name matches the `.ino`. Read the last lines:

```
Sketch uses 9876 bytes (30%) of program storage space. Maximum is 32256 bytes.
Global variables use 1534 bytes (74%) of dynamic memory, leaving 514 bytes for local variables.
```

On AVR, global variable usage above ~75% risks stack crashes; report it and reduce it.

"No such file or directory" on an `#include` means a missing library: find it with `lib search` and install it.

## Upload and monitor (only when the user asks and a board is connected)

```bash
arduino-cli board list                                   # find the port, e.g. COM3 or /dev/ttyUSB0
arduino-cli upload -p COM3 --fqbn arduino:avr:uno PlantWaterer
arduino-cli monitor -p COM3 -c baudrate=115200
```

`monitor` never exits on its own. Run it in the background or under a timeout and read its output; a stuck monitor also holds the port and blocks the next upload.

Upload troubleshooting:
- "not in sync" / "programmer is not responding" on a Nano: try `cpu=atmega328old`.
- Port busy: close the Serial Monitor or any other program using the port.
- ESP32 "Failed to connect… Wrong boot mode": hold BOOT while the upload starts, or add a 10 µF capacitor between EN and GND on boards with flaky auto-reset.
- No port appears: charge-only USB cable, or a missing CH340/CP210x driver.
