# AlRunner
This is an AI runner tool that uses your own computer's power. It supports both visual and text models, and allows you to make various adjustments
# AlExecutor

Bilgisayarında **yerel olarak** çalışan küçük bir yapay zeka (LLM) denemesi.
İnternet gerekmez. Qwen2.5-Coder 7B modelini yükler, "Merhaba, nasılsın?" diye sorar ve cevabı ekrana yazar.

## Klasördekiler

| Dosya / Klasör | Ne işe yarar |
|---|---|
| `AlExecutor.py` | Ana kod. Modeli yükler ve bir soru sorar. |
| `qwen2.5-coder-7b-instruct-q4_0.gguf` | Yapay zeka modeli (~4.4 GB). |
| `deneme.spec` | PyInstaller ayar dosyası (EXE yapmak için). |
| `deneme.exe` | Derlenmiş çalıştırılabilir dosya. |
| `build/`, `dist/` | PyInstaller'ın ürettiği geçici ve çıktı klasörleri. |

## Gereksinimler

- Python 3
- `llama-cpp-python` (`pip install llama-cpp-python`)
- Ekran kartı varsa GPU desteği kullanılır (`n_gpu_layers=-1`)

## Çalıştırma

```
python AlExecutor.py
```

Model dosyası, `AlExecutor.py` ile **aynı klasörde** olmalı.

## EXE yapma

```
pyinstaller deneme.spec
```

Sonra `.gguf` model dosyasını EXE'nin yanına koy. Kod modeli EXE'nin bulunduğu klasörde arar.

> Not: `deneme.spec` dosyası `deneme.py` adlı bir dosyayı bekliyor, ama klasörde `AlExecutor.py` var.
> Ya `.py` dosyasının adını `deneme.py` yap, ya da spec içindeki adı `AlExecutor.py` olarak değiştir.

## Ayarlar (`AlExecutor.py` içinde)

- `n_ctx=2048`: modelin aynı anda hatırlayabileceği metin uzunluğu
- `max_tokens=32`: cevabın en fazla uzunluğu
- `n_gpu_layers=-1`: tüm katmanları GPU'ya yükler (GPU yoksa `0` yap)
