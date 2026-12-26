"""Fast checks that need no dataset, GPU or model download."""

import copy
import dataclasses

import cv2
import numpy as np
import pytest

from src.agent.loop import TemporalSearchAgent, keep_real_times, run_agent
from src.agent.scan import evidence_curves, run_scan
from src.baselines.single_pass import pick_times
from src.config import apply_ablation, load_config
from src.data.samples import Sample
from src.eval.adaptive import VARIANTS, search
from src.eval.evidence import outside, random_window, spread, window
from src.eval.metrics import estimate_cost, evaluate, iou_iop, paired_difference
from src.models.vlm import Generation, MockVLM
from src.parsing import parse_answer, parse_json, parse_relation, parse_segment
from src.runner import read_jsonl, run_id, run_method
from src.video.frames import Video, uniform_times
from src.video.retriever import MockRetriever, peak_segment, top_k_times


@pytest.fixture
def cfg():
    c = copy.deepcopy(load_config())
    c["model"]["backend"] = "mock"
    c["agent"]["fixed_first"] = False  # most tests script the planner from the first step on
    c["agent"]["judge"] = "padded"     # the scripted judge answers yes/no questions
    return c


@pytest.fixture
def hybrid(cfg):
    cfg["agent"]["fixed_first"] = True
    return cfg


@pytest.fixture
def sample(tmp_path):
    path = tmp_path / "v1.mp4"
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
    for i in range(200):  # 20 seconds
        w.write(np.full((48, 64, 3), i, np.uint8))
    w.release()
    return Sample("v1_0", "v1", path, "what happens", ["a", "b", "c", "d", "e"], 0, "CW", [[2.0, 7.0]])


class Scripted:
    """VLM that replays fixed planner and verifier replies."""

    def __init__(self, planner, verifier):
        self.planner, self.verifier = iter(planner), iter(verifier)

    def generate(self, content):
        text = content[-1]
        reply = (next(self.planner) if "ROLE: planner" in text
                 else next(self.verifier) if "ROLE: verifier" in text else "note")
        return Generation(reply, 1, 1).text

    def choose(self, content, labels):
        """Verifier: next scripted probabilities. Judge: prefers the segment that starts at 1 s."""
        if labels == ["Yes", "No"]:
            return [0.9, 0.1] if "from 1.0s" in content[-1] else [0.2, 0.8]
        return next(self.verifier)


def agent(sample, cfg, planner, verifier):
    with Video(sample.video_path) as v:
        return run_agent(sample, v, Scripted(planner, verifier), cfg, MockRetriever())


def test_video_and_sampling(sample):
    with Video(sample.video_path) as v:
        assert v.duration == pytest.approx(20)
        assert v.frame(999).size == (64, 48)  # past the end is clamped
    assert uniform_times(0, 8, 4) == [1, 3, 5, 7]


def test_top_k_keeps_a_gap():
    assert top_k_times(np.arange(5.0), np.arange(5.0), 0) == []
    assert top_k_times(np.arange(5.0), np.array([0, 9, 8, 1, 7]), 2) == [1.0, 4.0]


def test_parsing():
    assert parse_json('Sure: ```json\n{"answer": "B"}\n```') == {"answer": "B"}
    assert parse_json("no json {oops") == {}
    assert [parse_answer(x) for x in ("B", "(c) red", "Dog", None)] == [1, 2, None, None]
    assert parse_segment([9, 4], 20) == [4, 9]
    assert parse_segment([5, 5], 20) == [4.5, 5.5]  # points are widened
    assert parse_segment([-3, 99], 20) == [0, 20]
    assert parse_segment("x", 20) is None
    assert parse_segment(["2.5s", "7 s"], 20) == [2.5, 7.0]
    assert parse_segment([None, 3], 20) is None


def test_time_spans_that_are_not_json():
    for text in ('{"answer": "A. x", "segment": [1.4 - 4.2]}', '[{"answer": "A", "segment": [1.4s, 4.2s]}]'):
        reply = parse_json(text)
        assert parse_answer(reply["answer"]) == 0 and parse_segment(reply["segment"], 20) == [1.4, 4.2]


