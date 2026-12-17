"""Human-readable names for the sidecar's storage keys.

Storage keys are stable identifiers — ``ai_autocheck``, ``help_suggestion`` — and they belong in the
database, the audit log and the tests. They do not belong on screen: a staff member configuring a
course should read what a feature does, not what its column is called.

Keeping the mapping here rather than in the templates means an unlabelled key is a test failure
rather than a blank cell, and the descriptions stay next to each other where their tone can be
kept consistent.
"""

from __future__ import annotations

from typing import NamedTuple

from hive_ai.store.settings_store import FEATURE_FLAGS, PASS_SIGNALS, PROMPT_TASKS


class Label(NamedTuple):
    """A name and one line of explanation for a stored key."""

    name: str
    description: str


#: What each feature toggle does, in terms of what a student or checker would see.
FEATURE_LABELS: dict[str, Label] = {
    "ai_autocheck": Label(
        "AI check on submission",
        "Runs alongside the exercise's deterministic autocheck and posts an AutoCheck response. "
        "It can never post Done or Redo, so it cannot pass or fail a hanich on its own.",
    ),
    "help_suggestion": Label(
        "Draft help-thread replies",
        "Suggests a reply in a help thread for a checker to edit and send. Nothing reaches a "
        "hanich until a human sends it.",
    ),
    "collective_rubric_review": Label(
        "Collective AI rubric preview",
        "Lets staff compare the latest cohort submissions against numeric rubric fields, review "
        "every proposal, and explicitly confirm before staff-only values are posted.",
    ),
}

#: What each base prompt is used for.
PROMPT_LABELS: dict[str, Label] = {
    "review": Label(
        "Submission review",
        "The base prompt for an AI check on submitted work.",
    ),
    "help_reply": Label(
        "Help-thread reply",
        "The base prompt for a suggested reply to a hanich's question.",
    ),
    "tutor": Label(
        "Tutoring",
        "The base prompt for explaining a concept rather than judging an answer.",
    ),
    "suggestion": Label(
        "Checker suggestion",
        "The base prompt for advice offered to a checker, never to a hanich.",
    ),
}

#: What a satisfied AI check does to the assignment's status.
PASS_SIGNAL_LABELS: dict[str, Label] = {
    "comment_only": Label(
        "Leave the status alone",
        "The AI posts its findings as a Comment, which Hive treats as status-neutral. Nothing "
        "advances and nothing is sent back; a human decides what the work is worth.",
    ),
    "autocheck_when_satisfied": Label(
        "Advance work the AI is happy with",
        "When the AI has no concerns it posts an AutoCheck, which can advance an exercise waiting "
        "on autochecks. When it does have concerns it posts a Comment instead, so it never sends "
        "work back on its own.",
    ),
}

#: What each egress class permits, in terms of where student writing physically goes.
EGRESS_LABELS: dict[str, Label] = {
    "in_cluster": Label(
        "In this deployment",
        "Only a model running inside this compose project. Student writing never leaves the host.",
    ),
    "network_attached": Label(
        "Inside your network",
        "A private endpoint you control — a VNet-linked Azure AI Foundry deployment, for example. "
        "Student writing leaves this host but stays on your network.",
    ),
    "public_internet": Label(
        "The open internet",
        "A provider reachable from the public internet. Student writing leaves your network.",
    ),
}


def _assert_every_key_is_labelled() -> None:
    """Fail at import if a key was added without a label."""
    for keys, labels, what in (
        (set(FEATURE_FLAGS), FEATURE_LABELS, "feature"),
        (set(PROMPT_TASKS), PROMPT_LABELS, "prompt task"),
        (set(PASS_SIGNALS), PASS_SIGNAL_LABELS, "pass signal"),
    ):
        missing = keys - set(labels)
        if missing:
            msg = f"unlabelled {what}(s): {', '.join(sorted(missing))}"
            raise RuntimeError(msg)


_assert_every_key_is_labelled()
