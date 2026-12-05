import json
import time
from google import genai
from config import Config
from logger import logger
from models import GitaPost
from reel_text import prepare_reel_text


def _parse_gemini_json(content: str) -> dict:
    start_idx = content.find('{')
    end_idx = content.rfind('}')
    if start_idx != -1 and end_idx > start_idx:
        content = content[start_idx:end_idx + 1]
    return json.loads(content)


def _verify_post_with_gemini(api_key: str, chapter: int, verse: int, post: GitaPost) -> None:
    """Verify the verse and the relevance of its question before rendering."""
    logger.info(f"🔍 Verifying the shloka and question for Chapter {chapter}, Verse {verse}...")
    client = genai.Client(api_key=api_key)
    verify_prompt = f"""You are a Bhagavad Gita scholar who verifies verse accuracy and understands Telugu.

Check whether the Telugu-script shloka is EXACTLY Bhagavad Gita Chapter {chapter}, Verse {verse}, and whether its question addresses a concrete idea in that same verse.

Shloka:
{post.sloka}

Poster question:
{post.cta}

VERIFICATION STEPS:
1. Identify the first three words of the previous verse and the next verse.
2. Check that the shloka matches verse {chapter}.{verse} and its verse boundaries.
3. Check that the question addresses a concrete teaching of verse {chapter}.{verse}. Reject a generic question that could accompany any verse, such as asking what the reader learned without naming a teaching.

Respond with ONLY valid JSON. Include booleans for "is_correct" and "is_cta_specific".
"""

    response = client.models.generate_content(model="gemini-2.5-flash", contents=verify_prompt)
    result = _parse_gemini_json(response.text)
    if result.get("is_correct") is not True:
        raise ValueError(f"Gemini could not verify shloka {chapter}.{verse}")
    if result.get("is_cta_specific") is not True:
        raise ValueError(f"Gemini could not verify that the question is specific to shloka {chapter}.{verse}")


def _generate_with_gemini(api_key: str, model_name: str, prompt: str) -> GitaPost:
    logger.info(f"Attempting generation with {model_name}...")
    client = genai.Client(api_key=api_key)
    system = (
        "You are an expert on the Bhagavad Gita. "
        "You strictly output valid JSON matching the requested schema. No markdown. No extra text."
    )
    response = client.models.generate_content(
        model=model_name,
        contents=f"{system}\n\n{prompt}"
    )
    logger.info(f"Received response from {model_name}.")
    return prepare_reel_text(GitaPost(**_parse_gemini_json(response.text)))


def generate_gita_post(chapter: int, verse: int, prompt: str) -> GitaPost:
    """
    Main entry point. Iterates through 5 Gemini Lite keys using gemini-3.5-flash-lite.
    If all 5 Lite keys fail, falls back to 5 Gemini Flash keys using gemini-2.5-flash.
    Verifies the verse and its question with a second Gemini call.
    """
    last_error = None

    # PHASE 1: Try Gemini 3.5 Flash Lite with its dedicated keys
    if Config.GEMINI_LITE_KEYS:
        for key_idx, api_key in enumerate(Config.GEMINI_LITE_KEYS):
            logger.info(f"--- Trying gemini-3.5-flash-lite on Lite Key #{key_idx + 1} ---")
            for attempt in range(1, 4):
                try:
                    post = _generate_with_gemini(api_key, "gemini-3.5-flash-lite", prompt)
                    logger.info(f"Generated Gita post for Chapter {chapter}, Verse {verse} via gemini-3.5-flash-lite (attempt {attempt}).")

                    _verify_post_with_gemini(api_key, chapter, verse, post)
                    logger.info(f"✅ Fully verified Gita post for Chapter {chapter}, Verse {verse}.")
                    return post

                except Exception as e:
                    last_error = e
                    wait = 5 * attempt
                    logger.warning(f"gemini-3.5-flash-lite attempt {attempt} failed on Lite Key #{key_idx + 1}: {e}. Retrying in {wait}s...")
                    time.sleep(wait)
            logger.warning(f"gemini-3.5-flash-lite exhausted on Lite Key #{key_idx + 1}.")
    else:
        logger.warning("No Gemini Lite API keys found. Skipping 3.5 Flash Lite phase.")

    # PHASE 2: Fallback to Gemini 2.5 Flash with its dedicated keys
    logger.warning("Falling back to gemini-2.5-flash...")
    if not Config.GEMINI_FLASH_KEYS:
        logger.error("No Gemini Flash API keys found. Cannot generate content.")
        if last_error:
            raise last_error
        else:
            raise ValueError("Missing API keys")

    for key_idx, api_key in enumerate(Config.GEMINI_FLASH_KEYS):
        logger.info(f"--- Trying gemini-2.5-flash on Flash Key #{key_idx + 1} ---")
        for attempt in range(1, 4):
            try:
                post = _generate_with_gemini(api_key, "gemini-2.5-flash", prompt)
                logger.info(f"Generated Gita post for Chapter {chapter}, Verse {verse} via gemini-2.5-flash (attempt {attempt}).")

                _verify_post_with_gemini(api_key, chapter, verse, post)
                logger.info(f"✅ Fully verified Gita post for Chapter {chapter}, Verse {verse}.")
                return post

            except Exception as e:
                last_error = e
                wait = 5 * attempt
                logger.warning(f"gemini-2.5-flash attempt {attempt} failed on Flash Key #{key_idx + 1}: {e}. Retrying in {wait}s...")
                time.sleep(wait)
        logger.warning(f"gemini-2.5-flash exhausted on Flash Key #{key_idx + 1}.")

    logger.error("All API keys and models exhausted. Cannot generate content.")
    raise last_error
