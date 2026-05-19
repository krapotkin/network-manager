"""Email channel implementation using IMAP polling + SMTP replies."""

import asyncio
import html
import imaplib
import logging
import re
import smtplib
import ssl
from datetime import date
from email import policy
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.parser import BytesParser
from email.utils import parseaddr

from app.config import EmailConfig

logger = logging.getLogger(__name__)


class EmailChannel:
    """
    Email channel for receiving commands via IMAP and sending responses via SMTP.
    
    Inspired by nanobot/channels/email.py pattern.
    """

    _IMAP_MONTHS = (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    )
    _IMAP_RECONNECT_MARKERS = (
        "disconnected for inactivity",
        "eof occurred in violation of protocol",
        "socket error",
        "connection reset",
        "broken pipe",
        "bye",
    )

    def __init__(
        self,
        config: EmailConfig,
        command_handler: callable,
    ):
        """
        Initialize email channel.
        
        Args:
            config: Email configuration.
            command_handler: Async callable(sender, command, args) -> response_text.
        """
        self.config = config
        self.command_handler = command_handler
        self._running = False
        self._last_subject_by_sender: dict[str, str] = {}
        self._last_message_id_by_sender: dict[str, str] = {}
        self._processed_uids: set[str] = set()
        self._MAX_PROCESSED_UIDS = 100000

    async def start(self) -> None:
        """Start polling IMAP for inbound emails."""
        if not self.config.enabled:
            logger.info("Email channel is disabled")
            return

        if not self.config.consent_granted:
            logger.warning(
                "Email channel disabled: consent_granted is false. "
                "Set consent_granted=true after explicit permission."
            )
            return

        if not self._validate_config():
            return

        self._running = True
        logger.info("Starting Email channel (IMAP polling mode)...")

        poll_seconds = max(5, self.config.poll_interval_seconds)
        while self._running:
            try:
                messages = await asyncio.to_thread(self._fetch_new_messages)
                for msg in messages:
                    sender = msg["sender"]
                    subject = msg.get("subject", "")
                    message_id = msg.get("message_id", "")

                    if subject:
                        self._last_subject_by_sender[sender] = subject
                    if message_id:
                        self._last_message_id_by_sender[sender] = message_id

                    # Extract command from email
                    command = self._extract_command(subject, msg["body"])
                    if command:
                        response = await self.command_handler(sender, command, msg["body"])
                        if response:
                            await self.reply(sender, response, subject)
            except Exception as e:
                logger.error("Email polling error: %s", e)

            await asyncio.sleep(poll_seconds)

    async def stop(self) -> None:
        """Stop polling loop."""
        self._running = False

    async def reply(self, to_addr: str, content: str, base_subject: str = "") -> None:
        """Send email reply."""
        if not self.config.smtp_host:
            logger.warning("SMTP host not configured")
            return

        subject = self._reply_subject(base_subject)
        email_msg = EmailMessage()
        email_msg["From"] = self.config.from_address or self.config.smtp_username
        email_msg["To"] = to_addr
        email_msg["Subject"] = subject
        email_msg.set_content(content)

        in_reply_to = self._last_message_id_by_sender.get(to_addr)
        if in_reply_to:
            email_msg["In-Reply-To"] = in_reply_to
            email_msg["References"] = in_reply_to

        try:
            await asyncio.to_thread(self._smtp_send, email_msg)
            logger.info("Reply sent to %s", to_addr)
        except Exception as e:
            logger.error("Error sending email reply to %s: %s", to_addr, e)

    def _extract_command(self, subject: str, body: str) -> str:
        """Extract command from email subject or body."""
        # Check subject first
        cmd = subject.strip().lower()
        if cmd in ("status", "help"):
            return cmd

        # Check body (first line)
        lines = body.strip().split("\n")
        if lines:
            cmd = lines[0].strip().lower()
            if cmd.startswith(("status", "wake", "shutdown", "help")):
                return cmd

        return ""

    def _smtp_send(self, msg: EmailMessage) -> None:
        timeout = 30
        if self.config.smtp_use_ssl:
            with smtplib.SMTP_SSL(
                self.config.smtp_host,
                self.config.smtp_port,
                timeout=timeout,
            ) as smtp:
                smtp.login(self.config.smtp_username, self.config.smtp_password)
                smtp.send_message(msg)
            return

        with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=timeout) as smtp:
            if self.config.smtp_use_tls:
                smtp.starttls(context=ssl.create_default_context())
            smtp.login(self.config.smtp_username, self.config.smtp_password)
            smtp.send_message(msg)

    def _fetch_new_messages(self) -> list[dict]:
        """Poll IMAP and return parsed unread messages."""
        messages = []
        mailbox = self.config.imap_mailbox or "INBOX"

        client = imaplib.IMAP4_SSL(
            self.config.imap_host, self.config.imap_port
        ) if self.config.imap_use_ssl else imaplib.IMAP4(
            self.config.imap_host, self.config.imap_port
        )

        try:
            client.login(self.config.imap_username, self.config.imap_password)
            client.select(mailbox)

            status, data = client.search(None, "UNSEEN")
            if status != "OK" or not data or not data[0]:
                return messages

            ids = data[0].split()
            for imap_id in ids:
                status, fetched = client.fetch(imap_id, "(BODY.PEEK[] UID)")
                if status != "OK" or not fetched:
                    continue

                raw_bytes = self._extract_message_bytes(fetched)
                if raw_bytes is None:
                    continue

                uid = self._extract_uid(fetched)
                if uid and uid in self._processed_uids:
                    continue

                parsed = BytesParser(policy=policy.default).parsebytes(raw_bytes)
                sender = parseaddr(parsed.get("From", ""))[1].strip().lower()

                # Check allow_from list
                if self.config.allow_from:
                    if sender not in [a.lower() for a in self.config.allow_from]:
                        logger.info("Ignoring email from non-allowed sender: %s", sender)
                        continue

                subject = self._decode_header_value(parsed.get("Subject", ""))
                message_id = parsed.get("Message-ID", "").strip()
                body = self._extract_text_body(parsed)

                if not body:
                    body = "(empty email body)"

                body = body[:self.config.max_body_chars]

                messages.append({
                    "sender": sender,
                    "subject": subject,
                    "message_id": message_id,
                    "body": body,
                    "uid": uid or "",
                })

                if uid:
                    self._processed_uids.add(uid)
                    if len(self._processed_uids) > self._MAX_PROCESSED_UIDS:
                        self._processed_uids = set(
                            list(self._processed_uids)[len(self._processed_uids) // 2:]
                        )

                if self.config.mark_seen:
                    client.store(imap_id, "+FLAGS", "\\Seen")

        finally:
            try:
                client.logout()
            except Exception:
                pass

        return messages

    def _validate_config(self) -> bool:
        missing = []
        if not self.config.imap_host:
            missing.append("imap_host")
        if not self.config.imap_username:
            missing.append("imap_username")
        if not self.config.imap_password:
            missing.append("imap_password")
        if not self.config.smtp_host:
            missing.append("smtp_host")
        if not self.config.smtp_username:
            missing.append("smtp_username")
        if not self.config.smtp_password:
            missing.append("smtp_password")

        if missing:
            logger.error("Email not configured, missing: %s", ", ".join(missing))
            return False
        return True

    # ── Helpers ──

    @staticmethod
    def _extract_message_bytes(fetched: list) -> bytes | None:
        for item in fetched:
            if isinstance(item, tuple) and len(item) >= 2 and isinstance(item[1], (bytes, bytearray)):
                return bytes(item[1])
        return None

    @staticmethod
    def _extract_uid(fetched: list) -> str:
        for item in fetched:
            if isinstance(item, tuple) and item and isinstance(item[0], (bytes, bytearray)):
                head = bytes(item[0]).decode("utf-8", errors="ignore")
                m = re.search(r"UID\s+(\d+)", head)
                if m:
                    return m.group(1)
        return ""

    @staticmethod
    def _decode_header_value(value: str) -> str:
        if not value:
            return ""
        try:
            return str(make_header(decode_header(value)))
        except Exception:
            return value

    @classmethod
    def _extract_text_body(cls, msg) -> str:
        if msg.is_multipart():
            plain_parts: list[str] = []
            html_parts: list[str] = []
            for part in msg.walk():
                if part.get_content_disposition() == "attachment":
                    continue
                content_type = part.get_content_type()
                try:
                    payload = part.get_content()
                except Exception:
                    payload_bytes = part.get_payload(decode=True) or b""
                    charset = part.get_content_charset() or "utf-8"
                    payload = payload_bytes.decode(charset, errors="replace")
                if not isinstance(payload, str):
                    continue
                if content_type == "text/plain":
                    plain_parts.append(payload)
                elif content_type == "text/html":
                    html_parts.append(payload)
            if plain_parts:
                return "\n\n".join(plain_parts).strip()
            if html_parts:
                return cls._html_to_text("\n\n".join(html_parts)).strip()
            return ""

        try:
            payload = msg.get_content()
        except Exception:
            payload_bytes = msg.get_payload(decode=True) or b""
            charset = msg.get_content_charset() or "utf-8"
            payload = payload_bytes.decode(charset, errors="replace")
        if not isinstance(payload, str):
            return ""
        if msg.get_content_type() == "text/html":
            return cls._html_to_text(payload).strip()
        return payload.strip()

    @staticmethod
    def _html_to_text(raw_html: str) -> str:
        text = re.sub(r"<\s*br\s*/?>", "\n", raw_html, flags=re.IGNORECASE)
        text = re.sub(r"<\s*/\s*p\s*>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", "", text)
        return html.unescape(text)

    def _reply_subject(self, base_subject: str) -> str:
        subject = (base_subject or "").strip() or "Network Manager"
        prefix = self.config.subject_prefix or "Re: "
        if subject.lower().startswith("re:"):
            return subject
        return f"{prefix}{subject}"
