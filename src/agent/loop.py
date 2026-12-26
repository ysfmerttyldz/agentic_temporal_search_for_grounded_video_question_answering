"""Agentic temporal search: search first, plan only when needed.

First steps (always the same): coarse look -> find the event of the question and look next to it (or
search for the question) -> verify. If the answer is confident and the event was clearly visible, stop.
Otherwise the planner takes over: observe -> plan -> act -> verify, until confident or out of budget.

Questions of the form "what happens after/before X" get an extra tool, `follow`: it finds event X
and looks at the time right after or before it.

The planner may only answer after a tool has returned new frames since the last verification, so
every answer rests on evidence that was looked up for it.

Stopping rule (first one that applies):
  first_check the first steps were enough, the planner was never asked
  confident  the probability of the verifier's option letter reaches the threshold
  repeated   the verifier gives the same answer twice in a row
  planner    the planner answers and verification is switched off (ablation)
  budget     no frames or steps left; the verifier gives a final answer
  fixed      the planner is switched off (ablation): one fixed tool call, then the verifier
"""

from __future__ import annotations

import re
from string import ascii_uppercase

import numpy as np

from src.agent import prompts
from src.data.samples import LETTERS, Sample
from src.parsing import parse_answer, parse_float, parse_json, parse_relation, parse_segment
from src.prediction import Prediction, with_timestamps
from src.video.frames import Video, uniform_times
from src.video.retriever import peak_segment, top_k_times

MAX_VERIFY_FRAMES = 8
COARSE = "coarse look"


def keep_real_times(text: str, times: list[float]) -> str:
    """Drop lines about timestamps that were not shown. Small models tend to invent more of them."""
    lines = []
    for line in filter(None, (x.strip() for x in text.splitlines())):
        m = re.search(r"t\s*=\s*(\d+(?:\.\d+)?)", line)
        if m is None or any(abs(float(m.group(1)) - t) < 0.11 for t in times):
            lines.append(line)
    return "\n".join(lines) or "Nothing relevant described."


