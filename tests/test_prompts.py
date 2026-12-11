"""The v2 system prompt is one string, and every stage quotes it by digest."""

from __future__ import annotations

import hashlib

from partcraft import prompts


def test_prompt_digest_matches_the_string():
    assert prompts.CAD_SYSTEM_PROMPT_SHA256 == hashlib.sha256(
        prompts.CAD_SYSTEM_PROMPT.encode("utf-8")
    ).hexdigest()
    assert len(prompts.CAD_SYSTEM_PROMPT_SHA256) == 64


def test_prompt_states_the_output_contract_the_extractor_enforces():
    text = prompts.CAD_SYSTEM_PROMPT
    # partcraft.contract.extract_program accepts exactly one bare ```python block, so the
    # prompt has to ask for that and nothing else.
    assert "single complete fenced python code block" in text
    assert "`result`" in text
    assert "import cadquery as cq" in text
    assert "millimetres" in text


def test_prompt_contains_no_literal_fence():
    """A literal fence inside the prompt teaches the model a nested block."""
    assert "```" not in prompts.CAD_SYSTEM_PROMPT


def test_every_stage_references_the_same_prompt_digest():
    # Spec I4: teacher distillation, SFT, evaluation and the web app quote one prompt.
    from partcraft import agent_arms
    from partcraft.web import model as web_model

    assert agent_arms.AGENT_SYSTEM == prompts.CAD_SYSTEM_PROMPT
    assert web_model.SYSTEM_PROMPT == prompts.CAD_SYSTEM_PROMPT
    assert web_model.SYSTEM_PROMPT_SHA256 == prompts.CAD_SYSTEM_PROMPT_SHA256


def test_prompt_stays_short():
    """v1's failure mode was a prompt long enough to argue with itself.

    The spec's own ceiling is "keep it short and clean"; 700 characters is roughly twice the
    text of the contract this project is modelled on, so crossing it is a decision, not drift.
    """
    assert len(prompts.CAD_SYSTEM_PROMPT) < 700
