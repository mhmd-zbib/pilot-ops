"""Course request/response DTOs (the API contract)."""

from api.modules.courses.dto.course_create import CourseCreate
from api.modules.courses.dto.course_read import CourseRead

__all__ = ["CourseCreate", "CourseRead"]
