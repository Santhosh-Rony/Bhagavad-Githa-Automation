import os
import sys
import json
import datetime
from logger import logger
from config import Config
from gita_state import load_state, get_current_audio
from prompt import get_gita_prompt
from ai_content_generator import generate_gita_post
from template_renderer import render_gita_image
from video_generator import generate_video
from video_uploader import upload_video


TEMPLATE_PATH = "templates/bhagavad_gita_bg.png"


def main():
    try:
        logger.info("═══════════════════════════════════════════════")
        logger.info("   Bhagavad Gita Automation — Starting Run")
        logger.info("═══════════════════════════════════════════════")

        Config.validate()

        # 1. Read the verse and audio for this post
        state = load_state()
        chapter, verse = state["chapter"], state["verse"]
        audio_path = get_current_audio(state["audio_index"])
        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        logger.info(f"📖 Posting: Chapter {chapter}, Verse {verse}, Audio {audio_path}")

        # 2. Build prompt and generate content
        prompt = get_gita_prompt(chapter, verse)
        post = generate_gita_post(chapter, verse, prompt)

        # 3. Render the image with the verse's question
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        os.makedirs(Config.OUTPUT_DIR, exist_ok=True)
        image_path = os.path.join(Config.OUTPUT_DIR, f"gita_ch{chapter}_v{verse}_{timestamp}.png")
        render_gita_image(post, TEMPLATE_PATH, image_path)

        # 4. Generate the reel MP4
        video_path = os.path.join(Config.OUTPUT_DIR, f"gita_ch{chapter}_v{verse}_{timestamp}.mp4")
        generate_video(image_path, audio_path, video_path)
        logger.info(f"🎬 Video generated: {video_path}")

        # 5. Resolve the URL that will serve the MP4
        video_url = upload_video(video_path)
        logger.info(f"🌐 Video URL: {video_url}")

        # 6. Save metadata for publish_instagram.py
        caption_full = f"{post.caption}\n\n{post.cta}\n\n{post.hashtags}"
        metadata = {
            "video_url": video_url,
            "caption": caption_full,
            "state": state,
        }
        metadata_path = os.path.join(Config.OUTPUT_DIR, "post_metadata.json")
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)
        logger.info(f"📋 Metadata saved: {metadata_path}")

        logger.info(f"✅ Reel prepared: Chapter {chapter}, Verse {verse}")
        logger.info("═══════════════════════════════════════════════")

    except Exception as e:
        logger.error(f"Application run failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