def test_relation_at_the_front_or_in_both_directions():
    assert parse_relation("After sitting down, what does he do") == ("after", "sitting down", None)
    assert parse_relation("what does he do before and after adding salt") is None


def test_half_written_line_is_dropped(tmp_path):
    f = tmp_path / "preds.jsonl"
    f.write_text('{"qid": 1}\n{"qid": 2', encoding="utf-8")
    assert read_jsonl(f) == [{"qid": 1}] and f.read_text(encoding="utf-8") == '{"qid": 1}\n'


@pytest.mark.parametrize("how", ["padded", "inside", "choose", "grouped"])
def test_judges_only_see_what_they_should(sample, cfg, how):
    calls = []

    class Spy:
        def choose(self, content, labels):
            calls.append((content, labels))
            return [0.1] * (len(labels) - 1) + [0.9]

    with Video(sample.video_path) as v:
        a = TemporalSearchAgent(sample, v, Spy(), MockRetriever(), cfg)
        a.cfg = {**a.cfg, "judge": how}
        a.seen = {float(t): v.frame(t) for t in range(20)}
        scores = a.judge(0, [[2.0, 6.0], [10.0, 14.0]])
    times = [[float(x[2:-1]) for x in c if isinstance(x, str) and x.startswith("t=")] for c, _ in calls]
    assert len(scores) == 2 and len(calls) == (2 if how in ("padded", "inside") else 1)
    expected = {"padded": [[0, 1, 2, 3, 5, 6, 7, 8], [8, 9, 10, 11, 13, 14, 15, 16]],  # 9 frames, thinned to 8
                "inside": [[2, 3, 4, 5, 6], [10, 11, 12, 13, 14]],
                "choose": [list(range(20))], "grouped": [[2, 4, 6, 10, 12, 14]]}[how]
    assert times == expected


def test_default_judge_returns_the_chosen_span(sample, cfg):
    cfg["agent"]["judge"] = load_config()["agent"]["judge"]

    class Spy:
        def choose(self, content, labels):
            return [0.1, 0.8, 0.1][:len(labels)]

    with Video(sample.video_path) as v:
        a = TemporalSearchAgent(sample, v, Spy(), MockRetriever(), cfg)
        a.seen = {float(t): v.frame(t) for t in range(20)}
        a.last_times, a.candidates = [1.0], [[10.0, 14.0], [2.0, 6.0]]  # judged latest first
        assert a.ground(0, None) == [10.0, 14.0]


def test_new_answer_does_not_inherit_old_evidence(sample, cfg):
    cfg["agent"] |= {"max_steps": 2, "score_segments": False}
    p = agent(sample, cfg, ['{"action": "zoom", "t0": 10, "t1": 14}', '{"action": "answer", "answer": "A", "segment": [1, 6]}'],
              [[0.4, 0.2, 0.2, 0.1, 0.1], [0.1, 0.6, 0.1, 0.1, 0.1]])
    assert (p.stop, p.answer, p.segment) == ("budget", 1, [10, 14])


def test_parse_relation():
    assert parse_relation("what did he do after sitting down at the start") == ("after", "sitting down", 0.0)
    assert parse_relation("what did he do before the dog ran?") == ("before", "the dog ran", None)
    assert parse_relation("why is the baby smiling") is None


def test_iou_iop():
    assert iou_iop([0, 10], [5, 15]) == pytest.approx((1 / 3, 0.5))
    assert iou_iop([0, 1], [5, 6]) == (0.0, 0.0)


