import hashlib
import difflib
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional

from backend.Server.core.models import Revision, User, SessionLocal
from backend.Server.utils.responses import success, fail
from backend.Server.services.log_audit import log_audit


#// Get Revision By Id
def get_revision_by_id(db: Session, revision_id: int) -> Optional[Revision]:
    return db.query(Revision).filter(Revision.id == revision_id).first()


#// Create Revision
def create_revision(data: dict):
    user_id = str(data.get("user_id", ""))
    session_id = data.get("session_id")
    code_source = data.get("code_source", "").strip()
    prompt = data.get("prompt")
    readme = data.get("readme")
    build_status = data.get("build_status", "pending")
    build_log = data.get("build_log")
    binary_size = data.get("binary_size")
    compile_time = data.get("compile_time")
    parent_revision_id = data.get("parent_revision_id")

    if not all([user_id, session_id]):
        return fail("User ID and Session ID are required", code=400)
    if not code_source:
        return fail("Code source cannot be empty", code=400)
    if len(code_source) > 10_000_000:
        return fail("Code source too large (max 10MB)", code=400)

    code_hash = hashlib.sha256(code_source.encode()).hexdigest()

    with SessionLocal() as db:
        try:
            latest = (
                db.query(Revision)
                .filter(Revision.session_id == session_id)
                .order_by(desc(Revision.revision_number))
                .first()
            )
            next_rev_num = (latest.revision_number + 1) if latest else 1

            revision = Revision(
                session_id=session_id,
                revision_number=next_rev_num,
                code_source=code_source,
                code_hash=code_hash,
                created_by=user_id,
                readme=readme,
                prompt=prompt,
                build_status=build_status,
                build_log=build_log,
                binary_size=binary_size,
                compile_time=compile_time,
                parent_revision_id=parent_revision_id,
            )
            db.add(revision)
            db.commit()
            db.refresh(revision)

            log_audit(db, user_id, "create_revision", f"Created revision v{next_rev_num} for session {session_id}")
            db.commit()

            creator = db.query(User).filter(User.user_id == user_id).first()
            return success("Revision created successfully", data={
                **revision.to_dict(),
                "creator_name": creator.username if creator else "Unknown",
            })

        except Exception as e:
            db.rollback()
            return fail(f"Failed to create revision: {str(e)}", code=500)


