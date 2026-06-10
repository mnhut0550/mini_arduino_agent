import os
import requests
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from typing import Optional

from .helper import _service_response, get_current_user
from backend.Server.services import service_revision
from .schema import (
    APIResponse,
    RevisionResponse,
    RevisionListResponse,
    DiffResponse,
    RevisionStats
)

BUILDER_URL = os.environ.get("BUILDER_URL", "http://builder:8003")

router = APIRouter(prefix="/revisions", tags=["Revisions"])


# ==========================
# LIST REVISIONS
# ==========================
@router.get(
    "",
    response_model=APIResponse[RevisionListResponse],
    summary="Get list of revisions",
    description="Lấy danh sách revisions (v1, v2, v3...) với pagination"
)
#// Get list of revisions
async def list_revisions(
    session_id: str = Query(...),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.get_revisions_list({
            "user_id": current_user,
            "session_id": session_id,
            "skip": skip,
            "limit": limit
        })
    )


# ==========================
# GET SINGLE REVISION
# ==========================
@router.get(
    "/{revision_id}",
    response_model=APIResponse[RevisionResponse],
    summary="Get revision details",
    description="Lấy chi tiết 1 revision cụ thể"
)
#// Get single revision details
async def get_revision(
    revision_id: int,
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.get_revision({
            "user_id": current_user,
            "revision_id": revision_id
        })
    )


# ==========================
# GET LATEST REVISION
# ==========================
@router.get(
    "/latest",
    response_model=APIResponse[RevisionResponse],
    summary="Get latest revision",
    description="Lấy revision mới nhất của session"
)
#// Get latest revision
async def get_latest(
    session_id: str = Query(...),
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.get_latest_revision({
            "user_id": current_user,
            "session_id": session_id
        })
    )


# ==========================
# COMPARE 2 REVISIONS
# ==========================
@router.get(
    "/{from_rev_id}/diff/{to_rev_id}",
    response_model=APIResponse[DiffResponse],
    summary="Compare two revisions",
    description="So sánh code giữa 2 revisions, generate unified diff"
)
#// Compare two revisions
async def compare_revisions(
    from_rev_id: int,
    to_rev_id: int,
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.compare_revisions({
            "user_id": current_user,
            "from_rev_id": from_rev_id,
            "to_rev_id": to_rev_id
        })
    )


# ==========================
# STATISTICS
# ==========================
@router.get(
    "/stats",
    response_model=APIResponse[RevisionStats],
    summary="Get revision statistics",
    description="Lấy thống kê revisions: total, success, failed, pending"
)
#// Get revision statistics
async def get_stats(
    session_id: str = Query(...),
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.get_revision_stats({
            "user_id": current_user,
            "session_id": session_id
        })
    )


# ==========================
# SEARCH
# ==========================
@router.get(
    "/search",
    response_model=APIResponse[RevisionListResponse],
    summary="Search revisions",
    description="Tìm revisions theo prompt hoặc build_status"
)
#// Search revisions
async def search_revisions(
    session_id: str = Query(...),
    search_text: Optional[str] = Query(None, description="Search in prompt"),
    build_status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100),
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_revision.search_revisions({
            "user_id": current_user,
            "session_id": session_id,
            "search_text": search_text,
            "build_status": build_status,
            "limit": limit
        })
    )


# ==========================
# DOWNLOAD FIRMWARE
# ==========================
@router.get(
    "/{revision_id}/download",
    summary="Download compiled firmware",
    description="Proxy download firmware (.bin/.hex) từ builder service"
)
#// Download compiled firmware — proxy to builder
def download_firmware(
    revision_id: int,
    session_id: str = Query(...),
    artifact_type: str = Query("bin", description="bin | hex | elf"),
    current_user: str = Depends(get_current_user)
):
    url = f"{BUILDER_URL}/sessions/{session_id}/revisions/{revision_id}/download/{artifact_type}"
    try:
        resp = requests.get(url, timeout=30, stream=True)
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail="Firmware file not found. Please compile first.")
        if not resp.ok:
            raise HTTPException(status_code=502, detail=f"Builder error: {resp.text}")

        filename = f"firmware_v{revision_id}.{artifact_type}"
        return StreamingResponse(
            resp.iter_content(chunk_size=8192),
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Cannot reach builder: {e}")