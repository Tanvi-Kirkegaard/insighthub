from django import forms

from surveys.models import Question


class SurveyResponseForm(forms.Form):
    """
    Generate response fields dynamically from a Survey's questions.
    """

    def __init__(self, *args, survey, **kwargs):
        super().__init__(*args, **kwargs)

        self.survey = survey
        self.questions = list(
            survey.questions.prefetch_related("choices").all()
        )

        for question in self.questions:
            field_name = f"question_{question.pk}"

            if question.question_type == Question.TEXT:
                self.fields[field_name] = forms.CharField(
                    label=question.text,
                    required=question.is_required,
                    widget=forms.Textarea(
                        attrs={
                            "rows": 3,
                            "placeholder": "Enter your answer...",
                        }
                    ),
                    error_messages={
                        "required": "This question requires an answer.",
                    },
                )

            elif question.question_type == Question.SINGLE_CHOICE:
                self.fields[field_name] = forms.ModelChoiceField(
                    queryset=question.choices.all(),
                    label=question.text,
                    required=question.is_required,
                    widget=forms.RadioSelect(),
                    empty_label=None,
                    error_messages={
                        "required": "Please select an answer.",
                        "invalid_choice": "Select a valid answer option.",
                    },
                )

            elif question.question_type == Question.MULTIPLE_CHOICE:
                self.fields[field_name] = forms.ModelMultipleChoiceField(
                    queryset=question.choices.all(),
                    label=question.text,
                    required=question.is_required,
                    widget=forms.CheckboxSelectMultiple(),
                    error_messages={
                        "required": "Please select at least one answer.",
                        "invalid_choice": "Select valid answer options.",
                        "invalid_list": "Select valid answer options.",
                    },
                )