def test_metrics():
    base = dict(qtype="CW", n_frames=1, calls=1, input_tokens=1_000_000, output_tokens=0, model_seconds=0)
    m = evaluate([
        dict(base, answer=0, prediction=0, segments=[[0, 1], [4, 8]], pred_segment=[4, 8]),   # right + grounded
        dict(base, answer=0, prediction=0, segments=[[0, 2]], pred_segment=[10, 12]),         # right, not grounded
        dict(base, answer=0, prediction=None, segments=[[0, 2]], pred_segment=None),          # no answer
    ])
    assert m["Acc"] == pytest.approx(200 / 3)
    assert m["Acc@GQA"] == pytest.approx(100 / 3)
    assert estimate_cost([base], {"input_per_mtok": 0.1, "output_per_mtok": 0.5}) == pytest.approx(0.1)


ANSWER = '{"action": "answer", "answer": "B", "segment": [1, 6]}'
ZOOM = '{"action": "zoom", "t0": 1, "t1": 6}'


def test_agent_stops_when_confident(sample, cfg):
    p = agent(sample, cfg, [ZOOM, ANSWER], [[0.05, 0.05, 0.9, 0, 0]])
    assert (p.stop, p.answer, p.segment) == ("confident", 2, [1, 6])


def test_agent_stops_on_repeated_answer(sample, cfg):
    p = agent(sample, cfg, [ZOOM, ANSWER, '{"action": "search", "query": "dog"}', ANSWER],
              [[0.2, 0.4, 0.2, 0.1, 0.1]] * 2)
    assert (p.stop, p.answer) == ("repeated", 1)


def test_early_answer_becomes_a_zoom(sample, cfg):
    p = agent(sample, cfg, [ANSWER, ANSWER], [[0, 1, 0, 0, 0]])
    assert [t["step"] for t in p.trace][:4] == ["coarse look", "plan", "zoom 1.0-6.0s", "plan"]
    assert (p.stop, p.n_frames) == ("confident", 14)


def test_invented_timestamps_are_dropped():
    assert keep_real_times("t=2.5s: a dog\nt=9.0s: a cat", [2.54]) == "t=2.5s: a dog"


def test_agent_respects_budget_and_survives_garbage(sample, cfg):
    zooms = [f'{{"action": "zoom", "t0": {i}, "t1": {i + 3}}}' for i in range(20)]
    cfg["agent"] |= {"max_frames": 16, "max_steps": 20}
    p = agent(sample, cfg, zooms, [[0.3, 0.2, 0.2, 0.2, 0.1]])
    assert (p.stop, p.n_frames) == ("budget", 16)
    cfg["agent"]["verbal_confidence"] = True
    p = agent(sample, cfg, ["garbage"] * 20, ["garbage"])
    assert (p.stop, p.answer) == ("budget", None) and p.segment


def test_ablations(sample, cfg):
    p = agent(sample, apply_ablation(cfg, "no_verify"), [ZOOM, ANSWER], [])
    assert (p.stop, p.answer) == ("planner", 1)
    p = agent(sample, apply_ablation(cfg, "no_search"), ['{"action": "search", "query": "x"}', ZOOM, ANSWER],
              [[0, 1, 0, 0, 0]])
    assert p.trace[2]["step"] == "invalid_action"


def test_follow_looks_next_to_the_event(sample, cfg):
    for word in ("after", "before"):
        q = dataclasses.replace(sample, question=f"what does he do {word} jumping in the middle")
        p = agent(q, cfg, ['{"action": "follow", "event": "jumping"}', ANSWER], [[0, 1, 0, 0, 0]])
        anchor, look = p.trace[2], p.trace[3]
        times = anchor["times"][:1]  # the scripted judge likes all moments equally, so the first wins
        assert look["step"].startswith(f"{word} 'jumping'") and look["times"]
        assert all((t >= times[0]) == (word == "after") for t in look["times"])
        assert p.n_frames <= cfg["agent"]["max_frames"] and p.stop == "confident"
    # an answer without evidence is redirected to the event; without the tool it becomes a zoom
    names = lambda c: [t["step"] for t in agent(q, c, [ANSWER, ANSWER], [[0, 1, 0, 0, 0]]).trace]
    assert names(cfg)[2] == "anchor 'jumping'"
    assert names(apply_ablation(cfg, "no_follow"))[2] == "zoom 1.0-6.0s"