#// Get Revisions List
def get_revisions_list(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    limit = min(int(data.get("limit", 20)), 100)
    skip = int(data.get("skip", 0))

    if not all([user_id, session_id]):
        return fail("User ID and Session ID are required", code=400)

    with SessionLocal() as db:
        try:
            results = (
                db.query(Revision, User.username)
                .outerjoin(User, Revision.created_by == User.user_id)
                .filter(Revision.session_id == session_id)
                .order_by(desc(Revision.revision_number))
                .offset(skip).limit(limit).all()
            )
            total = db.query(Revision).filter(Revision.session_id == session_id).count()

            return success("Revisions fetched successfully", data={
                "total": total,
                "revisions": [
                    {
                        "id": r.id, "revision_number": r.revision_number,
                        "build_status": r.build_status, "prompt": r.prompt,
                        "created_at": r.created_at.isoformat() if r.created_at else None,
                        "created_by": str(r.created_by) if r.created_by else None,
                        "creator_name": username, "binary_size": r.binary_size,
                        "compile_time": r.compile_time,
                    }
                    for r, username in results
                ],
            })
        except Exception as e:
            return fail(f"Failed to fetch revisions: {str(e)}", code=500)


#// Get Revision
def get_revision(data: dict):
    user_id = data.get("user_id")
    revision_id = data.get("revision_id")

    if not all([user_id, revision_id]):
        return fail("User ID and Revision ID are required", code=400)

    with SessionLocal() as db:
        try:
            result = (
                db.query(Revision, User.username)
                .outerjoin(User, Revision.created_by == User.user_id)
                .filter(Revision.id == revision_id)
                .first()
            )
            if not result:
                return fail("Revision not found", code=404)

            revision, username = result
            return success("Revision fetched successfully", data={**revision.to_dict(), "creator_name": username})
        except Exception as e:
            return fail(f"Failed to fetch revision: {str(e)}", code=500)


#// Get Latest Revision
def get_latest_revision(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")

    if not all([user_id, session_id]):
        return fail("User ID and Session ID are required", code=400)

    with SessionLocal() as db:
        try:
            result = (
                db.query(Revision, User.username)
                .outerjoin(User, Revision.created_by == User.user_id)
                .filter(Revision.session_id == session_id)
                .order_by(desc(Revision.revision_number))
                .first()
            )
            if not result:
                return fail("No revisions found", code=404)

            revision, username = result
            return success("Latest revision fetched successfully", data={**revision.to_dict(), "creator_name": username})
        except Exception as e:
            return fail(f"Failed to fetch latest revision: {str(e)}", code=500)


#// Update Build Status
def update_build_status(data: dict):
    user_id = data.get("user_id")
    revision_id = data.get("revision_id")
    build_status = data.get("build_status")
    build_log = data.get("build_log")
    binary_size = data.get("binary_size")
    compile_time = data.get("compile_time")

    if not all([user_id, revision_id, build_status]):
        return fail("User ID, Revision ID, and Build Status are required", code=400)
    if build_status not in ["pending", "success", "failed"]:
        return fail("Invalid build status", code=400)

    with SessionLocal() as db:
        try:
            revision = get_revision_by_id(db, revision_id)
            if not revision:
                return fail("Revision not found", code=404)

            revision.build_status = build_status
            if build_log is not None: revision.build_log = build_log
            if binary_size is not None: revision.binary_size = binary_size
            if compile_time is not None: revision.compile_time = compile_time

            log_audit(db, user_id, "update_build_status", f"Updated revision {revision_id}")
            db.commit()
            db.refresh(revision)

            creator = db.query(User).filter(User.user_id == revision.created_by).first()
            return success("Build status updated successfully", data={
                **revision.to_dict(),
                "creator_name": creator.username if creator else "Unknown",
            })
        except Exception as e:
            db.rollback()
            return fail(f"Failed to update build status: {str(e)}", code=500)


#// Update Revision
def update_revision(data: dict):
    revision_id = data.get("revision_id")
    build_status = data.get("build_status")

    if not revision_id or not build_status:
        return fail("Revision ID and Build Status are required", code=400)

    with SessionLocal() as db:
        try:
            revision = get_revision_by_id(db, revision_id)
            if not revision:
                return fail("Revision not found", code=404)
            user_id = revision.created_by
        except Exception as e:
            return fail(f"Error: {str(e)}", code=500)

    return update_build_status({
        "user_id": user_id, "revision_id": revision_id,
        "build_status": build_status, "build_log": data.get("build_log"),
        "binary_size": data.get("binary_size"), "compile_time": data.get("compile_time"),
    })


#// Compare Revisions
def compare_revisions(data: dict):
    user_id = data.get("user_id")
    from_rev_id = data.get("from_rev_id")
    to_rev_id = data.get("to_rev_id")

    if not all([user_id, from_rev_id, to_rev_id]):
        return fail("User ID and both Revision IDs are required", code=400)

    with SessionLocal() as db:
        try:
            from_rev = get_revision_by_id(db, from_rev_id)
            to_rev = get_revision_by_id(db, to_rev_id)
            if not from_rev or not to_rev:
                return fail("Revision not found", code=404)

            diff_lines = list(difflib.unified_diff(
                from_rev.code_source.splitlines(keepends=True),
                to_rev.code_source.splitlines(keepends=True),
                fromfile=f"v{from_rev.revision_number}", tofile=f"v{to_rev.revision_number}", lineterm="",
            ))

            return success("Diff generated successfully", data={
                "from_revision": {"id": from_rev.id, "revision_number": from_rev.revision_number,
                                   "build_status": str(from_rev.build_status),
                                   "created_at": from_rev.created_at.isoformat() if from_rev.created_at else None},
                "to_revision": {"id": to_rev.id, "revision_number": to_rev.revision_number,
                                 "build_status": str(to_rev.build_status),
                                 "created_at": to_rev.created_at.isoformat() if to_rev.created_at else None},
                "diff": "\n".join(diff_lines),
                "stats": {
                    "lines_added": sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++")),
                    "lines_removed": sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---")),
                },
            })
        except Exception as e:
            return fail(f"Failed to generate diff: {str(e)}", code=500)


#// Rollback Revision
def rollback_revision(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    from_revision_id = data.get("from_revision_id")

    if not all([user_id, session_id, from_revision_id]):
        return fail("User ID, Session ID, and From Revision ID are required", code=400)

    with SessionLocal() as db:
        try:
            old_revision = get_revision_by_id(db, from_revision_id)
            if not old_revision:
                return fail("Revision not found", code=404)

            result = create_revision({
                "user_id": user_id, "session_id": session_id,
                "code_source": old_revision.code_source,
                "prompt": f"Rolled back from v{old_revision.revision_number}",
                "build_status": "pending", "parent_revision_id": from_revision_id,
            })

            if result.get("success"):
                return success(f"Rolled back from v{old_revision.revision_number}", data={
                    "old_revision_number": old_revision.revision_number,
                    "new_revision": result["data"],
                })
            return result
        except Exception as e:
            return fail(f"Failed to rollback: {str(e)}", code=500)


#// Get Revision Stats
def get_revision_stats(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")

    if not all([user_id, session_id]):
        return fail("User ID and Session ID are required", code=400)

    with SessionLocal() as db:
        try:
            revisions = db.query(Revision).filter(Revision.session_id == session_id).all()
            return success("Stats fetched successfully", data={
                "total": len(revisions),
                "success": sum(1 for r in revisions if str(r.build_status).endswith("success")),
                "failed": sum(1 for r in revisions if str(r.build_status).endswith("failed")),
                "pending": sum(1 for r in revisions if str(r.build_status).endswith("pending")),
            })
        except Exception as e:
            return fail(f"Failed to fetch stats: {str(e)}", code=500)


#// Search Revisions
def search_revisions(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    search_text = data.get("search_text", "").strip()
    build_status = data.get("build_status")
    limit = min(int(data.get("limit", 20)), 100)

    if not all([user_id, session_id]):
        return fail("User ID and Session ID are required", code=400)

    with SessionLocal() as db:
        try:
            query = (
                db.query(Revision, User.username)
                .outerjoin(User, Revision.created_by == User.user_id)
                .filter(Revision.session_id == session_id)
            )
            if search_text:
                query = query.filter(Revision.prompt.ilike(f"%{search_text}%"))
            if build_status:
                query = query.filter(Revision.build_status == build_status)

            results = query.order_by(desc(Revision.created_at)).limit(limit).all()
            return success("Search completed", data={"revisions": [
                {
                    "id": r.id, "revision_number": r.revision_number,
                    "build_status": str(r.build_status), "prompt": r.prompt,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "creator_name": username,
                }
                for r, username in results
            ]})
        except Exception as e:
            return fail(f"Search failed: {str(e)}", code=500)


#// Get All Revisions By User
def get_all_revisions_by_user(data: dict):
    user_id = data.get("user_id")
    if not user_id:
        return fail("User ID is required", code=400)

    with SessionLocal() as db:
        try:
            results = (
                db.query(Revision, User.username)
                .join(User, Revision.created_by == User.user_id)
                .filter(Revision.created_by == user_id)
                .order_by(desc(Revision.created_at))
                .all()
            )
            return success("Revisions fetched", data={"total": len(results), "revisions": [
                {
                    "id": r.id, "revision_number": r.revision_number,
                    "build_status": str(r.build_status), "prompt": r.prompt,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "created_by": str(r.created_by), "creator_name": username or "Unknown",
                }
                for r, username in results
            ]})
        except Exception as e:
            return fail(f"Error fetching revisions: {str(e)}", code=500)