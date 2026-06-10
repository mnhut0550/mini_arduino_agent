import bcrypt
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from backend.Server.core.models import User, SessionLocal, EmailOTP
from backend.Server.utils.supscriptions_plan import PLANS
from backend.Server.utils.responses import success, fail
from backend.Server.services import tasks
from backend.Server.utils.jwt_handler import (
    create_access_token,
    create_refresh_token,
    verify_token,
)
from backend.Server.services.log_audit import log_audit

# ==========================
# Config
# ==========================
BCRYPT_ROUNDS = 12
OTP_TTL_MINUTES = 5
RESEND_COOLDOWN_SECONDS = 60
PASSWORD_MIN_LEN = 6


# ==========================
# Helpers
# ==========================

#// Utcnow
def utcnow():
    return datetime.now(timezone.utc)


#// Hash Password
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode()


#// Verify Password
def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password.encode())


#// Generate Otp
def generate_otp() -> str:
    return str(random.randint(100000, 999999))


#// Get User By Userid
def get_user_by_userid(db: Session, user_id: str) -> User:
    return db.query(User).filter(User.user_id == user_id).first()


#// Get User By Username
def get_user_by_username(db: Session, username: str) -> User:
    return db.query(User).filter(User.username == username).first()


#// Get User By Email
def get_user_by_email(db: Session, email: str) -> User:
    return db.query(User).filter(User.email == email).first()


#// Otp Last Sent At
def _otp_last_sent_at(record: EmailOTP) -> datetime:
    return record.expire - timedelta(minutes=OTP_TTL_MINUTES)


#// Otp Cooldown Remaining Seconds
def _otp_cooldown_remaining_seconds(record: EmailOTP) -> int:
    last_sent = _otp_last_sent_at(record)
    elapsed = (utcnow() - last_sent).total_seconds()
    return max(0, RESEND_COOLDOWN_SECONDS - int(max(0, elapsed)))


#// Upsert Otp
def _upsert_otp(db: Session, email: str, purpose: str, force_new: bool = False) -> str:
    now = utcnow()
    ttl_expire = now + timedelta(minutes=OTP_TTL_MINUTES)
    record = db.query(EmailOTP).filter(EmailOTP.email == email).first()

    if not record:
        code = generate_otp()
        db.add(EmailOTP(email=email, code=code, expire=ttl_expire, purpose=purpose))
        return code

    if record.purpose != purpose:
        code = generate_otp()
        record.code, record.expire, record.purpose = code, ttl_expire, purpose
        return code

    if utcnow() > record.expire:
        code = generate_otp()
        record.code, record.expire = code, ttl_expire
        return code

    remaining = _otp_cooldown_remaining_seconds(record)
    if remaining > 0:
        raise ValueError(f"OTP recently sent. Try again in {remaining}s")

    if force_new:
        code = generate_otp()
        record.code, record.expire = code, ttl_expire
        return code

    return record.code


# ==========================
# Service functions
# ==========================

#// Register User
def register_user(data: dict):
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all([username, email, password]):
        return fail("Missing fields", 400)
    if len(password) < PASSWORD_MIN_LEN:
        return fail("Password too short", 422)

    with SessionLocal() as db:
        if get_user_by_username(db, username):
            return fail("Username already exists", 409)
        if get_user_by_email(db, email):
            return fail("Email already exists", 409)

        new_user = User(
            username=username, email=email,
            hashed_password=hash_password(password),
            is_verified=False, plan_type="FREE",
            subscription_start_date=utcnow(),
        )
        db.add(new_user)
        db.flush()

        try:
            code = _upsert_otp(db, email=email, purpose="register", force_new=True)
        except ValueError as e:
            db.rollback()
            return fail(str(e), 429)

        tasks.send_verify_email_task(to_email=email, code=code)
        log_audit(db, new_user.user_id, "register_request", "User requested registration OTP")
        db.commit()
        return success("Verification code sent to email")


