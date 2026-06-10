"""Background tasks — chạy trong thread riêng, không cần Celery."""
import os
import threading
import requests
from backend.Server.services.email_service import EmailService
from backend.Server.core.models import SessionLocal, Message, Session as SessionModel


#// Fire-and-forget: chạy fn trong thread, lỗi chỉ log.
def _run(fn, *args, **kwargs):
    #// Target
    def _target():
        try:
            fn(*args, **kwargs)
        except Exception as e:
            print(f"[background task error] {fn.__name__}: {e}")
    threading.Thread(target=_target, daemon=True).start()


# ==========================
# EMAIL TASKS
# ==========================

#// Send Verify Email Task
def send_verify_email_task(to_email: str, code: str):
    _run(EmailService().send_verify_email, to_email=to_email, code=code)

#// Send Reset Pwd Email Task
def send_reset_pwd_email_task(to_email: str, code: str):
    _run(EmailService().send_reset_pwd_email, to_email=to_email, code=code)

#// Send Welcome Email Task
def send_welcome_email_task(to_email: str):
    _run(EmailService().send_welcome_email, to_email=to_email)

#// Send Password Changed Email Task
def send_password_changed_email_task(to_email: str):
    _run(EmailService().send_password_changed_email, to_email=to_email)


# ==========================
# MESSAGE PERSISTENCE
# ==========================

#// Save Messages Task
def save_messages_task(
    session_id: str,
    user_message: str | None,
    assistant_reply: str,
    generate_title: bool = False,
):
    _run(_save_messages, session_id, user_message, assistant_reply, generate_title)


#// Save Messages
#// user_message=None → silent mode: chỉ lưu assistant reply (dùng cho compile, v.v.)
def _save_messages(session_id, user_message, assistant_reply, generate_title):
    AGENT_API_URL = os.environ.get("AGENT_API_URL", "")
    with SessionLocal() as db:
        if user_message is not None:
            db.add(Message(session_id=session_id, role="user", content=user_message))
        db.add(Message(session_id=session_id, role="assistant", content=assistant_reply))

        if generate_title and AGENT_API_URL:
            try:
                resp = requests.post(
                    f"{AGENT_API_URL}/generate-title",
                    json={"message": user_message, "reply": assistant_reply},
                    timeout=15,
                )
                resp.raise_for_status()
                title = resp.json().get("title", "").strip()
                if title:
                    session = db.query(SessionModel).filter_by(session_id=session_id).first()
                    if session:
                        session.title = title[:100]
            except Exception:
                pass

        db.commit()