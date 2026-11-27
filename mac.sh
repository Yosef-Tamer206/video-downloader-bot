#!/bin/bash
# Joe.load bot launcher for macOS
set -e
D="$HOME/.joeload"; mkdir -p "$D"; cd "$D"
R=https://raw.githubusercontent.com/Yosef-Tamer206/video-downloader-bot/main
curl -fsSL "$R/bot.py" -o bot.py
if ! command -v python3 >/dev/null; then echo "Python3 مش موجود. اكتب xcode-select --install وبعدين شغل الأمر تاني."; exit 1; fi
[ -d venv ] || python3 -m venv venv
./venv/bin/pip install -q -U yt-dlp requests
if [ ! -s token ]; then
  printf "الصق توكن البوت هنا (مش هيظهر وانت بتلصق) ثم Enter: "
  read -s T </dev/tty; echo
  printf %s "$T" > token; chmod 600 token
fi
export JOELOAD_DIR="$D"
echo "البوت شغال. سيب النافذة مفتوحة. للإيقاف: Ctrl+C"
while true; do caffeinate -i ./venv/bin/python bot.py || true; sleep 3; done
