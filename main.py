import asyncio
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Optional

import whisper
import yt_dlp
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, Message
from dotenv import load_dotenv


MAX_TELEGRAM_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_YOUTUBE_DURATION_SECONDS = 2 * 60 * 60  # 2 hours
YOUTUBE_LINK_RE = re.compile(
    r"(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[\w\-]+",
    flags=re.IGNORECASE,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("transcriber_bot")


_PROJECT_DIR = Path(__file__).resolve().parent
# Поддерживаем и `.env`, и `token.env` (порядок: сначала token.env, затем .env перезаписывает).
load_dotenv(_PROJECT_DIR / "token.env")
load_dotenv(_PROJECT_DIR / ".env", override=True)
BOT_TOKEN = (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не найден. Создайте рядом с main.py файл `.env` или `token.env` "
        "и добавьте строку: BOT_TOKEN=ваш_токен"
    )

# Fast model for CPU. Change to "medium" here if you need better accuracy.
WHISPER_MODEL_NAME = "small"
WHISPER_MODEL = whisper.load_model(WHISPER_MODEL_NAME)


def is_youtube_link(text: str) -> bool:
    return bool(YOUTUBE_LINK_RE.search(text.strip()))


def _download_youtube_audio(url: str, output_dir: Path) -> Path:
    output_template = str(output_dir / "%(title).80s-%(id)s.%(ext)s")
    ydl_opts_preview = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts_preview) as ydl:
        info = ydl.extract_info(url, download=False)
        duration = info.get("duration")
        if duration and duration > MAX_YOUTUBE_DURATION_SECONDS:
            raise ValueError(
                "Видео слишком длинное (больше 2 часов). "
                "Отправьте более короткое видео или файл."
            )

    ydl_opts_download = {
        "format": "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio",
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
    }

    with yt_dlp.YoutubeDL(ydl_opts_download) as ydl:
        info = ydl.extract_info(url, download=True)
        downloaded_path = Path(ydl.prepare_filename(info))
        if downloaded_path.exists():
            return downloaded_path

        fallback_candidates = sorted(output_dir.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not fallback_candidates:
            raise FileNotFoundError("Не удалось найти скачанный аудиофайл.")
        return fallback_candidates[0]


def _transcribe_to_text(input_audio_path: Path) -> str:
    result = WHISPER_MODEL.transcribe(str(input_audio_path), fp16=False)
    text = (result.get("text") or "").strip()
    if not text:
        raise ValueError("Whisper не вернул текст (пустой результат).")
    return text


async def process_audio_and_send(
    message: Message,
    audio_path: Path,
    output_name: str,
    send_started_message: bool = True,
) -> None:
    status: Optional[Message] = None
    if send_started_message:
        status = await message.answer("🔄 Начал обработку...")

    try:
        text = await asyncio.to_thread(_transcribe_to_text, audio_path)
        txt_path = audio_path.with_name(f"{output_name}.txt")
        txt_path.write_text(text, encoding="utf-8")

        await message.answer_document(
            FSInputFile(str(txt_path)),
            caption="✅ Готово! Отправляю транскрипцию.",
        )
    except Exception as exc:
        logger.exception("Transcription failed")
        await message.answer(
            "❌ Не удалось обработать аудио.\n"
            f"Причина: {exc}"
        )
    finally:
        if status is not None:
            try:
                await status.delete()
            except Exception:
                pass


bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Привет! Я бот для транскрибации аудио через Whisper.\n\n"
        "Что я умею:\n"
        "1) Прими ссылку на YouTube и скачаю аудио.\n"
        "2) Приму аудио/видео файл из Telegram (до 20 MB).\n\n"
        "После обработки отправлю `.txt` с текстом.\n"
        "Просто отправь ссылку или файл."
    )


@dp.message(F.text)
async def handle_text(message: Message) -> None:
    text = (message.text or "").strip()
    if not is_youtube_link(text):
        await message.answer("Пришлите корректную YouTube-ссылку или аудио/видео файл.")
        return

    with tempfile.TemporaryDirectory(prefix="yt_audio_") as temp_dir:
        temp_path = Path(temp_dir)
        status = await message.answer("🔄 Начал обработку...")
        try:
            audio_path = await asyncio.to_thread(_download_youtube_audio, text, temp_path)
        except yt_dlp.utils.DownloadError:
            await status.delete()
            await message.answer(
                "❌ Не удалось скачать аудио с YouTube. "
                "Проверьте ссылку"
            )
            return
        except ValueError as exc:
            await status.delete()
            await message.answer(f"❌ {exc}")
            return
        except Exception:
            logger.exception("YouTube processing failed")
            await status.delete()
            await message.answer(
                "❌ Ошибка при обработке YouTube-ссылки. "
                "Попробуйте позже."
            )
            return
        finally:
            try:
                await status.delete()
            except Exception:
                pass

        await process_audio_and_send(
            message,
            audio_path,
            output_name=audio_path.stem,
            send_started_message=False,
        )


@dp.message(F.audio | F.voice | F.video | F.document)
async def handle_files(message: Message) -> None:
    tg_file = message.audio or message.voice or message.video or message.document
    if tg_file is None:
        await message.answer("❌ Не удалось определить файл.")
        return

    file_size = tg_file.file_size or 0
    if file_size > MAX_TELEGRAM_FILE_SIZE:
        await message.answer("❌ Файл больше 20 MB. Отправьте файл поменьше.")
        return

    with tempfile.TemporaryDirectory(prefix="tg_media_") as temp_dir:
        temp_path = Path(temp_dir)
        original_name = getattr(tg_file, "file_name", None) or f"media_{tg_file.file_id}"
        safe_stem = Path(original_name).stem[:100] or "transcription"
        extension = Path(original_name).suffix or ".ogg"
        local_path = temp_path / f"{safe_stem}{extension}"

        status = await message.answer("🔄 Начал обработку...")
        try:
            await bot.download(tg_file, destination=local_path)
            await status.delete()
            await process_audio_and_send(message, local_path, output_name=safe_stem)
        except Exception:
            logger.exception("Telegram file processing failed")
            try:
                await status.delete()
            except Exception:
                pass
            await message.answer(
                "❌ Не удалось обработать файл. "
                "Проверьте формат и попробуйте снова."
            )


async def main() -> None:
    logger.info("Bot started with model: %s", WHISPER_MODEL_NAME)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")