"""Vision-language model backends behind three calls.

generate(content)        -> free text
choose(content, labels)  -> probability of each label as the next token (one forward pass)
choose_many(images, questions, labels) -> the same for several questions about the same images
"""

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


@dataclass
class Choice:
    probs: list[float]       # sums to 1 over the given labels
    input_tokens: int
    output_tokens: int = 1


@dataclass
class Choices:
    probs: list[list[float]]  # one list per question
    input_tokens: int         # the images are counted once, because they are read once
    output_tokens: int


def _avoid_math_attention() -> None:
    """Keep attention memory low where PyTorch has no flash kernel (all Windows builds).

    transformers passes grouped key/value heads straight to PyTorch. Without flash attention only the
    "math" kernel accepts them, and it stores the full attention matrix: 32 frames then need 13 GB.
    Repeating the heads first gives the same result and allows the memory-efficient kernel.
    """
    import torch
    from transformers.integrations import sdpa_attention

    if not torch.backends.cuda.is_flash_attention_available():
        sdpa_attention.use_gqa_in_sdpa = lambda *args, **kwargs: False


def _read_weights_without_mapping() -> None:
    """Windows only: read the checkpoint tensor by tensor instead of mapping the whole file.

    A mapped checkpoint reserves its full size (6.4 GB) of virtual memory on top of the copy on the
    GPU. When that runs out, Python crashes while loading without any error message.
    """
    import inspect
    import os

    from safetensors import safe_open
    from transformers import modeling_utils

    if os.name == "nt" and "backend" in inspect.getsource(modeling_utils.PreTrainedModel._load_pretrained_model):
        def open_unmapped(*args, **kwargs):
            return safe_open(*args, **{**kwargs, "backend": "pread"})

        modeling_utils.safe_open = open_unmapped


def _encode_images_in_groups(model, size: int = 16) -> None:
    """Run the vision encoder on a few images at a time. Images do not attend to each other there, so the
    result is the same, but 128 frames at once do not fit on a 12 GB card."""
    encode = model.get_image_features

    def grouped(pixel_values, image_grid_thw=None, **kwargs):
        out, features, start = None, [], 0
        for grid in image_grid_thw.split(size):
            end = start + int(grid.prod(-1).sum())
            out = encode(pixel_values[start:end], grid, **kwargs)
            features += list(out.pooler_output)
            start = end
        out.pooler_output = tuple(features)
        return out

    model.get_image_features = grouped


