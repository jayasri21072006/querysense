"""
Transactional email delivery service using Resend SDK.

Reads RESEND_API_KEY and EMAIL_FROM_ADDRESS from environment.
Falls back gracefully to console logging when credentials are absent.
"""

from __future__ import annotations

import os
from typing import Final

_RESEND_API_KEY: Final[str | None] = os.environ.get("RESEND_API_KEY")
_FROM_ADDRESS: Final[str] = os.environ.get("EMAIL_FROM_ADDRESS", "onboarding@resend.dev")

_SMTP_HOST: Final[str | None] = os.environ.get("SMTP_HOST")
_SMTP_PORT: Final[str | None] = os.environ.get("SMTP_PORT")
_SMTP_USERNAME: Final[str | None] = os.environ.get("SMTP_USERNAME")
_SMTP_PASSWORD: Final[str | None] = os.environ.get("SMTP_PASSWORD")
_SMTP_FROM: Final[str | None] = os.environ.get("SMTP_FROM") or _SMTP_USERNAME


def _build_otp_html(code: str) -> str:
    """Build a premium HTML email template for OTP delivery."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
    <body style="margin:0;padding:0;background:#070f1e;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#070f1e;padding:40px 0;">
        <tr><td align="center">
          <table role="presentation" width="480" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid rgba(255,255,255,0.06);border-radius:20px;overflow:hidden;">
            <!-- Header -->
            <tr>
              <td style="padding:32px 32px 0 32px;">
                <table width="100%" cellpadding="0" cellspacing="0">
                  <tr>
                    <td>
                      <span style="font-size:20px;font-weight:900;color:#ffffff;letter-spacing:-0.5px;">QuerySense</span>
                      <span style="font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:2px;display:block;margin-top:2px;">Secure Gateway</span>
                    </td>
                    <td align="right">
                      <span style="display:inline-block;background:rgba(14,165,233,0.1);border:1px solid rgba(14,165,233,0.2);color:#22d3ee;font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;padding:4px 12px;border-radius:999px;">
                        Secure
                      </span>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <!-- Divider -->
            <tr><td style="padding:20px 32px 0 32px;"><hr style="border:none;border-top:1px solid rgba(255,255,255,0.06);margin:0;"></td></tr>
            <!-- Body -->
            <tr>
              <td style="padding:28px 32px;">
                <p style="color:#e2e8f0;font-size:14px;line-height:1.6;margin:0 0 20px 0;">
                  You requested a verification code to access your QuerySense analytics workspace. Enter the code below to authenticate your session.
                </p>
                <!-- OTP Code Block -->
                <table width="100%" cellpadding="0" cellspacing="0">
                  <tr><td align="center" style="padding:12px 0;">
                    <div style="display:inline-block;background:#070f1e;border:2px solid rgba(14,165,233,0.3);border-radius:16px;padding:20px 48px;">
                      <span style="font-size:36px;font-weight:900;color:#22d3ee;letter-spacing:12px;font-family:'Courier New',monospace;">{code}</span>
                    </div>
                  </td></tr>
                </table>
                <p style="color:#94a3b8;font-size:12px;line-height:1.5;margin:20px 0 0 0;text-align:center;">
                  This code expires in <strong style="color:#e2e8f0;">5 minutes</strong>. Do not share it with anyone.
                </p>
              </td>
            </tr>
            <!-- Footer -->
            <tr>
              <td style="padding:0 32px 28px 32px;">
                <hr style="border:none;border-top:1px solid rgba(255,255,255,0.06);margin:0 0 16px 0;">
                <p style="color:#475569;font-size:10px;line-height:1.5;margin:0;text-align:center;">
                  If you did not request this code, please ignore this email.<br>
                  &copy; QuerySense &mdash; NLU Database Gateway
                </p>
              </td>
            </tr>
          </table>
        </td></tr>
      </table>
    </body>
    </html>
    """


def send_otp_via_smtp(to: str, code: str) -> bool:
    """Send OTP code to target email via configured SMTP server."""
    if not _SMTP_HOST or not _SMTP_USERNAME or not _SMTP_PASSWORD:
        return False

    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    from_addr = _SMTP_FROM or _SMTP_USERNAME
    msg = MIMEMultipart()
    msg["From"] = from_addr
    msg["To"] = to
    msg["Subject"] = f"QuerySense Verification Code: {code}"

    html_content = _build_otp_html(code)
    msg.attach(MIMEText(html_content, "html"))

    try:
        port = int(_SMTP_PORT) if _SMTP_PORT else 587
        server = smtplib.SMTP(_SMTP_HOST, port)
        server.starttls()
        server.login(_SMTP_USERNAME, _SMTP_PASSWORD)
        server.sendmail(from_addr, [to], msg.as_string())
        server.quit()
        print(f"[EMAIL] OTP delivered to {to} via SMTP ({_SMTP_HOST})")
        return True
    except Exception as exc:
        print(f"[EMAIL] Failed to send OTP email to {to} via SMTP: {exc}")
        return False


def send_otp_email(to: str, code: str) -> bool:
    """
    Dispatch a formatted OTP email to the target address via SMTP or Resend.

    Returns True if delivery succeeded, False if API credentials are missing
    or delivery failed (caller should fall back to console logging).
    """
    # 1. Try SMTP first if configured
    if _SMTP_HOST and _SMTP_USERNAME and _SMTP_PASSWORD:
        if send_otp_via_smtp(to, code):
            return True

    # 2. Try Resend if configured
    if _RESEND_API_KEY:
        try:
            import resend
            resend.api_key = _RESEND_API_KEY

            params: resend.Emails.SendParams = {
                "from": _FROM_ADDRESS,
                "to": [to],
                "subject": f"QuerySense Verification Code: {code}",
                "html": _build_otp_html(code),
            }

            response = resend.Emails.send(params)

            if response and isinstance(response, dict) and response.get("id"):
                print(f"[EMAIL] OTP delivered to {to} via Resend (message_id={response['id']})")
                return True

            print(f"[EMAIL] Resend returned unexpected response: {response}")
        except ImportError:
            print("[EMAIL] 'resend' package not installed.")
        except Exception as exc:
            print(f"[EMAIL] Failed to send OTP email to {to} via Resend: {exc}")

    return False
