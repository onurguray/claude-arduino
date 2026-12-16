# Board reference

Facts that wiring and code must respect, per board family. Clone boards and variants (ESP32-S3, ESP32-C3, Wemos, etc.) can differ: when the user has a specific variant, say which assumptions might not hold and suggest checking that board's pinout diagram.

## Contents
- Arduino Uno R3 / Nano (ATmega328P)
- Arduino Mega 2560
- Arduino Uno R4 Minima / WiFi (Renesas RA4M1)
- ESP32 (classic ESP32-WROOM / DevKit)
- ESP32-S3 / ESP32-C3
- ESP8266 (NodeMCU, Wemos D1 mini)
- Raspberry Pi Pico / RP2040
- FQBN cheat sheet

---

## Arduino Uno R3 / Nano (ATmega328P)

- **Logic:** 5 V. 3.3 V-only parts (many sensors, SD cards, nRF24 data lines) need level shifting on lines from the Uno to the part.
- **Memory:** 32 KB flash, **2 KB SRAM**, 1 KB EEPROM. RAM is the usual limit: wrap constant strings in `F()`, avoid `String`, keep buffers small.
- **Current:** about 20 mA per pin recommended (40 mA absolute max), about 200 mA total for the chip. Drive LEDs with a resistor; anything bigger through a transistor.
- **Pins:**
  - D0/D1 are USB serial: using them breaks upload and Serial Monitor.
  - External interrupts: D2, D3 only (`attachInterrupt(digitalPinToInterrupt(2), ...)`).
  - PWM: D3, D5, D6, D9, D10, D11.
  - I2C: A4 (SDA), A5 (SCL). SPI: D10 (SS), D11 (MOSI), D12 (MISO), D13 (SCK).
  - Nano only: A6 and A7 are analog-input only (no digital I/O, no pull-ups).
  - D13 has the onboard LED, which can interfere with it as an input.
- **Timer conflicts:** the Servo library uses Timer1, disabling PWM on D9/D10. `tone()` uses Timer2, affecting PWM on D3/D11.
- **Power:** the 5V pin on USB is limited by the USB port and the polyfuse (~500 mA). From Vin/barrel jack the linear regulator overheats with large loads, especially at 12 V in. Servos and motors need their own supply.
- **Nano clones:** many use the CH340 USB chip (driver may be needed) and the old bootloader (FQBN option `cpu=atmega328old`) — if upload fails with "not in sync", try that.

## Arduino Mega 2560

- 5 V logic, 256 KB flash, **8 KB SRAM**, 4 KB EEPROM.
- Hardware serial: Serial (0/1, USB), Serial1 (19 RX/18 TX), Serial2 (17/16), Serial3 (15/14). Prefer these over SoftwareSerial.
- External interrupts: 2, 3, 18, 19, 20, 21.
- I2C: 20 (SDA), 21 (SCL) — not A4/A5 as on the Uno. SPI: 50 (MISO), 51 (MOSI), 52 (SCK), 53 (SS).
- Same per-pin current limits as the Uno.

## Arduino Uno R4 Minima / WiFi (Renesas RA4M1)

- 5 V logic, 256 KB flash, 32 KB SRAM. Far more RAM than the R3.
- **Per-pin current is much lower than the R3: about 8 mA.** Don't drive LEDs at 20 mA straight from pins; use a bigger resistor (≥ 330 Ω–1 kΩ) or a transistor.
- Same header layout as the Uno R3 (I2C on A4/A5), but timers and low-level register code from AVR **do not** carry over. Libraries that touch AVR registers directly (some IR, Servo forks, FastLED versions) may not compile.
- The WiFi model has a 12×8 LED matrix (`Arduino_LED_Matrix`) and an ESP32-S3 module for Wi-Fi (`WiFiS3` library).
- Core: `arduino:renesas_uno`.

## ESP32 (classic ESP32-WROOM / DevKit)

- **Logic: 3.3 V, not 5 V tolerant.** 5 V signals into a GPIO need a divider or level shifter.
- Plenty of RAM (~320 KB usable) and flash (usually 4 MB). Dual core, FreeRTOS underneath.
- **Pins to avoid or handle with care:**
  - GPIO 6–11: connected to the internal flash. Never use.
  - GPIO 34, 35, 36 (VP), 39 (VN): **input only**, no internal pull-up/pull-down.
  - Strapping pins, sampled at boot: **GPIO 0, 2, 5, 12, 15**. External circuits that pull them the wrong way stop the board from booting or uploading. GPIO 12 is the worst offender: pulled high at boot it selects 1.8 V flash and the board won't boot.
  - GPIO 1/3: USB serial (TX0/RX0).
