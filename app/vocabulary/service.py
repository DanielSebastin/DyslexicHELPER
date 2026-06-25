"""Vocabulary service — read operations for Unit 1."""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import VocabularyRepository


class VocabularyService:
    """Read-only vocabulary operations for transcription."""

    async def get_ready_vocab_name(
        self, db: AsyncSession, domain: str, language: str
    ) -> Optional[str]:
        """Get vocabulary name if it exists and is READY.

        Args:
            db: Database session.
            domain: Domain name.
            language: Language code.

        Returns:
            Vocabulary name string or None if not available.
        """
        repo = VocabularyRepository(db)
        return await repo.get_ready_vocab_name(domain, language)

    def build_vocab_name(self, domain: str, language: str) -> str:
        """Build vocabulary name from convention: <domain>_<language>_vocab."""
        clean_domain = domain.lower().replace(" ", "_")
        clean_language = language.lower().replace("-", "_")
        return f"{clean_domain}_{clean_language}_vocab"


# Singleton instance
vocabulary_service = VocabularyService()
