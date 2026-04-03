# Telegram Whisper Transcriber Bot

**Язык:** Русский · [English](README.en.md)

Асинхронный Telegram-бот на `aiogram 3.x`, который:
- принимает YouTube-ссылки и скачивает аудио через `yt-dlp`;
- принимает аудио/видео файлы из Telegram (до 20 MB);
- транскрибирует речь через OpenAI Whisper;
- отправляет результат пользователю в `.txt`.

## 1) Подготовка

### Python
Рекомендуется Python `3.10+`.

### ffmpeg (обязательно)
Whisper и часть сценариев `yt-dlp` требуют `ffmpeg`.

#### Windows
1. Скачайте сборку ffmpeg: [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)
2. Распакуйте архив.
3. Добавьте путь к папке `bin` (например `C:\ffmpeg\bin`) в `PATH`.
4. Проверьте:
   ```powershell
   ffmpeg -version
   ```

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install -y ffmpeg
```

#### macOS
```bash
brew install ffmpeg
```

## 2) Установка зависимостей

```bash
pip install -r requirements.txt
```

> Примечание: `openai-whisper` использует `torch`. Если установка `torch` не пройдет автоматически, установите его отдельно по инструкции: [https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/)

## 3) Создание бота через BotFather

1. Откройте Telegram и найдите официального бота [**@BotFather**](https://t.me/BotFather).
2. Нажмите **Start** или отправьте команду `/start`.
3. Создайте нового бота командой `/newbot`.
4. BotFather попросит **имя бота** (то, что видят пользователи в списке чатов, например `My Transcriber`) — отправьте любое название.
5. Затем нужен **username бота**: он должен быть уникальным и **заканчиваться на `bot`**, например `my_transcriber_bot` или `MyTranscriberBot`.
6. BotFather пришлёт сообщение с **токеном** вида `123456789:AAH...` — это секретный ключ API. **Никому его не показывайте** и не публикуйте в репозитории.
7. Скопируйте токен и переходите к следующему разделу — его нужно вписать в `.env` или `token.env`.

Если токен утёк или его нужно заменить: в чате с @BotFather используйте `/mybots` → выберите бота → **API Token** → **Revoke current token**, затем вставьте новый токен в конфиг.

## 4) Настройка токена

1. Скопируйте шаблон в `.env`:
   - Linux / macOS:
     ```bash
     cp .env.example .env
     ```
   - Windows (PowerShell), из папки проекта:
     ```powershell
     Copy-Item .env.example .env
     ```
2. Откройте `.env` в редакторе и укажите токен:
   ```env
   BOT_TOKEN=ваш_токен_от_BotFather
   ```
3. Альтернатива: положите тот же ключ в `token.env` в той же папке, что и `main.py` (удобно, если так уже настроено). Если есть оба файла, значения из `.env` имеют приоритет.

## 5) Запуск

```bash
python main.py
```

## 6) Использование

- Отправьте `/start`, чтобы получить инструкцию.
- Отправьте YouTube-ссылку (например `https://youtu.be/...`).
- Или отправьте аудио/видео файл до 20 MB.
- Бот отвечает:
  - `🔄 Начал обработку...`
  - затем присылает `.txt` с транскрипцией или сообщение об ошибке.

## Настройка модели Whisper

В файле `main.py` измените:
```python
WHISPER_MODEL_NAME = "small"
```

Можно переключить на:
- `"base"` - быстрее, но обычно менее точно;
- `"small"` - баланс скорости и качества;
- `"medium"` - точнее, но заметно тяжелее для CPU.
