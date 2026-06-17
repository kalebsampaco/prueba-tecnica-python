from fastapi import Request

from app.services.forms import FormService
from app.services.submissions import SubmissionService


def get_form_service(request: Request) -> FormService:
    return request.app.state.form_service


def get_submission_service(request: Request) -> SubmissionService:
    return request.app.state.submission_service
