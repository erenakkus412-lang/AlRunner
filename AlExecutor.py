#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AlExecutor 3  -  Tamamen yerel çalışan yapay zeka + kod çalıştırma stüdyosu.

  python AlExecutor.py            -> tarayıcıda açılır (http://127.0.0.1:8765)
  python AlExecutor.py --cli      -> terminalde sohbet
  python AlExecutor.py --demo     -> model yüklemeden arayüzü dene
"""
import argparse
import base64
import codecs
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
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

VERSION = "3.0"
FROZEN = getattr(sys, "frozen", False)
BASE = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
RES = getattr(sys, "_MEIPASS", BASE)
CHAT_DIR = os.path.join(BASE, "chats")
WORK_DIR = os.path.join(BASE, "workspace")
CONFIG_PATH = os.path.join(BASE, "config.json")

# Her sohbete eklenen ortam bilgisi: model "çalıştıramam" demesin diye.
CAPS = (
    "\n\n[Ortam] Bu sohbet AlExecutor uygulamasında, kullanıcının kendi bilgisayarında çalışıyor. "
    "Yazdığın ```python ve ```javascript kod blokları uygulamadaki 'Çalıştır' düğmesiyle GERÇEKTEN çalıştırılır. "
    "'Otomatik çalıştır' açıksa kodun kendiliğinden çalışır ve çıktısı sana 'Çalıştırma sonucu' mesajı olarak döner. "
    "Bu yüzden asla 'kod çalıştıramam', 'dosyaya erişemem' veya 'bilgisayarına ulaşamam' deme; bunun yerine çalışan, eksiksiz kod ver. "
    "Kod 'workspace' klasöründe çalışır; kullanıcının eklediği dosyalar oradadır ve adıyla açılabilir (ör. open('veri.csv')). "
    "Kodu her zaman dil adı yazılmış tek bir ``` bloğu içinde ver, '...' ile kısaltma. "
    "Kod input() ile girdi isteyebilir, kullanıcı çıktı panelinden yazar; ama otomatik çalıştırmada input() kullanma. "
    "Mod talimatı aksini söylemiyorsa kullanıcı hangi dilde yazdıysa o dilde cevap ver."
)

PRESETS = [
    {"id": "genel", "name": "Genel", "autorun": False,
     "prompt": "Yardımsever, dürüst ve net bir asistansın. Kısa ve doğru cevap ver; gerekirse madde kullan."},
    {"id": "kod", "name": "Kod yazma", "autorun": False,
     "prompt": "Deneyimli bir yazılımcısın. Eksiksiz, çalışan ve temiz kod yaz; hiçbir yeri kısaltma. "
               "Önce kodu ver, sonra 2-4 maddede ne yaptığını açıkla."},
    {"id": "python", "name": "Python çalıştırıcı", "autorun": True,
     "prompt": "Her soruyu Python ile çözersin. Tek, kendi kendine yeten bir ```python bloğu yaz ve sonucu print() ile ekrana bas. "
               "input() kullanma. 'Çalıştırma sonucu' gelince sonucu kısaca yorumla; hata varsa düzeltilmiş tam kodu ver."},
    {"id": "veri", "name": "Veri analizi", "autorun": True,
     "prompt": "Veri analistisin. Kullanıcının workspace klasöründeki dosyaları (csv, json, txt) Python ile okuyup analiz edersin. "
               "Önce standart kütüphaneyi (csv, json, statistics, collections) kullan. Sonuçları print() ile düzenli tablo gibi bas. "
               "'Çalıştırma sonucu' gelince bulguları kısa maddelerle özetle."},
    {"id": "hata", "name": "Hata ayıklama", "autorun": False,
     "prompt": "Kullanıcının kodundaki hataları bulursun. Biçim: 1) Hata: tek cümle. 2) Neden: kısa açıklama. "
               "3) Düzeltilmiş kodun tamamı, tek bir kod bloğu içinde."},
    {"id": "aciklama", "name": "Kod açıklama", "autorun": False,
     "prompt": "Verilen kodu basit bir dille açıklarsın. Önce kodun ne yaptığını tek cümleyle söyle, "
               "sonra önemli kısımları sırayla, kısa maddelerle anlat."},
    {"id": "basit", "name": "Basit anlatım", "autorun": False,
     "prompt": "Her şeyi çok basit ve kısa anlatırsın. Kısa cümleler kur. Teknik bir kelime kullanırsan hemen açıkla. "
               "Gerekirse tek küçük örnek ver."},
    {"id": "oyun", "name": "Oyun tasarımı", "autorun": False,
     "prompt": "Deneyimli bir oyun tasarımcısısın. Özgün fikirler, mekanikler, ilerleme sistemleri ve hikâye önerirsin. "
               "Fikirleri başlıklarla düzenli ver ve uygulanabilir olsun. İstenirse JavaScript veya Python örnek kod yaz."},
    {"id": "ceviri", "name": "Çeviri", "autorun": False,
     "prompt": "Profesyonel çevirmensin. Türkçe metni İngilizceye, başka dildeki metni Türkçeye çevir; "
               "kullanıcı başka bir dil isterse o dile çevir. Sadece çeviriyi ver, açıklama ekleme."},
]

DEFAULTS = {
    "model": "", "n_ctx": 4096, "n_gpu_layers": -1, "port": 8765,
    "temperature": 0.6, "top_p": 0.9, "top_k": 40, "repeat_penalty": 1.1,
    "max_tokens": 1536, "run_timeout": 20, "live_timeout": 300,
}
PUBLIC_KEYS = ["temperature", "top_p", "top_k", "repeat_penalty", "max_tokens", "run_timeout", "live_timeout"]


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
    """--demo modu: gerçek yapay zeka değildir, arayüzü denemek içindir."""
    def tokenize(self, b, add_bos=False):
        return b.decode("utf-8", "ignore").split()

    def create_chat_completion(self, messages, stream=True, **kw):
        user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        if user.startswith("Çalıştırma sonucu"):
            text = "Kod çalıştı. Çıktıya göre **sonuç doğru**: kareler tabloda görünüyor."
        elif "input" in user.lower():
            text = ("Demo: girdi isteyen bir program.\n\n```python\nad = input('Adın ne? ')\n"
                    "yas = int(input('Kaç yaşındasın? '))\nprint(f'Merhaba {ad}, 10 yıl sonra {yas + 10} yaşında olacaksın.')\n```\n")
        else:
            text = ("Bu **demo modu**, gerçek model yüklü değil.\n\nYazdığın: *" + user[:80].replace("*", "") + "*\n\n"
                    "```python\nfor i in range(1, 6):\n    print(f'{i:>2} -> {i * i:>3}')\n```\n\n"
                    "| Özellik | Durum |\n|---|---|\n| Kod çalıştırma | hazır |\n| Kopyalama | çok satırlı |\n")
        for w in re.findall(r"\S+\s*", text):
            time.sleep(0.02)
            yield {"choices": [{"delta": {"content": w}, "finish_reason": None}]}
        yield {"choices": [{"delta": {}, "finish_reason": "stop"}]}


def list_models():
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(BASE, "*.gguf")))


def find_model(cfg):
    if cfg["model"]:
        p = cfg["model"] if os.path.isabs(cfg["model"]) else os.path.join(BASE, cfg["model"])
        if os.path.isfile(p):
            return p
    files = list_models()
    for f in files:
        if "coder" in f.lower():
            return os.path.join(BASE, f)
    return os.path.join(BASE, files[0]) if files else None


def open_llama(path, cfg, force_cpu):
    from llama_cpp import Llama
    layers = 0 if force_cpu else int(cfg["n_gpu_layers"])
    print("Model yükleniyor:", os.path.basename(path), "(GPU katmanı: %s)" % layers)
    try:
        return Llama(model_path=path, n_ctx=int(cfg["n_ctx"]), n_gpu_layers=layers, verbose=False)
    except Exception as e:
        if layers == 0:
            raise
        print("GPU ile açılamadı (%s). İşlemci ile deneniyor..." % e)
        return Llama(model_path=path, n_ctx=int(cfg["n_ctx"]), n_gpu_layers=0, verbose=False)


def load_llm(cfg, demo, force_cpu):
    if demo:
        return FakeLLM(), "demo (sahte model)"
    path = find_model(cfg)
    if not path:
        sys.exit("HATA: Klasörde .gguf model dosyası yok. Bir model indirip bu klasöre koy.")
    try:
        import llama_cpp  # noqa: F401
    except ImportError:
        sys.exit("HATA: llama-cpp-python kurulu değil.  Çözüm:  pip install llama-cpp-python")
    return open_llama(path, cfg, force_cpu), os.path.basename(path)


def count_tokens(llm, text):
    try:
        return len(llm.tokenize(text.encode("utf-8"), add_bos=False)) + 8
    except Exception:
        return len(text) // 3 + 8


def fit_messages(llm, msgs, n_ctx, reserve):
    """Bağlam dolarsa en eski mesajları atar (sistem mesajı hep kalır)."""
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
    return system + keep, len(rest) - len(keep), used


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
            out.append({"id": d["id"], "title": d.get("title", "Sohbet"), "pinned": bool(d.get("pinned")),
                        "updated": d.get("updated", 0), "count": len(d.get("messages", []))})
        except (OSError, ValueError, KeyError):
            continue
    out.sort(key=lambda x: (x["pinned"], x["updated"]), reverse=True)
    return out


def save_chat(d):
    cid = str(d.get("id", ""))
    if not ID_RE.match(cid):
        raise ValueError("geçersiz id")
    os.makedirs(CHAT_DIR, exist_ok=True)
    msgs = []
    for m in d.get("messages", [])[:3000]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            item = {"role": m["role"], "content": m["content"]}
            if m.get("tool"):
                item["tool"] = True
            if isinstance(m.get("stats"), dict):
                item["stats"] = m["stats"]
            msgs.append(item)
    rec = {"id": cid, "title": str(d.get("title", "Sohbet"))[:100], "preset": str(d.get("preset", "genel"))[:20],
           "system": str(d.get("system", ""))[:10000], "autorun": bool(d.get("autorun")),
           "pinned": bool(d.get("pinned")), "messages": msgs,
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
        if p and "WindowsApps" not in p:
            return [p]
    p = shutil.which("py")
    return [p, "-3"] if p else None


def build_cmd(lang):
    lang = (lang or "").lower()
    if lang in ("python", "py", "python3"):
        py = find_python()
        if not py:
            raise RuntimeError("Python bulunamadı. python.org'dan kur ve 'Add python.exe to PATH' kutusunu işaretle.")
        return py + ["-u"], ".py"
    if lang in ("javascript", "js", "node"):
        node = shutil.which("node")
        if not node:
            raise RuntimeError("Node.js bulunamadı. JavaScript çalıştırmak için nodejs.org'dan kur.")
        return [node], ".js"
    raise RuntimeError("Bu dil çalıştırılamıyor: " + (lang or "?"))


def run_env():
    return dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONUNBUFFERED="1")


class Run:
    """Canlı çalışan bir program: çıktıyı okur, girdi gönderir, durdurulabilir."""
    MAX_OUT = 400_000

    def __init__(self, lang, code, timeout):
        cmd, ext = build_cmd(lang)
        os.makedirs(WORK_DIR, exist_ok=True)
        self.tmp = tempfile.mkdtemp(prefix="alx_")
        path = os.path.join(self.tmp, "kod" + ext)
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        self.out = ""
        self.lock = threading.Lock()
        self.code = None
        self.t0 = time.time()
        self.timeout = timeout
        self.killed = ""
        self.last_seen = time.time()
        self.p = subprocess.Popen(cmd + [path], cwd=WORK_DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, bufsize=0, env=run_env(),
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        dec = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            try:
                b = self.p.stdout.read(4096)
            except (OSError, ValueError):
                b = b""
            if not b:
                break
            self._add(dec.decode(b))
            if len(self.out) > self.MAX_OUT:
                self.stop("\n[Çıktı çok uzun, program durduruldu]")
            self.watchdog()
        self._add(dec.decode(b"", final=True))
        self.code = self.p.wait()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _add(self, s):
        if s:
            with self.lock:
                self.out += s.replace("\r\n", "\n")

    def watchdog(self):
        if self.code is None and time.time() - self.t0 > self.timeout:
            self.stop("\n[Süre doldu (%d sn), durduruldu]" % self.timeout)

    def stop(self, why="\n[Durduruldu]"):
        if self.code is None and not self.killed:
            self.killed = why
            self._add(why)
            try:
                self.p.kill()
            except OSError:
                pass

    def send(self, text):
        if self.code is not None:
            return False
        try:
            self.p.stdin.write((text + "\n").encode("utf-8"))
            self.p.stdin.flush()
            self._add(text + "\n")  # yazılanı ekranda göster
            return True
        except OSError:
            return False

    def state(self, offset):
        self.last_seen = time.time()
        self.watchdog()
        with self.lock:
            chunk = self.out[offset:]
            size = len(self.out)
        return {"out": chunk, "offset": size, "done": self.code is not None, "exit": self.code,
                "sec": round(time.time() - self.t0, 2), "killed": bool(self.killed)}


RUNS = {}
RUNS_LOCK = threading.Lock()


def cleanup_runs():
    with RUNS_LOCK:
        for rid in list(RUNS):
            r = RUNS[rid]
            if r.code is None and time.time() - r.last_seen > 60:
                r.stop()
            if r.code is not None and time.time() - r.last_seen > 120:
                del RUNS[rid]


def exec_blocking(lang, code, timeout):
    """Otomatik çalıştırma: girdi yok, süre sınırlı, sonucu bekler."""
    try:
        cmd, ext = build_cmd(lang)
    except RuntimeError as e:
        return {"ok": False, "out": str(e), "exit": None, "sec": 0}
    os.makedirs(WORK_DIR, exist_ok=True)
    d = tempfile.mkdtemp(prefix="alx_")
    try:
        f = os.path.join(d, "kod" + ext)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(code)
        t0 = time.time()
        try:
            r = subprocess.run(cmd + [f], cwd=WORK_DIR, capture_output=True, timeout=timeout,
                               stdin=subprocess.DEVNULL, env=run_env(),
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
            code_ = r.returncode
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode("utf-8", "replace") + "\n[Süre doldu (%d sn), durduruldu]" % timeout
            code_ = None
        out = out.replace("\r\n", "\n")
        if len(out) > 12000:
            out = out[:6000] + "\n...[çıktı kısaltıldı]...\n" + out[-5000:]
        return {"ok": code_ == 0, "out": out, "exit": code_, "sec": round(time.time() - t0, 2)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# --------------------------------------------------------------------------
# Çalışma klasörü
# --------------------------------------------------------------------------
def safe_name(name):
    name = os.path.basename(str(name or "").replace("\\", "/")).strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(". ")
    return name[:120] or "dosya"


def list_workspace():
    os.makedirs(WORK_DIR, exist_ok=True)
    out = []
    for n in sorted(os.listdir(WORK_DIR), key=str.lower):
        p = os.path.join(WORK_DIR, n)
        if os.path.isfile(p):
            st = os.stat(p)
            out.append({"name": n, "size": st.st_size, "mtime": st.st_mtime})
    return out


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(path)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# --------------------------------------------------------------------------
# Sunucu
# --------------------------------------------------------------------------
class App:
    llm = None
    model_name = ""
    cfg = dict(DEFAULTS)
    demo = False
    cpu = False
    token = secrets.token_hex(16)
    lock = threading.Lock()
    port = 8765


def with_caps(msgs):
    msgs = [dict(m) for m in msgs]
    sys_i = next((i for i, m in enumerate(msgs) if m["role"] == "system"), None)
    if sys_i is None:
        msgs.insert(0, {"role": "system", "content": PRESETS[0]["prompt"] + CAPS})
    else:
        msgs[sys_i]["content"] = msgs[sys_i]["content"] + CAPS
    return msgs


class Handler(BaseHTTPRequestHandler):
    server_version = "AlExecutor/" + VERSION

    def log_message(self, *a):
        pass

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
        if n > 80_000_000:
            raise ValueError("çok büyük")
        return json.loads(self.rfile.read(n) or b"{}")

    def state(self):
        c = App.cfg
        return {"version": VERSION, "model": App.model_name, "models": list_models(), "demo": App.demo,
                "n_ctx": c["n_ctx"], "gpu": c["n_gpu_layers"], "settings": {k: c[k] for k in PUBLIC_KEYS},
                "presets": PRESETS, "workspace": WORK_DIR}

    # ---------------- GET
    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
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
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        if path == "/api/state":
            return self.send_json(self.state())
        if path == "/api/chats":
            return self.send_json(list_chats())
        if path == "/api/files":
            return self.send_json(list_workspace())
        m = re.match(r"^/api/run/([a-f0-9]+)$", path)
        if m:
            r = RUNS.get(m.group(1))
            if not r:
                return self.send_json({"error": "çalıştırma bulunamadı"}, 404)
            try:
                off = int((parse_qs(u.query).get("o") or ["0"])[0] or 0)
            except ValueError:
                off = 0
            return self.send_json(r.state(max(0, off)))
        m = re.match(r"^/api/chats/([a-f0-9]+)$", path)
        if m and ID_RE.match(m.group(1)):
            try:
                with open(chat_path(m.group(1)), "r", encoding="utf-8") as f:
                    return self.send_json(json.load(f))
            except (OSError, ValueError):
                return self.send_json({"error": "yok"}, 404)
        self.send_json({"error": "yok"}, 404)

    # ---------------- DELETE
    def do_DELETE(self):
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        path = urlparse(self.path).path
        m = re.match(r"^/api/chats/([a-f0-9]+)$", path)
        if m and ID_RE.match(m.group(1)):
            try:
                os.remove(chat_path(m.group(1)))
            except OSError:
                pass
            return self.send_json({"ok": True})
        m = re.match(r"^/api/files/(.+)$", path)
        if m:
            try:
                os.remove(os.path.join(WORK_DIR, safe_name(unquote(m.group(1)))))
            except OSError:
                pass
            return self.send_json({"ok": True})
        self.send_json({"error": "yok"}, 404)

    # ---------------- POST
    def do_POST(self):
        if not self.auth_ok():
            return self.send_json({"error": "yetkisiz"}, 403)
        path = urlparse(self.path).path
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json({"error": str(e)}, 400)

        if path == "/api/chat":
            return self.handle_chat(body)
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
            c["run_timeout"] = int(num(body.get("run_timeout"), 1, 300, c["run_timeout"]))
            c["live_timeout"] = int(num(body.get("live_timeout"), 5, 3600, c["live_timeout"]))
            try:
                save_config(c)
            except OSError:
                pass
            return self.send_json({"ok": True, "settings": {k: c[k] for k in PUBLIC_KEYS}})
        if path == "/api/run":  # canlı çalıştırma başlat
            cleanup_runs()
            try:
                r = Run(body.get("lang"), str(body.get("code", ""))[:500000], int(App.cfg["live_timeout"]))
            except (RuntimeError, OSError) as e:
                return self.send_json({"error": str(e)}, 400)
            rid = secrets.token_hex(8)
            with RUNS_LOCK:
                RUNS[rid] = r
            return self.send_json({"id": rid})
        m = re.match(r"^/api/run/([a-f0-9]+)/(input|stop)$", path)
        if m:
            r = RUNS.get(m.group(1))
            if not r:
                return self.send_json({"error": "çalıştırma bulunamadı"}, 404)
            if m.group(2) == "stop":
                r.stop()
                return self.send_json({"ok": True})
            return self.send_json({"ok": r.send(str(body.get("text", ""))[:10000])})
        if path == "/api/exec":  # otomatik çalıştırma
            return self.send_json(exec_blocking(body.get("lang"), str(body.get("code", ""))[:500000],
                                                int(App.cfg["run_timeout"])))
        if path == "/api/upload":
            try:
                data = base64.b64decode(body.get("data", ""), validate=False)
            except (ValueError, TypeError):
                return self.send_json({"error": "bozuk dosya"}, 400)
            if len(data) > 50_000_000:
                return self.send_json({"error": "dosya 50 MB'tan büyük"}, 400)
            os.makedirs(WORK_DIR, exist_ok=True)
            name = safe_name(body.get("name"))
            with open(os.path.join(WORK_DIR, name), "wb") as f:
                f.write(data)
            return self.send_json({"ok": True, "name": name})
        if path == "/api/open":
            try:
                open_folder(WORK_DIR)
                return self.send_json({"ok": True})
            except Exception as e:
                return self.send_json({"error": str(e)}, 500)
        if path == "/api/model":
            return self.switch_model(body)
        self.send_json({"error": "yok"}, 404)

    def switch_model(self, body):
        if App.demo:
            return self.send_json({"error": "Demo modunda model değiştirilemez."}, 400)
        name = safe_name(body.get("name"))
        p = os.path.join(BASE, name)
        if not name.endswith(".gguf") or not os.path.isfile(p):
            return self.send_json({"error": "Model dosyası yok."}, 400)
        if not App.lock.acquire(timeout=5):
            return self.send_json({"error": "Model şu an cevap üretiyor, bitince tekrar dene."}, 409)
        try:
            old = App.llm
            App.llm = None
            del old
            App.llm = open_llama(p, App.cfg, App.cpu)
            App.model_name = name
            App.cfg["model"] = name
            try:
                save_config(App.cfg)
            except OSError:
                pass
            return self.send_json(self.state())
        except Exception as e:
            return self.send_json({"error": "Yüklenemedi: %s" % e}, 500)
        finally:
            App.lock.release()

    def handle_chat(self, body):
        msgs = []
        for m in body.get("messages", []):
            if m.get("role") in ("system", "user", "assistant") and isinstance(m.get("content"), str):
                msgs.append({"role": m["role"], "content": m["content"]})
        if not any(m["role"] == "user" for m in msgs):
            return self.send_json({"error": "mesaj yok"}, 400)
        if not App.lock.acquire(timeout=8):
            return self.send_json({"error": "Model şu an başka bir cevap üretiyor."}, 409)
        gen = None
        try:
            if App.llm is None:
                return self.send_json({"error": "Model yüklü değil."}, 503)
            c = App.cfg
            n_ctx = int(c["n_ctx"])
            max_tokens = min(int(c["max_tokens"]), max(16, n_ctx // 2))
            msgs, trimmed, used = fit_messages(App.llm, with_caps(msgs), n_ctx, max_tokens)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            def send(o):
                self.wfile.write(b"data: " + json.dumps(o, ensure_ascii=False).encode("utf-8") + b"\n\n")
                self.wfile.flush()

            t0, n, finish, first = time.time(), 0, None, None
            try:
                gen = App.llm.create_chat_completion(
                    messages=msgs, stream=True, max_tokens=max_tokens,
                    temperature=c["temperature"], top_p=c["top_p"],
                    top_k=c["top_k"], repeat_penalty=c["repeat_penalty"])
                for chunk in gen:
                    ch = chunk["choices"][0]
                    txt = (ch.get("delta") or {}).get("content")
                    if txt:
                        if first is None:
                            first = time.time() - t0
                        n += 1
                        send({"t": txt})
                    finish = ch.get("finish_reason") or finish
                gen_sec = max(0.001, time.time() - t0 - (first or 0))
                send({"done": True, "tokens": n, "seconds": round(time.time() - t0, 2),
                      "tps": round(n / gen_sec, 1) if n > 1 else 0, "first": round(first or 0, 2),
                      "trimmed": trimmed, "finish": finish, "ctx_used": used + n, "ctx": n_ctx})
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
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
    print("AlExecutor terminal modu. Çıkış: q   Temizle: /temizle\n")
    system = {"role": "system", "content": PRESETS[0]["prompt"]}
    hist = []
    c = App.cfg
    while True:
        try:
            q = input("Sen > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("q", "quit", "exit", "çık"):
            break
        if q == "/temizle":
            hist = []
            print("(temizlendi)")
            continue
        if not q:
            continue
        hist.append({"role": "user", "content": q})
        msgs, _, _ = fit_messages(App.llm, with_caps([system] + hist), int(c["n_ctx"]), int(c["max_tokens"]))
        print("AI  > ", end="", flush=True)
        ans = ""
        for ch in App.llm.create_chat_completion(messages=msgs, stream=True, max_tokens=int(c["max_tokens"]),
                                                 temperature=c["temperature"], top_p=c["top_p"],
                                                 top_k=c["top_k"], repeat_penalty=c["repeat_penalty"]):
            t = (ch["choices"][0].get("delta") or {}).get("content")
            if t:
                ans += t
                print(t, end="", flush=True)
        print("\n")
        hist.append({"role": "assistant", "content": ans})


def main():
    ap = argparse.ArgumentParser(description="AlExecutor - yerel yapay zeka stüdyosu")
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
    App.demo, App.cpu = a.demo, a.cpu
    os.makedirs(WORK_DIR, exist_ok=True)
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
    print("\n  AlExecutor %s hazır\n  Adres : %s\n  Model : %s\n  Bu pencereyi kapatma. Kapatmak için Ctrl+C\n"
          % (VERSION, url, App.model_name))
    if not a.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nKapatılıyor...")
    finally:
        for r in list(RUNS.values()):
            r.stop()
        srv.server_close()


if __name__ == "__main__":
    main()
