import os
import asyncio
import edge_tts
from app.config import settings
from app.database import SessionLocal
from app.models.entities import BlueprintStop, RelicArtifact
from app.services.groq_service import OFFLINE_QA_BANK
from app.services.tts_service import VOICE_MAP
from init_db import seed_database

TAMIL_STOP_OVERRIDES = {
    1: "வணக்கம்! மாமல்லபுரம் பஞ்ச ரதங்கள் வளாகத்திற்கு நல்வரவு. முதலில் திரௌபதி ரதம்: கூரைக் குடிசை வடிவில் துர்க்கைக்கும் அதன் முற்றத்தில் உள்ள 6 அடி சிங்கச் சிற்பத்திற்கும் பெயர் பெற்றது.",
    2: "நிறுத்தம் இரண்டு, அர்ஜுன ரதம். இது தர்மராஜ ரதத்தைப் போன்ற சதுர அமைப்புக் கொண்டது; நந்தி சிற்பத்தின் சரியான இடம் விக்கிப்பீடியா கட்டுரைகளில் வேறுபடுவதால் உறுதிப்படுத்தப்படவில்லை.",
    3: "நிறுத்தம் மூன்று, நகுல சகாதேவ ரதம். மற்ற நான்கு ரதங்கள் மேற்கு நோக்கியிருக்க இது தெற்கு நோக்கி யானையின் முதுகு போன்ற கஜபிருஷ்ட வடிவில் உள்ளது; அருகில் ஒற்றைக்கல் யானை சிற்பம் உள்ளது.",
    4: "நிறுத்தம் நான்கு, பீம ரதம். 42க்கு 24 அடி நீள்சதுர அமைப்பிலும் சிங்கத் தூண்களுடன் கூடிய வளைவான சால சிகரக் கூரையுடனும் செதுக்கப்பட்டுள்ளது.",
    5: "நிறுத்தம் ஐந்து, தர்மராஜ ரதம். மூன்று தளங்களுடன் 35 அடி உயரம் கொண்ட மிகப் பெரிய ரதம்; நந்தி சிற்பத்தின் இடம் மூலங்களில் மாறுபடுவதால் உறுதிப்படுத்தப்படவில்லை.",
}

HINDI_STOP_OVERRIDES = {
    1: "नमस्ते! महाबलीपुरम के पंच रथ परिसर में आपका स्वागत है। पहला पड़ाव द्रौपदी रथ है, जो झोपड़ी के आकार में देवी दुर्गा को समर्पित है और इसके प्रांगण में छह फुट की पाषाण सिंह मूर्ति है।",
    2: "दूसरा पड़ाव अर्जुन रथ है। यह धर्मराज रथ के समान दो मंजिला वर्गाकार रचना है; नंदी मूर्ति का सटीक स्थान स्रोतों में भिन्न होने के कारण अपुष्ट है।",
    3: "तीसरा पड़ाव नकुल सहदेव रथ है। यह दक्षिणमुखी गजपृष्ठाकार यानी हाथी की पीठ जैसा मेहराबदार रथ है, जिसके पास खुले स्थान में विशाल एकाश्म हाथी की मूर्ति स्थित है।",
    4: "चौथा पड़ाव भीम रथ है। आयताकार 42 गुणा 24 फुट आधार पर ढलवाँ छत और सिंह-स्तंभ बरामदे के साथ यह रथ तराशा गया है।",
    5: "पाँचवाँ और अंतिम पड़ाव धर्मराज रथ है। यह तीन मंजिला और 35 फुट ऊँचा सबसे बड़ा रथ है; नंदी मूर्ति का स्थान स्रोतों में अलग-अलग बताए जाने के कारण अपुष्ट है।",
}

RELIC_LOCALIZED_SCRIPTS = {
    "draupadi_ratha": {
        "ta": "திரௌபதி ரதம். துர்க்கைக்கு அர்ப்பணிக்கப்பட்ட குடிசை வடிவ ஒற்றைக்கல் ரதமும் அதன் முற்றத்து சிங்கமும்.",
        "hi": "द्रौपदी रथ। देवी दुर्गा को समर्पित झोपड़ी के आकार का एकाश्म रथ और इसके प्रांगण की सिंह मूर्ति।",
    },
    "elephant": {
        "ta": "பஞ்ச ரதங்கள் ஒற்றைக்கல் யானை சிற்பம். தெற்கு நோக்கிய நகுல சகாதேவ ரதத்தின் அருகில் உள்ள பிரம்மாண்ட கருங்கல் யானை.",
        "hi": "पंच रथ की एकाश्म हाथी मूर्ति। दक्षिणमुखी नकुल सहदेव रथ के पास खुले स्थान में उकेरा गया विशाल पाषाण हाथी।",
    },
    "bhima_ratha": {
        "ta": "பீம ரதம். சிங்கத் தூண்களும் வளைவான கூரையும் கொண்ட நீள்சதுர பல்லவ ஒற்றைக்கல் ரதம்.",
        "hi": "भीम रथ। सिंह-स्तंभों और मेहराबदार छत वाला आयताकार पल्लव एकाश्म रथ स्मारक।",
    },
    "dharmaraja_ratha": {
        "ta": "தர்மராஜ ரதம். மூன்று தளங்களும் எண்கோண சிகரமும் கொண்ட பஞ்ச ரதங்களின் மிக உயரமான ஒற்றைக்கல் ரதம்.",
        "hi": "धर्मराज रथ। तीन मंजिला पिरामिड शिखर और अष्टकोणीय कलश वाला पंच रथ परिसर का सबसे ऊँचा रथ।",
    },
}


