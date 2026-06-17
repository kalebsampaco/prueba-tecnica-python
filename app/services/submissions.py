from __future__ import annotations

from uuid import uuid4

from app.core.errors import NotFoundError, ValidationError
from app.domain.enums import QuestionType
from app.domain.models import FormSubmission
from app.domain.schemas import (SubmissionCreateRequest,
                                SubmissionCreateResponse, SubmissionDetail,
                                SubmissionListResponse)
from app.repositories.interfaces import FormRepository, SubmissionRepository
from app.services.forms import get_question_map


class SubmissionService:
    def __init__(self, form_repository: FormRepository, submission_repository: SubmissionRepository) -> None:
        self.form_repository = form_repository
        self.submission_repository = submission_repository

    def create_submission(self, form_id: str, payload: SubmissionCreateRequest) -> SubmissionCreateResponse:
        form = self.form_repository.get(form_id, payload.form_version)
        if form is None:
            raise NotFoundError("form version not found")

        question_map = get_question_map(form)
        errors: list[dict] = []

        response_by_id = {response.question_id: response for response in payload.responses}

        for question in form.questions:
            response = response_by_id.get(question.question_id)
            if question.required and response is None:
                errors.append({"question_id": question.question_id, "reason": "required"})
                continue
            if response is None:
                continue

            if response.type != question.type:
                errors.append(
                    {
                        "question_id": question.question_id,
                        "reason": "type_mismatch",
                        "expected": question.type,
                        "received": response.type,
                    }
                )
                continue

            errors.extend(_validate_response_value(question.type, response.value, question.options, question.validation, question.question_id))

        # Any response to unknown question is rejected.
        unknown = set(response_by_id.keys()) - set(question_map.keys())
        for question_id in sorted(unknown):
            errors.append({"question_id": question_id, "reason": "unknown_question"})

        if errors:
            raise ValidationError("submission validation failed", details=errors)

        submission = FormSubmission(
            submission_id=f"sub_{uuid4().hex[:12]}",
            form_id=form_id,
            form_version=payload.form_version,
            locale=payload.locale,
            channel=payload.channel,
            country=payload.country,
            product_context=payload.product_context,
            responses=payload.responses,
            actor=payload.actor,
        )
        saved = self.submission_repository.create(submission)
        return SubmissionCreateResponse(
            submission_id=saved.submission_id,
            form_id=saved.form_id,
            form_version=saved.form_version,
            received_at=saved.responded_at,
        )

    def list_submissions(self, form_id: str, version: int | None = None) -> SubmissionListResponse:
        items = self.submission_repository.list_by_form(form_id=form_id, version=version)
        detail = [
            SubmissionDetail(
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
            for submission in items
        ]
        return SubmissionListResponse(items=detail, total=len(detail))


def _validate_response_value(question_type, value, options, validation, question_id: str) -> list[dict]:
    errors: list[dict] = []

    if question_type == QuestionType.TEXT:
        if not isinstance(value, str):
            errors.append({"question_id": question_id, "reason": "invalid_text_type"})
            return errors
        if validation and validation.max_length is not None and len(value) > validation.max_length:
            errors.append({"question_id": question_id, "reason": "max_length_exceeded"})
        if validation and validation.min_length is not None and len(value) < validation.min_length:
            errors.append({"question_id": question_id, "reason": "min_length_not_met"})

    elif question_type == QuestionType.RATING:
        if not isinstance(value, int):
            errors.append({"question_id": question_id, "reason": "invalid_rating_type"})
            return errors
        if validation and validation.min_value is not None and value < validation.min_value:
            errors.append({"question_id": question_id, "reason": "below_min_value"})
        if validation and validation.max_value is not None and value > validation.max_value:
            errors.append({"question_id": question_id, "reason": "above_max_value"})

    elif question_type == QuestionType.SINGLE_CHOICE:
        if not isinstance(value, str):
            errors.append({"question_id": question_id, "reason": "invalid_choice_type"})
            return errors
        allowed = {option.value for option in options or []}
        if value not in allowed:
            errors.append({"question_id": question_id, "reason": "invalid_choice_value"})

    elif question_type == QuestionType.MULTI_CHOICE:
        if not isinstance(value, list) or not value:
            errors.append({"question_id": question_id, "reason": "invalid_multi_choice_type"})
            return errors
        allowed = {option.value for option in options or []}
        invalid_values = [item for item in value if item not in allowed]
        if invalid_values:
            errors.append(
                {
                    "question_id": question_id,
                    "reason": "invalid_multi_choice_values",
                    "invalid_values": invalid_values,
                }
            )

    return errors
