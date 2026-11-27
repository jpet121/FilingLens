"""Pinned local sentence encoder. No request or source content leaves this process."""

import hashlib
import os
from pathlib import Path
import threading

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_ID = "all-MiniLM-L6-v2@" + REVISION
HASHES = {
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}


class EncoderUnavailable(Exception):
    pass


class Encoder:
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for name, digest in HASHES.items():
            if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
                raise EncoderUnavailable("Semantic model integrity check failed")
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        self.np = np

    def encode(self, texts):
        encoded = self.tokenizer.encode_batch(texts)
        values = {
            "input_ids": self.np.array(
                [item.ids for item in encoded], dtype=self.np.int64
            ),
            "attention_mask": self.np.array(
                [item.attention_mask for item in encoded], dtype=self.np.int64
            ),
            "token_type_ids": self.np.array(
                [item.type_ids for item in encoded], dtype=self.np.int64
            ),
        }
        values = {item.name: values[item.name] for item in self.session.get_inputs()}
        tokens = self.session.run([self.session.get_outputs()[0].name], values)[0]
        mask = values["attention_mask"][:, :, None]
        pooled = (tokens * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
        return pooled / self.np.linalg.norm(pooled, axis=1, keepdims=True).clip(
            min=1e-12
        )


_lock = threading.Lock()
_encoders: dict[str, Encoder] = {}


def encoder():
    path = os.environ.get("FILINGLENS_SEMANTIC_MODEL")
    if not path:
        raise EncoderUnavailable("Local semantic model is not configured")
    directory = Path(path).resolve()
    with _lock:
        if str(directory) not in _encoders:
            try:
                _encoders[str(directory)] = Encoder(directory)
            except EncoderUnavailable:
                raise
            except Exception:
                raise EncoderUnavailable(
                    "Local semantic model is unavailable"
                ) from None
        return _encoders[str(directory)]
