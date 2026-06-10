"""
Static pre-compile checker cho Arduino/ESP32 code.
Phát hiện lỗi cơ bản trước khi gọi arduino-cli, tiết kiệm thời gian build.
"""
import re
from typing import List


#// Kiểm tra code cơ bản. Trả về danh sách lỗi tìm thấy.
#// Danh sách rỗng = code ổn (về mặt cú pháp cơ bản).
def check(code: str) -> List[str]:
    errors = []
    errors += _check_setup_loop(code)
    errors += _check_empty_functions(code)
    errors += _check_missing_includes(code)
    errors += _check_unmatched_braces(code)
    return errors


# ==========================
# Checks
# ==========================

#// void setup() và void loop() phải tồn tại.
def _check_setup_loop(code: str) -> List[str]:
    errors = []
    if not re.search(r'\bvoid\s+setup\s*\(\s*\)', code):
        errors.append("Missing void setup() — Arduino requires setup() function.")
    if not re.search(r'\bvoid\s+loop\s*\(\s*\)', code):
        errors.append("Missing void loop() — Arduino requires loop() function.")
    return errors


#// setup() hoặc loop() không được rỗng hoàn toàn.
def _check_empty_functions(code: str) -> List[str]:
    errors = []

    # Tìm body của setup() và loop()
    for fn in ("setup", "loop"):
        # Match: void setup() { ... }
        pattern = rf'void\s+{fn}\s*\(\s*\)\s*\{{([^{{}}]*)\}}'
        match = re.search(pattern, code, re.DOTALL)
        if match:
            body = match.group(1).strip()
            # Bỏ comments
            body_no_comments = re.sub(r'//[^\n]*', '', body)
            body_no_comments = re.sub(r'/\*.*?\*/', '', body_no_comments, flags=re.DOTALL)
            if not body_no_comments.strip():
                errors.append(f"void {fn}() is empty — add at least a comment or logic.")

    return errors


#// Kiểm tra các function/keyword thường cần #include nhưng không có.
#// Chỉ cảnh báo (warning), không phải hard error.
def _check_missing_includes(code: str) -> List[str]:
    warnings = []

    rules = [
        # (keyword_pattern, required_include, hint)
        (r'\bSerial\b',      r'#include\s*[<"]HardwareSerial\.h[">]|Arduino\.h',
         "Serial used but missing #include <Arduino.h>"),

        (r'\bWiFi\b',        r'#include\s*[<"]WiFi\.h[">]',
         "WiFi used but missing #include <WiFi.h>"),

        (r'\bMQTT|PubSubClient\b', r'#include\s*[<"]PubSubClient\.h[">]',
         "MQTT used but missing #include <PubSubClient.h>"),

        (r'\bWire\b',        r'#include\s*[<"]Wire\.h[">]',
         "Wire (I2C) used but missing #include <Wire.h>"),

        (r'\bSPI\b',         r'#include\s*[<"]SPI\.h[">]',
         "SPI used but missing #include <SPI.h>"),

        (r'\bEEPROM\b',      r'#include\s*[<"]EEPROM\.h[">]',
         "EEPROM used but missing #include <EEPROM.h>"),

        (r'\bArduinoJson\b|JsonDocument\b|StaticJsonDocument\b',
         r'#include\s*[<"]ArduinoJson\.h[">]',
         "ArduinoJson used but missing #include <ArduinoJson.h>"),

        (r'\bBluetooth|BluetoothSerial\b',
         r'#include\s*[<"]BluetoothSerial\.h[">]',
         "Bluetooth used but missing #include <BluetoothSerial.h>"),
    ]

    for keyword_pat, include_pat, hint in rules:
        if re.search(keyword_pat, code) and not re.search(include_pat, code):
            warnings.append(f"⚠️  {hint}")

    return warnings


#// Kiểm tra số lượng { } có khớp nhau không.
def _check_unmatched_braces(code: str) -> List[str]:
    # Bỏ string literals và comments trước khi đếm
    clean = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)        # strings
    clean = re.sub(r"'(?:[^'\\]|\\.)*'", "''", clean)        # char literals
    clean = re.sub(r'//[^\n]*', '', clean)                    # line comments
    clean = re.sub(r'/\*.*?\*/', '', clean, flags=re.DOTALL)  # block comments

    open_count = clean.count('{')
    close_count = clean.count('}')

    if open_count != close_count:
        diff = open_count - close_count
        if diff > 0:
            return [f"Unmatched braces: {diff} opening '{{' without closing '}}'."]
        else:
            return [f"Unmatched braces: {abs(diff)} closing '}}' without opening '{{'."]

    return []


# ==========================
# Result helper
# ==========================

#// Format Result
def format_result(errors: List[str]) -> str:
    return "\n".join(errors)