- **ADC:** ADC1 (GPIO 32–39) works anytime. **ADC2 (GPIO 0, 2, 4, 12–15, 25–27) does not work while Wi-Fi is on.** For analog sensors in Wi-Fi projects, use GPIO 32–39. Readings are non-linear near 0 V and 3.3 V; default attenuation reads up to roughly 3.1 V.
- Default I2C: GPIO 21 (SDA), 22 (SCL). Default SPI (VSPI): 18 (SCK), 19 (MISO), 23 (MOSI), 5 (SS).
- Safe general-purpose outputs: 4, 13, 14, 16–19, 21–23, 25–27, 32, 33 (25/26 are also the DAC).
- **PWM API changed in core 3.x:** use `ledcAttach(pin, freq, resolutionBits)` and `ledcWrite(pin, duty)`. The 2.x `ledcSetup(channel, ...)`/`ledcAttachPin(pin, channel)` calls no longer compile. `analogWrite()` also works on 3.x.
- Wi-Fi draws current spikes of several hundred mA; a weak USB cable or supply causes brownout resets ("Brownout detector was triggered").
- Core: `esp32:esp32`, needs the board manager URL (see arduino-cli reference).

## ESP32-S3 / ESP32-C3

Pin maps differ from the classic ESP32; don't reuse classic ESP32 pin advice.

- **ESP32-S3:** native USB (enable "USB CDC On Boot" for `Serial` over USB on many boards). Strapping pins 0, 3, 45, 46. Boards with octal PSRAM use GPIO 35–37 internally. ADC2 also conflicts with Wi-Fi.
- **ESP32-C3:** single RISC-V core, fewer pins. Strapping pins 2, 8, 9. GPIO 18/19 are native USB.
- Always check the specific dev board's pinout: onboard LEDs and RGB LEDs sit on different pins between boards.

## ESP8266 (NodeMCU, Wemos D1 mini)

- **Logic: 3.3 V**, not reliably 5 V tolerant — treat it as not tolerant.
- Board silkscreen labels (D1, D2…) differ from GPIO numbers. In code, `D1` etc. work when the matching board is selected; otherwise use GPIO numbers. D1 = GPIO5, D2 = GPIO4 (default I2C SCL/SDA).
- **Boot-sensitive pins:** GPIO0 (D3) and GPIO2 (D4) must be high at boot; GPIO15 (D8) must be low. Don't hang buttons or relays there that change those levels at power-up.
- GPIO 6–11: flash, don't use. GPIO16 (D0): no interrupts or PWM; used for deep-sleep wake (wire to RST).
- **One ADC (A0).** On NodeMCU and D1 mini it reads 0–3.3 V through an onboard divider; the bare chip only reads 0–1 V.
- Long blocking code starves Wi-Fi and triggers the watchdog: call `yield()` or `delay(0)` in long loops.
- Core: `esp8266:esp8266`, needs the board manager URL.

## Raspberry Pi Pico / RP2040

- **Logic: 3.3 V, not 5 V tolerant.** 264 KB RAM, 2 MB flash.
- Two cores: the Arduino-Pico core supports `setup1()`/`loop1()` for the second core.
- ADC: GPIO 26, 27, 28 (ADC0–2), 12-bit hardware but `analogRead` defaults to 10-bit (`analogReadResolution(12)`).
- Most GPIO can do PWM, I2C, SPI and UART via pin muxing; the core's defaults are I2C0 on GPIO 4/5 and SPI0 on 16–19.
- Recommended core: Earle Philhower's `rp2040:rp2040` (more complete than the official `arduino:mbed_rp2040`).

---

## FQBN cheat sheet

| Board | FQBN | Extra board-manager URL |
|---|---|---|
| Uno R3 | `arduino:avr:uno` | — |
| Nano (new bootloader) | `arduino:avr:nano` | — |
| Nano (old bootloader, most clones) | `arduino:avr:nano:cpu=atmega328old` | — |
| Mega 2560 | `arduino:avr:mega` | — |
| Uno R4 Minima | `arduino:renesas_uno:minima` | — |
| Uno R4 WiFi | `arduino:renesas_uno:unor4wifi` | — |
| ESP32 DevKit | `esp32:esp32:esp32` | `https://espressif.github.io/arduino-esp32/package_esp32_index.json` |
| ESP32-S3 DevKit | `esp32:esp32:esp32s3` | same as ESP32 |
| ESP32-C3 DevKit | `esp32:esp32:esp32c3` | same as ESP32 |
| NodeMCU (ESP8266) | `esp8266:esp8266:nodemcuv2` | `https://arduino.esp8266.com/stable/package_esp8266com_index.json` |
| Wemos D1 mini | `esp8266:esp8266:d1_mini` | same as ESP8266 |
| Raspberry Pi Pico | `rp2040:rp2040:rpipico` | `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json` |

If unsure of an FQBN, `arduino-cli board listall <keyword>` lists the installed ones.
