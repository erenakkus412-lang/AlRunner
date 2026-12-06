#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AlExecutor v2  -  Tamamen yerel çalışan yapay zeka sohbet uygulaması.

  python AlExecutor.py            -> tarayıcıda açılır (http://127.0.0.1:8765)
  python AlExecutor.py --cli      -> terminalde sohbet
  python AlExecutor.py --demo     -> model yüklemeden arayüzü dene
"""
import argparse
import glob
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

VERSION = "2.0"
FROZEN = getattr(sys, "frozen", False)
BASE = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
RES = getattr(sys, "_MEIPASS", BASE)  # ui.html burada aranır
CHAT_DIR = os.path.join(BASE, "chats")
CONFIG_PATH = os.path.join(BASE, "config.json")

PRESETS = [
    {"id": "genel", "name": "🤖 Genel Asistan",
     "prompt": "Sen yardımsever, dürüst ve kısa cevap veren bir yapay zeka asistanısın. Kullanıcı hangi dilde yazarsa o dilde cevap ver."},
    {"id": "kod", "name": "💻 Kod Uzmanı",
     "prompt": "Sen uzman bir yazılımcısın. Temiz, çalışan ve açıklamalı kod yaz. Kodu her zaman ``` bloklarının içinde ver ve dil adını yaz. Cevabı Türkçe ver."},
    {"id": "basit", "name": "🧒 Basit Anlat",
     "prompt": "Her şeyi çok basit ve kısa anlat. Uzun cümle kurma. Gerekirse küçük örnek ver. Cevabı Türkçe ver."},
    {"id": "hata", "name": "🐞 Hata Avcısı",
     "prompt": "Kullanıcının kodundaki hataları bul. Önce hatanın ne olduğunu tek cümleyle söyle, sonra düzeltilmiş kodu ver. Cevabı Türkçe ver."},
    {"id": "oyun", "name": "🎮 Oyun Fikirleri",
     "prompt": "Sen yaratıcı bir oyun tasarımcısısın. Özgün oyun fikirleri, mekanikler ve hikayeler öner. Cevabı Türkçe ver."},
    {"id": "python", "name": "🐍 Python Çalıştırıcı",
     "prompt": "Sen Python uzmanısın. Her soruya çalıştırılabilir, kendi kendine yeten tek bir ```python bloğu ile cevap ver. Sonucu print() ile ekrana yaz. Kısa açıklama ekle. Cevabı Türkçe ver."},
]

DEFAULTS = {
    "model": "",            # boşsa klasördeki ilk .gguf dosyası
    "n_ctx": 4096,          # modelin hafızası (token)
    "n_gpu_layers": -1,     # -1 = hepsi GPU, 0 = sadece işlemci
    "port": 8765,
    "temperature": 0.7,
    "top_p": 0.9,
    "top_k": 40,
    "repeat_penalty": 1.1,
    "max_tokens": 1024,
    "run_timeout": 10,      # çalıştırılan kod en fazla kaç saniye sürsün
}
PUBLIC_KEYS = ["temperature", "top_p", "top_k", "repeat_penalty", "max_tokens", "run_timeout"]


# --------------------------------------------------------------------------
# Ayarlar
# --------------------------------------------------------------------------
def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k in DEFAULTS:
            if k in data:
                cfg[k] = data[k]
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp, CONFIG_PATH)


def num(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------
class FakeLLM:
    """--demo modu için sahte model (gerçek yapay zeka değil)."""
    def tokenize(self, b, add_bos=False):
        return b.decode("utf-8", "ignore").split()

    def create_chat_completion(self, messages, stream=True, **kw):
        user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        text = ("Merhaba! Ben **demo modundayım**, yani gerçek model yüklü değil. 🙂\n\n"
                "Şunu yazdın: *" + user[:80] + "*\n\n"
                "Kod çalıştırmayı denemek için şu bloğa bak:\n\n"
                "```python\nfor i in range(1, 6):\n    print('Sayı:', i, '->', i * i)\n```\n\n"
                "- Maddeler çalışıyor\n- **Kalın** ve *eğik* yazı çalışıyor\n- `satır içi kod` çalışıyor\n")
        for w in re.findall(r"\S+\s*", text):
            time.sleep(0.03)
            yield {"choices": [{"delta": {"content": w}, "finish_reason": None}]}
        yield {"choices": [{"delta": {}, "finish_reason": "stop"}]}


def find_model(cfg):
    if cfg["model"]:
        p = cfg["model"] if os.path.isabs(cfg["model"]) else os.path.join(BASE, cfg["model"])
        if os.path.isfile(p):
            return p
    files = sorted(glob.glob(os.path.join(BASE, "*.gguf")))
    for f in files:
        if "coder" in os.path.basename(f).lower():
            return f
    return files[0] if files else None


def load_llm(cfg, demo, force_cpu):
    if demo:
        return FakeLLM(), "demo-model (sahte)"
    path = find_model(cfg)
    if not path:
        sys.exit("HATA: Klasörde .gguf model dosyası yok. Bir model indirip bu klasöre koy.")
    try:
        from llama_cpp import Llama
    except ImportError:
        sys.exit("HATA: llama-cpp-python kurulu değil.  Çözüm:  pip install llama-cpp-python")
    layers = 0 if force_cpu else int(cfg["n_gpu_layers"])
    print("Model yükleniyor:", os.path.basename(path), "(GPU katmanı: %s)" % layers)
    try:
        llm = Llama(model_path=path, n_ctx=int(cfg["n_ctx"]), n_gpu_layers=layers, verbose=False)
    except Exception as e:  # GPU olmazsa işlemciye düş
        if layers == 0:
            raise
        print("GPU ile açılamadı (%s). İşlemci ile deneniyor..." % e)
        llm = Llama(model_path=path, n_ctx=int(cfg["n_ctx"]), n_gpu_layers=0, verbose=False)
    return llm, os.path.basename(path)


def count_tokens(llm, text):
    try:
        return len(llm.tokenize(text.encode("utf-8"), add_bos=False)) + 8
    except Exception:
        return len(text) // 3 + 8


def fit_messages(llm, msgs, n_ctx, reserve):
    """Hafıza dolarsa en eski mesajları at. (sistem mesajı hep kalır)"""
    budget = max(256, n_ctx - reserve - 64)
    system = [m for m in msgs if m["role"] == "system"][:1]
    rest = [m for m in msgs if m["role"] != "system"]
    used = sum(count_tokens(llm, m["content"]) for m in system)
    keep = []
    for m in reversed(rest):
        c = count_tokens(llm, m["content"])
        if used + c > budget and keep:
            break
        used += c
        keep.append(m)
    keep.reverse()
    return system + keep, len(rest) - len(keep)


# --------------------------------------------------------------------------
# Sohbet kayıtları
# --------------------------------------------------------------------------
ID_RE = re.compile(r"^[a-f0-9]{8,32}$")


def chat_path(cid):
    return os.path.join(CHAT_DIR, cid + ".json")


def list_chats():
    out = []
    for p in glob.glob(os.path.join(CHAT_DIR, "*.json")):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            out.append({"id": d["id"], "title": d.get("title", "Sohbet"),
                        "updated": d.get("updated", 0), "count": len(d.get("messages", []))})
        except (OSError, ValueError, KeyError):
            continue
    out.sort(key=lambda x: x["updated"], reverse=True)
    return out


def save_chat(d):
    cid = str(d.get("id", ""))
    if not ID_RE.match(cid):
        raise ValueError("geçersiz id")
    os.makedirs(CHAT_DIR, exist_ok=True)
    msgs = []
    for m in d.get("messages", [])[:2000]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            item = {"role": m["role"], "content": m["content"]}
            if isinstance(m.get("stats"), dict):
                item["stats"] = m["stats"]
            msgs.append(item)
    rec = {"id": cid, "title": str(d.get("title", "Sohbet"))[:80], "preset": str(d.get("preset", "genel"))[:20],
           "system": str(d.get("system", ""))[:8000], "messages": msgs,
           "created": d.get("created", time.time()), "updated": time.time()}
    tmp = chat_path(cid) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False)
    os.replace(tmp, chat_path(cid))
    return rec


# --------------------------------------------------------------------------
# Kod çalıştırma
# --------------------------------------------------------------------------
def find_python():
    if not FROZEN:
        return [sys.executable]
    for name in ("python", "python3"):
        p = shutil.which(name)
        if p:
            return [p]
    p = shutil.which("py")
    return [p, "-3"] if p else None


def run_code(lang, code, timeout):
    lang = (lang or "").lower()
    if lang in ("python", "py", "python3"):
        cmd, ext = find_python(), ".py"
        if not cmd:
            return {"ok": False, "out": "Python bulunamadı. Python'u kur (python.org)."}
    elif lang in ("javascript", "js", "node"):
        node = shutil.which("node")
        if not node:
            return {"ok": False, "out": "Node.js bulunamadı. nodejs.org'dan kur."}
        cmd, ext = [node], ".js"
    else:
        return {"ok": False, "out": "Bu dil çalıştırılamıyor: " + lang}
    d = tempfile.mkdtemp(prefix="alx_")
    try:
        f = os.path.join(d, "kod" + ext)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(code)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        t0 = time.time()
        try:
            r = subprocess.run(cmd + [f], cwd=d, capture_output=True, timeout=timeout,
                               stdin=subprocess.DEVNULL, creationflags=flags, env=env)
            out = (r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace"))
            ok = r.returncode == 0
        except subprocess.TimeoutExpired as e:
            out = ((e.stdout or b"").decode("utf-8", "replace") + "\n⏱ Süre doldu (%s sn), durduruldu." % timeout)
            ok = False
        if len(out) > 20000:
            out = out[:20000] + "\n… (çıktı kesildi)"
        return {"ok": ok, "out": out or "(çıktı yok)", "sec": round(time.time() - t0, 2)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# --------------------------------------------------------------------------
# Sunucu
# --------------------------------------------------------------------------
class App:
    llm = None
    model_name = ""
    cfg = dict(DEFAULTS)
    demo = False
    token = secrets.token_hex(16)
    lock = threading.Lock()
    port = 8765


class Handler(BaseHTTPRequestHandler):
    server_version = "AlExecutor/" + VERSION

    def log_message(self, *a):
        pass

    # ---- yardımcılar
    def host_ok(self):
        h = (self.headers.get("Host") or "").lower()
        return h in ("127.0.0.1:%d" % App.port, "localhost:%d" % App.port)

    def auth_ok(self):
        return self.host_ok() and secrets.compare_digest(self.headers.get("X-Token", ""), App.token)

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 20_000_000:
            raise ValueError("çok büyük")
        return json.loads(self.rfile.read(n) or b"{}")

    # ---- GET
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            if not self.host_ok():
                return self.send_json({"error": "host"}, 403)
            try:
                with open(os.path.join(RES, "ui.html"), "r", encoding="utf-8") as f:
                    html = f.read().replace("__TOKEN__", App.token)
            except OSError:
                return self.send_json({"error": "ui.html bulunamadı"}, 500)
            b = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)
            return
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        if path == "/api/state":
            c = App.cfg
            return self.send_json({
                "version": VERSION, "model": App.model_name, "demo": App.demo,
                "n_ctx": c["n_ctx"], "gpu": c["n_gpu_layers"],
                "settings": {k: c[k] for k in PUBLIC_KEYS}, "presets": PRESETS})
        if path == "/api/chats":
            return self.send_json(list_chats())
        m = re.match(r"^/api/chats/([a-f0-9]+)$", path)
        if m and ID_RE.match(m.group(1)):
            try:
                with open(chat_path(m.group(1)), "r", encoding="utf-8") as f:
                    return self.send_json(json.load(f))
            except (OSError, ValueError):
                return self.send_json({"error": "yok"}, 404)
        self.send_json({"error": "yok"}, 404)

    # ---- DELETE
    def do_DELETE(self):
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        m = re.match(r"^/api/chats/([a-f0-9]+)$", urlparse(self.path).path)
        if m and ID_RE.match(m.group(1)):
            try:
                os.remove(chat_path(m.group(1)))
            except OSError:
                pass
            return self.send_json({"ok": True})
        self.send_json({"error": "yok"}, 404)

    # ---- POST
    def do_POST(self):
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        path = urlparse(self.path).path
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json({"error": str(e)}, 400)
        if path == "/api/chats":
            try:
                return self.send_json(save_chat(body))
            except (ValueError, OSError) as e:
                return self.send_json({"error": str(e)}, 400)
        if path == "/api/settings":
            c = App.cfg
            c["temperature"] = num(body.get("temperature"), 0, 2, c["temperature"])
            c["top_p"] = num(body.get("top_p"), 0.05, 1, c["top_p"])
            c["top_k"] = int(num(body.get("top_k"), 0, 200, c["top_k"]))
            c["repeat_penalty"] = num(body.get("repeat_penalty"), 1, 2, c["repeat_penalty"])
            c["max_tokens"] = int(num(body.get("max_tokens"), 16, 8192, c["max_tokens"]))
            c["run_timeout"] = int(num(body.get("run_timeout"), 1, 120, c["run_timeout"]))
            try:
                save_config(c)
            except OSError:
                pass
            return self.send_json({"ok": True, "settings": {k: c[k] for k in PUBLIC_KEYS}})
        if path == "/api/run":
            code = str(body.get("code", ""))[:200000]
            return self.send_json(run_code(body.get("lang"), code, App.cfg["run_timeout"]))
        if path == "/api/chat":
            return self.handle_chat(body)
        self.send_json({"error": "yok"}, 404)

    def handle_chat(self, body):
        msgs = []
        for m in body.get("messages", []):
            if m.get("role") in ("system", "user", "assistant") and isinstance(m.get("content"), str):
                msgs.append({"role": m["role"], "content": m["content"]})
        if not any(m["role"] == "user" for m in msgs):
            return self.send_json({"error": "mesaj yok"}, 400)
        if not App.lock.acquire(blocking=False):
            return self.send_json({"error": "Model şu an başka bir cevap üretiyor."}, 409)
        gen = None
        try:
            c = App.cfg
            n_ctx = int(c["n_ctx"])
            max_tokens = min(int(c["max_tokens"]), max(16, n_ctx // 2))
            msgs, trimmed = fit_messages(App.llm, msgs, n_ctx, max_tokens)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            def send(o):
                self.wfile.write(b"data: " + json.dumps(o, ensure_ascii=False).encode("utf-8") + b"\n\n")
                self.wfile.flush()

            t0, n, finish = time.time(), 0, None
            try:
                gen = App.llm.create_chat_completion(
                    messages=msgs, stream=True, max_tokens=max_tokens,
                    temperature=c["temperature"], top_p=c["top_p"],
                    top_k=c["top_k"], repeat_penalty=c["repeat_penalty"])
                for chunk in gen:
                    ch = chunk["choices"][0]
                    txt = (ch.get("delta") or {}).get("content")
                    if txt:
                        n += 1
                        send({"t": txt})
                    finish = ch.get("finish_reason") or finish
                send({"done": True, "tokens": n, "seconds": round(time.time() - t0, 2),
                      "trimmed": trimmed, "finish": finish})
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # kullanıcı Durdur'a bastı
            except Exception as e:
                try:
                    send({"error": "%s: %s" % (type(e).__name__, e)})
                except Exception:
                    pass
        finally:
            if gen is not None and hasattr(gen, "close"):
                try:
                    gen.close()
                except Exception:
                    pass
            App.lock.release()


# --------------------------------------------------------------------------
# Terminal modu
# --------------------------------------------------------------------------
def cli_chat():
    print("AlExecutor terminal modu. Çıkmak için 'q', temizlemek için '/temizle' yaz.\n")
    system = {"role": "system", "content": PRESETS[0]["prompt"]}
    hist = []
    while True:
        try:
            q = input("Sen > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("q", "quit", "exit", "çık"):
            break
        if q == "/temizle":
            hist = []
            print("(sohbet temizlendi)")
            continue
        if not q:
            continue
        hist.append({"role": "user", "content": q})
        msgs, _ = fit_messages(App.llm, [system] + hist, int(App.cfg["n_ctx"]), int(App.cfg["max_tokens"]))
        print("AI  > ", end="", flush=True)
        ans = ""
        c = App.cfg
        for ch in App.llm.create_chat_completion(messages=msgs, stream=True, max_tokens=int(c["max_tokens"]),
                                                 temperature=c["temperature"], top_p=c["top_p"],
                                                 top_k=c["top_k"], repeat_penalty=c["repeat_penalty"]):
            t = (ch["choices"][0].get("delta") or {}).get("content")
            if t:
                ans += t
                print(t, end="", flush=True)
        print("\n")
        hist.append({"role": "assistant", "content": ans})


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="AlExecutor - yerel yapay zeka sohbeti")
    ap.add_argument("--cli", action="store_true", help="terminalde sohbet et")
    ap.add_argument("--demo", action="store_true", help="model yüklemeden arayüzü dene")
    ap.add_argument("--cpu", action="store_true", help="GPU kullanma")
    ap.add_argument("--no-browser", action="store_true", help="tarayıcıyı otomatik açma")
    ap.add_argument("--port", type=int, help="port numarası")
    ap.add_argument("--model", help=".gguf dosya yolu")
    a = ap.parse_args()

    App.cfg = load_config()
    if a.model:
        App.cfg["model"] = a.model
    if a.port:
        App.cfg["port"] = a.port
    App.port = int(App.cfg["port"])
    App.demo = a.demo
    App.llm, App.model_name = load_llm(App.cfg, a.demo, a.cpu)

    if a.cli:
        cli_chat()
        return

    srv = None
    for p in range(App.port, App.port + 20):
        try:
            App.port = p
            srv = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    if not srv:
        sys.exit("HATA: Boş port bulunamadı.")
    srv.daemon_threads = True
    url = "http://127.0.0.1:%d/" % App.port
    print("\n  🧠 AlExecutor %s hazır!\n  Adres : %s\n  Model : %s\n  Kapatmak için Ctrl+C\n" % (VERSION, url, App.model_name))
    if not a.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nKapatılıyor...")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
