"""Idempotent seeding of the initial draft pronunciation references.

Run from the backend folder:  python -m src.pronunciation.seed

Insert-only: a word that already has a reference (any status, including verified or
reviewer-edited records) is left untouched, so re-running never duplicates or overwrites.
"""

import asyncio
from dataclasses import dataclass, field
from typing import Any

from src.db import client as mongo
from src.db import pronunciation_attempts, pronunciation_references
from src.pronunciation.seed_data import DRAFT_SOURCE, INITIAL_REFERENCES, MANUAL_REVIEW_NOTES


@dataclass
class SeedReport:
    inserted: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def build_seed_documents() -> list[dict[str, Any]]:
    return [
        pronunciation_references.build_document(
            word,
            transcription,
            source=DRAFT_SOURCE,
            verification_status="pending_review",
            requires_manual_review=word in MANUAL_REVIEW_NOTES,
            review_notes=MANUAL_REVIEW_NOTES.get(word),
        )
        for word, transcription in INITIAL_REFERENCES
    ]


async def seed() -> SeedReport:
    await pronunciation_references.ensure_indexes()
    report = SeedReport()
    for doc in build_seed_documents():
        inserted = await pronunciation_references.insert_if_absent(doc)
        (report.inserted if inserted else report.skipped).append(doc["word"])
    return report


async def _main() -> None:
    await mongo.connect()
    try:
        await pronunciation_attempts.ensure_indexes()
        report = await seed()
    finally:
        await mongo.close()
    print(f"Inserted {len(report.inserted)} reference(s); {len(report.skipped)} already existed and were left unchanged.")
    if report.inserted:
        print("Inserted:", ", ".join(report.inserted))


if __name__ == "__main__":
    asyncio.run(_main())
