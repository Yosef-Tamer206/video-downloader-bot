# Joe.load - Telegram Video Downloader Bot

A Telegram bot that takes a link and sends back the video or audio file, built on yt-dlp. Hosted on Render, with a one-command launcher for macOS.

## Features

- Send a link and get the media back in the chat
- Files up to 49 MB, the Telegram bot upload limit
- Owner downloads are unlimited; everyone else gets 5 downloads per rolling hour
- Up to 2 downloads in parallel
- A small built-in HTTP server answers Render's health check, and a GitHub Actions job pings it every 5 minutes so the free instance stays awake

## Tech Stack

- Python 3, yt-dlp, requests
- Render for hosting, GitHub Actions for the keepalive ping

## Project Structure

```
bot.py              the whole bot
requirements.txt    yt-dlp and requests
mac.sh              one-command installer and launcher for macOS
.github/workflows/keepalive.yml   pings the Render URL every 5 minutes
```

## Run Locally

```bash
git clone https://github.com/Yosef-Tamer206/video-downloader-bot.git
cd video-downloader-bot
pip install -r requirements.txt
BOT_TOKEN=your-token python3 bot.py
```

Or run `./mac.sh` on macOS: it installs everything under `~/.joeload`, asks for the token once and starts the bot.

## Notes

- The limits (`PUBLIC_LIMIT_PER_HOUR`, `MAX_PARALLEL`) can be changed with environment variables.
- The bot only downloads what the link points to; nothing is stored after the file is sent.
