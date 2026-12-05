import os
import json
from pathlib import Path
from logger import logger
from gita_chapters import GITA_CHAPTERS, TOTAL_CHAPTERS

STATE_FILE = "gita_state.json"

AUDIO_TRACKS = [f"audio/GITA_{number}.wav" for number in range(1, 31)]

def load_state() -> dict:
    """Load the next verse and track, starting at GITA_1 for older state files."""
    if not os.path.exists(STATE_FILE):
        return {"chapter": 1, "verse": 1, "audio_index": 0}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
        return {
            "chapter": state.get("chapter", 1),
            "verse": state.get("verse", 1),
            "audio_index": state.get("audio_index", 0),
        }
    except Exception as e:
        logger.warning(f"Could not read gita_state.json, starting fresh. Error: {e}")
        return {"chapter": 1, "verse": 1, "audio_index": 0}

def save_state(state: dict):
    """Persist the current state to disk."""
    state_path = Path(STATE_FILE)
    temp_path = state_path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(state, indent=4) + "\n", encoding="utf-8")
    temp_path.replace(state_path)

def get_current_verse() -> tuple[int, int]:
    """Returns (chapter, verse) for the current post."""
    state = load_state()
    return state["chapter"], state["verse"]

def get_current_audio(audio_index: int) -> str:
    """Return the WAV for the current position in the rotation."""
    return AUDIO_TRACKS[audio_index % len(AUDIO_TRACKS)]

def advance_state():
    """
    Increments to the next verse after a successful post.
    Moves to next chapter when current chapter is exhausted.
    Wraps back to Chapter 1 Verse 1 after all 700 verses are complete.
    """
    state = load_state()
    chapter = state["chapter"]
    verse = state["verse"]

    max_verses = GITA_CHAPTERS.get(chapter, 1)

    if verse < max_verses:
        # Next verse in the same chapter
        verse += 1
    else:
        # Move to next chapter
        chapter += 1
        verse = 1
        if chapter > TOTAL_CHAPTERS:
            # All 700 verses complete — loop back to the beginning
            logger.info("🎉 All 700 Bhagavad Gita verses completed! Restarting from Chapter 1, Verse 1.")
            chapter = 1
            verse = 1

    audio_index = (state["audio_index"] + 1) % len(AUDIO_TRACKS)

    new_state = {"chapter": chapter, "verse": verse, "audio_index": audio_index}
    save_state(new_state)
    logger.info(f"Next post: Chapter {chapter}, Verse {verse}, Audio {get_current_audio(audio_index)}")
