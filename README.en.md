# Telegram Whisper Transcriber Bot

**Language:** [Русский](README.md) · English

An asynchronous Telegram bot built with `aiogram 3.x` that:
- accepts YouTube links and downloads audio via `yt-dlp`;
- accepts audio/video files from Telegram (up to 20 MB);
- transcribes speech with OpenAI Whisper;
- sends the result to the user as a `.txt` file.

## 1) Prerequisites

### Python
Python `3.10+` is recommended.

### ffmpeg (required)
Whisper and some `yt-dlp` flows need `ffmpeg`.

#### Windows
1. Download ffmpeg: [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)
2. Extract the archive.
3. Add the `bin` folder to `PATH` (e.g. `C:\ffmpeg\bin`).
4. Verify:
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

## 2) Install dependencies

```bash
pip install -r requirements.txt
```

> Note: `openai-whisper` depends on `torch`. If `torch` fails to install automatically, follow: [https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/)

## 3) Create a bot with BotFather

1. Open Telegram and open the official [**@BotFather**](https://t.me/BotFather) bot.
2. Tap **Start** or send `/start`.
3. Create a new bot with `/newbot`.
4. BotFather asks for a **display name** (what users see in their chat list, e.g. `My Transcriber`) — send any name you like.
5. Then choose a **username**: it must be unique and **end with `bot`**, e.g. `my_transcriber_bot` or `MyTranscriberBot`.
6. BotFather replies with an **API token** like `123456789:AAH...` — this is a secret. **Do not share it** or commit it to a repository.
7. Copy the token and continue to the next section — you will put it in `.env` or `token.env`.

If a token is leaked or you need a new one: in @BotFather use `/mybots` → pick your bot → **API Token** → **Revoke current token**, then update your config with the new token.

## 4) Configure the token

1. Copy the example file to `.env`:
   - Linux / macOS:
     ```bash
     cp .env.example .env
     ```
   - Windows (PowerShell), from the project folder:
     ```powershell
     Copy-Item .env.example .env
     ```
2. Open `.env` and set your token:
   ```env
   BOT_TOKEN=your_token_from_BotFather
   ```
3. Alternatively, put the same value in `token.env` next to `main.py`. If both files exist, `.env` takes precedence.

## 5) Run

```bash
python main.py
```

## 6) Usage

- Send `/start` for instructions.
- Send a YouTube link (e.g. `https://youtu.be/...`).
- Or send an audio/video file up to 20 MB.
- The bot replies with:
  - `🔄 Начал обработку...`
  - then a `.txt` transcript or an error message.

## Whisper model settings

In `main.py`, change:
```python
WHISPER_MODEL_NAME = "small"
```

You can switch to:
- `"base"` — faster, usually less accurate;
- `"small"` — balance of speed and quality;
- `"medium"` — more accurate, much heavier on CPU.
