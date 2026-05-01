import base64
import re

import requests


DATA_URL_RE = re.compile(r"^data:(?P<mime>[-\w.]+/[-\w.+]+);base64,(?P<data>.+)$")


class AiProviderError(Exception):
    pass


def _prompt_for_mode(mode: str, language_code: str, memory_context: str | None = None):
    language = "Spanish" if language_code.lower().startswith("es") else "English"
    memory_instruction = ""

    if memory_context:
        memory_instruction = (
            "\nConfirmed user memory. Use only as context, never as absolute proof. "
            "If there is not enough visual evidence, say it is a possible match. "
            f"\n{memory_context}"
        )

    if mode == "environment":
        return (
            f"{language}. For a blind user, describe the scene in max 4 short "
            "sentences. Focus on obstacles, paths, people, objects and safety."
            f"{memory_instruction}"
        )

    if mode == "people":
        return (
            f"{language}. Say if people are visible. Max 3 short sentences. "
            "Do not identify names unless known. Include count and position."
            f"{memory_instruction}"
        )

    return (
        f"{language}. List nearby objects only. Include quantity and position. "
        f"Max 6 bullets.{memory_instruction}"
    )


def _build_parts(
    mode: str,
    photo_source: str,
    language_code: str,
    memory_context: str | None = None,
):
    parts = [{"text": _prompt_for_mode(mode, language_code, memory_context)}]
    match = DATA_URL_RE.match(photo_source)

    if match:
        parts.append(
            {
                "inline_data": {
                    "mime_type": match.group("mime"),
                    "data": match.group("data"),
                }
            }
        )
    else:
        parts.append({"text": f"Image URL or source: {photo_source}"})

    return parts


def recognize_with_gemini(
    *,
    api_key: str,
    model: str,
    max_output_tokens: int,
    mode: str,
    photo_source: str,
    language_code: str,
    memory_context: str | None = None,
):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": _build_parts(
                    mode,
                    photo_source,
                    language_code,
                    memory_context,
                ),
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": max_output_tokens,
        },
    }

    response = requests.post(
        url,
        params={"key": api_key},
        json=payload,
        timeout=30,
    )

    if response.status_code >= 400:
        raise AiProviderError(
            f"Gemini error {response.status_code}: {response.text[:500]}"
        )

    data = response.json()

    try:
        parts = data["candidates"][0]["content"]["parts"]
        text = " ".join(part.get("text", "") for part in parts).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise AiProviderError("Gemini response did not include text") from exc

    if not text:
        raise AiProviderError("Gemini returned an empty response")

    return text
