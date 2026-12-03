import logging

from django import forms
from django.db import transaction
from kombu.exceptions import OperationalError

from .models import Answer, Question, Tag
from .tasks import notify_question_author, publish_answer

logger = logging.getLogger(__name__)


def queue_answer_notifications(question_id, answer_id):
    for task, args in (
        (publish_answer, (question_id, answer_id)),
        (notify_question_author, (answer_id,)),
    ):
        try:
            task.delay(*args)
        except OperationalError:
            logger.exception("Could not enqueue %s for answer %s", task.name, answer_id)


class QuestionForm(forms.ModelForm):
    tags = forms.CharField(label="Теги", required=False, max_length=300,
                           help_text="До трёх тегов через запятую, например python, django.")

    class Meta:
        model = Question
        fields = ("title", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 8, "maxlength": 5000})}

    def clean_tags(self):
        tags = list(dict.fromkeys(
            tag.strip().lower() for tag in self.cleaned_data["tags"].split(",") if tag.strip()
        ))
        if len(tags) > 3 or any(len(tag) > 40 or "/" in tag or "\\" in tag or tag in {".", ".."} for tag in tags):
            raise forms.ValidationError("Укажите до трёх тегов по 40 символов без косой черты.")
        return tags

    @transaction.atomic
    def save(self, commit=True):
        question = super().save(commit=False)
        if commit:
            question.save()
            question.tags.set(Tag.objects.get_or_create(name=tag)[0] for tag in self.cleaned_data["tags"])
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ("text",)
        labels = {"text": "Ваш ответ"}
        widgets = {"text": forms.Textarea(attrs={"rows": 5, "maxlength": 5000})}


    @transaction.atomic
    def save(self, commit=True):
        answer = super().save(commit=commit)
        if commit:
            transaction.on_commit(lambda: queue_answer_notifications(answer.question_id, answer.pk))
        return answer


class VoteForm(forms.Form):
    id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    value = forms.TypedChoiceField(choices=[(-1, "Дизлайк"), (1, "Лайк")], coerce=int)


class CorrectAnswerForm(forms.Form):
    question_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    answer_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    correct = forms.TypedChoiceField(choices=[("true", "Да"), ("false", "Нет")],
                                     coerce=lambda value: value == "true")
