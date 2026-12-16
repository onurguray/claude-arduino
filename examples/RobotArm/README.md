# RobotArm

Three SG90 servos for a small robotic arm plus a 60-LED WS2812B strip for mood lighting, controlled by an Arduino Nano. This folder covers wiring, power and parts only; the sketch comes later.

## Board

Arduino Nano, ATmega328P (FQBN `arduino:avr:nano`, or `arduino:avr:nano:cpu=atmega328old` for most clones)

## Can it all run from the Nano's 5V pin over USB?

**No.** Power budget:

| Load | Typical | Worst case |
|---|---|---|
| 3x SG90 | ~100-250 mA each while moving | ~650-750 mA each at stall/startup, ~2.2 A total |
| 60x WS2812B | ~1 mA each when off, a few hundred mA for dim colours | ~60 mA each at full white = 3.6 A |
| Nano | ~30 mA | ~50 mA |
| **Total** | | **~5.8 A** |

USB gives 500 mA (the Nano's polyfuse trips around there), and the trace to the 5V pin is not meant for amps. Even one servo starting up can brown out the Nano and reset it. The Nano's own regulator (Vin) is worse: a small linear regulator good for a few hundred mA at most.

So: **separate 5 V supply for the servos and strip, Nano on USB for logic, all grounds tied together.**

## Parts

| Qty | Part | Notes |
|---|---|---|
| 1 | Arduino Nano (ATmega328P) | Clone with CH340 is fine |
| 3 | SG90 micro servo | 4.8-6 V |
| 1 | WS2812B strip, 60 LEDs (1 m at 60/m) | 5 V version |
| 1 | 5 V regulated power supply, **6 A minimum, 8 A recommended** (e.g. 5 V 8 A / 40 W brick or Mean Well LRS-50-5 / LRS-35-5 class) | Margin over the ~5.8 A worst case. A 5 V 4 A supply is OK only if you cap LED brightness in code (see below). |
| 1 | DC barrel jack to screw terminal adapter (female, 5.5 x 2.1 mm) | To get the supply onto wires |
| 1 | 1000 µF, 10 V (or higher) electrolytic capacitor | Across strip 5V/GND at the strip input. Absorbs the inrush when the strip powers up. |
| 1 | 470-1000 µF, 10 V (or higher) electrolytic capacitor | Across the servo power rail. Smooths servo current spikes. |
| 1 | 330 Ω resistor (300-500 Ω) | In series with strip data line, near the strip |
| 1 | Inline blade fuse holder + 7.5 A fuse (optional, recommended) | Protects wiring if something shorts |
| - | 18 AWG (or thicker) wire | Supply to strip and servo rail (amps flow here) |
| - | 22-24 AWG hookup / Dupont wire | Signal lines and the Nano ground link |
| 1 | Breadboard is NOT recommended for the power rail | Breadboard contacts are rated ~1 A; use a screw-terminal block, Wago connectors or a soldered perfboard rail for the 5 V/GND distribution |
| 1 | Screw terminal block or Wago 221 connectors | Power distribution |
| 1 | Servo extension leads / 3-pin header strip (optional) | Makes the servo rail neat on perfboard |
| 1 | PCA9685 16-channel servo driver board (optional) | Only if servo jitter bothers you, see "Gotchas" |

## Wiring

![Wiring diagram](wiring.svg)

| From (part, pin) | To | Notes |
|---|---|---|
| 5 V supply +5V | Fuse A | 18 AWG |
| Fuse B | Strip 5V | 18 AWG, at the DIN end of the strip |
| 5 V supply GND | Strip GND | 18 AWG |
| 1000 µF cap + | Strip 5V | At the strip input; mind polarity (stripe = minus) |
| 1000 µF cap - | Strip GND | |
| Fuse B | Servo 1 V+ (red) | Servo power rail |
| Fuse B | Servo 2 V+ (red) | Servo power rail |
| Fuse B | Servo 3 V+ (red) | Servo power rail |
| 5 V supply GND | Servo 1 GND (brown) | |
| 5 V supply GND | Servo 2 GND (brown) | |
| 5 V supply GND | Servo 3 GND (brown) | |
| 470-1000 µF cap + | Servo rail +5V | Across the servo rail |
| 470-1000 µF cap - | Servo rail GND | |
| 5 V supply GND | Nano GND | **Common ground. Without it the data/signal lines have no reference and nothing works.** |
| Nano D6 | 330 Ω resistor | |
| 330 Ω resistor | Strip DIN | Put the resistor close to the strip |
| Nano D9 | Servo 1 SIG (orange) | |
| Nano D10 | Servo 2 SIG (orange) | |
| Nano D11 | Servo 3 SIG (orange) | |

Nano is powered by its USB cable. **Do not connect the supply's +5V to the Nano's 5V pin while USB is plugged in** (two supplies fighting; on many clones there's no protection). If you later want it standalone without USB, connect supply +5V to the Nano's 5V pin (not Vin; Vin needs ~7 V+).

### Power notes

- **Star the power from the supply:** run the strip's power wires and the servo rail's power wires each directly from the supply terminals, rather than daisy-chaining servo current through the strip (or through the Nano).
- **Ground is shared everywhere:** supply GND, strip GND, servo GNDs, Nano GND.
- For 60 LEDs, feeding power at the input end is usually enough. If the far end looks yellowish/dim at full white, also connect 5V/GND at the far end of the strip to the same supply.
- **Power-up order:** ideally power the strip before (or together with) the Nano. A WS2812B whose data pin is driven while its 5V is off gets back-powered through the data line; the 330 Ω resistor limits that current.
- Logic level is fine: the Nano outputs 5 V, which WS2812B needs (it wants ≥ 0.7 x VDD = 3.5 V). No level shifter required.

## Pin choices

- **D6 → strip data.** Any digital pin works; D6 is the common default in examples.
- **D9, D10, D11 → servos.** The Servo library works on any pin, but it takes over Timer1, which disables `analogWrite()` on D9/D10. Using those pins for servos means no PWM pins are lost for anything else.
- Avoid D0/D1 (USB serial) and A6/A7 (analog-input only on the Nano).
- Free for later: D2/D3 (interrupt-capable, good for buttons), A0-A3 (potentiometers to control the arm), A4/A5 (I2C, for a PCA9685 if you go that way).

## Gotchas to know before you write the code

- **Servo jitter while the strip updates.** On AVR, WS2812B libraries (Adafruit NeoPixel, FastLED) turn interrupts off for ~1.8 ms per `show()` on 60 LEDs, which upsets the Servo library's timing and makes servos twitch. Mitigations: only call `show()` when the colours actually change (not every loop), keep animations slow, or move the servos to a PCA9685 I2C servo driver (pins: VCC to Nano 5V, GND, SDA→A4, SCL→A5, V+ to the 5 V supply), which generates servo pulses in hardware and removes the problem.
- **Brightness cap.** If you use a smaller supply, limit the strip in code (FastLED `FastLED.setMaxPowerInVoltsAndMilliamps(5, 2500)` or NeoPixel `setBrightness()`), so 60 LEDs can't pull 3.6 A. Mood lighting rarely needs full white anyway.
- **RAM:** 60 LEDs use 180 bytes of the Nano's 2 KB SRAM. Fine, just don't go wild with `String`.
- **SG90 at power-up** jumps to wherever its first pulse says. Set servo start positions before `attach()` (`servo.write(90); servo.attach(pin);`) to avoid a violent snap on boot.

## Libraries (for later)

- `Servo` (built in)
- `Adafruit NeoPixel` or `FastLED` (Library Manager)
- `Adafruit PWM Servo Driver Library` (only if you add a PCA9685)
