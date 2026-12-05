from models import CTA_MAX_CHARACTERS


def get_gita_prompt(chapter: int, verse: int) -> str:
    return f"""You are an expert on the Bhagavad Gita with deep knowledge of all 18 chapters, all 700 slokas, their original Sanskrit text, and their meaning in Telugu.

Your mission is to generate high-impact, spiritually rich content for an Instagram Reel about Bhagavad Gita Chapter {chapter}, Verse {verse}.

CRITICAL REQUIREMENT: Write "sloka" in Devanagari. Write "artha", "teaching", "cta", and "caption" in Telugu script (తెలుగు లిపి).

However, you must use "సాధారణ తెలుగు" — simple, everyday Telugu that any person can read and understand at a glance. DO NOT use complex Sanskritized or bookish "గ్రాంథికం" words. Write it like a calm, wise elder explaining the Gita to the common person.

Return ONLY valid JSON matching the schema below. Do not output anything else.

Format:
{{
    "audit_trail": "STEP 1: The verse BEFORE {chapter}.{verse} (i.e. {chapter}.{verse - 1 if verse > 1 else 'N/A'}) starts with the words: [state first 3 Sanskrit words]. STEP 2: The verse AFTER {chapter}.{verse} (i.e. {chapter}.{verse + 1}) starts with the words: [state first 3 Sanskrit words]. STEP 3: Therefore, Bhagavad Gita {chapter}.{verse} starts with the words: [state first 3 Sanskrit words]. I confirm this is NOT verse {verse - 1 if verse > 1 else 'N/A'} or {verse + 1}.",
    "chapter": {chapter},
    "verse": {verse},
    "sloka": "<The EXACT Sanskrit text of Bhagavad Gita {chapter}.{verse} in Devanagari script. Use two lines separated by '।' and end with '॥ {chapter}.{verse} ॥'.>",
    "artha": "<Detailed Telugu meaning of the sloka for a deeper understanding. Should be about 4-5 lines long. Max 400 Telugu characters. Use సాధారణ తెలుగు. A child should be able to understand it.>",
    "teaching": [
        "కర్తవ్యాన్ని నిజాయితీగా చేయాలి.",
        "ఫలితం కోసం మాత్రమే పని చేయకూడదు.",
        "మన ప్రయత్నమే మన చేతిలో ఉంటుంది.",
        "జయాపజయాలను సమానంగా తీసుకోవాలి."
    ],
    "cta": "<One short question in everyday Telugu about a concrete idea from this exact shloka. Maximum {CTA_MAX_CHARACTERS} characters including spaces and the question mark.>",
    "caption": "<An engaging Telugu caption for Instagram. 1-2 sentences. Include a few relevant emojis. It should act as an indirect call to action, inspiring the reader to reflect or apply this teaching in their life.>",
    "hashtags": "#భగవద్గీత #BhagavadGita #గీతజ్ఞానం #శ్రీకృష్ణుడు #అధ్యాయం{chapter} #శ్లోకం{verse} #TeluguSpiritual #HinduPhilosophy"
}}

Rules:

* ANTI-HALLUCINATION PROTOCOL: You MUST fill out "audit_trail" FIRST. In it, explicitly state the first 3 words of the PREVIOUS verse and the NEXT verse. This forces you to locate the exact verse boundary. Only then write the sloka.
* Write the exact Sanskrit verse in Devanagari so the renderer can convert it to Telugu. Use Devanagari for every word, keep the original sandhi, and write every character in full. Use '।' and '॥' for verse punctuation and Arabic digits for the verse number. The verse MUST end with ॥ {chapter}.{verse} ॥. CRITICAL: Do NOT accidentally write verse {verse - 1 if verse > 1 else 'N/A'} or verse {verse + 1}.
* Write "artha", "teaching", "cta", and "caption" in Telugu script. Emojis are allowed ONLY in the caption.
* LANGUAGE RULE: "artha" and "teaching" MUST be written in extremely simple, daily conversational Telugu (వాడుక భాష). Do NOT use complex words, heavy bookish language, or difficult vocabulary. A normal person reading it on Instagram should instantly understand it without effort.
* "artha" must provide a deeper understanding in clean, easy Telugu — around 4-5 lines long, max 400 characters. Count carefully. No emojis.
* "teaching" must be a JSON array of EXACTLY 4 practical strings. Keep the points short, grounded, and highly relevant to daily life. No generic fluff. Do not include bullet characters like `-` in the string itself. No emojis.
* "cta" appears at the bottom of the poster. Ask about a concrete idea from this verse that makes the question specific to the verse. Aim for 30 to 40 characters and keep it within {CTA_MAX_CHARACTERS} characters including spaces and punctuation. Use a single question ending in '?'. Omit generic questions about the shloka, requests to comment, and hashtags.
* "caption" MUST include appropriate, highly relevant emojis. Keep it short, powerful, and frame it as an indirect call to action that inspires the reader.
* "hashtags" are the only field that can be in English/Telugu mixed.

* Before returning the JSON, silently verify:
  ✓ The sloka is the exact Devanagari text of Bhagavad Gita {chapter}.{verse}, with no mixed scripts or placeholder characters
  ✓ artha and teaching are in Telugu script only (absolutely no emojis)
  ✓ cta is specific to this verse and within {CTA_MAX_CHARACTERS} characters
  ✓ caption is in Telugu script but MUST contain relevant emojis
  ✓ artha is within 400 characters, and teaching is a JSON array of EXACTLY 4 strings
  ✓ Valid JSON only. No markdown code blocks like ```json.
"""
