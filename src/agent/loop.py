"""Agentic temporal search: observe -> plan -> act -> verify, until confident or out of budget.

Stopping rule (first one that applies):
  confident  the verifier's confidence reaches the threshold
  repeated   the verifier gives the same answer twice in a row
  planner    the planner answers and verification is switched off (ablation)
  budget     no frames or steps left; the verifier gives a final answer
"""

from __future__ import annotations

from src.agent import prompts
from src.data.samples import LETTERS, Sample
from src.parsing import parse_answer, parse_float, parse_json, parse_segment
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times

MAX_VERIFY_FRAMES = 8


class TemporalSearchAgent:
    def __init__(self, sample: Sample, video: Video, vlm, retriever, cfg: dict):
        self.sample, self.video, self.vlm, self.retriever = sample, video, vlm, retriever
        self.cfg = cfg["agent"]
        self.seen: dict[float, object] = {}     # timestamp -> image; its size is the budget used
        self.last_times: list[float] = []       # frames returned by the latest tool call
        self.notes: list[str] = []
        self.trace: list[dict] = []

    @property
    def frames_left(self) -> int:
        return self.cfg["max_frames"] - len(self.seen)

    # ---- perceive ---------------------------------------------------------------------------
    def observe(self, label: str, times: list[float]) -> None:
        """Look at new frames and store the description as a note."""
        times = [t for t in times if t not in self.seen][:self.frames_left]
        if not times:
            self.notes.append(f"[{label}] returned no new frames.")
            self.trace.append({"step": label, "times": []})
            return
        frames = {t: self.video.frame(t) for t in times}
        self.seen.update(frames)
        self.last_times = times
        text = self.vlm.generate(with_timestamps(frames)
                                 + [prompts.OBSERVER.format(question=self.sample.prompt())])
        self.notes.append(f"[{label}]\n{text.strip()}")
        self.trace.append({"step": label, "times": times, "raw": text})

    # ---- plan -------------------------------------------------------------------------------
    def plan(self, steps_left: int) -> dict:
        tools = [prompts.TOOL_SEARCH] if self.cfg["use_search"] else []
        text = self.vlm.generate([prompts.PLANNER.format(
            duration=self.video.duration, question=self.sample.prompt(), notes="\n".join(self.notes),
            frames_left=self.frames_left, steps_left=steps_left,
            tools="\n".join(tools + [prompts.TOOL_ZOOM]))])
        self.trace.append({"step": "plan", "raw": text})
        return parse_json(text)

    # ---- act --------------------------------------------------------------------------------
    def act(self, plan: dict) -> None:
        action = plan.get("action")
        if action == "search" and self.cfg["use_search"] and plan.get("query"):
            query = str(plan["query"])
            self.observe(f"search '{query}'", self.retriever.search(self.video, query, self.cfg["top_k"]))
        elif action == "zoom" and (seg := parse_segment([plan.get("t0"), plan.get("t1")], self.video.duration)):
            n = max(1, min(self.cfg["zoom_frames"], self.frames_left))
            self.observe(f"zoom {seg[0]:.1f}-{seg[1]:.1f}s", uniform_times(*seg, n))
        else:
            self.notes.append("[error] Invalid action. Reply with one of the listed JSON actions.")
            self.trace.append({"step": "invalid_action"})

    # ---- check ------------------------------------------------------------------------------
    def verify(self, segment: list[float] | None) -> dict:
        """Re-answer from already seen frames, preferring those inside the proposed segment."""
        times = sorted(self.seen)
        if segment:
            times = [t for t in times if segment[0] <= t <= segment[1]] or times
        if len(times) > MAX_VERIFY_FRAMES:
            times = [times[round(i * (len(times) - 1) / (MAX_VERIFY_FRAMES - 1))] for i in range(MAX_VERIFY_FRAMES)]
        text = self.vlm.generate(with_timestamps({t: self.seen[t] for t in times}) + [prompts.VERIFIER.format(
            duration=self.video.duration, question=self.sample.prompt(), notes="\n".join(self.notes))])
        self.trace.append({"step": "verify", "times": times, "raw": text})
        r = parse_json(text)
        return {"answer": parse_answer(r.get("answer")),
                "confidence": parse_float(r.get("confidence"), 0.0),
                "segment": parse_segment(r.get("segment"), self.video.duration) or segment,
                "missing": r.get("missing", "")}

    def finish(self, answer: int | None, segment: list[float] | None, stop: str) -> Prediction:
        if segment is None:  # fall back to the span of the frames returned by the last tool call
            segment = parse_segment([min(self.last_times), max(self.last_times)], self.video.duration)
        return Prediction(answer, segment, len(self.seen), stop, self.trace)

    # ---- loop -------------------------------------------------------------------------------
    def run(self) -> Prediction:
        self.observe("coarse look", uniform_times(0, self.video.duration, self.cfg["coarse_frames"]))
        last: dict | None = None
        for step in range(self.cfg["max_steps"]):
            plan = self.plan(self.cfg["max_steps"] - step)
            if plan.get("action") != "answer":
                if self.frames_left <= 0:
                    break
                self.act(plan)
                continue
            segment = parse_segment(plan.get("segment"), self.video.duration)
            if not self.cfg["use_verify"]:
                return self.finish(parse_answer(plan.get("answer")), segment, "planner")
            check = self.verify(segment)
            if check["answer"] is not None:
                if check["confidence"] >= self.cfg["confidence"]:
                    return self.finish(check["answer"], check["segment"], "confident")
                if last and last["answer"] == check["answer"]:
                    return self.finish(check["answer"], check["segment"], "repeated")
                last = check
                self.notes.append(f"[verifier] leans to {LETTERS[check['answer']]} with confidence "
                                  f"{check['confidence']:.2f}. Missing: {check['missing'] or 'not stated'}")
        final = self.verify(last["segment"] if last else None)
        if final["answer"] is None and last:
            final = last
        return self.finish(final["answer"], final["segment"], "budget")


def run_agent(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    return TemporalSearchAgent(sample, video, vlm, retriever, cfg).run()