def test_judge_picks_the_best_segment(sample, cfg):
    plans = ['{"action": "zoom", "t0": 1, "t1": 5}', '{"action": "answer", "answer": "A", "segment": [10, 18]}']
    assert agent(sample, cfg, plans, [[1, 0, 0, 0, 0]]).segment == [1, 5]
    off = apply_ablation(cfg, "no_segment_scoring")
    assert agent(sample, off, plans, [[1, 0, 0, 0, 0]]).segment == [10, 18]


def test_baseline_variants_pick_their_frames(sample, cfg):
    times = {}
    for name in cfg["baseline_variants"]:
        with Video(sample.video_path) as v:
            c = apply_ablation(cfg, name)["baseline"]
            times[name] = pick_times(sample, v, MockRetriever(), c["frames"], c["n_frames"])
        assert len(set(times[name])) == (20 if name.startswith("dense") else c["n_frames"])  # the video has 20 seconds
    assert all(2 <= t <= 7 for t in times["oracle_16"])  # the true segment is 2-7 s
    ts, scores = MockRetriever().scores(v, [sample.question])
    left_out = [x for t, x in zip(ts, scores) if t not in times["siglip_16"]]
    assert min(x for t, x in zip(ts, scores) if t in times["siglip_16"]) >= max(left_out)


def test_evidence_test_separates_shown_and_removed():
    shown = [window([18.0, 19.0], 20.0, 5.0)]
    assert shown == [[15.0, 20.0]] and window(None, 20.0, 5.0) == [7.5, 12.5]
    assert window([0, 1], 6.0, 5.0) == [0.0, 3.0]  # something must be left of a short video
    assert outside([[2, 7], [5, 9], [12, 20]], 20.0) == [[0.0, 2], [9, 12]]
    for spans in (shown, [[2.0, 3.0], [8.0, 12.0]]):
        only, without = spread(spans, 16), spread(outside(spans, 20.0), 16)
        assert len(only) == len(without) == 16
        assert all(any(a <= t <= b for a, b in spans) for t in only)
        assert not any(a < t < b for a, b in spans for t in without)
    assert spread(outside([[0, 20.0]], 20.0), 16) == []
    assert random_window("v1_0", 20.0, 5.0, 42) == random_window("v1_0", 20.0, 5.0, 42)


def test_no_planner_runs_fixed_steps(sample, cfg):
    fixed = apply_ablation(cfg, "no_planner")
    p = agent(sample, fixed, [], [[0, 1, 0, 0, 0]])  # an empty planner script: it is never asked
    assert (p.stop, p.answer) == ("fixed", 1) and p.segment and p.trace[1]["step"].startswith("search")
    q = dataclasses.replace(sample, question="what does he do after jumping")
    assert agent(q, fixed, [], [[0, 1, 0, 0, 0]]).trace[1]["step"] == "anchor 'jumping'"


def test_verifier_can_work_without_notes(sample, cfg):
    seen = []

    class Spy(Scripted):
        def choose(self, content, labels):
            seen.append(content[-1])
            return super().choose(content, labels)

    for c in (cfg, apply_ablation(cfg, "no_notes")):
        with Video(sample.video_path) as v:
            run_agent(sample, v, Spy([ZOOM, ANSWER], [[0, 1, 0, 0, 0]]), c, MockRetriever())
    checks = [x for x in seen if "ROLE: verifier" in x]
    assert "[coarse look]" in checks[0] and "[coarse look]" not in checks[1]


def steps(p):
    return [t["step"].split(" ")[0] for t in p.trace]


def test_hybrid_skips_the_planner_when_sure(sample, hybrid):
    q = dataclasses.replace(sample, question="what does he do after jumping")
    hybrid["agent"]["event_confidence"] = 0.1  # the scripted judge gives 0.2
    p = agent(q, hybrid, [], [[0, 1, 0, 0, 0]])  # an empty planner script: it is never asked
    assert (p.stop, p.answer) == ("first_check", 1) and "plan" not in steps(p)


