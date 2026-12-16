# <Project name>

<One or two sentences: what it does.>

## Board

<Board name> (FQBN `<fqbn>`)

## Parts

| Qty | Part | Notes |
|---|---|---|
| 1 | <board> | |
| 1 | <sensor/module> | <variant, voltage> |
| 1 | <resistor 10 kΩ> | <purpose> |

## Wiring

![Wiring diagram](wiring.svg)

| From (part, pin) | To (board pin) | Notes |
|---|---|---|
| <part> VCC | 3V3 | |
| <part> GND | GND | |
| <part> DATA | GPIO <n> | <pull-up, level shifter…> |

<Power notes: supply rating, shared ground, anything that must not be powered from the board.>

## Libraries

Install from Library Manager:

- `<Exact Library Name>` (<why>)

## Settings to change

| Constant | Default | What it does |
|---|---|---|
| `<NAME>` | `<value>` | <description> |

## Compile and upload

Arduino IDE: open `<Project>/<Project>.ino`, select **<board>** and the port, then Upload.

arduino-cli:

```bash
arduino-cli compile --fqbn <fqbn> <Project>
arduino-cli upload -p <PORT> --fqbn <fqbn> <Project>
arduino-cli monitor -p <PORT> -c baudrate=115200
```

## What you should see

<Expected Serial Monitor output / behaviour, and the first thing to check if it doesn't work.>
