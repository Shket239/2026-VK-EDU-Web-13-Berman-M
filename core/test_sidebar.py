from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from questions.models import Answer, AnswerLike, Question, Tag

from .sidebar import BEST_MEMBERS, POPULAR_TAGS, sidebar
from .tasks import refresh_best_members, refresh_popular_tags


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class SidebarTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_periods_ranking_and_cache_fallback(self):
        author = User.objects.create_user(username="author")
        reader = User.objects.create_user(username="reader")
        current = Question.objects.create(author=author, title="Свежий вопрос", text="Текст")
        older = Question.objects.create(author=author, title="Старый вопрос", text="Текст")
        Question.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(days=120))
        current.tags.add(Tag.objects.create(name="django"))
        older.tags.add(Tag.objects.create(name="old"))
        answer = Answer.objects.create(question=current, author=reader, text="Ответ")
        AnswerLike.objects.create(answer=answer, user=author, value=1)

        request = RequestFactory().get("/")
        self.assertEqual(sidebar(request), {"popular_tags": ["django"], "best_members": ["reader", "author"]})
        with self.assertNumQueries(0):
            self.assertEqual(sidebar(request)["popular_tags"], ["django"])
        cache.clear()
        refresh_popular_tags()
        refresh_best_members()
        self.assertEqual(cache.get(POPULAR_TAGS), ["django"])
        self.assertEqual(cache.get(BEST_MEMBERS), ["reader", "author"])
