"""Telegram Bot API client.

Implements the Telegram Bot API Integration Layer as defined in the
API Design Specification (Section 4). Handles webhook reception,
message sending, and voice file download.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import httpx

from libs.shared.config import get_settings
from libs.shared.exceptions import (
    ExternalServiceError,
    RateLimitExceededError,
    TelegramAPIError,
)

logger = logging.getLogger(__name__)
settings = get_settings()



class TelegramClient:
    """Async client for the Telegram Bot API.

    Handles all communication with Telegram servers, including:
    - Sending messages, typing indicators, keyboards
    - Downloading voice message files
    - Managing webhook configuration
    - Automatic rate limit handling
    """

    BASE_URL: str = settings.TELEGRAM_API_BASE_URL

    def __init__(self, bot_token: Optional[str] = None):
        self.bot_token = bot_token or settings.TELEGRAM_BOT_TOKEN
        self.api_url = f"{self.BASE_URL}{self.bot_token}"
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            base_url=self.api_url,
            timeout=httpx.Timeout(30.0, connect=10.0),
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.api_url,
                timeout=httpx.Timeout(30.0, connect=10.0),
            )
        return self._client

    # ─── Message Methods ─────────────────────────────────────────────────

    async def send_message(
        self,
        chat_id: int,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[dict] = None,
        disable_notification: bool = False,
    ) -> dict[str, Any]:
        """Send a text message to a Telegram chat.

        Args:
            chat_id: Telegram chat ID.
            text: Message text (max 4096 characters).
            parse_mode: 'HTML', 'Markdown', or None.
            reply_markup: Inline keyboard markup.
            disable_notification: Send silently.

        Returns:
            Telegram API response.

        Raises:
            TelegramRateLimitError: If rate limited.
            TelegramError: On other API errors.
        """
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_notification": disable_notification,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup

        return await self._call_api("sendMessage", payload)

    async def send_typing(self, chat_id: int) -> dict[str, Any]:
        """Send typing indicator to show the bot is processing.

        Args:
            chat_id: Telegram chat ID.
        """
        return await self._call_api("sendChatAction", {
            "chat_id": chat_id,
            "action": "typing",
        })

    async def send_voice_action(self, chat_id: int) -> dict[str, Any]:
        """Send 'record voice' action indicator."""
        return await self._call_api("sendChatAction", {
            "chat_id": chat_id,
            "action": "record_voice",
        })

    async def edit_message_text(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[dict] = None,
    ) -> dict[str, Any]:
        """Edit an existing message."""
        payload = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": parse_mode,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return await self._call_api("editMessageText", payload)

    async def delete_message(
        self, chat_id: int, message_id: int
    ) -> dict[str, Any]:
        """Delete a message."""
        return await self._call_api("deleteMessage", {
            "chat_id": chat_id,
            "message_id": message_id,
        })

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: Optional[str] = None,
        show_alert: bool = False,
    ) -> dict[str, Any]:
        """Answer a callback query from an inline button."""
        payload = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text
            payload["show_alert"] = show_alert
        return await self._call_api("answerCallbackQuery", payload)

    # ─── File Methods ────────────────────────────────────────────────────

    async def get_file_url(self, file_id: str) -> str:
        """Get the download URL for a Telegram file.

        Args:
            file_id: Telegram file ID.

        Returns:
            Full download URL for the file.

        Raises:
            TelegramError: If the file path cannot be retrieved.
        """
        response = await self._call_api("getFile", {"file_id": file_id})
        file_path = response["result"]["file_path"]
        return f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"

    async def download_file(self, file_id: str) -> bytes:
        """Download a file from Telegram (e.g., voice message).

        Args:
            file_id: Telegram file ID.

        Returns:
            Raw file bytes.
        """
        file_url = await self.get_file_url(file_id)
        response = await self.client.get(file_url)
        response.raise_for_status()
        return response.content

    # ─── Webhook Methods ─────────────────────────────────────────────────

    async def set_webhook(
        self,
        url: str,
        secret_token: Optional[str] = None,
        max_connections: int = 40,
        allowed_updates: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Set the webhook URL for the bot."""
        payload = {
            "url": url,
            "max_connections": max_connections,
        }
        if secret_token:
            payload["secret_token"] = secret_token
        if allowed_updates:
            payload["allowed_updates"] = allowed_updates
        return await self._call_api("setWebhook", payload)

    async def delete_webhook(self) -> dict[str, Any]:
        """Remove the webhook integration."""
        return await self._call_api("deleteWebhook", {})

    async def get_webhook_info(self) -> dict[str, Any]:
        """Get current webhook status."""
        return await self._call_api("getWebhookInfo", {})

    # ─── Internal API Call ───────────────────────────────────────────────

    async def _call_api(
        self, method: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Make an API call to the Telegram Bot API with error handling.

        Args:
            method: Telegram API method name (e.g., 'sendMessage').
            payload: Request payload.

        Returns:
            Parsed API response.

        Raises:
            TelegramRateLimitError: On 429 response.
            TelegramError: On other API errors.
        """
        url = f"{self.api_url}/{method}"

        for attempt in range(3):
            try:
                response = await self.client.post(url, json=payload)
                data = response.json()

                if response.status_code == 429:
                    retry_after = data.get("parameters", {}).get("retry_after", 10)
                    if attempt < 2:
                        logger.warning(
                            "Telegram rate limited. Retrying in %ds (attempt %d/3)",
                            retry_after, attempt + 1,
                        )
                        import asyncio
                        await asyncio.sleep(retry_after)
                        continue
                    raise RateLimitExceededError(
                        retry_after=retry_after,
                        details=f"Rate limited by Telegram API: {data.get('description', '')}",
                    )

                if not data.get("ok"):
                    error_code = data.get("error_code", 500)
                    description = data.get("description", "Unknown error")

                    if error_code == 403:
                        logger.warning("Bot blocked by user: %s", description)
                    elif error_code == 400:
                        logger.warning("Bad request: %s", description)

                    raise TelegramAPIError(
                        telegram_error_code=error_code,
                        message=description,
                    )

                return data

            except httpx.TimeoutException:
                if attempt < 2:
                    logger.warning(
                        "Telegram API timeout (attempt %d/3). Retrying...",
                        attempt + 1,
                    )
                    import asyncio
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise ExternalServiceError(
                    details="Telegram API timeout after 3 attempts",
                ) from None

            except httpx.HTTPError as e:
                if attempt < 2:
                    logger.warning(
                        "Telegram HTTP error: %s (attempt %d/3). Retrying...",
                        str(e), attempt + 1,
                    )
                    import asyncio
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise ExternalServiceError(
                    details=f"Telegram API error: {e!s}",
                ) from e

        raise ExternalServiceError(
            details="Max retries exceeded for Telegram API call",
        )