#// Verify User
def verify_user(data: dict):
    email = data.get("email")
    code = data.get("code")

    if not all([email, code]):
        return fail("Email and code required", 400)

    with SessionLocal() as db:
        user = get_user_by_email(db, email)
        if not user:
            return fail("User not found", 404)
        if user.is_verified:
            return fail("User already verified", 400)

        record = db.query(EmailOTP).filter(EmailOTP.email == email).first()
        if not record or record.purpose != "register":
            return fail("No verification request found", 400)
        if utcnow() > record.expire:
            return fail("Verification code expired", 410)
        if code != record.code:
            log_audit(db, user.user_id, "verify_failed", "Invalid verification code")
            db.commit()
            return fail("Invalid verification code", 400)

        user.is_verified = True
        db.delete(record)
        tasks.send_welcome_email_task(to_email=email)
        log_audit(db, user.user_id, "verify", "User verified email")
        db.commit()
        return success("User verified successfully")


#// Login User
def login_user(data: dict):
    username = data.get("username")
    password = data.get("password")

    if not all([username, password]):
        return fail("Missing fields", 400)

    with SessionLocal() as db:
        user = get_user_by_username(db, username)
        if not user or not verify_password(password, user.hashed_password):
            if user:
                log_audit(db, user.user_id, "login_failed", "Invalid credentials")
                db.commit()
            return fail("Invalid credentials", 401)

        if not user.is_verified:
            log_audit(db, user.user_id, "login_failed_unverified", "User not verified")
            db.commit()
            return fail("User not verified", 403, data={"email": user.email})

        if user.subscription_end_date and utcnow() > user.subscription_end_date:
            user.plan_type, user.vip_quota_used, user.total_quota_used = "FREE", 0, 0
            log_audit(db, user.user_id, "plan_expired", "Subscription expired → reset to FREE")

        user.last_active = utcnow()
        log_audit(db, user.user_id, "login", "User logged in")
        db.commit()

        return success("Login successful", data={
            "access_token": create_access_token({"sub": str(user.user_id), "username": user.username}),
            "refresh_token": create_refresh_token({"sub": str(user.user_id)}),
        })


#// Forgot Password
def forgot_password(data: dict):
    email = data.get("email")
    if not email:
        return fail("Email required", 400)

    with SessionLocal() as db:
        user = get_user_by_email(db, email)
        if not user:
            return fail("User not found", 404)

        try:
            code = _upsert_otp(db, email=email, purpose="reset_password", force_new=False)
        except ValueError as e:
            db.rollback()
            return fail(str(e), 429)

        tasks.send_reset_pwd_email_task(to_email=email, code=code)
        log_audit(db, user.user_id, "forgot_password", "Requested password reset")
        db.commit()
        return success("Password reset code sent to email")


#// Reset Password
def reset_password(data: dict):
    email, code, new_password = data.get("email"), data.get("code"), data.get("new_password")

    if not all([email, code, new_password]):
        return fail("Missing fields", 400)
    if len(new_password) < PASSWORD_MIN_LEN:
        return fail("Password too short", 422)

    with SessionLocal() as db:
        record = db.query(EmailOTP).filter(EmailOTP.email == email).first()
        if not record or record.purpose != "reset_password":
            return fail("No reset request found", 400)
        if utcnow() > record.expire:
            return fail("Reset code expired", 410)
        if record.code != code:
            return fail("Invalid reset code", 400)

        user = get_user_by_email(db, email)
        if not user:
            return fail("User not found", 404)
        if verify_password(new_password, user.hashed_password):
            return fail("New password cannot be the same as old password", 422)

        user.hashed_password = hash_password(new_password)
        user.last_active = utcnow()
        user.token_version = (user.token_version or 0) + 1
        db.delete(record)
        tasks.send_password_changed_email_task(to_email=email)
        log_audit(db, user.user_id, "reset_password", "Password reset successfully")
        db.commit()
        return success("Password reset successfully")


#// Resend Otp
def resend_otp(data: dict):
    email, purpose = data.get("email"), data.get("purpose")
    if not all([email, purpose]):
        return fail("Email and purpose required", 400)
    if purpose not in ("register", "reset_password"):
        return fail("Invalid purpose", 422)

    with SessionLocal() as db:
        user = get_user_by_email(db, email)
        if not user:
            return fail("User not found", 404)
        if purpose == "register" and user.is_verified:
            return fail("User already verified", 400)

        try:
            code = _upsert_otp(db, email=email, purpose=purpose, force_new=True)
        except ValueError as e:
            db.rollback()
            return fail(str(e), 429)

        if purpose == "register":
            tasks.send_verify_email_task(to_email=email, code=code)
        else:
            tasks.send_reset_pwd_email_task(to_email=email, code=code)

        log_audit(db, user.user_id, "resend_otp", f"Resent OTP for {purpose}")
        db.commit()
        return success("OTP resent to email")


