from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_form_service, get_submission_service
from app.domain.enums import FormType
from app.domain.schemas import (ActiveFormResponse, SubmissionCreateRequest,
                                SubmissionCreateResponse)
from app.services.forms import FormService
from app.services.submissions import SubmissionService

router = APIRouter(prefix="/v1/public", tags=["public"])


@router.get("/forms/active", response_model=ActiveFormResponse)
def get_active_form(
    form_type: FormType,
    locale: str,
    product: str | None = Query(default=None),
    country: str | None = Query(default=None),
    channel: str | None = Query(default=None),
    service: FormService = Depends(get_form_service),
) -> ActiveFormResponse:
    return service.get_active_form(
        form_type=form_type,
        locale=locale,
        product=product,
        country=country,
        channel=channel,
    )


@router.post(
    "/forms/{form_id}/submissions",
    response_model=SubmissionCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_submission(
    form_id: str,
    payload: SubmissionCreateRequest,
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionCreateResponse:
    return service.create_submission(form_id=form_id, payload=payload)
