from unittest.mock import patch

import jwt
from django.conf import settings
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Answer, Question
from .tasks import notify_question_author, publish_answer


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY="test-key-for-connection-tokens-123456",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class SearchAndAnswerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="author", email="author@example.test")
        cls.reader = User.objects.create_user(username="reader")
        cls.question = Question.objects.create(author=cls.author, title="Настройка сервера",
                                               text="Подключаем PostgreSQL.")

    def test_search_uses_title_and_text(self):
        for phrase in ("серверы", "PostgreSQL"):
            response = self.client.get(reverse("questions:suggestions"), {"q": phrase})
            self.assertEqual(response.json()["suggestions"], [
                {"title": self.question.title, "url": self.question.get_absolute_url()},
            ])
        self.assertEqual(self.client.get(reverse("questions:suggestions"), {"q": "x"}).json(),
                         {"suggestions": []})
        self.assertContains(self.client.get("/search/", {"q": "серверы"}), self.question.title)

    def test_answer_fragment_and_notification_queue(self):
        fragment = reverse("questions:answer_list", args=[self.question.pk])
        self.assertContains(self.client.get(fragment), "Ответов пока нет.")
        self.client.force_login(self.reader)
        with (
            patch("questions.forms.publish_answer.delay") as publish,
            patch("questions.forms.notify_question_author.delay") as email,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.client.post(self.question.get_absolute_url(), {"text": "Используйте миграции."})
        answer = self.question.answers.get()
        publish.assert_called_once_with(self.question.pk, answer.pk)
        email.assert_called_once_with(answer.pk)
        self.assertEqual(response.url, answer.page_url(settings.ANSWERS_PER_PAGE))
        self.assertContains(self.client.get(fragment), f'id="answer-{answer.pk}"')

    def test_guest_token_can_connect(self):
        response = self.client.get(reverse("questions:connection_token"))
        claims = jwt.decode(response.json()["token"], settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY,
                            algorithms=["HS256"])
        self.assertEqual(claims["sub"], "guest")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_worker_tasks_publish_and_send_mail(self):
        answer = Answer.objects.create(question=self.question, author=self.reader, text="Миграции")
        with patch("questions.tasks.requests.post") as post:
            post.return_value.json.return_value = {}
            publish_answer(self.question.pk, answer.pk)
            self.assertEqual(post.call_args.kwargs["json"], {
                "channel": f"answers:{self.question.pk}", "data": {"answer_id": str(answer.pk)},
            })
        notify_question_author(answer.pk)
        self.assertEqual(mail.outbox[0].to, [self.author.email])
        self.assertIn(f"#answer-{answer.pk}", mail.outbox[0].body)