#// Refresh Token
def refresh_token(data: dict):
    token = data.get("refresh_token")
    if not token:
        return fail("Refresh token required", 400)

    payload = verify_token(token, "refresh")
    if not payload:
        return fail("Invalid or expired refresh token", 401)

    user_id = payload["sub"]
    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)

        return success("Token refreshed", data={
            "access_token": create_access_token({"sub": str(user_id), "username": user.username}),
            "refresh_token": create_refresh_token({"sub": str(user_id)}),
        })


#// Check Availability
def check_availability(data: dict):
    username = data.get("username")
    email = data.get("email")

    with SessionLocal() as db:
        if username and get_user_by_username(db, username):
            return fail("Username already exists", 409)
        if email and get_user_by_email(db, email):
            return fail("Email already exists", 409)
        return success("Available")


#// Change Plan
def change_plan(data: dict):
    user_id = data.get("user_id")
    new_plan = data.get("plan")

    if not user_id or not new_plan:
        return fail("Missing user_id or plan", 400)
    if new_plan not in PLANS:
        return fail("Invalid plan", 422)

    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)

        user.plan_type, user.vip_quota_used, user.total_quota_used = new_plan, 0, 0
        log_audit(db, user.user_id, "change_plan", f"Changed plan to {new_plan}")
        db.commit()

        plan_info = PLANS[new_plan]
        return success("Plan updated successfully", data={
            "plan": new_plan,
            "vip_quota_total": plan_info["vip_quota"],
            "total_quota_total": plan_info["total_quota"],
            "model": plan_info["vip_model"],
        })


#// Change Password
def change_password(data: dict):
    user_id = data.get("user_id")
    old_password = data.get("old_password")
    new_password = data.get("new_password")

    if not all([user_id, old_password, new_password]):
        return fail("Missing fields", 400)
    if len(new_password) < PASSWORD_MIN_LEN:
        return fail("New password too short", 422)

    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)
        if not verify_password(old_password, user.hashed_password):
            return fail("Incorrect old password", 401)
        if verify_password(new_password, user.hashed_password):
            return fail("New password cannot be the same as old password", 422)

        user.hashed_password = hash_password(new_password)
        user.last_active = utcnow()
        user.token_version = (user.token_version or 0) + 1
        tasks.send_password_changed_email_task(to_email=user.email)
        log_audit(db, user.user_id, "change_password", "User changed password")
        db.commit()
        return success("Password changed successfully")


#// Delete User
def delete_user(data: dict):
    user_id = data.get("user_id")
    if not user_id:
        return fail("User ID required", 400)

    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)

        db.delete(user)
        log_audit(db, user_id, "delete_user", "User account deleted")
        db.commit()
        return success("User deleted")


#// Get User Info
def get_user_info(data: dict):
    user_id = data.get("user_id")
    if not user_id:
        return fail("User ID required", 400)

    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)

        sub_end = user.subscription_end_date
        subscription_expired = bool(sub_end and utcnow() > sub_end)
        plan_info = PLANS.get(user.plan_type, PLANS["FREE"])

        return success("User info fetched successfully", data={
            "username": user.username,
            "email": user.email,
            "plan_type": user.plan_type,
            "vip_quota_total": plan_info["vip_quota"],
            "vip_quota_used": user.vip_quota_used,
            "total_quota_total": plan_info["total_quota"],
            "total_quota_used": user.total_quota_used,
            "model": plan_info["vip_model"],
            "fallback_model": plan_info["fallback_model"],
            "subscription_expired": subscription_expired,
            "created_at": str(user.created_at),
            "last_active": str(user.last_active),
        })


#// Logout User
def logout_user(data: dict):
    user_id = data.get("user_id")
    if not user_id:
        return fail("User ID required", 400)

    with SessionLocal() as db:
        user = get_user_by_userid(db, user_id)
        if not user:
            return fail("User not found", 404)

        user.token_version = (user.token_version or 0) + 1
        log_audit(db, user.user_id, "logout", "User logged out")
        db.commit()
        return success("Logged out successfully")