"""
Builder Service — FastAPI app.
Chỉ chứa: app setup, routes, và business logic nhỏ.
Compile pipeline → compiler.py | Paths → path_helpers.py | Board → board_setup.py
"""
import os
import shutil
import subprocess
import time
from typing import List, Optional

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from .code_checker import check as static_check, format_result
from .compiler import (
    _run_compile, collect_artifacts, extract_errors, save_code, save_logs, setup_board,
)
from .path_helpers import (
    ARTIFACT_EXTS, errors_log_path, output_dir, revision_dir, session_dir, sketch_dir,
)
from .schemas import ArtifactInfo, CompileRequest, CompileResponse

AGENT_URL = os.environ.get("AGENT_URL", "http://agent:8001")
MAX_FIX_ATTEMPTS = int(os.environ.get("MAX_FIX_ATTEMPTS", "3"))

app = FastAPI(
    title="Builder Service",
    description="Arduino/ESP32 compile service — multi-user, per-revision isolation.",
    version="2.0.0",
)


# ──────────────────────────────────────────────
# Agent helper
# ──────────────────────────────────────────────

#// Gọi Agent /fix-code, trả về fixed_code hoặc None nếu thất bại.
def _call_agent_fix(session_id: str, code_source: str, errors: str, board: str = None) -> Optional[str]:
    try:
        resp = requests.post(
            f"{AGENT_URL}/fix-code",
            json={"session_id": session_id, "code_source": code_source, "errors": errors, "board": board},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json().get("fixed_code")
    except Exception as e:
        print(f"⚠️  Agent fix-code failed: {e}")
        return None


# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────

@app.post("/compile", response_model=CompileResponse)
#// Compile code với auto-fix loop:
#// 1. Static check → nếu lỗi rõ, gọi Agent fix ngay
def compile_sketch(req: CompileRequest):
    start_time = time.time()

    sk_dir = sketch_dir(req.session_id, req.revision_id)
    out_dir = output_dir(req.session_id, req.revision_id)
    os.makedirs(sk_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    was_fixed = False
    fixed_code = None
    fix_attempts = 0
    current_code = req.code_source

    # ── Pre-compile static check ──────────────────
    static_errors = static_check(current_code)
    hard_errors = [e for e in static_errors if not e.startswith("⚠️")]
    warnings    = [e for e in static_errors if e.startswith("⚠️")]

    if warnings:
        print("⚠️  Static check warnings:\n" + "\n".join(warnings))

    if hard_errors:
        error_text = format_result(hard_errors)
        print(f"🚫 Static check failed:\n{error_text}")
        save_logs(req.session_id, req.revision_id, "", error_text, False)

        fixed = _call_agent_fix(req.session_id, current_code, error_text, req.board)
        if not fixed:
            return CompileResponse(
                success=False, build_status="failed",
                build_log=error_text, errors=error_text,
                binary_size=None, compile_time=int(time.time() - start_time),
                artifacts=[], was_fixed=False, fix_attempts=0,
            )
        current_code = fixed
        was_fixed = True
        fixed_code = fixed
        fix_attempts += 1

    # ── Setup board (1 lần) ───────────────────────
    save_code(sk_dir, current_code, filename="sketch.ino")
    setup_result = setup_board(sk_dir, default_board=req.board or "esp32")

    if not setup_result["success"]:
        errors = "\n".join(setup_result.get("errors", ["Setup failed"]))
        save_logs(req.session_id, req.revision_id, "", errors, False)
        return CompileResponse(
            success=False, build_status="failed",
            build_log=errors, errors=errors,
            binary_size=None, compile_time=int(time.time() - start_time), artifacts=[],
        )

    board_fqbn = setup_result["board"]
    last_stdout = last_stderr = ""
    success = False

    # ── Fix loop ──────────────────────────────────
    for attempt in range(MAX_FIX_ATTEMPTS + 1):
        success, last_stdout, last_stderr = _run_compile(sk_dir, out_dir, board_fqbn)
        save_logs(req.session_id, req.revision_id, last_stdout, last_stderr, success)

        if success or attempt >= MAX_FIX_ATTEMPTS:
            break

        errors_text = extract_errors(last_stderr) or last_stderr
        print(f"🔧 Compile failed (attempt {attempt + 1}), asking Agent to fix…")
        fixed = _call_agent_fix(req.session_id, current_code, errors_text, req.board)

        if not fixed or fixed.strip() == current_code.strip():
            print("⚠️  Agent returned no fix, stopping.")
            break

        fix_attempts += 1
        current_code = fixed
        was_fixed = True
        fixed_code = fixed
        save_code(sk_dir, current_code, filename="sketch.ino")

    compile_time = int(time.time() - start_time)

    if not success:
        errors_text = extract_errors(last_stderr) or last_stderr
        return CompileResponse(
            success=False, build_status="failed",
            build_log=last_stderr, errors=errors_text,
            binary_size=None, compile_time=compile_time, artifacts=[],
            was_fixed=was_fixed, fixed_code=fixed_code, fix_attempts=fix_attempts,
        )

    artifacts, binary_size = collect_artifacts(req.session_id, req.revision_id, out_dir)
    return CompileResponse(
        success=True, build_status="success",
        build_log=last_stdout, errors="",
        binary_size=binary_size, compile_time=compile_time, artifacts=artifacts,
        was_fixed=was_fixed, fixed_code=fixed_code, fix_attempts=fix_attempts,
    )


@app.get("/sessions/{session_id}/revisions/{revision_id}/artifacts",
         response_model=List[ArtifactInfo])
#// Liệt kê artifacts đã build của 1 revision.
def list_artifacts(session_id: str, revision_id: str):
    out = output_dir(session_id, revision_id)
    if not os.path.exists(out):
        raise HTTPException(status_code=404, detail="Revision not found")

    artifacts = []
    for filename in os.listdir(out):
        file_path = os.path.join(out, filename)
        if not os.path.isfile(file_path):
            continue
        for ext, atype in ARTIFACT_EXTS.items():
            if filename.endswith(ext):
                artifacts.append(ArtifactInfo(
                    artifact_type=atype, filename=filename,
                    file_size=os.path.getsize(file_path),
                    download_url=f"/sessions/{session_id}/revisions/{revision_id}/download/{atype}",
                ))
                break
    return artifacts


@app.get("/sessions/{session_id}/revisions/{revision_id}/download/{artifact_type}")
#// Download artifact (hex/bin/elf/map) của revision.
def download_artifact(session_id: str, revision_id: str, artifact_type: str):
    out = output_dir(session_id, revision_id)
    if not os.path.exists(out):
        raise HTTPException(status_code=404, detail="Revision not found")

    ext_map = {v: k for k, v in ARTIFACT_EXTS.items()}
    ext = ext_map.get(artifact_type)
    if not ext:
        raise HTTPException(status_code=400, detail=f"Unknown artifact type: {artifact_type}")

    for filename in os.listdir(out):
        if filename.endswith(ext):
            return FileResponse(
                path=os.path.join(out, filename),
                filename=f"firmware_{revision_id}{ext}",
                media_type="application/octet-stream",
            )

    raise HTTPException(status_code=404, detail=f"No {artifact_type} file found for this revision")


@app.get("/sessions/{session_id}/revisions/{revision_id}/errors")
#// Lấy nội dung errors.log để AI đọc và fix.
def get_errors(session_id: str, revision_id: str):
    path = errors_log_path(session_id, revision_id)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="No error log found")
    with open(path, "r", encoding="utf-8") as f:
        return {"errors": f.read()}


@app.delete("/sessions/{session_id}")
#// Xóa toàn bộ build files của session.
def cleanup_session(session_id: str):
    s_dir = session_dir(session_id)
    if os.path.exists(s_dir):
        shutil.rmtree(s_dir)
        return {"success": True, "message": f"Deleted build folder for session {session_id}"}
    return {"success": True, "message": "Session folder not found (already clean)"}


@app.get("/health")
#// Health
def health():
    try:
        out = subprocess.check_output(["arduino-cli", "version"], text=True, timeout=5)
        return {"status": "ok", "arduino_cli": out.strip()}
    except Exception as e:
        return {"status": "error", "error": str(e)}