from __future__ import annotations

from typing import Protocol

from app.domain.enums import FormStatus, FormType
from app.domain.models import FormDefinition, FormSubmission


class FormRepository(Protocol):
    def create(self, form: FormDefinition) -> FormDefinition: ...

    def get(self, form_id: str, version: int) -> FormDefinition | None: ...

    def list(self, form_type: FormType | None = None, status: FormStatus | None = None) -> list[FormDefinition]: ...

    def update(self, form: FormDefinition) -> FormDefinition: ...

    def soft_delete(self, form_id: str, version: int) -> None: ...

    def next_version(self, form_id: str) -> int: ...

    def set_active(self, form_id: str, version: int) -> None: ...

    def get_active(
        self,
        form_type: FormType,
        product: str | None,
        country: str | None,
        channel: str | None,
    ) -> FormDefinition | None: ...


class SubmissionRepository(Protocol):
    def create(self, submission: FormSubmission) -> FormSubmission: ...

    def list_by_form(self, form_id: str, version: int | None = None) -> list[FormSubmission]: ...
