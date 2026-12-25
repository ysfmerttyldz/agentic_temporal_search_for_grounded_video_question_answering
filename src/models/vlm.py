"""Vision-language model backends behind one call: generate(content) -> Generation."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from PIL import Image

Content = list  # interleaved str and PIL.Image


@dataclass
class Generation:
    text: str
    input_tokens: int
    output_tokens: int


class QwenVLM:
    """Local Hugging Face VLM (Qwen2.5-VL by default). Greedy decoding, so runs are repeatable."""

    def __init__(self, name: str, max_new_tokens: int = 384):
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.max_new_tokens = max_new_tokens
        self.processor = AutoProcessor.from_pretrained(name)
        self.model = AutoModelForImageTextToText.from_pretrained(name, dtype="auto", device_map="auto").eval()

    def generate(self, content: Content) -> Generation:
        import torch

        parts = [{"type": "image", "image": c} if isinstance(c, Image.Image) else {"type": "text", "text": c}
                 for c in content]
        inputs = self.processor.apply_chat_template(
            [{"role": "user", "content": parts}], tokenize=True, add_generation_prompt=True,
            return_dict=True, return_tensors="pt").to(self.model.device)
        with torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        n_in = inputs["input_ids"].shape[1]
        new = out[0, n_in:]
        return Generation(self.processor.decode(new, skip_special_tokens=True), n_in, len(new))


class MockVLM:
    """Scripted replies that exercise every branch of the pipeline. Its answers are meaningless."""

    def generate(self, content: Content) -> Generation:
        text = "\n".join(c for c in content if isinstance(c, str))
        if "ROLE: planner" in text:
            if "[search" not in text and "search(" in text:
                reply = {"action": "search", "query": "person moving"}
            elif "[zoom" not in text:
                reply = {"action": "zoom", "t0": 1, "t1": 6}
            else:
                reply = {"action": "answer", "answer": "A", "segment": [1, 6]}
        elif "ROLE: observer" in text:
            return Generation("A person is visible.", len(text) // 4, 5)
        else:
            reply = {"answer": "A", "confidence": 0.6, "segment": [1, 6]}
        out = json.dumps(reply)
        return Generation(out, len(text) // 4, len(out) // 4)


class Meter:
    """Wraps a VLM and adds up calls, tokens and time for one question."""

    def __init__(self, vlm):
        self.vlm = vlm
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "model_seconds": 0.0}

    def generate(self, content: Content) -> str:
        start = time.perf_counter()
        g = self.vlm.generate(content)
        self.usage["calls"] += 1
        self.usage["input_tokens"] += g.input_tokens
        self.usage["output_tokens"] += g.output_tokens
        self.usage["model_seconds"] += time.perf_counter() - start
        return g.text


def build_vlm(cfg: dict):
    m = cfg["model"]
    if m["backend"] == "mock":
        return MockVLM()
    if m["backend"] == "qwen":
        return QwenVLM(m["name"], m["max_new_tokens"])
    raise ValueError(f"unknown backend: {m['backend']}")
