# WeatherStation

Reads temperature and humidity from a DHT22 every 2 seconds and shows them on a 0.96" SSD1306 OLED and in the Serial Monitor (115200 baud).

## Board

ESP32 DevKit, classic ESP32-WROOM (FQBN `esp32:esp32:esp32`, Arduino IDE board **ESP32 Dev Module**)

## Parts

| Qty | Part | Notes |
|---|---|---|
| 1 | ESP32 DevKit (ESP32-WROOM) | 3.3 V logic |
| 1 | DHT22 / AM2302 | Bare 4-pin sensor or 3-pin module |
| 1 | 10 kΩ resistor, 1/4 W | DHT22 DATA pull-up. Not needed if your DHT22 is on a small PCB module (it already has one) |
| 1 | 0.96" SSD1306 OLED, 128x64, I2C (4-pin) | Address 0x3C on most modules |
| - | Breadboard and jumper wires | |

## Wiring

![Wiring diagram](wiring.svg)

| From (part, pin) | To (board pin) | Notes |
|---|---|---|
| DHT22 VCC (pin 1) | 3V3 | |
| DHT22 GND (pin 4) | GND | |
| DHT22 DATA (pin 2) | GPIO 4 | Pin 3 (NC) of the bare sensor stays unconnected |
| 10 kΩ resistor leg A | 3V3 | Pull-up |
| 10 kΩ resistor leg B | DHT22 DATA | Pull-up |
| OLED VCC | 3V3 | |
| OLED GND | GND | |
| OLED SDA | GPIO 21 | ESP32 default I2C SDA |
| OLED SCL | GPIO 22 | ESP32 default I2C SCL |

Power notes:

- Power both the DHT22 and the OLED from **3V3**, not 5V/VIN. The ESP32 pins are not 5 V tolerant, and powering the parts from 3V3 keeps their signal lines at 3.3 V. Total draw is a few mA plus ~20 mA for the OLED, well within what USB and the onboard regulator supply.
- GPIO 4, 21 and 22 are safe on the classic ESP32: not strapping pins, not input-only, not flash pins.
- OLED modules print their pins in different orders (GND-VCC-SCL-SDA vs VCC-GND-SCL-SDA). Wire by the labels, not by position; swapping VCC and GND can kill the module.
- The OLED breakout already has I2C pull-ups, so no extra resistors are needed on SDA/SCL.

## Libraries

Install from Library Manager (Sketch > Include Library > Manage Libraries):

- `DHT sensor library` by Adafruit (reads the DHT22)
- `Adafruit Unified Sensor` (dependency of the DHT library; the IDE usually offers to install it)
- `Adafruit SSD1306` (OLED driver)
- `Adafruit GFX Library` (drawing and text; dependency of SSD1306)

Board support: install **esp32 by Espressif Systems** in Boards Manager (add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` under File > Preferences > Additional boards manager URLs first). The sketch uses no core-version-specific APIs.

## Settings to change

| Constant | Default | What it does |
|---|---|---|
| `DHT_PIN` | `4` | GPIO wired to DHT22 DATA |
| `DHT_TYPE` | `DHT22` | Change to `DHT11` if you swap sensors |
| `I2C_SDA_PIN` / `I2C_SCL_PIN` | `21` / `22` | OLED I2C pins |
| `OLED_ADDRESS` | `0x3C` | Try `0x3D` if the screen stays dark |
| `SCREEN_HEIGHT` | `64` | Set to `32` for a 128x32 OLED |
| `READ_INTERVAL_MS` | `2000` | Time between readings (DHT22 minimum is 2000) |
| `USE_FAHRENHEIT` | `false` | `true` shows °F instead of °C |

## Compile and upload

Arduino IDE: open `WeatherStation/WeatherStation.ino`, select **Tools > Board > esp32 > ESP32 Dev Module** and the port, then Upload. If upload hangs at "Connecting....", hold the board's **BOOT** button until it starts writing.

arduino-cli (if you install it later):

```bash
arduino-cli compile --fqbn esp32:esp32:esp32 WeatherStation
arduino-cli upload -p <PORT> --fqbn esp32:esp32:esp32 WeatherStation
arduino-cli monitor -p <PORT> -c baudrate=115200
```

## What you should see

Serial Monitor at 115200:

```
WeatherStation starting (ESP32 + DHT22 + SSD1306)
Temp: 22.4 C  Humidity: 48.1 %
Temp: 22.4 C  Humidity: 48.0 %
```

The OLED shows "Weather station" at the top and the temperature and humidity in large text, updated every 2 seconds.

If it doesn't work:

- `SSD1306 not found at 0x3C`: check SDA/SCL (not swapped), VCC/GND, then try `OLED_ADDRESS = 0x3D`.
- `DHT22 read failed`: check the DATA wire is on GPIO 4, the pull-up is in place (bare sensor), and the sensor gets 3V3. An occasional single failure is normal; the screen only shows "Sensor error" after 3 in a row.
- Garbage characters in the Serial Monitor: set the baud rate to 115200.
