from aiogram.exceptions import TelegramBadRequest
import logging

logger = logging.getLogger(__name__)

async def safe_edit_text(message, text, **kwargs):
    """
    Safely edits a message's text or caption, suppressing common Telegram errors.
    If the message has media (photo, video, etc.), it uses edit_caption.
    """
    try:
        if message.text is not None:
            return await message.edit_text(text, **kwargs)
        else:
            # It's a media message (photo/video/etc)
            # Use edit_caption instead of edit_text
            return await message.edit_caption(caption=text, **kwargs)
    except TelegramBadRequest as e:
        if "message is not modified" in str(e):
            return message
        if "message to edit not found" in str(e):
            logger.warning(f"Message to edit not found: {e}")
            return None
        if "there is no text in the message to edit" in str(e):
            # Fallback in case the initial check failed for some reason
            try:
                return await message.edit_caption(caption=text, **kwargs)
            except Exception:
                raise e
        raise e
