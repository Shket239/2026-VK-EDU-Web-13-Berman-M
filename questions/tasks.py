from smtplib import SMTPException
from urllib.parse import urljoin

import requests
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Answer, Question


@shared_task(ignore_result=True, autoretry_for=(requests.RequestException,), retry_backoff=True)
def publish_answer(question_id, answer_id):
    response = requests.post(
        f"{settings.CENTRIFUGO_API_URL.rstrip('/')}/publish",
        headers={"X-API-Key": settings.CENTRIFUGO_HTTP_API_KEY},
        json={"channel": Question.answer_channel(question_id), "data": {"answer_id": str(answer_id)}},
        timeout=5,
    )
    response.raise_for_status()
    error = response.json().get("error")
    if error:
        raise ValueError(f"Centrifugo: {error}")


@shared_task(ignore_result=True, autoretry_for=(SMTPException, OSError), retry_backoff=True)
def notify_question_author(answer_id):
    answer = Answer.objects.select_related("question__author").filter(pk=answer_id).first()
    if answer is None:
        return
    question = answer.question
    if not question.author.email:
        return
    link = urljoin(settings.SITE_URL, answer.page_url(settings.ANSWERS_PER_PAGE))
    send_mail(
        "Новый ответ на ваш вопрос",
        f"На вопрос «{question.title}» появился новый ответ.\n\n{link}",
        settings.DEFAULT_FROM_EMAIL,
        [question.author.email],
    )
