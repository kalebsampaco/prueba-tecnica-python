from app.domain.enums import FormType, QuestionType
from app.domain.models import (FormDefinition, QuestionDefinition,
                               QuestionOption, QuestionValidation)


def build_seed_form() -> FormDefinition:
    return FormDefinition(
        form_id="form_post_match_es",
        version=1,
        form_type=FormType.POST_MATCH,
        supported_locales=["es", "en"],
        title_i18n={
            "es": "Gracias por tu valoracion",
            "en": "Thanks for your feedback",
        },
        description_i18n={
            "es": "Tu opinion nos ayuda a mejorar el feedback que damos tras los partidos.",
            "en": "Your opinion helps us improve the feedback we provide after matches.",
        },
        questions=[
            QuestionDefinition(
                question_id="q_reason",
                type=QuestionType.SINGLE_CHOICE,
                required=False,
                order=1,
                label_i18n={
                    "es": "Por que has elegido esta valoracion?",
                    "en": "Why did you choose this rating?",
                },
                help_text_i18n={"es": "Opcional", "en": "Optional"},
                options=[
                    QuestionOption(
                        option_id="tone",
                        value="tone",
                        label_i18n={
                            "es": "El tono no me ha gustado",
                            "en": "I did not like the tone",
                        },
                    ),
                    QuestionOption(
                        option_id="fit",
                        value="fit",
                        label_i18n={
                            "es": "El mensaje no se ajusta a mi partido",
                            "en": "The message does not fit my match",
                        },
                    ),
                    QuestionOption(
                        option_id="generic",
                        value="generic",
                        label_i18n={
                            "es": "Es demasiado generico",
                            "en": "It is too generic",
                        },
                    ),
                ],
            ),
            QuestionDefinition(
                question_id="q_score",
                type=QuestionType.RATING,
                required=True,
                order=2,
                label_i18n={"es": "Califica la utilidad del feedback", "en": "Rate feedback usefulness"},
                validation=QuestionValidation(min_value=1, max_value=5),
            ),
            QuestionDefinition(
                question_id="q_extra",
                type=QuestionType.TEXT,
                required=False,
                order=3,
                label_i18n={"es": "Quieres contarnos algo mas?", "en": "Do you want to tell us more?"},
                validation=QuestionValidation(max_length=500),
            ),
        ],
    )
