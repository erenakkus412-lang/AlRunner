<div align="center">

# 🧠 AlExecutor 2.0

### ⚡ Fully offline AI chat studio that runs on your own computer ⚡

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![llama.cpp](https://img.shields.io/badge/llama.cpp-GGUF-FF6F00?style=for-the-badge)
![Model](https://img.shields.io/badge/Model-Qwen2.5--Coder_7B-7C3AED?style=for-the-badge)
![Offline](https://img.shields.io/badge/Internet-Not_Required-22C55E?style=for-the-badge)
![UI](https://img.shields.io/badge/UI-Web_Chat-06B6D4?style=for-the-badge)
![Windows](https://img.shields.io/badge/Windows-EXE-0078D6?style=for-the-badge&logo=windows&logoColor=white)

**Your model. Your computer. Zero cloud.** 🚀

</div>

---

## ✨ What's new in 2.0

AlExecutor used to answer one hard-coded question. Now it is a full chat app with a modern web interface. 🎉

| | Feature |
|---|---|
| 💬 | **Live streaming chat**: words appear as the AI writes them |
| 💾 | **Saved chats**: every chat is stored in the `chats/` folder, searchable, deletable |
| ▶️ | **Run code in one click**: Python and JavaScript blocks get a **Run** button (that's the "Executor") |
| 🎨 | **Syntax highlighting + Copy** on every code block |
| 🧩 | **6 ready-made modes**: Assistant, Code Expert, Explain Simply, Bug Hunter, Game Ideas, Python Runner |
| 🎛️ | **Settings panel**: creativity, top_p, top_k, repeat penalty, answer length, run timeout, custom system prompt |
| 🔄 | **Regenerate** and **✏️ Edit** your last message |
| ⏹ | **Stop button** (or press `Esc`) |
| 📎 | **Attach a file** (or drag & drop) and ask about it |
| ⬇️ | **Export a chat** to Markdown |
| 🌗 | **Dark / light theme** |
| ⚡ | **Speed meter**: tokens per second after every answer |
| 🧠 | **Smart memory**: when the context fills up, the oldest messages are dropped automatically |
| 🎮 | **GPU auto-fallback**: if the GPU fails, it switches to CPU by itself |
| 🔒 | **Secure by design**: local only (127.0.0.1), secret token, blocks other websites |
| 🖥️ | **Terminal mode** and **demo mode** (try the UI without a model) |

---

## 📁 Project Structure

```
📦 asd
 ┣ 🐍 AlExecutor.py                        ← server + model code
 ┣ 🎨 ui.html                              ← the chat interface
 ┣ 🧠 qwen2.5-coder-7b-instruct-q4_0.gguf  ← AI model (~4.4 GB)
 ┣ 🛠️ AlExecutor.spec                      ← PyInstaller config (fixed)
 ┣ ▶️ run.bat / demo.bat / build.bat       ← double-click helpers
 ┣ ⚙️ config.json                          ← created automatically (your settings)
 ┗ 💾 chats/                               ← created automatically (saved chats)
```

---

## 🧰 Requirements

- 🐍 Python 3.9+
- 📚 `llama-cpp-python`
- 🎮 (Optional) A graphics card for much faster answers

```bash
pip install llama-cpp-python
```

---

## ▶️ Run

| Command | What it does |
|---|---|
| `python AlExecutor.py` | Opens the chat in your browser 🌐 |
| `python AlExecutor.py --cli` | Chat inside the terminal ⌨️ |
| `python AlExecutor.py --demo` | Try the interface without loading a model 🧪 |
| `python AlExecutor.py --cpu` | Don't use the GPU |
| `python AlExecutor.py --port 9000` | Use another port |
| `python AlExecutor.py --model other.gguf` | Use another model file |

Or just double-click **`run.bat`**. 🖱️

> 📌 Any `.gguf` file in the folder is picked up automatically. Qwen2.5-Coder is preferred if there are several.

---

## 📦 Build the EXE

```bash
pyinstaller AlExecutor.spec
```

(or double-click `build.bat`). Then put the `.gguf` file next to `AlExecutor.exe`. 📍

---

## 🎛️ Advanced settings (`config.json`)

| Setting | Default | What it does |
|---|---|---|
| `n_ctx` | `4096` | 🧾 How much text the model remembers (restart needed) |
| `n_gpu_layers` | `-1` | 🎮 `-1` = all on GPU, `0` = CPU only (restart needed) |
| `port` | `8765` | 🌐 Web port |
| `model` | `""` | 📄 Model file name (empty = auto) |

Creativity, answer length and the others are changed live from the ⚙️ button in the app.

---

## ⚠️ Safety note

The **▶ Run** button runs the code **on your computer, with your permissions**. Read AI-written code before running it. Code is stopped after the time limit (10 s by default).

---

<div align="center">

### 💜 Made by Hevxi / ETA

⭐ Don't forget to star if you like it! ⭐

</div>