class TemporalSearchAgent:
    def __init__(self, sample: Sample, video: Video, vlm, retriever, cfg: dict):
        self.sample, self.video, self.vlm, self.retriever = sample, video, vlm, retriever
        self.cfg = cfg["agent"]
        self.seen: dict[float, object] = {}     # timestamp -> image; its size is the budget used
        self.last_times: list[float] = []       # frames returned by the latest tool call
        self.candidates: list[list[float]] = [] # possible evidence segments found on the way
        self.relation = parse_relation(sample.question) if self.cfg["use_follow"] else None
        self.anchors: list[float] = []          # event moments that were already followed
        self.event_prob: float | None = None    # how clearly the followed event was visible
        self.fresh = False                      # new targeted frames since the last verification?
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
                                 + [prompts.OBSERVER.format(question=self.sample.prompt(), times=", ".join(
                                     f"t={t:.1f}s" for t in sorted(frames)))])
        self.notes.append(f"[{label}]\n{keep_real_times(text, times)}")
        self.fresh = label != COARSE
        self.trace.append({"step": label, "times": times, "raw": text})

    # ---- plan -------------------------------------------------------------------------------
    def plan(self, steps_left: int, only_answer: bool = False) -> dict:
        tools = [prompts.TOOL_FOLLOW.format(relation=self.relation[0], event=self.relation[1])] if self.relation else []
        tools += ([prompts.TOOL_SEARCH] if self.cfg["use_search"] else []) + [prompts.TOOL_ZOOM]
        if only_answer:
            tools = [prompts.TOOL_ANSWER]
        elif self.fresh:
            tools.append(prompts.TOOL_ANSWER)
        text = self.vlm.generate([prompts.PLANNER.format(
            duration=self.video.duration, question=self.sample.prompt(), notes="\n".join(self.notes),
            frames_left=self.frames_left, steps_left=steps_left,
            tools="\n".join(tools))])
        self.trace.append({"step": "plan", "raw": text})
        return parse_json(text)

    # ---- act --------------------------------------------------------------------------------
    def follow(self, event: str) -> None:
        """Find an event, then look at the time right after (or before) it."""
        relation, _, where = self.relation
        times, scores = self.retriever.scores(self.video, [event])
        if where is not None:  # the question says "at the start", "in the middle" or "at the end"
            scores = scores - self.cfg["position_weight"] * np.abs((times + 0.5) / self.video.duration - where)
        new = np.array([all(abs(t - a) >= 1.5 for a in self.anchors) for t in times])
        hits = top_k_times(times[new], scores[new], min(self.cfg["anchor_candidates"], self.frames_left))
        if not hits:
            self.observe(f"follow '{event}'", [])
            return
        # The retriever proposes moments, the VLM checks in the frames which one shows the event.
        frames = {t: self.video.frame(t) for t in hits}
        self.seen.update(frames)
        probs = [self.vlm.choose([frames[t], prompts.CHECK_EVENT.format(event=event)], ["Yes", "No"])[0] for t in hits]
        anchor = hits[max(range(len(hits)), key=probs.__getitem__)]
        self.anchors.append(anchor)
        self.event_prob = max(probs)
        self.trace.append({"step": f"anchor '{event}'", "times": hits, "raw": str([round(p, 3) for p in probs])})

        def window(t: float) -> list[float]:
            w = self.cfg["follow_seconds"]
            return parse_segment([t, t + w] if relation == "after" else [t - w, t], self.video.duration)

        self.candidates += [window(t) for t in hits if t != anchor] + [window(anchor)]
        self.observe(f"{relation} '{event}' at {anchor:.1f}s", uniform_times(*window(anchor), self.cfg["zoom_frames"]))

    def act(self, plan: dict) -> None:
        action = plan.get("action")
        if action == "follow" and self.relation:
            self.follow(str(plan.get("event") or self.relation[1]))
        elif action == "search" and self.cfg["use_search"] and plan.get("query"):
            query = str(plan["query"])
            # The question keeps the context, the query names the action (as in DiffGround).
            times, scores = self.retriever.scores(self.video, [self.sample.question, query])
            # Look only at moments that were not seen yet, so a repeated query still brings new frames.
            new = np.array([all(abs(t - s) >= 0.5 for s in self.seen) for t in times])
            hits = top_k_times(times[new], scores[new], self.cfg["top_k"])
            # The best moments are candidates even if they were seen before, and so is every new frame.
            best = top_k_times(times, scores, self.cfg["top_k"])
            self.candidates += [peak_segment(times, scores, t) for t in sorted({*best, *hits})]
            self.observe(f"search '{query}'", hits)
        elif action == "zoom" and (seg := parse_segment([plan.get("t0"), plan.get("t1")], self.video.duration)):
            n = max(1, min(self.cfg["zoom_frames"], self.frames_left))
            self.candidates.append(seg)
            self.observe(f"zoom {seg[0]:.1f}-{seg[1]:.1f}s", uniform_times(*seg, n))
        else:
            self.notes.append("[error] Invalid action. Reply with one of the listed JSON actions.")
            self.trace.append({"step": "invalid_action"})

    # ---- check ------------------------------------------------------------------------------
    def seen_in(self, t0: float, t1: float, limit: int = MAX_VERIFY_FRAMES) -> dict:
        """At most `limit` already seen frames inside [t0, t1], evenly spread."""
        times = [t for t in sorted(self.seen) if t0 <= t <= t1]
        if len(times) > limit:
            times = [times[round(i * (len(times) - 1) / (limit - 1))] for i in range(limit)]
        return {t: self.seen[t] for t in times}

    def verify(self, segment: list[float] | None) -> dict:
        """Re-answer from the frames themselves. No new frames are used."""
        t0, t1 = segment or [0, self.video.duration]
        pad = (t1 - t0) / 2
        frames = self.seen_in(t0 - pad, t1 + pad) or self.seen_in(0, self.video.duration)
        context = dict(duration=self.video.duration, question=self.sample.prompt(),
                       notes="\n".join(self.notes) if self.cfg["verifier_sees_notes"] else "(not shown)")
        if self.cfg["verbal_confidence"]:
            text = self.vlm.generate(with_timestamps(frames) + [prompts.VERIFIER.format(**context)])
            r = parse_json(text)
            check = {"answer": parse_answer(r.get("answer")), "confidence": parse_float(r.get("confidence"), 0.0)}
            hint = f"Missing: {r.get('missing') or 'not stated'}"
        else:
            probs = self.vlm.choose(with_timestamps(frames) + [prompts.CHECK_ANSWER.format(**context)],
                                    list(LETTERS[:len(self.sample.options)]))
            text = [round(p, 3) for p in probs]
            first, second = sorted(range(len(probs)), key=lambda i: -probs[i])[:2]
            check = {"answer": first, "confidence": probs[first]}
            hint = f"The alternative is {LETTERS[second]}. Look for evidence that separates the two."
        self.trace.append({"step": "verify", "times": list(frames), "raw": str(text), **check})
        return {**check, "segment": segment, "hint": hint}

    def judge(self, answer: int, spans: list[list[float]]) -> list[float]:
        """How well does each span show the evidence for the answer? Uses only frames that were already seen.

        padded   one yes/no question per span, with the frames around it (idea of VideoMind's verifier)
        inside   one yes/no question per span, with only the frames inside it
        choose   all frames in one call: which of these spans?
        grouped  one call, at most 3 frames per span, shown span by span
        """
        how, question, option = self.cfg["judge"], self.sample.question, self.sample.options[answer]
        if how in ("padded", "inside"):
            scores = []
            for t0, t1 in spans:
                pad = (t1 - t0) / 2 if how == "padded" else 0
                prompt = (prompts.CHECK_SEGMENT.format(question=self.sample.prompt(), answer=option, t0=t0, t1=t1)
                          if how == "padded" else prompts.CHECK_INSIDE.format(question=question, answer=option))
                scores.append(self.vlm.choose(with_timestamps(self.seen_in(t0 - pad, t1 + pad)) + [prompt],
                                              ["Yes", "No"])[0])
            return scores
        names = ascii_uppercase[:len(spans)]
        text = [f"{n}. {t0:.1f}s to {t1:.1f}s" for n, (t0, t1) in zip(names, spans)]
        if how == "choose":
            content = with_timestamps(self.seen)
        elif how == "grouped":
            content = [x for line, span in zip(text, spans)
                       for x in (f"Time span {line}", *with_timestamps(self.seen_in(*span, limit=3)))]
        else:
            raise ValueError(f"unknown judge: {how}")
        return self.vlm.choose(content + [prompts.CHOOSE_SEGMENT.format(
            question=question, answer=option, spans="\n".join(text))], list(names))

    def ground(self, answer: int | None, proposed: list[float] | None) -> list[float]:
        """Pick the evidence among the planner's segment, zoomed spans, spans next to the event and search peaks."""
        fallback = parse_segment([min(self.last_times), max(self.last_times)], self.video.duration)
        candidates = ([proposed] if proposed else []) + self.candidates[::-1]  # latest first
        unique = []
        for c in (parse_segment(c, self.video.duration) for c in candidates):
            if c not in unique and self.seen_in(*c):
                unique.append(c)
        if not self.cfg["score_segments"] or answer is None or len(unique) < 2:
            return unique[0] if unique else fallback  # never a span without a seen frame
        unique = unique[:self.cfg["max_candidates"]]
        scores = self.judge(answer, unique)
        best = max(range(len(scores)), key=scores.__getitem__)
        self.trace.append({"step": "ground", "raw": str([[c, round(p, 3)] for c, p in zip(unique, scores)])})
        return unique[best]

    def finish(self, answer: int | None, segment: list[float] | None, stop: str) -> Prediction:
        return Prediction(answer, self.ground(answer, segment), len(self.seen), stop, self.trace)

    def note_check(self, check: dict) -> None:
        self.notes.append(f"[verifier] leans to {LETTERS[check['answer']]} with confidence "
                          f"{check['confidence']:.2f}. {check['hint']}")

    # ---- loop -------------------------------------------------------------------------------
    def run(self) -> Prediction:
        self.observe(COARSE, uniform_times(0, self.video.duration, self.cfg["coarse_frames"]))
        last: dict | None = None
        if self.cfg["fixed_first"] or not self.cfg["use_planner"]:
            self.act({"action": "follow"} if self.relation else {"action": "search", "query": self.sample.question})
            segment = parse_segment([min(self.last_times), max(self.last_times)], self.video.duration)
            if not self.cfg["use_planner"]:
                return self.finish(self.verify(segment)["answer"], segment, "fixed")
            if self.cfg["use_verify"]:
                last = self.verify(segment)
                self.fresh = False
                event_clear = self.event_prob is None or self.event_prob >= self.cfg["event_confidence"]
                if last["answer"] is not None and last["confidence"] >= self.cfg["confidence"] and event_clear:
                    return self.finish(last["answer"], segment, "first_check")
                if last["answer"] is not None:
                    self.note_check(last)
                if not event_clear:
                    self.notes.append(f"[check] \"{self.relation[1]}\" is not clearly visible at {self.anchors[-1]:.1f}s. "
                                      "The event may be at another moment.")
        for step in range(self.cfg["max_steps"]):
            plan = self.plan(self.cfg["max_steps"] - step)
            if plan.get("action") == "answer" and not self.fresh and self.frames_left > 0:
                # An answer needs evidence that was looked up for it. Without any, treat the
                # proposed segment as a hypothesis and look at it closely first. For after/before
                # questions the evidence is next to the named event, so look there instead.
                t0, t1 = parse_segment(plan.get("segment"), self.video.duration) or [0, self.video.duration]
                plan = ({"action": "follow"} if self.relation and not self.anchors
                        else {"action": "zoom", "t0": t0, "t1": t1})
            if plan.get("action") != "answer":
                if self.frames_left <= 0:
                    break
                self.act(plan)
                continue
            segment = parse_segment(plan.get("segment"), self.video.duration)
            self.fresh = False
            if not self.cfg["use_verify"]:
                return self.finish(parse_answer(plan.get("answer")), segment, "planner")
            check = self.verify(segment)
            if check["answer"] is not None:
                if check["confidence"] >= self.cfg["confidence"]:
                    return self.finish(check["answer"], check["segment"], "confident")
                if last and last["answer"] == check["answer"]:
                    return self.finish(check["answer"], check["segment"], "repeated")
                last = check
                self.note_check(check)
        if not self.cfg["use_verify"]:  # the ablation must not fall back on the verifier here
            plan = self.plan(0, only_answer=True)
            return self.finish(parse_answer(plan.get("answer")),
                               parse_segment(plan.get("segment"), self.video.duration), "budget")
        final = self.verify(None)
        if final["answer"] is None and last:
            final = last
        # The earlier segment was evidence for the earlier answer. A new answer needs its own.
        same = last is not None and last["answer"] == final["answer"]
        return self.finish(final["answer"], last["segment"] if same else None, "budget")


def run_agent(sample: Sample, video: Video, vlm, cfg: dict, retriever=None) -> Prediction:
    return TemporalSearchAgent(sample, video, vlm, retriever, cfg).run()
