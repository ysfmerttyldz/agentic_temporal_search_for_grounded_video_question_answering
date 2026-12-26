"""Prompts of the three roles. All roles are played by the same VLM as the baseline."""

OBSERVER = """ROLE: observer
The images are frames of one video, each preceded by its timestamp.
{question}

Describe what is visible at each timestamp that matters for the question. Do not answer the question.
Write exactly one short line for each of these timestamps, in the form "t=<time>s: <description>":
{times}"""

PLANNER = """ROLE: planner
You answer a question about a video of {duration:.0f} seconds by searching it over time. You cannot see the video, only the notes below.
{question}

Notes so far:
{notes}

You may look at {frames_left} more frames and have {steps_left} steps left. Choose ONE action:
{tools}
Do not repeat an action.
Reply with JSON only."""

TOOL_SEARCH = '- search(query): frames that best match a short description of a visible action: {"action": "search", "query": "<text>"}'
TOOL_ZOOM = '- zoom(t0, t1): look closely at a time span: {"action": "zoom", "t0": <start>, "t1": <end>}'

TOOL_FOLLOW = """- follow(event): find the moment of an event and look at what happens right {relation} it: {{"action": "follow", "event": "<visible event>"}}
  The question asks what happens {relation} "{event}", so start with this event."""

CHECK_EVENT = """ROLE: judge
The image is one frame of a video.
Is this happening in the image: "{event}"? Reply with Yes or No only."""

TOOL_ANSWER = """- answer when the notes contain the evidence: {"action": "answer", "answer": "<A-E>", "segment": [<start>, <end>]}
  The segment is the time span in seconds that shows the evidence."""

CHECK_ANSWER = """ROLE: verifier
The images are frames of one video of {duration:.0f} seconds, each preceded by its timestamp.
{question}

Notes from the search:
{notes}

Answer the question from the frames. Reply with the option letter only."""

CHECK_SEGMENT = """ROLE: judge
The images are frames of one video, each preceded by its timestamp.
{question}
Answer: {answer}

Do the frames from {t0:.1f}s to {t1:.1f}s show the moment that supports this answer? Reply with Yes or No only."""

CHECK_INSIDE = """Question: {question}?
Answer: {answer}

Is this moment visible in the images? Reply with Yes or No only."""

CHOOSE_SEGMENT = """The images are frames of one video, each preceded by its timestamp.
Question: {question}?
Answer: {answer}

Which time span shows the moment that supports this answer?
{spans}
Reply with the letter only."""

# Only used by the `verbal_confidence` ablation: the model states its own confidence.
VERIFIER = """ROLE: verifier
The images are the evidence frames of a video of {duration:.0f} seconds, each preceded by its timestamp.
{question}

Notes from the search:
{notes}

Check the frames yourself and answer the question. Lower the confidence if the frames do not show the evidence.
Reply with JSON only: {{"answer": "<A-E>", "confidence": <0 to 1>, "segment": [<start>, <end>], "missing": "<what is still unclear>"}}"""
