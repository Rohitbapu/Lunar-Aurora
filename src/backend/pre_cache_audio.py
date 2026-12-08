import os
import asyncio
import edge_tts
from app.config import settings
from app.database import SessionLocal
from app.models.entities import BlueprintStop, RelicArtifact
from app.services.groq_service import OFFLINE_QA_BANK
from app.services.tts_service import VOICE_MAP
from app.services.localized_scripts import (
    FAREWELL_MESSAGES,
    HINDI_STOP_SCRIPTS as HINDI_STOP_OVERRIDES,
    RELIC_LOCALIZED_SCRIPTS,
    TAMIL_STOP_SCRIPTS as TAMIL_STOP_OVERRIDES,
)
from init_db import seed_database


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
    tasks.append(("farewell", "clip", "ta", FAREWELL_MESSAGES["ta"]))
    tasks.append(("farewell", "clip", "hi", FAREWELL_MESSAGES["hi"]))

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