class QwenVLM:
    """Local Hugging Face VLM (Qwen2.5-VL by default). Greedy decoding, so runs are repeatable."""

    def __init__(self, name: str, max_new_tokens: int = 384, revision: str | None = None):
        from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor

        _avoid_math_attention()
        _read_weights_without_mapping()
        self.max_new_tokens = max_new_tokens
        self.processor = AutoProcessor.from_pretrained(name, revision=revision)
        config = AutoConfig.from_pretrained(name, revision=revision)
        quant = getattr(config, "quantization_config", None)
        if quant:
            # The vision encoder of the 4-bit checkpoint is stored unquantized under the name "visual".
            # transformers 5 calls it "model.visual", so its skip list must name it that way too.
            quant["llm_int8_skip_modules"] = [*(quant.get("llm_int8_skip_modules") or []), "model.visual"]
        self.model = AutoModelForImageTextToText.from_pretrained(
            name, revision=revision, config=config, dtype="auto", device_map="auto").eval()
        _encode_images_in_groups(self.model.model)
        broken = [n for n, m in self.model.named_modules()
                  if type(m).__name__ == "Linear4bit" and getattr(m.weight, "quant_state", None) is None]
        assert not broken, f"4-bit layers without quantized weights: {broken[:3]}"

    def _inputs(self, content: Content):
        parts = [{"type": "image", "image": c} if isinstance(c, Image.Image) else {"type": "text", "text": c}
                 for c in content]
        return self.processor.apply_chat_template(
            [{"role": "user", "content": parts}], tokenize=True, add_generation_prompt=True,
            return_dict=True, return_tensors="pt").to(self.model.device)

    def generate(self, content: Content) -> Generation:
        import torch

        inputs = self._inputs(content)
        with torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        n_in = inputs["input_ids"].shape[1]
        new = out[0, n_in:]
        return Generation(self.processor.decode(new, skip_special_tokens=True), n_in, len(new))

    def choose(self, content: Content, labels: list[str]) -> Choice:
        import torch

        ids = [self.processor.tokenizer.encode(x, add_special_tokens=False) for x in labels]
        assert all(len(i) == 1 for i in ids), f"labels must be single tokens: {labels}"
        inputs = self._inputs(content)
        with torch.inference_mode():
            logits = self.model(**inputs, logits_to_keep=1).logits[0, -1].float()
        return Choice(logits[[i[0] for i in ids]].softmax(-1).tolist(), inputs["input_ids"].shape[1])

    def choose_many(self, images: Content, questions: list[str], labels: list[str]) -> Choices:
        """Read the images once, keep the key/value cache and ask every question from there."""
        import torch

        tok = self.processor.tokenizer
        ids = [tok.encode(x, add_special_tokens=False)[0] for x in labels]
        inputs = self._inputs([*images, questions[0]])
        tokens = inputs["input_ids"][0]
        split = int((tokens == tok.convert_tokens_to_ids("<|vision_end|>")).nonzero()[-1]) + 1
        ends = [tok.encode(q + "<|im_end|>\n<|im_start|>assistant\n", add_special_tokens=False) for q in questions]
        assert tokens[split:].tolist() == ends[0], "the chat template changed: the prompt cannot be split"
        probs = []
        with torch.inference_mode():
            first = {k: v[:, :split] if k in ("input_ids", "attention_mask", "mm_token_type_ids") else v
                     for k, v in inputs.items()}
            cache = self.model(**first, use_cache=True, logits_to_keep=1).past_key_values
            for end in ends:
                out = self.model(input_ids=torch.tensor([end], device=tokens.device), past_key_values=cache,
                                 use_cache=True, logits_to_keep=1)
                probs.append(out.logits[0, -1].float()[ids].softmax(-1).tolist())
                cache.crop(-len(end))
                assert cache.get_seq_length() == split
        return Choices(probs, split + sum(map(len, ends)), len(ends))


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

    def choose(self, content: Content, labels: list[str]) -> Choice:
        n = len(labels)
        return Choice([0.5] + [0.5 / (n - 1)] * (n - 1), sum(len(c) for c in content if isinstance(c, str)) // 4)

    def choose_many(self, images: Content, questions: list[str], labels: list[str]) -> Choices:
        return Choices([self.choose([q], labels).probs for q in questions], sum(map(len, questions)) // 4, len(questions))


class Meter:
    """Wraps a VLM and adds up calls, tokens and time for one question."""

    def __init__(self, vlm):
        self.vlm = vlm
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "model_seconds": 0.0, "images": 0}

    def generate(self, content: Content) -> str:
        return self._timed(self.vlm.generate, content).text

    def choose(self, content: Content, labels: list[str]) -> list[float]:
        return self._timed(self.vlm.choose, content, labels).probs

    def choose_many(self, images: Content, questions: list[str], labels: list[str]) -> list[list[float]]:
        return self._timed(self.vlm.choose_many, images, questions, labels).probs

    def _timed(self, call, *args):
        start = time.perf_counter()
        g = call(*args)
        self.usage["calls"] += 1
        self.usage["images"] += sum(not isinstance(c, str) for c in args[0])  # repeated frames count again
        self.usage["input_tokens"] += g.input_tokens
        self.usage["output_tokens"] += g.output_tokens
        self.usage["model_seconds"] += time.perf_counter() - start
        return g


def reset_peak_memory() -> None:
    """Start every question with a clean GPU cache.

    PyTorch keeps freed memory for itself. After many questions of different sizes the 12 GB card was
    full and some calls took 31 s instead of 8 s, which would make the timing comparison unfair.
    """
    import torch

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def peak_memory_gb() -> float:
    import torch

    return torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0


def build_vlm(cfg: dict):
    m = cfg["model"]
    if m["backend"] == "mock":
        return MockVLM()
    if m["backend"] == "qwen":
        return QwenVLM(m["name"], m["max_new_tokens"], m["revision"])
    raise ValueError(f"unknown backend: {m['backend']}")
