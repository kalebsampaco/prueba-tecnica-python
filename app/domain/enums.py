from enum import Enum


class FormType(str, Enum):
    POST_MATCH = "post_match"
    NPS = "nps"
    INCIDENT = "incident"
    CUSTOM = "custom"


class FormStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class QuestionType(str, Enum):
    TEXT = "text"
    RATING = "rating"
    SINGLE_CHOICE = "single_choice"
    MULTI_CHOICE = "multi_choice"


class ClientChannel(str, Enum):
    MOBILE = "mobile"
    WEB = "web"
    KIOSK = "kiosk"
    BACKOFFICE = "backoffice"


class AgentType(str, Enum):
    APP = "app"
    BACKOFFICE = "backoffice"
    CV_VM = "cv_vm"
    SYSTEM = "system"
