from __future__ import annotations

from app.core.errors import BadRequestError, NotFoundError
from app.domain.enums import FormStatus, FormType
from app.domain.models import FormDefinition, QuestionDefinition
from app.domain.schemas import (ActiveFormResponse, FormCreateRequest,
                                FormListResponse, FormUpdateRequest,
                                LocalizedQuestion, LocalizedQuestionOption,
                                NewVersionRequest, PublishResponse,
                                create_form_definition, update_form_definition)
from app.repositories.interfaces import FormRepository


class FormService:
    def __init__(self, repository: FormRepository) -> None:
        self.repository = repository

    def create_form(self, payload: FormCreateRequest) -> FormDefinition:
        form = create_form_definition(payload)
        return self.repository.create(form)

    def list_forms(self, form_type: FormType | None, status: FormStatus | None) -> FormListResponse:
        items = self.repository.list(form_type=form_type, status=status)
        return FormListResponse(items=items, total=len(items))

    def get_form(self, form_id: str, version: int) -> FormDefinition:
        form = self.repository.get(form_id, version)
        if form is None or form.status == FormStatus.DELETED:
            raise NotFoundError("form not found")
        return form

    def update_form(self, form_id: str, version: int, payload: FormUpdateRequest) -> FormDefinition:
        current = self.get_form(form_id, version)
        if current.status != FormStatus.DRAFT:
            raise BadRequestError("only draft forms can be edited")
        updated = update_form_definition(current, payload)
        return self.repository.update(updated)

    def create_version(self, form_id: str, payload: NewVersionRequest) -> FormDefinition:
        source = self.get_form(form_id, payload.source_version)
        if source.status == FormStatus.DELETED:
            raise NotFoundError("source form not found")

        next_version = self.repository.next_version(form_id)
        cloned = source.model_copy(
            update={
                "version": next_version,
                "status": FormStatus.DRAFT,
            }
        )
        return self.repository.create(cloned)

    def publish_form(self, form_id: str, version: int) -> PublishResponse:
        form = self.get_form(form_id, version)
        if form.status == FormStatus.DELETED:
            raise NotFoundError("form not found")
        self.repository.set_active(form_id, version)
        active = self.get_form(form_id, version)
        return PublishResponse(
            form_id=active.form_id,
            version=active.version,
            status=active.status,
            published_at=active.updated_at,
        )

    def soft_delete(self, form_id: str, version: int) -> None:
        form = self.repository.get(form_id, version)
        if form is None:
            raise NotFoundError("form not found")
        self.repository.soft_delete(form_id, version)

    def get_active_form(
        self,
        form_type: FormType,
        locale: str,
        product: str | None,
        country: str | None,
        channel: str | None,
    ) -> ActiveFormResponse:
        form = self.repository.get_active(form_type=form_type, product=product, country=country, channel=channel)
        if form is None:
            raise NotFoundError("active form not found for context")
        return self._localize_form(form, locale)

    def _localize_form(self, form: FormDefinition, locale: str) -> ActiveFormResponse:
        selected_locale = locale if locale in form.supported_locales else form.supported_locales[0]

        def pick(i18n_map: dict[str, str] | None) -> str | None:
            if i18n_map is None:
                return None
            return i18n_map.get(selected_locale) or i18n_map.get(form.supported_locales[0])

        localized_questions: list[LocalizedQuestion] = []
        for question in sorted(form.questions, key=lambda item: item.order):
            localized_options = None
            if question.options:
                localized_options = [
                    LocalizedQuestionOption(
                        option_id=option.option_id,
                        value=option.value,
                        label=pick(option.label_i18n) or option.value,
                    )
                    for option in question.options
                ]

            localized_questions.append(
                LocalizedQuestion(
                    question_id=question.question_id,
                    type=question.type,
                    label=pick(question.label_i18n) or question.question_id,
                    help_text=pick(question.help_text_i18n),
                    required=question.required,
                    order=question.order,
                    options=localized_options,
                    validation=question.validation.model_dump() if question.validation else None,
                )
            )

        return ActiveFormResponse(
            form_id=form.form_id,
            version=form.version,
            form_type=form.form_type,
            locale=selected_locale,
            title=pick(form.title_i18n) or form.form_id,
            description=pick(form.description_i18n),
            questions=localized_questions,
        )


def get_question_map(form: FormDefinition) -> dict[str, QuestionDefinition]:
    return {question.question_id: question for question in form.questions}
