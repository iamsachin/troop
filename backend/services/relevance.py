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
