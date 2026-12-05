import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ai_content_generator import generate_gita_post
from config import Config
from models import GitaPost
from reel_text import prepare_reel_text


class ReelTextTests(unittest.TestCase):
    def test_mixed_script_verse_renders_as_telugu(self):
        post = GitaPost(
            audit_trail="", chapter=9, verse=12,
            sloka="మోఘాశా మోఘకర్\u200dಮಾಣೋ मोघज्ञाना విచేతసః।\n"
                  "రాక్షసీమాಸುరీం చైవ ప్రకృతిం మోహినీం శ్రితాః॥ 9.12 ॥",
            artha="అర్థం.", teaching=["• మంచి చేయండి."], caption="🙏", hashtags="#Gita",
        )

        prepared = prepare_reel_text(post)

        self.assertEqual(
            prepared.sloka,
            "మోఘాశా మోఘకర్\u200dమాణో మోఘజ్ఞానా విచేతసః।\n"
            "రాక్షసీమాసురీం చైవ ప్రకృతిం మోహినీం శ్రితాః॥ 9.12 ॥",
        )
        self.assertEqual(prepared.teaching, ["మంచి చేయండి."])
        self.assertEqual(prepared.caption, "🙏")

    def test_generation_retries_a_response_with_missing_characters(self):
        verse = "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।\nमा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि॥ 2.47 ॥"
        post = GitaPost(
            audit_trail="", chapter=2, verse=47, sloka=verse,
            artha="అర్థం.", teaching=["మంచి చేయండి."], caption="🙏", hashtags="#Gita",
        )
        invalid = post.model_copy(update={"sloka": verse.replace("कर्म", "□", 1)})
        responses = [
            SimpleNamespace(text=invalid.model_dump_json()),
            SimpleNamespace(text=post.model_dump_json()),
        ]

        with (
            patch.object(Config, "GEMINI_LITE_KEYS", ["test-key"]),
            patch("ai_content_generator.genai.Client") as client,
            patch("ai_content_generator.time.sleep"),
            patch("ai_content_generator._verify_sloka_with_gemini", return_value=True) as verify,
        ):
            generate = client.return_value.models.generate_content
            generate.side_effect = responses
            prepared = generate_gita_post(2, 47, "test prompt")

        self.assertEqual(generate.call_count, 2)
        self.assertTrue(prepared.sloka.startswith("కర్మణ్యేవాధికారస్తే"))
        verify.assert_called_once_with("test-key", 2, 47, prepared.sloka)
