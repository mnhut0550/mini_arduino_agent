"""
Board detection, core/library installation, and file helpers.
Wraps arduino-cli core/lib commands.
"""
import os
import re
import subprocess
from typing import Optional

from .library_map import LIBRARY_MAP


# ──────────────────────────────────────────────
# File / Folder helpers
# ──────────────────────────────────────────────

#// Tạo thư mục từ danh sách parts, trả về absolute path.
def create_folder(path_parts: list[str]) -> str:
    path = os.path.join(*path_parts)
    os.makedirs(path, exist_ok=True)
    return os.path.abspath(path)


#// Lưu code Arduino vào file .ino trong thư mục chỉ định.
def save_file(folder: str, code: str, filename: str = "latest.ino") -> str:
    filepath = os.path.join(folder, filename)
    os.makedirs(folder, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code.strip() + "\n")
    return filepath



#// Tìm file .ino chính trong thư mục project.
def find_ino_file(sketch_dir: str) -> str | None:
    for root, _, files in os.walk(sketch_dir):
        for file in files:
            if file.endswith(".ino"):
                return os.path.join(root, file)
    return None



# ──────────────────────────────────────────────
# Board & Library detection
# ──────────────────────────────────────────────

#// Phân tích code để xác định board + thư viện cần dùng.
def detect_board_and_libraries(code: str):
    board = None
    libs = {}
    urls = set()
    core_version = None

    includes = re.findall(r'#include\s+<(.+?)>', code)

    for inc in includes:
        entry = LIBRARY_MAP.get(inc)
        if entry:
            libs[entry["name"]] = entry.get("version")
            if "url" in entry:
                urls.add(entry["url"])
            if entry.get("core_version"):
                core_version = entry["core_version"]

        # Gán board theo header đặc trưng
        if inc == "WiFi.h":
            board = "esp32:esp32:esp32:PartitionScheme=default"
        elif inc == "ESP8266WiFi.h":
            board = "esp8266:esp8266:generic"
        elif inc == "STM32F1xx.h":
            board = "STMicroelectronics:stm32:GenF1"
        elif inc.startswith("avr/") or inc in {"EEPROM.h", "Servo.h"}:
            board = "arduino:avr:uno"

    return board, libs, list(urls), core_version


#// Chuyển định danh ngắn gọn sang FQBN chuẩn Arduino CLI.
def normalize_board(board: Optional[str]) -> Optional[str]:
    if not board:
        return None
    b = board.strip().lower()
    if ":" in b:
        return b
    if b == "esp32":
        return "esp32:esp32:esp32:PartitionScheme=default"
    if b == "esp8266":
        return "esp8266:esp8266:generic"
    if b == "uno":
        return "arduino:avr:uno"
    return None


# ──────────────────────────────────────────────
# Environment setup (install core + libs)
# ──────────────────────────────────────────────

#// Xác định board và cài đặt core/thư viện cần thiết.
#// Trả về dict: {success, board, installed_cores, installed_libs, errors, logs}
def ensure_setup(sketch_dir: str, default_board: str = None) -> dict:
    result: dict = {
        "success": False,
        "board": None,
        "installed_cores": [],
        "installed_libs": [],
        "errors": [],
        "logs": [],
    }

    print("=" * 50)
    print("STARTING ENSURE_SETUP")
    print("=" * 50)

    try:
        ino_file = find_ino_file(sketch_dir)
        if not ino_file:
            result["errors"].append("Không tìm thấy file .ino trong sketch_dir")
            return result

        print(f"Found .ino file: {ino_file}")

        # Đọc toàn bộ code để detect board/libs (không giới hạn số dòng)
        code_snippets = []
        for filename in os.listdir(sketch_dir):
            if filename.endswith((".ino", ".h", ".cpp")):
                filepath = os.path.join(sketch_dir, filename)
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    code_snippets.append(f.read())

        all_code = "\n".join(code_snippets)
        board, libs, urls, core_version = detect_board_and_libraries(all_code)

        # Fallback về default_board nếu không detect được
        if not board:
            board = normalize_board(default_board or "esp32")
            print(f"Board not detected from code → fallback: {board}")
        else:
            print(f"Detected — Board: {board}, Libs: {list(libs)}, Core version: {core_version}")

        # board đã được set (từ detect hoặc fallback ở trên)
        result["board"] = board

        # Kiểm tra arduino-cli
        try:
            ver = subprocess.check_output(["arduino-cli", "version"], stderr=subprocess.STDOUT, text=True)
            print(f"Arduino CLI: {ver.strip()}")
        except Exception as e:
            result["errors"].append(f"Arduino CLI không khả dụng: {e}")
            return result

        # Thêm board manager URLs
        if urls:
            try:
                config_dump = subprocess.check_output(["arduino-cli", "config", "dump"], text=True)
                for url in urls:
                    if url not in config_dump:
                        proc = subprocess.run(
                            ["arduino-cli", "config", "add", "board_manager.additional_urls", url],
                            capture_output=True, text=True,
                        )
                        if proc.returncode != 0:
                            result["errors"].append(f"Lỗi thêm URL {url}: {proc.stderr}")
                        else:
                            result["logs"].append(f"Thêm URL {url}")
                subprocess.run(["arduino-cli", "core", "update-index"], capture_output=True)
            except Exception as e:
                result["errors"].append(f"Lỗi xử lý board manager URLs: {e}")

        # Cài core nếu chưa có
        core_id = ":".join(board.split(":")[:2])
        try:
            installed_cores = subprocess.check_output(["arduino-cli", "core", "list"], text=True)
            if core_id not in installed_cores:
                core_spec = f"{core_id}@{core_version}" if core_version else core_id
                proc = subprocess.run(
                    ["arduino-cli", "core", "install", core_spec],
                    capture_output=True, text=True,
                )
                if proc.returncode != 0:
                    result["errors"].append(f"Lỗi cài core {core_id}: {proc.stderr}")
                else:
                    result["logs"].append(f"Đã cài core {core_id}")
                    result["installed_cores"].append(core_id)
            else:
                result["logs"].append(f"Core {core_id} đã có sẵn")
                result["installed_cores"].append(core_id)
        except Exception as e:
            result["errors"].append(f"Lỗi kiểm tra/cài core: {e}")

        # Cài libraries nếu chưa có
        if libs:
            try:
                installed_libs = subprocess.check_output(["arduino-cli", "lib", "list"], text=True)
                for lib_name, lib_version in libs.items():
                    if lib_name.lower() not in installed_libs.lower():
                        lib_spec = f"{lib_name}@{lib_version}" if lib_version else lib_name
                        proc = subprocess.run(
                            ["arduino-cli", "lib", "install", lib_spec],
                            capture_output=True, text=True,
                        )
                        if proc.returncode != 0:
                            result["errors"].append(f"Lỗi cài lib {lib_name}: {proc.stderr}")
                        else:
                            result["logs"].append(f"Đã cài lib {lib_name}")
                            result["installed_libs"].append(lib_name)
                    else:
                        result["logs"].append(f"Lib {lib_name} đã có sẵn")
                        result["installed_libs"].append(lib_name)
            except Exception as e:
                result["errors"].append(f"Lỗi kiểm tra/cài libraries: {e}")

        result["success"] = len(result["errors"]) == 0

    except Exception as e:
        result["errors"].append(f"Lỗi không xác định trong ensure_setup: {e}")
        import traceback
        traceback.print_exc()

    print("=" * 50)
    print(f"ENSURE_SETUP {'OK' if result['success'] else 'FAILED'} — errors: {result['errors']}")
    print("=" * 50)

    return result