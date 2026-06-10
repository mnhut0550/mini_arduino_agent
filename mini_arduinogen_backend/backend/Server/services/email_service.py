import smtplib
import ssl, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage


class EmailService:
    #// Init
    def __init__(self):

        self.SMTP_SERVER = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
        self.SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
        self.SENDER_EMAIL = os.environ.get("SMTP_EMAIL", "")
        self.SENDER_PASSWORD = os.environ.get("SMTP_PASSWORD", "")

    #// Send Email
    def _send_email(self, to_email: str, code: str = "", email_type: str = "verify"):
        message = MIMEMultipart("related")

        # ==== Chọn loại email ====
        if email_type == "verify":
            subject = "Xác nhận đăng ký tài khoản"
            title = "Mã xác nhận đăng ký"
            description = "Cảm ơn bạn đã đăng ký tài khoản với chúng tôi.<br>Vui lòng nhập mã sau để hoàn tất đăng ký:"
            highlight_color = "#2E86C1"
            footer_note = "Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email để đảm bảo an toàn."

        elif email_type == "reset":
            subject = "Yêu cầu đặt lại mật khẩu"
            title = "Mã OTP đặt lại mật khẩu"
            description = "Chúng tôi đã nhận được yêu cầu đặt lại mật khẩu.<br>Vui lòng nhập mã OTP sau để tiếp tục:"
            highlight_color = "#E74C3C"
            footer_note = "Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email để đảm bảo an toàn."

        elif email_type == "welcome":
            subject = "Chúc mừng bạn đã đăng ký thành công"
            title = "Đăng ký thành công"
            description = "Xin chúc mừng! Tài khoản của bạn đã được tạo thành công.<br>Bạn có thể đăng nhập và trải nghiệm dịch vụ ngay bây giờ."
            highlight_color = "#27AE60"
            footer_note = "Chúng tôi hân hạnh được đồng hành cùng bạn."

        elif email_type == "password_changed":
            subject = "Mật khẩu của bạn đã được thay đổi"
            title = "Đổi mật khẩu thành công"
            description = "Mật khẩu của bạn đã được thay đổi thành công."
            highlight_color = "#F39C12"
            footer_note = "<b style='color:#E74C3C;'>Nếu bạn KHÔNG thực hiện thao tác này, vui lòng liên hệ ngay với chúng tôi để bảo vệ tài khoản.</b>"
        
        elif email_type == "invite":
            subject = "Lời mời đăng ký tài khoản"
            title = "Mã mời tham gia"
            description = (
                "Bạn đã được mời tham gia nền tảng của chúng tôi!<br>"
                "Sử dụng mã mời sau để đăng ký tài khoản của bạn."
            )
            highlight_color = "#8E44AD"
            footer_note = (
                f"<p>Bạn có thể đăng ký ngay bằng cách nhấn vào nút bên dưới:</p>"
                f"<div style='text-align:center; margin:20px 0;'>"
                f"<a href='{os.environ.get('FRONTEND_URL', '')}/register?invitecode={code}' "
                f"style='background:{highlight_color}; color:white; padding:12px 25px; border-radius:6px; "
                f"text-decoration:none; font-weight:bold;'>Đăng ký ngay</a></div>"
                f"<p style='font-size:13px; color:#555;'>"
                f"Hoặc sao chép liên kết sau để dán vào trình duyệt của bạn:<br>"
                f"<a href='{os.environ.get('FRONTEND_URL', '')}/register?invitecode={code}' style='color:{highlight_color};'>"
                f"\" + os.environ.get('FRONTEND_URL', '') + \"/register?invitecode={code}</a></p>"
            )


        else:
            raise ValueError("Loại email không hợp lệ.")

        # ==== Header ====
        message["Subject"] = subject
        message["From"] = self.SENDER_EMAIL
        message["To"] = to_email

        alternative_part = MIMEMultipart("alternative")

        # ==== Plain text ====
        desc_text = description.replace("<br>", "\n")
        text_body = f"Xin chào,\n\n{title}: {code}\n\n{desc_text}"
        if email_type in ["verify", "reset"]:
            text_body += "\n\nMã này chỉ có hiệu lực trong 5 phút."
        text_body += f"\n\n{footer_note.replace('<b>', '').replace('</b>', '')}\n\nTrân trọng,\nĐội ngũ Hỗ trợ"

        alternative_part.attach(MIMEText(text_body, "plain"))

        # ==== HTML ====
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height:1.6; background-color:#f9f9f9; padding:20px;">
            <div style="max-width:600px; margin:auto; background:#ffffff; padding:20px; border-radius:10px; box-shadow:0 2px 5px rgba(0,0,0,0.1);">
                <div style="text-align:center;">
                    <img src="cid:logo_image" alt="Company Logo" style="width:120px; height:120px; margin-bottom:20px;">
                </div>
                <p>Xin chào,</p>
                <p>{description}</p>
                {"<p style='font-size:20px; font-weight:bold; color:" + highlight_color + "; text-align:center; margin:20px 0;'>" + code + "</p>" if code else ""}
                {"<p style='text-align:center; font-size:12px; color:#555;'>(Mã này chỉ có hiệu lực trong <b>5 phút</b>)</p>" if email_type in ["verify", "reset"] else ""}
                <p style="margin-top:15px;">{footer_note}</p>
                <hr style="margin:30px 0; border:none; border-top:1px solid #eee;">
                <div style="text-align:center; color:#888; font-size:12px;">
                    <p>Trân trọng,<br><b>Đội ngũ Hỗ trợ Khách hàng</b></p>
                    <p>
                        <img src="https://cdn-icons-png.flaticon.com/512/732/732200.png" style="width:16px; vertical-align:middle;"> support@yourcompany.com <br>
                        <img src="https://cdn-icons-png.flaticon.com/512/724/724664.png" style="width:16px; vertical-align:middle;"> +84 123 456 789
                    </p>
                    <p style="font-size:11px; color:#aaa;">© 2025 Mini Arduino Agent. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        alternative_part.attach(MIMEText(html, "html"))
        message.attach(alternative_part)

        # ==== Gắn logo công ty ====
        with open(os.path.join(os.getcwd(), "backend/Server/logo/logo.png"), "rb") as img_file:
            img = MIMEImage(img_file.read())
            img.add_header("Content-ID", "<logo_image>")
            img.add_header("Content-Disposition", "inline", filename="logo.png")
            message.attach(img)

        # ==== Gửi email ====
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(self.SMTP_SERVER, self.SMTP_PORT, context=context) as server:
            server.login(self.SENDER_EMAIL, self.SENDER_PASSWORD)
            server.sendmail(self.SENDER_EMAIL, to_email, message.as_string())

    # ==== Public Methods ====
    #// Send Verify Email
    def send_verify_email(self, to_email: str, code: str):
        self._send_email(to_email, code, email_type="verify")

    #// Send Reset Pwd Email
    def send_reset_pwd_email(self, to_email: str, code: str):
        self._send_email(to_email, code, email_type="reset")

    #// Send Welcome Email
    def send_welcome_email(self, to_email: str):
        self._send_email(to_email, email_type="welcome")

    #// Send Password Changed Email
    def send_password_changed_email(self, to_email: str):
        self._send_email(to_email, email_type="password_changed")

    #// Send Invite Email
    def send_invite_email(self, to_email: str, invite_code: str):
        self._send_email(to_email, code=invite_code, email_type="invite")
