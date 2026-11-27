import os, re, time, glob, shutil, tempfile, threading, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
import yt_dlp

DDIR = os.environ.get("JOELOAD_DIR", "")
def _rd(name):
    try:
        return open(os.path.join(DDIR, name)).read().strip()
    except Exception:
        return ""
TOKEN = os.environ.get("BOT_TOKEN") or _rd("token")
OWNER = int(os.environ.get("OWNER_ID") or _rd("owner") or 0)  # 0 = first /start claims the bot
API = f"https://api.telegram.org/bot{TOKEN}"
LIMIT = 49 * 1024 * 1024
URL_RE = re.compile(r"https?://\S+")
PUBLIC_LIMIT = int(os.environ.get("PUBLIC_LIMIT_PER_HOUR", "5"))  # downloads per hour for non-owner users
_hits = {}
_hits_lock = threading.Lock()
_slots = threading.Semaphore(int(os.environ.get("MAX_PARALLEL", "2")))

def allowed(uid):
    """Owner is unlimited. Everyone else gets PUBLIC_LIMIT downloads per rolling hour."""
    if uid == OWNER:
        return True
    now = time.time()
    with _hits_lock:
        h = [t for t in _hits.get(uid, []) if now - t < 3600]
        if len(h) >= PUBLIC_LIMIT:
            _hits[uid] = h
            return False
        h.append(now); _hits[uid] = h
    return True

def tg(method, **kw):
    return requests.post(f"{API}/{method}", data=kw, timeout=60).json()

def send(chat, text):
    tg("sendMessage", chat_id=chat, text=text)

def download(url, tmp, audio=False):
    opts = {
        "outtmpl": os.path.join(tmp, "%(title).60B.%(ext)s"),
        "noplaylist": True, "quiet": True, "no_warnings": True,
        "format": "bestaudio[ext=m4a][filesize<49M]/bestaudio[ext=m4a]/bestaudio" if audio else
                  "best[filesize<49M][ext=mp4]/best[filesize_approx<49M][ext=mp4]/worst[ext=mp4]/best[height<=480]/worst",
        "max_filesize": LIMIT, "socket_timeout": 30,
    }
    cf = os.environ.get("COOKIES_FILE")
    if cf and os.path.exists(cf):
        opts["cookiefile"] = cf
    with yt_dlp.YoutubeDL(opts) as y:
        y.extract_info(url, download=True)
    files = glob.glob(os.path.join(tmp, "*"))
    return files[0] if files else None

def handle(msg):
    global OWNER
    chat = msg["chat"]["id"]; uid = msg["from"]["id"]
    if not OWNER and msg.get("text", "").startswith("/start"):
        OWNER = uid
        if DDIR:
            try: open(os.path.join(DDIR, "owner"), "w").write(str(uid))
            except Exception: pass
        print("OWNER claimed uid=%s" % uid, flush=True)
    print("MSG from uid=%s username=%s" % (uid, msg["from"].get("username")), flush=True)
    text = msg.get("text", "")
    if text.startswith("/start") or text.startswith("/help"):
        return send(chat, f"أهلا! ابعتلي لينك فيديو من يوتيوب، تيك توك، انستجرام، فيسبوك، تويتر وغيرهم وأنزله لك.\nلتحميل صوت بس ابعت: mp3 ثم اللينك.\nالحد الأقصى 50MB، و{PUBLIC_LIMIT} تحميلات في الساعة.")
    m = URL_RE.search(text)
    if not m:
        return send(chat, "ابعتلي لينك فيديو.")
    if not allowed(uid):
        return send(chat, "وصلت للحد: %d تحميلات في الساعة. جرب بعد شوية." % PUBLIC_LIMIT)
    audio = text.lower().startswith(("mp3", "audio", "صوت"))
    send(chat, "جاري التحميل...")
    tmp = tempfile.mkdtemp()
    try:
        with _slots:
            f = download(m.group(0), tmp, audio)
        if not f:
            return send(chat, "ملقتش فيديو في اللينك ده.")
        if os.path.getsize(f) > LIMIT:
            return send(chat, "الملف أكبر من 50MB، تليجرام مش بيسمح. جرب فيديو أقصر.")
        method, field = ("sendAudio", "audio") if audio else ("sendVideo", "video")
        with open(f, "rb") as fh:
            r = requests.post(f"{API}/{method}", data={"chat_id": chat, "supports_streaming": "true"},
                              files={field: fh}, timeout=300).json()
        if not r.get("ok"):
            send(chat, "فشل الرفع: " + str(r.get("description"))[:150])
    except Exception as e:
        send(chat, "معرفتش أحمل اللينك ده (" + str(e)[:150] + "). ممكن الموقع حاظر السيرفر أو الفيديو خاص.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass

def serve():
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), H).serve_forever()

def main():
    if os.environ.get("PORT"):
        threading.Thread(target=serve, daemon=True).start()
    try:
        print("BOT_STARTED username=@%s" % tg("getMe").get("result", {}).get("username"), flush=True)
    except Exception as e:
        print("getMe failed", e, flush=True)
    offset = None; seen = set()
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=45)
            j = r.json()
            if not j.get("ok"):
                time.sleep(5 if r.status_code == 409 else 3); continue
            for u in j["result"]:
                offset = u["update_id"] + 1
                if u["update_id"] in seen: continue
                seen.add(u["update_id"])
                if "message" in u:
                    threading.Thread(target=handle, args=(u["message"],), daemon=True).start()
        except Exception:
            time.sleep(3)

if __name__ == "__main__":
    main()
