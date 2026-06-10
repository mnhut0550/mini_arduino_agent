"""
Mapping từ #include header → thư viện Arduino cần cài đặt.

Mỗi entry:
  name         - Tên thư viện trên Arduino Library Manager
  version      - Phiên bản cụ thể (None = latest)
  url          - Board Manager URL (chỉ dùng cho board packages)
  core_version - Phiên bản ESP32/ESP8266 core (None = latest)
"""

LIBRARY_MAP = {
    # ── WiFi / Network ──────────────────────────────────────────
    "WiFi.h": {
        "name": "WiFi",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json",
        "core_version": "2.0.14"
    },
    "ESP8266WiFi.h": {
        "name": "ESP8266WiFi",
        "url": "http://arduino.esp8266.com/stable/package_esp8266com_index.json",
        "core_version": None
    },

    # ── Bluetooth ────────────────────────────────────────────────
    "BluetoothSerial.h": {
        "name": "BluetoothSerial",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json",
        "core_version": "2.0.14"
    },
    "BLEDevice.h": {
        "name": "ESP32 BLE",
        "url": "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json",
        "core_version": "2.0.14"
    },

    # ── STM32 ───────────────────────────────────────────────────
    "STM32F1xx.h": {
        "name": "STM32",
        "url": "https://github.com/stm32duino/BoardManagerFiles/raw/main/package_stmicroelectronics_index.json",
        "core_version": None
    },

    # ── MQTT / JSON ──────────────────────────────────────────────
    "PubSubClient.h": {"name": "PubSubClient",       "version": None},
    "ArduinoJson.h":  {"name": "ArduinoJson",        "version": None},

    # ── Sensors ──────────────────────────────────────────────────
    "DHT.h":                 {"name": "DHT sensor library",        "version": None},
    "Adafruit_Sensor.h":     {"name": "Adafruit Unified Sensor",   "version": None},
    "OneWire.h":             {"name": "OneWire",                   "version": None},
    "DallasTemperature.h":   {"name": "DallasTemperature",         "version": None},
    "MPU6050.h":             {"name": "MPU6050",                   "version": None},
    "HX711.h":               {"name": "HX711",                     "version": None},
    "IRremote.h":            {"name": "IRremote",                  "version": None},

    # ── Display ──────────────────────────────────────────────────
    "LiquidCrystal_I2C.h":  {"name": "LiquidCrystal I2C",         "version": None},
    "Adafruit_NeoPixel.h":  {"name": "Adafruit NeoPixel",         "version": None},

    # ── Communication ────────────────────────────────────────────
    "Wire.h":           {"name": "Wire",           "version": None},
    "SPI.h":            {"name": "SPI",            "version": None},
    "SoftwareSerial.h": {"name": "SoftwareSerial", "version": None},

    # ── Misc ─────────────────────────────────────────────────────
    "Servo.h":  {"name": "Servo",  "version": None},
    "EEPROM.h": {"name": "EEPROM", "version": None},
}