from __future__ import annotations

from threading import RLock

from app.domain.enums import FormStatus, FormType
from app.domain.models import FormDefinition, FormSubmission


class InMemoryFormRepository:
    def __init__(self) -> None:
        self._forms: dict[tuple[str, int], FormDefinition] = {}
        self._active_index: dict[str, tuple[str, int]] = {}
        self._lock = RLock()

    def create(self, form: FormDefinition) -> FormDefinition:
        with self._lock:
            key = (form.form_id, form.version)
            if key in self._forms:
                raise ValueError("form version already exists")
            self._forms[key] = form
            return form

    def get(self, form_id: str, version: int) -> FormDefinition | None:
        return self._forms.get((form_id, version))

    def list(self, form_type: FormType | None = None, status: FormStatus | None = None) -> list[FormDefinition]:
        forms = list(self._forms.values())
        if form_type is not None:
            forms = [f for f in forms if f.form_type == form_type]
        if status is not None:
            forms = [f for f in forms if f.status == status]
        forms.sort(key=lambda item: (item.form_id, item.version))
        return forms

    def update(self, form: FormDefinition) -> FormDefinition:
        with self._lock:
            key = (form.form_id, form.version)
            if key not in self._forms:
                raise ValueError("form does not exist")
            self._forms[key] = form
            return form

    def soft_delete(self, form_id: str, version: int) -> None:
        with self._lock:
            key = (form_id, version)
            form = self._forms.get(key)
            if form is None:
                return
            self._forms[key] = form.model_copy(update={"status": FormStatus.DELETED})
            index_key = self._make_active_key(form.form_type, form.targeting)
            current = self._active_index.get(index_key)
            if current == key:
                self._active_index.pop(index_key, None)

    def next_version(self, form_id: str) -> int:
        versions = [version for stored_form_id, version in self._forms if stored_form_id == form_id]
        return (max(versions) + 1) if versions else 1

    def set_active(self, form_id: str, version: int) -> None:
        with self._lock:
            key = (form_id, version)
            form = self._forms.get(key)
            if form is None:
                raise ValueError("form does not exist")

            index_key = self._make_active_key(form.form_type, form.targeting)
            previous = self._active_index.get(index_key)
            if previous and previous != key:
                previous_form = self._forms.get(previous)
                if previous_form is not None and previous_form.status != FormStatus.DELETED:
                    self._forms[previous] = previous_form.model_copy(update={"status": FormStatus.ARCHIVED})

            self._forms[key] = form.model_copy(update={"status": FormStatus.ACTIVE})
            self._active_index[index_key] = key

    def get_active(
        self,
        form_type: FormType,
        product: str | None,
        country: str | None,
        channel: str | None,
    ) -> FormDefinition | None:
        exact_key = self._make_active_key(form_type, _TargetingProxy(product, country, channel))
        key = self._active_index.get(exact_key)
        if key:
            form = self._forms.get(key)
            if form and form.status == FormStatus.ACTIVE:
                return form

        # Fallback to wildcard context.
        wildcard_key = self._make_active_key(form_type, _TargetingProxy(None, None, None))
        wildcard = self._active_index.get(wildcard_key)
        if wildcard:
            form = self._forms.get(wildcard)
            if form and form.status == FormStatus.ACTIVE:
                return form
        return None

    @staticmethod
    def _make_active_key(form_type: FormType | str, targeting) -> str:
        product = targeting.product if targeting and targeting.product else "*"
        country = targeting.country if targeting and targeting.country else "*"
        channel = targeting.channel if targeting and targeting.channel else "*"
        form_type_value = form_type.value if hasattr(form_type, "value") else str(form_type)
        channel_value = channel.value if hasattr(channel, "value") else channel
        return f"{form_type_value}|{product}|{country}|{channel_value}"


class _TargetingProxy:
    def __init__(self, product: str | None, country: str | None, channel: str | None) -> None:
        self.product = product
        self.country = country
        self.channel = channel


class InMemorySubmissionRepository:
    def __init__(self) -> None:
        self._submissions: dict[str, FormSubmission] = {}
        self._lock = RLock()

    def create(self, submission: FormSubmission) -> FormSubmission:
        with self._lock:
            self._submissions[submission.submission_id] = submission
            return submission

    def list_by_form(self, form_id: str, version: int | None = None) -> list[FormSubmission]:
        items = [submission for submission in self._submissions.values() if submission.form_id == form_id]
        if version is not None:
            items = [submission for submission in items if submission.form_version == version]
        items.sort(key=lambda item: item.responded_at)
        return items