def test_hybrid_plans_when_the_answer_or_the_event_is_unclear(sample, hybrid):
    q = dataclasses.replace(sample, question="what does he do after jumping")
    p = agent(q, hybrid, [ZOOM, ANSWER], [[0, 1, 0, 0, 0]] * 2)  # sure of the answer, event not visible
    assert p.stop == "confident" and steps(p)[:5] == ["coarse", "anchor", "after", "verify", "plan"]
    hybrid["agent"]["event_confidence"] = 0.1
    p = agent(q, hybrid, [ZOOM, ANSWER], [[0.4, 0.3, 0.3, 0, 0], [0, 1, 0, 0, 0]])  # unsure of the answer
    assert (p.stop, p.answer) == ("confident", 1) and "plan" in steps(p)


def test_no_verify_never_verifies(sample, cfg):
    off = apply_ablation(cfg, "no_verify")
    off["agent"] |= {"max_steps": 2}
    p = agent(sample, off, [ZOOM, ZOOM, ANSWER], [])  # the budget ends before the planner answered
    assert (p.stop, p.answer, "verify" in steps(p)) == ("budget", 1, False)


def test_no_retrieval_never_retrieves(sample, cfg):
    q = dataclasses.replace(sample, question="what does he do after jumping")
    with Video(sample.video_path) as v:  # retriever=None: any use of it would crash
        p = run_agent(q, v, Scripted(['{"action": "follow", "event": "x"}', ZOOM, ANSWER], [[0, 1, 0, 0, 0]]),
                      apply_ablation(cfg, "no_retrieval"), None)
    assert p.stop == "confident"


def test_paired_difference_resamples_videos():
    rec = lambda qid, right: dict(qid=qid, answer=0, prediction=0 if right else 1, segments=[[0, 1]], pred_segment=[0, 1])
    qids = ["a_1", "a_2", "b_1", "b_2"]
    mean, low, high = paired_difference([rec(q, True) for q in qids], [rec(q, q[0] == "a") for q in qids], "Acc@GQA")
    assert (mean, low, high) == (50, 0, 100)
    with pytest.raises(ValueError):
        paired_difference([rec("a_1", True)], [rec("b_1", True)], "Acc")


def test_run_id_follows_the_code_and_settings(cfg):
    assert run_id("agent", cfg) != run_id("agent", apply_ablation(cfg, "no_verify"))
    assert run_id("baseline", cfg) == run_id("baseline", apply_ablation(cfg, "no_verify"))


def test_evidence_needs_the_event_on_the_right_side():
    centres = np.array([1.0, 3.0, 5.0, 7.0, 9.0])
    option = np.array([[1.0, 0, 0, 0, 1.0]])  # visible at 1 s and at 9 s
    event = np.array([0, 0, 1.0, 0, 0])       # visible at 5 s
    assert evidence_curves(option, event, centres, "after", 10).argmax() == 4
    assert evidence_curves(option, event, centres, "before", 10).argmax() == 0
    assert evidence_curves(option, event, centres, "after", 2).max() == 0  # too far apart


class ScanScript:
    """Sees event "jumping" around 5 s and option "b" around 9 s; answers come from a script."""

    def __init__(self, answers):
        self.answers, self.clip = iter(answers), 0

    def choose(self, content, labels):
        return next(self.answers)

    def choose_many(self, images, questions, labels):
        t, self.clip = 1 + 2 * self.clip, self.clip + 1
        yes = lambda q: ("following: jumping" in q and t == 5) or ((": b?" in q or "answer: b\n" in q) and t == 9)
        return [[0.9, 0.1] if yes(q) else [0.1, 0.9] for q in questions]


def scan(sample, cfg, answers):
    q = dataclasses.replace(sample, question="what does he do after jumping")
    with Video(sample.video_path) as v:
        return run_scan(q, v, ScanScript(answers), cfg)


