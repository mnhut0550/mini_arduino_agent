from fastapi import APIRouter, Depends
from .helper import _service_response, get_current_user
from backend.Server.services import service_user
from .schema import (
    RegisterRequest,
    LoginRequest,
    VerifyRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePlanRequest,
    ResetTokenRequest,
    ResendOtpRequest,
    CheckAvailabilityRequest,
    APIResponse,
    UserInfo,
)

router = APIRouter(prefix="")


# ==========================
# AUTH & USERS
# ==========================
@router.post(
    "/auth/register",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Register new user (creates pending user + sends OTP)",
    description="Tạo tài khoản mới (is_verified=false) và gửi mã OTP xác thực về email. "
                "Đăng nhập chỉ được phép sau khi verify OTP."
)
#// Register User
async def register_user(payload: RegisterRequest):
    return _service_response(service_user.register_user(payload.dict()))


@router.post(
    "/auth/verify",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Verify new user by OTP",
    description="Xác thực tài khoản vừa đăng ký bằng email và mã OTP đã gửi. Sau khi xác thực, user sẽ được active."
)
#// Verify User
async def verify_user(payload: VerifyRequest):
    return _service_response(service_user.verify_user(payload.dict()))


@router.post(
    "/auth/login",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Login",
    description="Đăng nhập bằng user_id và password. Nếu user chưa verified sẽ trả về 403."
)
#// Login User
async def login_user(payload: LoginRequest):
    return _service_response(service_user.login_user(payload.dict()))


@router.post(
    "/auth/forgot_password",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Request password reset (send OTP)",
    description="Yêu cầu reset password; hệ thống gửi mã OTP reset tới email nếu user tồn tại."
)
#// Forgot Password
async def forgot_password(payload: ForgotPasswordRequest):
    return _service_response(service_user.forgot_password(payload.dict()))


@router.post(
    "/auth/reset_password",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Reset password using OTP",
    description="Đặt lại mật khẩu bằng email, mã OTP và mật khẩu mới."
)
#// Reset Password
async def reset_password(payload: ResetPasswordRequest):
    return _service_response(service_user.reset_password(payload.dict()))


@router.post(
    "/auth/refresh_token",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Refresh access token",
    description="Cấp mới access_token bằng refresh_token hợp lệ."
)
#// Refresh Token
async def refresh_token(payload: ResetTokenRequest):
    return _service_response(
        service_user.refresh_token({"refresh_token": payload.refresh_token})
    )


@router.post(
    "/auth/resend_otp",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Resend OTP code",
    description="Gửi lại mã OTP cho register & forgot password. body: { email, purpose } with purpose in ('register','reset_password')"
)
#// Resend Otp
async def resend_otp(payload: ResendOtpRequest):
    return _service_response(service_user.resend_otp(payload.dict()))


@router.post(
    "/auth/check_availability",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Check username/email availability",
    description="Kiểm tra username hoặc email đã tồn tại chưa; trả về Available nếu chưa."
)
#// Check Availability
async def check_availability(payload: CheckAvailabilityRequest):
    return _service_response(service_user.check_availability(payload.dict()))


@router.get(
    "/users/me",
    tags=["User & Auth"],
    response_model=APIResponse[UserInfo],
    summary="Get user info",
    description="Lấy thông tin chi tiết của user hiện tại từ access token."
)
#// Get User Info
async def get_user_info(current_user: str = Depends(get_current_user)):
    return _service_response(service_user.get_user_info({"user_id": current_user}))


@router.delete(
    "/users/me",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Delete account",
    description="Xóa vĩnh viễn tài khoản user hiện tại."
)
#// Delete User
async def delete_user(current_user: str = Depends(get_current_user)):
    return _service_response(service_user.delete_user({"user_id": current_user}))


@router.put(
    "/users/me/password",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Change password (authenticated)",
    description="Thay đổi mật khẩu khi đang đăng nhập, cần cung cấp mật khẩu cũ."
)
#// Change Password
async def change_password(
    payload: ChangePasswordRequest, current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_user.change_password({"user_id": current_user, **payload.dict()})
    )


@router.put(
    "/users/me/plan",
    tags=["User & Auth"],
    response_model=APIResponse[dict],
    summary="Change subscription plan",
    description="Thay đổi gói dịch vụ (FREE, PRO, VIP, ...)."
)
#// Change Plan
async def change_plan(
    payload: ChangePlanRequest, current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_user.change_plan({"user_id": current_user, **payload.dict()})
    )


@router.post(
    "/auth/logout",
    tags=["User & Auth"],
    response_model=APIResponse[None],
    summary="Logout user",
    description="Đăng xuất user hiện tại và thu hồi refresh token."
)
#// Logout User Endpoint
async def logout_user_endpoint(current_user: str = Depends(get_current_user)):
    return _service_response(service_user.logout_user({"user_id": current_user}))