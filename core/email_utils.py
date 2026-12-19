from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
import asyncio
from core.config import Config


SUPPORT_DESK_EMAILS = Config.SUPPORT_DESK_EMAILS

from utils.logger import logger


async def send_guardrail_violation_email(
    *,
    agent_key: str,
    context: str,
):
    """
    Send an email alert when harmful or non-compatible guardrail rules are detected.
    This is triggered during guardrail compilation and should stop the system.
    """

    sendgrid_key = Config.SENDGRID_API_KEY
    sendgrid_mail_from = Config.SENDGRID_EMAIL_FROM

    if not sendgrid_key:
        print("SendGrid API key missing in environment.")
        logger.error("SendGrid API key missing in environment.")
        return

    if not sendgrid_mail_from:
        print("SENDGRID_EMAIL_FROM not configured.")
        logger.error("SENDGRID_EMAIL_FROM not configured.")
        return

    if not SUPPORT_DESK_EMAILS:
        print("No SUPPORT_DESK_EMAILS configured.")
        logger.error("No SUPPORT_DESK_EMAILS configured.")
        return

    subject = "[ALERT] Harmful or Non-Compatible Guardrail Rules Detected"

    # --- HTML body ---
    html_content = f"""
    <div style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
        <h2 style="color:#d9534f;">🚨 Guardrail Safety Violation Detected</h2>

        <p>
            The guardrail compiler has detected <b>harmful or non-compatible rules</b>
            during the compilation process.
        </p>

        <hr>

        <p><b>Affected Agent:</b></p>
        <pre style="background:#f5f5f5; padding:10px; border-radius:5px;">
{agent_key}
        </pre>

        <p><b>Violation Details:</b></p>
        <pre style="background:#fff4e6; padding:12px; border-radius:5px; color:#663c00; white-space:pre-wrap;">
{context}
        </pre>

        <hr>

        <p>
            As a safety measure, the <b>guardrail compilation process was terminated</b>
            and no executable guardrail code was generated for this agent.
        </p>

        <p>
            Please review the guardrail rules and ensure they comply with:
        </p>
        <ul>
            <li>State contract constraints</li>
            <li>No side effects (no DB writes, no file/network access)</li>
            <li>No unsafe or harmful instructions</li>
            <li>Agent-only responsibilities (no UI loops or logging)</li>
        </ul>

        <p style="color:#999;">
            This is an automated safety notification from the Shopping Workflow Guardrail Compiler.
        </p>
    </div>
    """

    def send_sync():
        """Send synchronously inside a thread (SendGrid SDK is blocking)."""
        sg = SendGridAPIClient(sendgrid_key)
        for admin_email in SUPPORT_DESK_EMAILS:
            try:
                message = Mail(
                    from_email=sendgrid_mail_from,
                    to_emails=admin_email,
                    subject=subject,
                    html_content=html_content,
                )
                response = sg.send(message)
                logger.info(
                    f"📧 Guardrail alert email sent to {admin_email} "
                    f"(status {response.status_code})"
                )
            except Exception as e:
                print(f"Failed to send email to {admin_email}: {e}")
                logger.error(f"Failed to send email to {admin_email}: {e}")

    await asyncio.to_thread(send_sync)
