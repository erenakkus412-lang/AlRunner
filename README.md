<div align="center">

# 🧠 AlExecutor 3.0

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

## ✨ Features (v3)

| | Feature |
|---|---|
| ▶️ | **Live code runner**: Python and JavaScript blocks get a **Run** button with a real terminal: live output, **keyboard input** for `input()` programs, stop button, exit code and time |
| 🤖 | **Auto-run (agent mode)**: the AI's code runs by itself, the output goes back to the AI, and it fixes its own errors (up to 3 tries) |
| 📂 | **Workspace folder**: attach files (or drag & drop), the AI's code can open them by name |
| 🧩 | **9 modes**: General, Code, Python Runner, Data Analysis, Debugging, Code Explainer, Explain Simply, Game Design, Translation |
| 💬 | **Streaming chat** with stop (`Esc`), regenerate, edit last message |
| 💾 | **Saved chats**: search, rename, pin, delete, export to Markdown / JSON |
| 🎨 | **Clean, sharp interface**: syntax highlighting, line numbers, copy / download per code block, dark + light theme |
| 📊 | **Context meter** and **speed stats** (tokens/sec, time to first word) |
| 🔁 | **Switch models** from the sidebar without restarting |
| ⌨️ | **Keyboard shortcuts**: `Ctrl N`, `Ctrl K`, `Ctrl Shift C` (copy last code), `Ctrl Shift R` (run last code) |
| 🎮 | **GPU auto-fallback** to CPU |
| 🔒 | **Local only**: 127.0.0.1, secret token, other websites are blocked |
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
 ┣ 📂 workspace/                           ← files your code can read and write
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

The **▶ Run** button runs the code **on your computer, with your permissions**. Read AI-written code before running it. Auto-run stops code after 20 s, the Run button after 300 s (both changeable in ⚙️ Settings).

---

<div align="center">

### 💜 Made by Hevxi / ETA

⭐ Don't forget to star if you like it! ⭐

</div>
