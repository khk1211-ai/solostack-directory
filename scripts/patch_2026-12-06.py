#!/usr/bin/env python3
"""One-off content patch: 2026-12-06.

- Jasper: public affiliate program closed (404) -> status "none"
- Lindy: creator program now US/UK/CA/AU only -> status "creator-only"
- New tools: ElevenLabs (affiliate link live) and Murf AI (application pending)
- New comparison page: ElevenLabs alternatives
- Meta/counter text: 24 -> 26 tools
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tools.json"
raw = json.loads(DATA.read_text(encoding="utf-8"))
tools = raw["tools"]
by_slug = {t["slug"]: t for t in tools}

# ---------------------------------------------------------------- Jasper
jasper = by_slug["jasper"]
jasper["affiliate"] = {
    "status": "none",
    "details": (
        "Jasper does not run a public affiliate program. Its affiliate page now redirects to legal "
        "documents, the FirstPromoter sign-up portal returns a 404, and the Solutions Partner program "
        "is for agencies and software companies rather than individual promoters. We link to Jasper "
        "without earning anything from it."
    ),
    "program": "None (public program closed)",
    "url": "https://www.jasper.ai/legal/affiliates",
    "disclosure_note": "",
}

# ---------------------------------------------------------------- Lindy
lindy = by_slug["lindy"]
lindy["affiliate"] = {
    "status": "creator-only",
    "details": (
        "Lindy's own partner page now describes a creator program limited to the United States, the "
        "United Kingdom, Canada and Australia, and it pays in credits rather than cash. A PartnerStack "
        "listing still shows 30% for the first year and 15% for the second, but whether that cash "
        "program accepts partners outside those four countries is unconfirmed, so we do not count on it."
    ),
    "program": "Creator program (4 countries) / PartnerStack entry unconfirmed",
    "url": "https://www.lindy.ai/partners",
    "disclosure_note": "",
}

# ---------------------------------------------------------------- ElevenLabs
elevenlabs = {
    "slug": "elevenlabs",
    "name": "ElevenLabs",
    "category": "ai-video-shorts",
    "tagline": "The most natural AI voiceover, priced by the character",
    "website": "https://elevenlabs.io",
    "affiliate_link": "https://try.elevenlabs.io/kdtglyym2w0f",
    "score": 4.6,
    "best_for": "Solo creators publishing narrated short-form video every week",
    "summary": (
        "ElevenLabs turns a script into narration that sounds like a person reading it. Free gives "
        "10,000 characters a month, Starter is $6 for 30,000, Creator $22 for 121,000 with "
        "professional voice cloning, and Pro $99 for 600,000. It is the voice layer most AI video "
        "stacks end up using."
    ),
    "overview": (
        "ElevenLabs sells one thing well: speech that does not sound synthetic. The same account gives "
        "you text to speech, speech to text, dubbing, a voice changer, sound effects, music and a Studio "
        "for long-form projects, all drawn from a single credit balance. For a solo founder who publishes "
        "narrated video, that pool is the point: you write the script once, generate it in the voice you "
        "built, and drop the audio into the edit. The catch is arithmetic. Text to speech costs 1 credit "
        "per character, but dubbing costs 2,000 to 3,000 credits per minute and music about 900, so a "
        "single dubbed clip can spend what a week of shorts would have cost. Budget in characters, keep "
        "dubbing on a separate job, and Creator is enough for a serious posting cadence."
    ),
    "pricing_model": "Free credits, then subscription by characters",
    "free_tier": True,
    "free_tier_detail": (
        "Free: 10,000 credits a month (about 10,000 characters of speech, roughly ten minutes of audio), "
        "no card required, 1 full seat, three projects in Studio, image generation up to three a day."
    ),
    "entry_price": "$6/mo",
    "price_note": (
        "Credits are shared across products: text to speech uses 1 credit per character, speech to text "
        "330 per minute, music about 900 per minute, dubbing 2,000-3,000 per minute in the app. Starter "
        "is $6 for 30,000 credits, Creator $22 for 121,000, Pro $99 for 600,000, Scale $299 for "
        "1,800,000 and Business $990 for 6,000,000; Enterprise is custom. Annual billing gives two months "
        "free ($60, $220, $990, $2,990 and $9,900 a year). First-month offers of $1 (Starter) and $11 "
        "(Creator) are available once per account."
    ),
    "plans": [
        {"name": "Free", "price": "$0", "period": "month",
         "note": "10,000 credits, 1 full seat, 3 Studio projects, images up to 3 a day"},
        {"name": "Starter", "price": "$6", "period": "month",
         "note": "30,000 credits, all products, $1 for the first month"},
        {"name": "Creator", "price": "$22", "period": "month",
         "note": "121,000 credits, professional voice cloning, additional credit top-ups"},
        {"name": "Pro", "price": "$99", "period": "month",
         "note": "600,000 credits, 192kbps audio, 44.1kHz PCM via API"},
        {"name": "Scale", "price": "$299", "period": "month",
         "note": "1,800,000 credits, 3 workspace seats, 3 professional voice clones"},
        {"name": "Business", "price": "$990", "period": "month",
         "note": "6,000,000 credits, 10 seats, 10 professional voice clones, low-latency TTS for agents"},
    ],
    "features": [
        "Text to speech with the voice library and your own cloned voices",
        "Speech to text, sound effects, music and a voice changer on the same credit pool",
        "Dubbing into other languages, priced per source minute",
        "Studio projects for long-form narration",
        "API with named models and 44.1kHz PCM output on Pro",
        "Professional voice cloning from Creator upward",
    ],
    "pros": [
        "The most natural narration in this price range",
        "One credit pool covers voice, dubbing, music and sound effects",
        "Per-character pricing makes a video's voice cost easy to predict",
        "The same account works in the Studio and through the API",
    ],
    "cons": [
        "Dubbing and music burn credits far faster than text to speech",
        "The ladder jumps steeply: 121,000 credits on Creator, then 600,000 on Pro",
        "Free credits reset monthly instead of rolling over",
        "Professional voice cloning needs Creator, so the cheapest plans cannot use your own voice",
    ],
    "alternatives": ["murf", "descript", "capcut"],
    "alternative_to": ["Murf AI", "PlayHT", "Google Cloud TTS", "a human voice actor"],
    "affiliate": {
        "status": "active",
        "details": (
            "22% recurring commission for the first 12 months on Starter, Creator, Pro and Scale "
            "subscriptions and 11% on Business, paid through PartnerStack; free to join, one account per "
            "person, and the referral link is usable straight away."
        ),
        "program": "PartnerStack",
        "url": "https://elevenlabs.io/affiliates",
        "disclosure_note": "",
    },
    "affiliate_attribution": (
        "ElevenLabs and the ElevenLabs logo are trademarks of ElevenLabs, Inc. SoloStack is an "
        "independent participant in the ElevenLabs affiliate program and is not endorsed by ElevenLabs "
        "beyond that program."
    ),
    "faq": [
        {"q": "Is ElevenLabs free?",
         "a": "There is a free plan with 10,000 credits a month, about ten minutes of speech, and no card "
              "is required. Paid plans start at $6 for 30,000 credits and $22 for 121,000."},
        {"q": "How many short videos will 121,000 characters cover?",
         "a": "A one-minute script runs about 900 characters, so Creator's 121,000 credits cover roughly "
              "130 narrated shorts a month, or about two hours of finished narration."},
        {"q": "Does ElevenLabs speak Korean?",
         "a": "Its multilingual models include Korean, though quality varies by voice and by model. Test a "
              "line with the free credits before you build a workflow around it."},
    ],
    "source": "https://elevenlabs.io/pricing",
    "verified": "2026-12-06",
}

# ---------------------------------------------------------------- Murf AI
murf = {
    "slug": "murf",
    "name": "Murf AI",
    "category": "ai-video-shorts",
    "tagline": "A voiceover studio with word-level control",
    "website": "https://murf.ai",
    "score": 4.2,
    "best_for": "Creators and small teams who want to control every word of a voiceover",
    "summary": (
        "Murf is a voiceover studio rather than a single text-to-speech box: 200+ voices, emphasis on "
        "individual words, pitch, speed and pauses, plus dubbing. Free gives 10 minutes with no downloads; "
        "Creator is $29/month, or $19 billed yearly, for 24 hours a year, and Business $99/month for 96 "
        "hours and a business licence."
    ),
    "overview": (
        "Murf is built for the part of narration that a plain text-to-speech call cannot do: making one "
        "sentence land the way you heard it in your head. You can emphasise a word, stretch a pause, save "
        "a pronunciation so a product name is never misread twice, and re-render without spending voice "
        "time, because changing voice, pitch or speed on the same text is free. It is billed in hours of "
        "generated speech rather than characters, which is easier to budget for video: a 24-hour yearly "
        "plan is 24 hours of finished audio. The trade-off is price per hour and a single editor seat even "
        "on Business, so a solo founder should compare it with ElevenLabs before committing to a year."
    ),
    "pricing_model": "Freemium, priced by voice-generation hours",
    "free_tier": True,
    "free_tier_detail": (
        "Free: 10 projects, 10 minutes of voice generation in total, 1 editor, no downloads and no "
        "commercial rights."
    ),
    "entry_price": "$29/mo",
    "price_note": (
        "Studio plans are billed in voice-generation time. Free is $0 for 10 minutes in total. Creator is "
        "$29/month for 2 hours a month, or $19/month billed yearly ($228 a year) for 24 hours with 100 "
        "projects and commercial rights. Business is $99/month for 8 hours, or $66/month billed yearly "
        "($792 a year) for 96 hours, 500 projects, a business licence and audio to text. Enterprise is "
        "custom. Murf API and Murf Dub are separate meters: the API starts at $0.01 per 1,000 characters "
        "for Falcon, and Dub costs $0.25 per credit at 2 credits per minute per language."
    ),
    "plans": [
        {"name": "Free", "price": "$0", "period": "",
         "note": "10 projects, 10 minutes of voice generation, 1 editor, no downloads or commercial rights"},
        {"name": "Creator", "price": "$29", "period": "month",
         "note": "2 hours a month, 100 projects, 200+ voices, commercial rights ($19/mo billed yearly)"},
        {"name": "Business", "price": "$99", "period": "month",
         "note": "8 hours a month, 500 projects, business licence, emphasis and variability, audio to text ($66/mo yearly)"},
        {"name": "Enterprise", "price": "Custom", "period": "",
         "note": "Unlimited voice generation, custom editors, SSO, AI translation, MSA"},
    ],
    "features": [
        "200+ voices across 30+ languages and accents",
        "Word-level emphasis, variability, pitch, speed and pause control",
        "Pronunciation library so names and brands are read the same way every time",
        "Dubbing and AI translation priced on separate Dub credits",
        "Canva, PowerPoint and Google Slides integrations",
        "Audio to text transcription on Business and above",
    ],
    "pros": [
        "Voice hours are easier to budget than per-character credits",
        "Real control over emphasis, pauses and pronunciation",
        "Yearly plans pool the hours instead of capping each month",
        "Business adds a business licence for client-facing work",
    ],
    "cons": [
        "The free plan has no downloads and no commercial rights",
        "Monthly pricing works out to about $14.50 per hour of voice on Creator",
        "One editor seat even on Business",
        "Studio, API and Dub are three separate meters to track",
    ],
    "alternatives": ["elevenlabs", "descript", "capcut"],
    "alternative_to": ["ElevenLabs", "PlayHT", "WellSaid Labs", "a human voice actor"],
    "affiliate": {
        "status": "active",
        "details": (
            "20% recurring commission on each referred subscription for its first 24 months, with a "
            "90-day cookie, paid through PartnerStack; anyone can apply and approval is by review."
        ),
        "program": "PartnerStack",
        "url": "https://murf.ai/partner-with-us/affiliate",
        "disclosure_note": "",
    },
    "faq": [
        {"q": "Is Murf free?",
         "a": "The free plan includes 10 minutes of voice generation, 10 projects and one editor, with no "
              "card, but downloads and commercial use require a paid plan. The 10 minutes do not renew."},
        {"q": "How much script is two hours of voice generation?",
         "a": "At a normal narration pace of about 150 words a minute, two hours is roughly 18,000 words of "
              "script, and Business's eight hours a month is about 72,000 words."},
        {"q": "Does Murf have Korean voices?",
         "a": "Korean is listed among its supported languages, but the library leans heavily English. Listen "
              "to a Korean sample on the free plan before you buy a year of it for Korean-language video."},
    ],
    "source": "https://murf.ai/pricing",
    "verified": "2026-12-06",
}

for new in (elevenlabs, murf):
    if new["slug"] not in by_slug:
        # insert the two voice tools together after the existing AI Video & Shorts block
        idx = max(i for i, t in enumerate(tools) if t["category"] == "ai-video-shorts")
        tools.insert(idx + 1, new)
        by_slug[new["slug"]] = new

# ---------------------------------------------------------------- comparison page
alt_slug = "elevenlabs-alternatives"
if not any(p["slug"] == alt_slug for p in raw["alternatives_pages"]):
    raw["alternatives_pages"].append({
        "slug": alt_slug,
        "target": "elevenlabs",
        "title": "ElevenLabs Alternatives for Solo Founders (2026): Murf, Descript and CapCut",
        "intro": (
            "ElevenLabs is the voice most solo creators try first, and for good reason: the narration "
            "sounds human, the free plan is real, and you pay per character rather than per seat. The "
            "reasons to look elsewhere are narrower than they look, and each of the three alternatives "
            "below answers one of them: a dubbing bill that grows faster than the videos, a preference "
            "for controlling every word, or a workflow that already lives inside a video editor."
        ),
        "why": (
            "Most people comparing these tools are not unhappy with the voice. They are reacting to credit "
            "maths, because dubbing, music and sound effects draw from the same character balance as "
            "narration, and a single dubbed clip can spend what a week of shorts would have cost. The other "
            "half want the opposite: less tool, more control over how each word lands."
        ),
        "picks": ["murf", "descript", "capcut"],
        "also_consider": [
            {"name": "Google Cloud Text-to-Speech",
             "note": "Pay-per-character voices inside Google Cloud, including WaveNet and Chirp; broad language coverage, but no editor, dubbing workflow or voice library to browse."},
            {"name": "OpenAI's speech API",
             "note": "Text to speech through an API key you may already have; reliable default voices, with no studio, dubbing or voice cloning."},
            {"name": "Your own recorded voice",
             "note": "A $40 lavalier mic and a free editor beat every synthetic voice on trust; the trade-off is the minutes it takes to record each script."},
        ],
        "verdict": (
            "Start with ElevenLabs if narration is the product and you publish several shorts a week: at $22 "
            "for 121,000 characters, Creator covers roughly 130 one-minute scripts a month. Move to Murf when "
            "you need emphasis, pronunciation control and a business licence, and are willing to pay about "
            "$14.50 an hour for them. Choose Descript when the voice and the edit should happen in the same "
            "document. Stay on CapCut when captions, templates and a free export matter more than a perfect "
            "synthetic voice."
        ),
        "faq": [
            {"q": "Is there a free alternative to ElevenLabs?",
             "a": "Murf's free plan gives 10 minutes of generation but no downloads and no commercial rights, and CapCut's editor is free. Neither replaces ElevenLabs' 10,000 free characters a month if voice quality is what you are after."},
            {"q": "Is Murf cheaper than ElevenLabs?",
             "a": "They land close. ElevenLabs Creator is $22 a month for 121,000 characters, about two hours of speech. Murf Creator is $29 a month, or $19 if you pay yearly, for two hours a month or 24 hours a year, and the yearly plan pools those hours instead of capping each month."},
            {"q": "Can I use these voices for client work?",
             "a": "Murf sells a business licence on its Business plan. For ElevenLabs, read the current terms and the licence attached to the specific voice before delivering client work, because library voices and cloned voices are licensed differently."},
        ],
    })

# ---------------------------------------------------------------- meta + category copy
meta = raw["meta"]
meta["last_updated"] = "2026-12-06"
meta["description"] = (
    f"Independent comparisons of {len(tools)} AI and no-code tools for solo founders, with real 2026 "
    "pricing, free-tier limits, pros and cons, and cheaper alternatives."
)

for cat in raw["categories"]:
    if cat["slug"] == "ai-video-shorts":
        cat["description"] = (
            "Editors, clipping engines, AI presenters and voiceover studios for producing short-form "
            "video at a publishing cadence a single person can sustain."
        )
        cat["intro"] = (
            "Short-form video is the highest-reach organic channel available to a solo founder, and also "
            "the one that consumes the most time per asset. This category is about removing that time: "
            "clipping long recordings into vertical cuts, generating captions and b-roll automatically, "
            "replacing a camera with an AI presenter, or replacing your own voice with one that sounds "
            "better on a phone speaker. Every tool here prices by credits, media minutes or voice hours, "
            "so the real cost depends on how much you publish, not on the sticker price."
        )
        cat["how_to_choose"] = (
            "CapCut is the default editor because the free tier is genuinely usable. Add Opus Clip if you "
            "already record long video and need volume. Descript wins when the recording is a talking head "
            "or an interview you want to edit like a document. HeyGen is only worth the credits if you need "
            "a presenter in multiple languages and cannot be on camera. For narration itself, ElevenLabs is "
            "the cheapest route to a voice that does not sound synthetic, and Murf is worth its higher "
            "hourly cost when you want word-level emphasis, saved pronunciations and a business licence."
        )

DATA.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("tools:", len(tools), "| alt pages:", len(raw["alternatives_pages"]))
print("order ok:", [t["slug"] for t in tools if t["category"] == "ai-video-shorts"])
