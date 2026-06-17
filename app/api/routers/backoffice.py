from fastapi import APIRouter, Body, Depends, Path, Query, Response, status

from app.api.deps import get_form_service, get_submission_service
from app.domain.enums import FormStatus, FormType
from app.domain.models import FormDefinition
from app.domain.schemas import (FormCreateRequest, FormListResponse,
                                FormUpdateRequest, NewVersionRequest,
                                PublishResponse, SubmissionListResponse)
from app.services.forms import FormService
from app.services.submissions import SubmissionService

router = APIRouter(prefix="/v1/backoffice", tags=["backoffice"])


@router.post("/forms", response_model=FormDefinition, status_code=status.HTTP_201_CREATED)
def create_form(
    payload: FormCreateRequest = Body(
        ...,
        openapi_examples={
            "post_match_es_en": {
                "summary": "Crear formulario post_match (es/en)",
                "value": {
                    "form_type": "post_match",
                    "supported_locales": ["es", "en"],
                    "title_i18n": {
                        "es": "Gracias por tu valoracion",
                        "en": "Thanks for your feedback",
                    },
                    "description_i18n": {
                        "es": "Tu opinion nos ayuda a mejorar el feedback.",
                        "en": "Your opinion helps us improve feedback quality.",
                    },
                    "questions": [
                        {
                            "question_id": "q_reason",
                            "type": "single_choice",
                            "required": False,
                            "order": 1,
                            "label_i18n": {
                                "es": "Por que has elegido esta valoracion?",
                                "en": "Why did you choose this rating?",
                            },
                            "options": [
                                {
                                    "option_id": "generic",
                                    "value": "generic",
                                    "label_i18n": {
                                        "es": "Es demasiado generico",
                                        "en": "It is too generic",
                                    },
                                },
                                {
                                    "option_id": "tone",
                                    "value": "tone",
                                    "label_i18n": {
                                        "es": "El tono no me ha gustado",
                                        "en": "I did not like the tone",
                                    },
                                },
                            ],
                        },
                        {
                            "question_id": "q_score",
                            "type": "rating",
                            "required": True,
                            "order": 2,
                            "label_i18n": {
                                "es": "Califica la utilidad del feedback",
                                "en": "Rate feedback usefulness",
                            },
                            "validation": {"min_value": 1, "max_value": 5},
                        },
                    ],
                    "targeting": {"product": "padmi", "country": "MX", "channel": "mobile"},
                },
            }
        },
    ),
    service: FormService = Depends(get_form_service),
) -> FormDefinition:
    return service.create_form(payload)


@router.get("/forms", response_model=FormListResponse)
def list_forms(
    form_type: FormType | None = Query(default=None),
    status_filter: FormStatus | None = Query(default=None, alias="status"),
    service: FormService = Depends(get_form_service),
) -> FormListResponse:
    return service.list_forms(form_type=form_type, status=status_filter)


@router.get("/forms/{form_id}/versions/{version}", response_model=FormDefinition)
def get_form(form_id: str, version: int, service: FormService = Depends(get_form_service)) -> FormDefinition:
    return service.get_form(form_id, version)


@router.put("/forms/{form_id}/versions/{version}", response_model=FormDefinition)
def update_form(
    form_id: str,
    version: int,
    payload: FormUpdateRequest = Body(
        ...,
        openapi_examples={
            "update_draft_form": {
                "summary": "Actualizar formulario draft",
                "value": {
                    "supported_locales": ["es", "en"],
                    "title_i18n": {
                        "es": "Gracias por compartir tu valoracion",
                        "en": "Thanks for sharing your rating",
                    },
                    "description_i18n": {
                        "es": "Tu feedback nos ayuda a mejorar tras cada partido.",
                        "en": "Your feedback helps us improve after every match.",
                    },
                    "questions": [
                        {
                            "question_id": "q_reason",
                            "type": "single_choice",
                            "required": False,
                            "order": 1,
                            "label_i18n": {
                                "es": "Cual es el principal motivo de tu valoracion?",
                                "en": "What is the main reason for your rating?",
                            },
                            "options": [
                                {
                                    "option_id": "fit",
                                    "value": "fit",
                                    "label_i18n": {
                                        "es": "No se ajusta a mi partido",
                                        "en": "It does not fit my match",
                                    },
                                },
                                {
                                    "option_id": "repetitive",
                                    "value": "repetitive",
                                    "label_i18n": {
                                        "es": "Es repetitivo",
                                        "en": "It is repetitive",
                                    },
                                },
                            ],
                        },
                        {
                            "question_id": "q_extra",
                            "type": "text",
                            "required": False,
                            "order": 2,
                            "label_i18n": {
                                "es": "Quieres contarnos algo mas?",
                                "en": "Do you want to tell us more?",
                            },
                            "validation": {"max_length": 500},
                        },
                    ],
                    "targeting": {"product": "padmi", "country": "MX", "channel": "mobile"},
                },
            }
        },
    ),
    service: FormService = Depends(get_form_service),
) -> FormDefinition:
    return service.update_form(form_id, version, payload)


@router.post("/forms/{form_id}/versions", response_model=FormDefinition, status_code=status.HTTP_201_CREATED)
def create_form_version(
    form_id: str,
    payload: NewVersionRequest,
    service: FormService = Depends(get_form_service),
) -> FormDefinition:
    return service.create_version(form_id=form_id, payload=payload)


@router.post("/forms/{form_id}/versions/{version}/publish", response_model=PublishResponse)
def publish_form(form_id: str, version: int, service: FormService = Depends(get_form_service)) -> PublishResponse:
    return service.publish_form(form_id, version)


@router.delete(
    "/forms/{form_id}/versions/{version}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar (soft delete) una version",
    description="Operacion de borrado logico. Este endpoint DELETE no requiere body; usa solo form_id y version.",
)
def delete_form(
    form_id: str = Path(..., examples=["form_post_match_es"]),
    version: int = Path(..., examples=[1]),
    service: FormService = Depends(get_form_service),
) -> Response:
    service.soft_delete(form_id, version)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/forms/{form_id}/submissions", response_model=SubmissionListResponse)
def list_form_submissions(
    form_id: str,
    version: int | None = Query(default=None),
    service: SubmissionService = Depends(get_submission_service),
) -> SubmissionListResponse:
    return service.list_submissions(form_id=form_id, version=version)