@pytest.mark.parametrize("wording", ["shows", "supports"])
def test_scan_agent_finds_tests_and_stops(sample, cfg, wording):
    cfg["scan"].update(wording=wording, loop="single", sure=1.1)
    even, sure_b, sure_a = [0.2] * 5, [0, 1, 0, 0, 0], [1, 0, 0, 0, 0]
    p = scan(sample, cfg, [even, sure_b])
    assert (p.stop, p.answer, p.segment) == ("confirmed", 1, [6.5, 11.5])
    p = scan(sample, cfg, [even, sure_a, sure_a])  # b is rejected by the close look, then a is confirmed
    assert (p.stop, p.answer, len(p.trace)) == ("confirmed", 0, 4)
    p = scan(sample, cfg, [even, [0.2, 0.3, 0.2, 0.2, 0.1]])  # not sure, but nothing better is left to test
    assert (p.stop, p.answer) == ("settled", 1)
    p = scan(sample, apply_ablation(cfg, "scan_ground_only"), [[0.6, 0.1, 0.1, 0.1, 0.1]])
    assert (p.stop, p.answer) == ("budget", 0)


def test_scan_loop_compares_rivals_only_when_unsure(sample, cfg):
    cfg["scan"].update(loop="duel_wide", sure=0.9)
    p = scan(sample, cfg, [[0.0, 1.0, 0.0, 0.0, 0.0]])  # the glance and the scan agree: no close look
    assert (p.stop, p.answer, len(p.trace)) == ("sure", 1, 2)
    p = scan(sample, cfg, [[0.2] * 5, [0.98, 0.0, 0.02, 0.0, 0.0]])
    assert p.trace[2]["step"].startswith("test B at") and " against " in p.trace[2]["step"]
    wide = len(p.trace[2]["times"])
    cfg["scan"]["loop"] = "duel"
    assert len(scan(sample, cfg, [[0.2] * 5, [0.98, 0.0, 0.02, 0.0, 0.0]]).trace[2]["times"]) < wide


def test_frozen_design_of_the_scan_agent():
    """The settings chosen on val before the test runs. Changing them needs a new choice on val."""
    c = load_config()["scan"]
    assert (c["wording"], c["loop"], c["sure"], c["max_hypotheses"]) == ("supports", "duel", 0.9, 3)


def test_adaptive_search_moves_towards_the_event_within_its_budget(cfg):
    c, n = cfg["scan"], 40
    centres, asked = np.arange(n) * 2 + 1.0, []

    def observe(i):  # event in clip 21, option 1 in clip 22; everything else is dull
        assert i not in asked
        asked.append(i)
        return (0.9 if i == 21 else 0.05), [0.05, 0.9 if i == 22 else 0.05]

    answer, clip, order = search(np.array([0.5, 0.5]), centres, "after", observe, c,
                                 glance_frames=32, **VARIANTS["adaptive_96"])
    assert order == asked and 32 + 3 * len(order) <= 96 and len(order) < n
    assert (answer, clip) == (1, 22)


def test_only_a_broken_last_line_is_dropped(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text('{"a": 1}\n{"a": 2}', encoding="utf-8")
    assert read_jsonl(path) == [{"a": 1}, {"a": 2}] and path.read_text(encoding="utf-8").endswith("\n")
    path.write_text('{"a": 1}\n{"a": ', encoding="utf-8")
    assert read_jsonl(path) == [{"a": 1}] == read_jsonl(path)


def test_peak_segment():
    times, scores = np.arange(6.0), np.array([0, 0, 8, 10, 0, 0.0])
    assert peak_segment(times, scores, 3) == [1.5, 3.5]


def test_runner_resumes(sample, cfg, tmp_path):
    for method in ("blind", "baseline", "agent"):
        first = run_method(method, [sample], MockVLM(), MockRetriever(), cfg, out_root=tmp_path)
        again = run_method(method, [sample], None, None, cfg, out_root=tmp_path)  # nothing left to run
        assert repr(first) == repr(again)  # as text, because NaN is not equal to itself
        assert first[0]["n"] == 1
        assert first[0]["avg_images"] >= first[0]["avg_n_frames"]
