import json
import logging

logger = logging.getLogger(__name__)

_EXTRACTION_PROMPT = """You are a memory extraction assistant. Given a conversation history, extract 3-5 memorable facts about the user.

Focus on:
- Interests and hobbies mentioned
- Professional background or expertise
- Learning goals or knowledge gaps
- Personal preferences (communication style, topics they enjoy)
- Any specific context shared (projects, goals, experiences)

Respond ONLY with a JSON array of concise fact strings. Example:
["User is a software engineer interested in machine learning.", "User prefers detailed technical explanations.", "User is learning about neural networks."]

If no useful facts are present, return an empty array: []"""


async def extract_memories(history: list[dict], gemini_key: str) -> list[str]:
    """Extract memorable user facts from conversation history using Gemini Flash.

    Args:
        history: List of conversation turns, each with 'role' and 'parts' or 'content'.
        gemini_key: Gemini API key.

    Returns:
        A list of fact strings (may be empty).
    """
    if not gemini_key or not history:
        return []

    # Format history into a readable string
    formatted_lines: list[str] = []
    for turn in history:
        role = turn.get("role", "unknown")
        # Support both 'parts' (Gemini format) and 'content' (OpenAI format)
        content = turn.get("content") or ""
        if not content:
            parts = turn.get("parts", [])
            if isinstance(parts, list):
                content = " ".join(
                    p.get("text", "") if isinstance(p, dict) else str(p) for p in parts
                )
            elif isinstance(parts, str):
                content = parts

        if content:
            formatted_lines.append(f"{role.capitalize()}: {content}")

    if not formatted_lines:
        return []

    conversation_text = "\n".join(formatted_lines)
    prompt = f"{_EXTRACTION_PROMPT}\n\nConversation:\n{conversation_text}"

    try:
        from google import genai
        from google.genai import types as gtypes

        client = genai.Client(api_key=gemini_key)

        response = await client.aio.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=prompt,
            config=gtypes.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=512,
                thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
            ),
        )

        raw = response.text.strip() if response.text else ""
        if not raw:
            return []

        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item) for item in parsed if item]
        return []

    except json.JSONDecodeError as exc:
        logger.warning("extract_memories: JSON decode error — %s", exc)
        return []
    except ImportError:
        logger.warning("extract_memories: google-genai not installed")
        return []
    except Exception as exc:
        logger.warning("extract_memories: unexpected error — %s", exc)
        return []
