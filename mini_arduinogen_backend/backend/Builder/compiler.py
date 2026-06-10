"""
Compile pipeline: save code → compile via arduino-cli → collect artifacts → save logs.
"""
import os
import subprocess
from typing import Optional

from .path_helpers import ARTIFACT_EXTS, build_log_path, errors_log_path, revision_dir
from .board_setup import create_folder, ensure_setup
from .schemas import ArtifactInfo


# ──────────────────────────────────────────────
# Source helpers
# ──────────────────────────────────────────────

#// Lưu Arduino sketch vào file .ino.
def save_code(sketch_dir: str, code: str, filename: str = "latest.ino") -> str:
    os.makedirs(sketch_dir, exist_ok=True)
    filepath = os.path.join(sketch_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code)
    return filepath


#// Wrapper gọn cho ensure_setup.
def setup_board(sketch_dir: str, default_board: str) -> dict:
    return ensure_setup(sketch_dir, default_board=default_board)


# ──────────────────────────────────────────────
# arduino-cli compile
# ──────────────────────────────────────────────

#// Chạy arduino-cli compile.
#// Trả về (success: bool, stdout: str, stderr: str).
def _run_compile(sketch_dir: str, out_dir: str, board_fqbn: str) -> tuple:
    print("=" * 50)
    print("STARTING COMPILE")
    print("=" * 50)

    if not board_fqbn:
        return False, "", "Board FQBN not found"

    try:
        from .path_helpers import BUILD_ROOT
        cache_dir = create_folder([BUILD_ROOT, ".cache", board_fqbn.replace(":", "_")])
        output_path = create_folder([out_dir])

        cmd = [
            "arduino-cli", "compile",
            "--fqbn", board_fqbn,
            "--build-path", cache_dir,
            "--export-binaries",
            "--output-dir", output_path,
            sketch_dir,
        ]

        print(f"CMD: {' '.join(cmd)}")
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        success = proc.returncode == 0

        print(f"Return code: {proc.returncode}")
        print(f"STDOUT:\n{proc.stdout}")
        print(f"STDERR:\n{proc.stderr}")
        print("=" * 50)
        print(f"COMPILE {'SUCCESS' if success else 'FAILED'}")
        print("=" * 50)

        return success, proc.stdout, proc.stderr

    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, "", f"Exception during compile: {e}"


# ──────────────────────────────────────────────
# Log helpers
# ──────────────────────────────────────────────

#// Trích xuất dòng lỗi từ build log để AI có thể đọc.
def extract_errors(log: str) -> str:
    keywords = ("error:", "undefined reference", "fatal error", "was not declared")
    lines = [l for l in log.splitlines() if any(k in l.lower() for k in keywords)]
    return "\n".join(lines)


#// Lưu build.log và errors.log sau mỗi lần compile.
def save_logs(session_id: str, revision_id: str, stdout: str, stderr: str, success: bool):
    rev_dir = revision_dir(session_id, revision_id)
    os.makedirs(rev_dir, exist_ok=True)

    full_log = f"=== STDOUT ===\n{stdout}\n\n=== STDERR ===\n{stderr}"
    with open(build_log_path(session_id, revision_id), "w", encoding="utf-8") as f:
        f.write(full_log)

    if not success:
        errors = extract_errors(stderr) or stderr
        with open(errors_log_path(session_id, revision_id), "w", encoding="utf-8") as f:
            f.write(errors)


# ──────────────────────────────────────────────
# Artifact collector
# ──────────────────────────────────────────────

#// Tìm các file build output (.hex/.bin/.elf/.map/.lst).
#// Trả về (artifacts, binary_size_kb).
def collect_artifacts(session_id: str, revision_id: str, out_dir: str) -> tuple[list[ArtifactInfo], Optional[float]]:
    artifacts = []
    binary_size = None

    if not os.path.exists(out_dir):
        return artifacts, binary_size

    for filename in os.listdir(out_dir):
        file_path = os.path.join(out_dir, filename)
        if not os.path.isfile(file_path):
            continue
        for ext, atype in ARTIFACT_EXTS.items():
            if filename.endswith(ext):
                size = os.path.getsize(file_path)
                artifacts.append(ArtifactInfo(
                    artifact_type=atype,
                    filename=filename,
                    file_size=size,
                    download_url=f"/sessions/{session_id}/revisions/{revision_id}/download/{atype}",
                ))
                if ext in (".bin", ".hex") and binary_size is None:
                    binary_size = round(size / 1024, 2)
                break

    return artifacts, binary_size