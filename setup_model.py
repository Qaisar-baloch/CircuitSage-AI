"""Fetch the two public MiniLM runtime files for a fresh checkout."""
from pathlib import Path
from urllib.request import urlretrieve

if __name__ == "__main__":
    folder = Path("work/model")
    folder.mkdir(parents=True, exist_ok=True)
    base = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/"
    for name in ("tokenizer.json", "onnx/model_quint8_avx2.onnx"):
        target = folder / Path(name).name
        temp = target.with_suffix(".part")
        urlretrieve(base + name, temp)
        temp.replace(target)
