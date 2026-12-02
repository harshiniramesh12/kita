import unicodedata

import pytest
from pymongo.errors import DuplicateKeyError

from src.config import settings
from src.db import pronunciation_references as refs
from src.pronunciation import seed
from src.pronunciation.seed_data import DRAFT_SOURCE

from tests.conftest import make_wav


def _doc(word="lori", transcription="[lo+ri]"):
    return refs.build_document(word, transcription, source=DRAFT_SOURCE)


async def test_insert_and_retrieve(db):
    created = await refs.insert(_doc())
    fetched = await refs.get_by_word("LORI")
    assert fetched["id"] == created["id"]
    assert fetched["ipa_transcription"] == "[lori]"
    assert fetched["syllable_transcription"] == "[lo+ri]"
    assert fetched["target_phonemes"] == ["r"]
    assert fetched["verification_status"] == "pending_review"


async def test_missing_word(db):
    with pytest.raises(refs.ReferenceNotFound):
        await refs.get_by_word("tiada")


async def test_duplicate_prevention(db):
    await refs.insert(_doc())
    with pytest.raises(refs.DuplicateReference):
        await refs.insert(_doc("Lori", "[lo+ri]"))
    # Enforced by the database itself, not only by the repository.
    with pytest.raises(DuplicateKeyError):
        await db[settings.PRONUNCIATION_REFERENCES_COLLECTION].insert_one(
            {"word": "lori", "pronunciation_standard": "standard_malay"}
        )
    # A different pronunciation standard for the same word is allowed.
    other = refs.build_document("lori", "[lo+ri]", source="x", pronunciation_standard="other_standard")
    await refs.insert(other)


async def test_update_recomputes_derived_fields(db):
    await refs.insert(_doc("cari", "[tʃa+ri]"))
    updated = await refs.update("cari", {"syllable_transcription": "[ca+ri]", "review_notes": "checked"})
    assert updated["ipa_transcription"] == "[cari]"
    assert updated["phonemes"] == ["c", "a", "r", "i"]
    assert updated["review_notes"] == "checked"
    assert updated["updated_at"] >= updated["created_at"]
    with pytest.raises(ValueError):
        await refs.update("cari", {"word": "other"})
    with pytest.raises(ValueError):
        await refs.update("cari", {"verification_status": "approved"})


async def test_unicode_ipa_round_trip(db):
    for word, transcription in [("rakyat", "[raʔ+jat]"), ("takut", "[ta+kut̚]"), ("perap", "[pʰə+rap]"),
                                ("cari", "[tʃa+ri]"), ("banyak", "[ba+ɲaʔ]"), ("datang", "[da+taŋ]")]:
        await refs.insert(_doc(word, transcription))
        raw = await db[settings.PRONUNCIATION_REFERENCES_COLLECTION].find_one({"word": word})
        assert raw["syllable_transcription"] == unicodedata.normalize("NFC", transcription)
        assert raw["ipa_transcription"] == transcription.replace("+", "")
        for symbol in "ʔ̚ʰʃɲŋə":
            if symbol in transcription:
                assert symbol in raw["ipa_transcription"]
    raw = await db[settings.PRONUNCIATION_REFERENCES_COLLECTION].find_one({"word": "takut"})
    assert raw["phonemes"][-1] == "t̚"


async def test_seed_is_idempotent(db):
    first = await seed.seed()
    assert len(first.inserted) == 60 and first.skipped == []
    second = await seed.seed()
    assert second.inserted == [] and len(second.skipped) == 60
    collection = db[settings.PRONUNCIATION_REFERENCES_COLLECTION]
    assert await collection.count_documents({}) == 60
    assert await collection.count_documents({"verification_status": "pending_review"}) == 60
    kole = await refs.get_by_word("kole")
    assert kole["requires_manual_review"] is True and kole["review_notes"]


async def test_seed_does_not_overwrite_verified_records(db):
    await seed.seed()
    await refs.update("lori", {"syllable_transcription": "[lo+ɾi]", "verification_status": "verified"})
    await seed.seed()
    lori = await refs.get_by_word("lori")
    assert lori["verification_status"] == "verified"
    assert lori["syllable_transcription"] == "[lo+ɾi]"


async def test_seed_does_not_touch_other_collections(db):
    await db[settings.RECORDINGS_COLLECTION].insert_one({"marker": "existing user recording"})
    await seed.seed()
    assert await db[settings.RECORDINGS_COLLECTION].count_documents({"marker": "existing user recording"}) == 1


async def test_multiple_reference_audio_per_word(db):
    reference = await refs.insert(_doc())
    for speaker in ("spk-1", "spk-2"):
        await refs.add_audio(
            reference, audio=make_wav(), filename=f"{speaker}.wav", content_type="audio/wav",
            speaker={"speaker_id": speaker}, quality={"duration_seconds": 1.0},
        )
    audio = await refs.list_audio(reference["id"])
    assert [item["speaker"]["speaker_id"] for item in audio] == ["spk-1", "spk-2"]
    assert all(item["verification_status"] == "pending_review" for item in audio)
    data, content_type = await refs.get_audio(reference["id"], audio[0]["id"])
    assert data == make_wav() and content_type == "audio/wav"
