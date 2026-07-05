"""Chapter request/response DTOs (the API contract)."""

from api.modules.chapters.dto.chapter_create import ChapterCreate
from api.modules.chapters.dto.chapter_read import ChapterRead

__all__ = ["ChapterCreate", "ChapterRead"]
