from functools import lru_cache


@lru_cache(maxsize=1)
def model():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file("work/model/tokenizer.json")
    tokenizer.enable_padding()
    tokenizer.enable_truncation(max_length=256)
    session = ort.InferenceSession("work/model/model_quint8_avx2.onnx", providers=["CPUExecutionProvider"])
    return tokenizer, session


def semantic(query, chunks, limit):
    import faiss
    import numpy as np
    tokenizer, session = model()
    index = faiss.IndexFlatIP(384)
    texts = [query] + [c.text for c in chunks]
    for start in range(0, len(texts), 8):
        batch = tokenizer.encode_batch(texts[start:start + 8])
        ids = np.array([x.ids for x in batch], dtype=np.int64)
        mask = np.array([x.attention_mask for x in batch], dtype=np.int64)
        inputs = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        raw = session.run(None, {i.name: inputs[i.name] for i in session.get_inputs()})[0]
        vectors = (raw * mask[..., None]).sum(axis=1).astype("float32")
        faiss.normalize_L2(vectors)
        if start == 0:
            question, vectors = vectors[:1], vectors[1:]
        index.add(vectors)
    scores, ids = index.search(question, limit)
    return [chunks[i].chunk_id for i, score in zip(ids[0], scores[0]) if i >= 0 and score >= .35]
