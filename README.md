# AlRunner
This is an AI runner tool that uses your own computer's power. It supports both visual and text models, and allows you to make various adjustments
<div align="center">

# 🧠 AlExecutor

### ⚡ An AI that runs fully offline, right on your own computer ⚡

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![llama.cpp](https://img.shields.io/badge/llama.cpp-GGUF-FF6F00?style=for-the-badge)
![Model](https://img.shields.io/badge/Model-Qwen2.5--Coder_7B-7C3AED?style=for-the-badge)
![GPU](https://img.shields.io/badge/GPU-Supported-76B900?style=for-the-badge&logo=nvidia&logoColor=white)
![Offline](https://img.shields.io/badge/Internet-Not_Required-22C55E?style=for-the-badge)
![Platform](https://img.shields.io/badge/Windows-EXE-0078D6?style=for-the-badge&logo=windows&logoColor=white)

**Your model. Your computer. Zero cloud.** 🚀

</div>

---

## ✨ What is this?

AlExecutor is a small, fast Python project that runs the **Qwen2.5-Coder 7B** model directly on your computer.
It loads the model, asks **"Merhaba, nasılsın?"** ("Hello, how are you?") and prints the answer. 🎯

> 💡 Your data never leaves your machine. No subscription, no internet.

---

## 🎁 Features

| | Feature |
|---|---|
| 🔒 | **Fully local**: everything runs on your machine |
| ⚡ | **GPU acceleration**: all layers are loaded onto the graphics card |
| 📦 | **EXE support**: build a one-click program with PyInstaller |
| 🪶 | **Minimal code**: just a few lines |
| 🤖 | **Code-focused model**: Qwen2.5-Coder |

---

## 📁 Project Structure

```
📦 asd
 ┣ 🐍 AlExecutor.py                        ← main code
 ┣ 🧠 qwen2.5-coder-7b-instruct-q4_0.gguf  ← AI model (~4.4 GB)
 ┣ 🛠️ deneme.spec                          ← PyInstaller config
 ┣ 🚀 deneme.exe                           ← compiled program
 ┣ 📂 build/                               ← temporary build files
 ┗ 📂 dist/                                ← build output
```

---

## 🧰 Requirements

- 🐍 Python 3
- 📚 `llama-cpp-python`
- 🎮 (Optional) A graphics card, much faster

```bash
pip install llama-cpp-python
```

---

## ▶️ Run

```bash
python AlExecutor.py
```

> ⚠️ The `.gguf` model file must be in the **same folder** as `AlExecutor.py`.

---

## 📦 Build the EXE

```bash
pyinstaller deneme.spec
```

Then put the `.gguf` file next to the EXE. The program looks for the model in its own folder. 📍

> 🚨 **Heads up:** `deneme.spec` expects a file named `deneme.py`, but the code is in `AlExecutor.py`.
> Either rename the file to `deneme.py` **or** change the name inside the spec to `AlExecutor.py`.

---

## 🎛️ Settings

| Setting | Value | What it does |
|---|---|---|
| `n_gpu_layers` | `-1` | 🎮 Loads everything onto the GPU (use `0` if you have no GPU) |
| `n_ctx` | `2048` | 🧾 How much text the model can keep in mind at once |
| `max_tokens` | `32` | ✂️ Maximum length of the answer |

---

<div align="center">

### 💜 Made by Hevxi / ETA

⭐ Don't forget to star if you like it! ⭐

</div>
