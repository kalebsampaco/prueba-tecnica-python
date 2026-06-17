from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import (AgentType, ClientChannel, FormStatus, FormType,
                              QuestionType)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TargetingContext(BaseModel):
    product: str | None = None
    country: str | None = None
    channel: ClientChannel | None = None


class QuestionValidation(BaseModel):
    min_length: int | None = None
    max_length: int | None = None
    min_value: int | None = None
    max_value: int | None = None

    @model_validator(mode="after")
    def check_ranges(self) -> "QuestionValidation":
        if self.min_length is not None and self.max_length is not None and self.min_length > self.max_length:
            raise ValueError("min_length cannot be greater than max_length")
        if self.min_value is not None and self.max_value is not None and self.min_value > self.max_value:
            raise ValueError("min_value cannot be greater than max_value")
        return self


class QuestionOption(BaseModel):
    option_id: str = Field(min_length=1)
    value: str = Field(min_length=1)
    label_i18n: dict[str, str] = Field(min_length=1)


class QuestionDefinition(BaseModel):
    question_id: str = Field(min_length=1)
    type: QuestionType
    label_i18n: dict[str, str] = Field(min_length=1)
    help_text_i18n: dict[str, str] | None = None
    required: bool = False
    order: int = Field(ge=1)
    validation: QuestionValidation | None = None
    options: list[QuestionOption] | None = None

    @model_validator(mode="after")
    def check_type_specific_fields(self) -> "QuestionDefinition":
        if self.type in {QuestionType.SINGLE_CHOICE, QuestionType.MULTI_CHOICE}:
            if not self.options:
                raise ValueError("choice questions require options")
            values = [opt.value for opt in self.options]
            if len(values) != len(set(values)):
                raise ValueError("choice option values must be unique")
        if self.type == QuestionType.RATING:
            if self.validation is None:
                raise ValueError("rating questions require validation")
            if self.validation.min_value is None or self.validation.max_value is None:
                raise ValueError("rating validation requires min_value and max_value")
        return self


class FormDefinition(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    form_id: str = Field(min_length=1)
    version: int = Field(ge=1)
    form_type: FormType
    status: FormStatus = FormStatus.DRAFT
    supported_locales: list[str] = Field(min_length=1)
    title_i18n: dict[str, str] = Field(min_length=1)
    description_i18n: dict[str, str] | None = None
    questions: list[QuestionDefinition] = Field(min_length=1)
    targeting: TargetingContext | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def check_i18n_and_order(self) -> "FormDefinition":
        locale_set = set(self.supported_locales)
        if len(locale_set) != len(self.supported_locales):
            raise ValueError("supported_locales cannot contain duplicates")
        if not locale_set:
            raise ValueError("supported_locales cannot be empty")

        def ensure_locales(i18n: dict[str, str], field_name: str) -> None:
            missing = set(i18n.keys()) - locale_set
            if missing:
                raise ValueError(f"{field_name} contains unsupported locales: {sorted(missing)}")

        ensure_locales(self.title_i18n, "title_i18n")
        if self.description_i18n:
            ensure_locales(self.description_i18n, "description_i18n")

        orders = [q.order for q in self.questions]
        if len(orders) != len(set(orders)):
            raise ValueError("question order values must be unique")

        question_ids = [q.question_id for q in self.questions]
        if len(question_ids) != len(set(question_ids)):
            raise ValueError("question_id values must be unique")

        for question in self.questions:
            ensure_locales(question.label_i18n, f"question[{question.question_id}].label_i18n")
            if question.help_text_i18n:
                ensure_locales(
                    question.help_text_i18n,
                    f"question[{question.question_id}].help_text_i18n",
                )
            if question.options:
                for option in question.options:
                    ensure_locales(
                        option.label_i18n,
                        f"question[{question.question_id}].options[{option.option_id}].label_i18n",
                    )
        return self


class ActorContext(BaseModel):
    user_id: str | None = None
    actor_id: str | None = None
    agent: AgentType = AgentType.APP


class BaseQuestionResponse(BaseModel):
    question_id: str = Field(min_length=1)


class TextResponse(BaseQuestionResponse):
    type: Literal[QuestionType.TEXT] = QuestionType.TEXT
    value: str


class RatingResponse(BaseQuestionResponse):
    type: Literal[QuestionType.RATING] = QuestionType.RATING
    value: int


class SingleChoiceResponse(BaseQuestionResponse):
    type: Literal[QuestionType.SINGLE_CHOICE] = QuestionType.SINGLE_CHOICE
    value: str


class MultiChoiceResponse(BaseQuestionResponse):
    type: Literal[QuestionType.MULTI_CHOICE] = QuestionType.MULTI_CHOICE
    value: list[str] = Field(min_length=1)


QuestionResponse = Annotated[
    TextResponse | RatingResponse | SingleChoiceResponse | MultiChoiceResponse,
    Field(discriminator="type"),
]


class FormSubmission(BaseModel):
    submission_id: str = Field(min_length=1)
    form_id: str = Field(min_length=1)
    form_version: int = Field(ge=1)
    locale: str = Field(min_length=2)
    channel: ClientChannel
    product_context: str | None = None
    country: str | None = None
    responded_at: datetime = Field(default_factory=utc_now)
    responses: list[QuestionResponse] = Field(min_length=1)
    actor: ActorContext | None = None