def remove_all_existing_cache(precache_dir: str):
    if not os.path.isdir(precache_dir):
        return []
    removed = []
    for fname in sorted(os.listdir(precache_dir)):
        if fname.endswith(".mp3"):
            os.remove(os.path.join(precache_dir, fname))
            removed.append(fname)
    return removed


async def _synth(text: str, voice: str, out_path: str):
    last_err = None
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(text, voice)
            await asyncio.wait_for(comm.save(out_path), timeout=20.0)
            if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                return
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.8 * (attempt + 1))
    print(f"  [Error] {os.path.basename(out_path)}: {last_err}")


async def pre_cache_all():
    seed_database(force_reset=False)
    db = SessionLocal()
    precache_dir = settings.AUDIO_PRECACHE_DIR
    os.makedirs(precache_dir, exist_ok=True)

    removed = remove_all_existing_cache(precache_dir)
    print(f"[PreCache] Removed {len(removed)} prior MP3 files:")
    for f in removed:
        print(f"  - removed: {f}")

    tasks = []
    stops = db.query(BlueprintStop).order_by(BlueprintStop.step_number).all()
    for s in stops:
        en_text = s.script_welcome.replace("{name}", "Traveler")
        tasks.append(("stop", str(s.step_number), "en", en_text))
        tasks.append(("stop", str(s.step_number), "ta", TAMIL_STOP_OVERRIDES.get(s.step_number, en_text)))
        tasks.append(("stop", str(s.step_number), "hi", HINDI_STOP_OVERRIDES.get(s.step_number, en_text)))

    relics = db.query(RelicArtifact).all()
    for r in relics:
        en_rel = f"{r.name}. {r.story}"
        loc = RELIC_LOCALIZED_SCRIPTS.get(r.code, {})
        tasks.append(("relic", r.code, "en", en_rel))
        tasks.append(("relic", r.code, "ta", loc.get("ta", en_rel)))
        tasks.append(("relic", r.code, "hi", loc.get("hi", en_rel)))

    for lang in ("en", "ta", "hi"):
        bank = OFFLINE_QA_BANK[lang]
        for topic, tmpl in bank.items():
            txt = tmpl.format(
                name="Traveler",
                loc="Draupadi Ratha",
                step=1,
                stop_details="Part of the 7th-century Pancha Rathas monolithic complex (UNESCO 1984).",
                next_guidance="Explore Draupadi, Arjuna, Nakula Sahadeva, Bhima, and Dharmaraja Rathas.",
            )
            tasks.append(("qa", topic, lang, txt))

    tasks.append(("farewell", "clip", "en", "Thank you for visiting the Pancha Rathas complex at Mahabalipuram with Lunar Aurora!"))
    tasks.append(("farewell", "clip", "ta", "லூனார் அரோராவுடன் மாமல்லபுரம் பஞ்ச ரதங்கள் வளாகத்தைப் பார்வையிட்டமைக்கு நன்றி!"))
    tasks.append(("farewell", "clip", "hi", "लूनर ऑरोरा के साथ महाबलीपुरम के पंच रथ परिसर की यात्रा के लिए धन्यवाद!"))

    print(f"[PreCache] Synthesizing {len(tasks)} Pancha Rathas EN/TA/HI clips in {precache_dir}...")
    sem = asyncio.Semaphore(2)

    async def _worker(kind, key, lang, txt):
        async with sem:
            fname = f"farewell_{lang}.mp3" if kind == "farewell" else f"{kind}_{key}_{lang}.mp3"
            voice = VOICE_MAP.get(lang, settings.DEFAULT_VOICE)
            await _synth(txt, voice, os.path.join(precache_dir, fname))

    await asyncio.gather(*[_worker(*t) for t in tasks])
    db.close()

    generated = sorted(f for f in os.listdir(precache_dir) if f.endswith(".mp3") and os.path.getsize(os.path.join(precache_dir, f)) > 0)
    print(f"[PreCache] Final synthesized MP3 count: {len(generated)}")
    for f in generated:
        print(f"  + active: {f}")


if __name__ == "__main__":
    asyncio.run(pre_cache_all())
