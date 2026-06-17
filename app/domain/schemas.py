from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, Field

from app.domain.enums import ClientChannel, FormStatus, FormType, QuestionType
from app.domain.models import (ActorContext, FormDefinition,
                               QuestionDefinition, QuestionResponse,
                               TargetingContext, utc_now)


class FormCreateRequest(BaseModel):
    form_type: FormType
    supported_locales: list[str] = Field(min_length=1)
    title_i18n: dict[str, str] = Field(min_length=1)
    description_i18n: dict[str, str] | None = None
    questions: list[QuestionDefinition] = Field(min_length=1)
    targeting: TargetingContext | None = None


class FormUpdateRequest(BaseModel):
    supported_locales: list[str] = Field(min_length=1)
    title_i18n: dict[str, str] = Field(min_length=1)
    description_i18n: dict[str, str] | None = None
    questions: list[QuestionDefinition] = Field(min_length=1)
    targeting: TargetingContext | None = None


class NewVersionRequest(BaseModel):
    source_version: int = Field(ge=1)


class FormListResponse(BaseModel):
    items: list[FormDefinition]
    total: int


class PublishResponse(BaseModel):
    form_id: str
    version: int
    status: FormStatus
    published_at: datetime


class LocalizedQuestionOption(BaseModel):
    option_id: str
    value: str
    label: str


class LocalizedQuestion(BaseModel):
    question_id: str
    type: QuestionType
    label: str
    help_text: str | None = None
    required: bool
    order: int
    options: list[LocalizedQuestionOption] | None = None
    validation: dict | None = None


class ActiveFormResponse(BaseModel):
    form_id: str
    version: int
    form_type: FormType
    locale: str
    title: str
    description: str | None = None
    questions: list[LocalizedQuestion]


class SubmissionCreateRequest(BaseModel):
    form_version: int = Field(ge=1)
    locale: str = Field(min_length=2)
    channel: ClientChannel
    country: str | None = None
    product_context: str | None = None
    responses: list[QuestionResponse] = Field(min_length=1)
    actor: ActorContext | None = None


class SubmissionCreateResponse(BaseModel):
    submission_id: str
    form_id: str
    form_version: int
    received_at: datetime


class SubmissionDetail(BaseModel):
    submission_id: str
    form_id: str
    form_version: int
    locale: str
    channel: ClientChannel
    country: str | None = None
    product_context: str | None = None
    responses: list[QuestionResponse]
    actor: ActorContext | None = None
    responded_at: datetime


class SubmissionListResponse(BaseModel):
    items: list[SubmissionDetail]
    total: int


class ErrorPayload(BaseModel):
    code: str
    message: str
    details: list[dict] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: ErrorPayload


def create_form_definition(payload: FormCreateRequest, form_id: str | None = None) -> FormDefinition:
    now = utc_now()
    return FormDefinition(
        form_id=form_id or f"form_{uuid4().hex[:10]}",
        version=1,
        form_type=payload.form_type,
        supported_locales=payload.supported_locales,
        title_i18n=payload.title_i18n,
        description_i18n=payload.description_i18n,
        questions=payload.questions,
        targeting=payload.targeting,
        created_at=now,
        updated_at=now,
    )


def update_form_definition(form: FormDefinition, payload: FormUpdateRequest) -> FormDefinition:
    return form.model_copy(
        update={
            "supported_locales": payload.supported_locales,
            "title_i18n": payload.title_i18n,
            "description_i18n": payload.description_i18n,
            "questions": payload.questions,
            "targeting": payload.targeting,
            "updated_at": utc_now(),
        }
    )


def to_submission_detail(submission) -> SubmissionDetail:
    return SubmissionDetail(
        submission_id=submission.submission_id,
        form_id=submission.form_id,
        form_version=submission.form_version,
        locale=submission.locale,
        channel=submission.channel,
        country=submission.country,
        product_context=submission.product_context,
        responses=submission.responses,
        actor=submission.actor,
        responded_at=submission.responded_at,
    )
