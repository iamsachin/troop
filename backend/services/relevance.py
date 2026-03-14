"""Relevance checking service for multi-agent orchestration."""

import json

import httpx


RELEVANCE_SYSTEM_PROMPT = """You are a strict relevance evaluator. Given a personality description and a user message, determine if the personality is the RIGHT expert to respond.

Reply with ONLY a JSON object: {"relevant": true/false, "confidence": 0.0-1.0}

Rules:
- Only mark as relevant if the message DIRECTLY relates to this personality's core expertise
- A message about design is NOT relevant to a product manager, even if they have opinions on it
- A message about marketing is NOT relevant to a developer, even if they understand it
- General greetings or direct questions to all → confidence 0.5
- Tangentially related topics → confidence 0.3 or lower
- Clearly in this personality's domain → confidence 0.8-1.0
- Be strict: when in doubt, give LOW confidence. It is better to stay silent than to chime in on another expert's topic."""

RELEVANCE_USER_TEMPLATE = """<personality>
Name: {name}
Description: {system_prompt}
</personality>

<user_message>
{message}
</user_message>

Is this message relevant to this personality? Reply with JSON only."""


async def check_relevance(
    personality: dict,
    message: str,
    api_key: str,
    provider: str,
    model: str,
    relevancy: float,
) -> bool:
    """Check if a message is relevant to a personality's expertise.

    Args:
        personality: Dict with 'name' and 'system_prompt_raw' keys.
        message: The user message to check relevance for.
        api_key: API key for the provider.
        provider: 'openai' or 'anthropic'.
        model: Model to use for relevance check.
        relevancy: 0.0-1.0, used directly as the confidence threshold.
            Higher relevancy = higher threshold = responds less often
            (only to very relevant messages).

    Returns:
        True if the message is relevant (confidence >= threshold).
        Defaults to True on any failure (fail-open).
    """
    prompt = RELEVANCE_USER_TEMPLATE.format(
        name=personality["name"],
        system_prompt=personality.get("system_prompt_raw", ""),
        message=message,
    )

    threshold = relevancy

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if provider == "openai":
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model or "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": RELEVANCE_SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                        "max_tokens": 50,
                    },
                )
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
            elif provider == "anthropic":
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": model or "claude-3-haiku-20240307",
                        "max_tokens": 50,
                        "system": RELEVANCE_SYSTEM_PROMPT,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                data = resp.json()
                content = data["content"][0]["text"]
            else:
                return True  # unknown provider, fail open

            result = json.loads(content)
            confidence = float(result.get("confidence", 0))
            return confidence >= threshold
    except Exception:
        # Fail open: if relevance check fails, assume relevant
        return True


# ---------------------------------------------------------------------------
# Inter-reply relevance checking
# ---------------------------------------------------------------------------

INTER_REPLY_SYSTEM_PROMPT = """You are a strict inter-reply evaluator for a group AI conversation. Given a personality description and another personality's message, determine if this personality should REPLY to that message.

Reply with ONLY a JSON object: {"should_reply": true/false, "confidence": 0.0-1.0}

Rules:
- Only reply if the personality has GENUINE EXPERTISE to add that wasn't already covered
- Only reply if the personality DISAGREES substantively with a claim in their domain
- Only reply if the personality was DIRECTLY REFERENCED or asked about by name
- Do NOT reply just to agree, paraphrase, or add minor commentary
- Do NOT reply if the topic is outside this personality's core expertise
- Do NOT reply just because the message is interesting
- Be extremely strict: inter-replies should be RARE and MEANINGFUL
- When in doubt, return confidence 0.0 — silence is preferred over noise"""

INTER_REPLY_USER_TEMPLATE = """<personality>
Name: {name}
Description: {system_prompt}
</personality>

<original_user_message>
{original_message}
</original_user_message>

<message_from_{trigger_name}>
{trigger_message}
</message_from_{trigger_name}>

Should {name} reply to {trigger_name}'s message? Reply with JSON only."""


INTER_REPLY_CONFIDENCE_THRESHOLD = 0.8


async def check_inter_reply_relevance(
    personality: dict,
    trigger_personality_name: str,
    trigger_message: str,
    original_user_message: str,
    api_key: str,
    provider: str,
    model: str,
) -> bool:
    """Check if a personality should reply to another personality's message.

    Uses a HIGH fixed confidence threshold of 0.8 — inter-replies should be
    rare and meaningful. Fails CLOSED (returns False on error).

    Args:
        personality: Dict with 'name' and 'system_prompt_raw' keys.
        trigger_personality_name: Name of the personality whose message to evaluate.
        trigger_message: The message content to evaluate replying to.
        original_user_message: The original user message that started the conversation.
        api_key: API key for the provider.
        provider: 'openai' or 'anthropic'.
        model: Model to use for the check.

    Returns:
        True if the personality should reply (confidence >= 0.8).
        Defaults to False on any failure (fail-closed).
    """
    prompt = INTER_REPLY_USER_TEMPLATE.format(
        name=personality["name"],
        system_prompt=personality.get("system_prompt_raw", ""),
        original_message=original_user_message,
        trigger_name=trigger_personality_name,
        trigger_message=trigger_message,
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if provider == "openai":
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model or "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": INTER_REPLY_SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                        "max_tokens": 50,
                    },
                )
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
            elif provider == "anthropic":
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": model or "claude-3-haiku-20240307",
                        "max_tokens": 50,
                        "system": INTER_REPLY_SYSTEM_PROMPT,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                data = resp.json()
                content = data["content"][0]["text"]
            else:
                return False  # unknown provider, fail closed

            result = json.loads(content)
            confidence = float(result.get("confidence", 0))
            return confidence >= INTER_REPLY_CONFIDENCE_THRESHOLD
    except Exception:
        # Fail closed: if inter-reply relevance check fails, don't reply
        return False
