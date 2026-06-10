"""
Path helpers — tất cả đường dẫn liên quan đến build folder.
BUILD_ROOT mặc định là /builds, override qua env var.
"""
import os

BUILD_ROOT = os.environ.get("BUILD_ROOT", "/builds")

ARTIFACT_EXTS = {
    ".hex": "hex",
    ".bin": "bin",
    ".elf": "elf",
    ".map": "map",
    ".lst": "lst",
}


#// Session Dir
def session_dir(session_id: str) -> str:
    return os.path.join(BUILD_ROOT, session_id)


#// Revision Dir
def revision_dir(session_id: str, revision_id: str) -> str:
    return os.path.join(BUILD_ROOT, session_id, str(revision_id))


#// Sketch Dir
def sketch_dir(session_id: str, revision_id: str) -> str:
    return os.path.join(revision_dir(session_id, revision_id), "sketch")


#// Output Dir
def output_dir(session_id: str, revision_id: str) -> str:
    return os.path.join(revision_dir(session_id, revision_id), "output")


#// Build Log Path
def build_log_path(session_id: str, revision_id: str) -> str:
    return os.path.join(revision_dir(session_id, revision_id), "build.log")


#// Errors Log Path
def errors_log_path(session_id: str, revision_id: str) -> str:
    return os.path.join(revision_dir(session_id, revision_id), "errors.log")