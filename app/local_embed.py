"""Embeddings multilingües de E5 ejecutados en la CPU local."""

from functools import lru_cache

from . import config


@lru_cache(maxsize=1)
def _load_model():
    from onnxruntime import InferenceSession, SessionOptions
    from tokenizers import Tokenizer

    directory = config.BASE_DIR / config.LOCAL_EMBED_MODEL_DIR
    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")

    opts = SessionOptions()
    opts.intra_op_num_threads = 2
    model = InferenceSession(
        str(directory / "model_quantized.onnx"),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )
    return tokenizer, model


def embed(texts: list[str], prefix: str) -> list[list[float]]:
    import numpy as np

    if not texts:
        return []

    tokenizer, model = _load_model()
    tokens = tokenizer.encode_batch([f"{prefix}: {text}" for text in texts])
    ids = np.asarray([item.ids for item in tokens], dtype=np.int64)
    mask = np.asarray([item.attention_mask for item in tokens], dtype=np.int64)
    inputs = {"input_ids": ids, "attention_mask": mask}
    if any(item.name == "token_type_ids" for item in model.get_inputs()):
        inputs["token_type_ids"] = np.zeros_like(ids)
    hidden = model.run(["last_hidden_state"], inputs)[0]

    # E5 usa el promedio de los tokens reales y normaliza cada vector.
    weights = mask[..., None]
    vectors = (hidden * weights).sum(axis=1) / weights.sum(axis=1)
    return (vectors / np.linalg.norm(vectors, axis=1, keepdims=True)).tolist()
