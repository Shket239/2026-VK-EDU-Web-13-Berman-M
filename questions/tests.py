from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class QuestionPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="author")
        cls.tag = Tag.objects.create(name="css")
        cls.question = Question.objects.create(author=cls.author, title="CSS", text="Как работает Grid?")
        cls.question.tags.add(cls.tag)
        Question.objects.bulk_create(
            Question(author=cls.author, title=f"Вопрос {i}", text="Текст") for i in range(22)
        )
        Answer.objects.bulk_create(
            Answer(question=cls.question, author=cls.author, text=f"Ответ {i}") for i in range(30)
        )
        QuestionLike.objects.create(question=cls.question, user=cls.author, value=1)

    def test_lists_and_pagination(self):
        newest = self.client.get("/").context["page_obj"]
        hot = self.client.get("/hot/").context["page_obj"]
        tagged = self.client.get("/tag/css/").context["page_obj"]
        self.assertEqual(len(newest), 20)
        self.assertEqual(hot[0], self.question)
        self.assertEqual(list(tagged), [self.question])
        second = self.client.get("/?page=2").context["page_obj"]
        self.assertEqual(len(second), 3)
        self.assertTrue(set(newest).isdisjoint(second))
        self.assertContains(self.client.get("/?filter=css"), "?filter=css&amp;page=2")

    def test_missing_and_empty(self):
        Tag.objects.create(name="empty")
        self.assertContains(self.client.get("/tag/empty/"), "Пока нет ни одного вопроса")
        self.assertEqual(self.client.get("/tag/missing/").status_code, 404)
        self.assertEqual(self.client.get("/question/999999/").status_code, 404)

    def test_list_queries_do_not_grow_per_question(self):
        cache.clear()
        with self.assertNumQueries(7):
            self.assertEqual(self.client.get("/").status_code, 200)

    def test_guest_requires_login_and_new_answer_links_to_first_page(self):
        url = self.question.get_absolute_url()
        self.assertRedirects(self.client.get("/ask/"), "/login/?next=/ask/")
        self.assertEqual(self.client.post(url, {"text": "Ответ"}).status_code, 302)
        self.client.force_login(self.author)
        response = self.client.post(url, {"text": "Новый ответ"})
        answer = self.question.answers.latest("pk")
        self.assertEqual(response.url, f"{url}?page=1#answer-{answer.pk}")
        self.assertContains(self.client.get(response.url), f'id="answer-{answer.pk}"')

    def test_ask_validates_and_saves_tags(self):
        self.client.force_login(self.author)
        response = self.client.post("/ask/", {"title": "Пагинация", "text": "Как разбить на страницы?",
                                             "tags": "Django, django, python"})
        question = Question.objects.latest("pk")
        self.assertRedirects(response, question.get_absolute_url())
        self.assertCountEqual(question.tags.values_list("name", flat=True), ["django", "python"])

    def test_votes_and_correct_answer_permissions(self):
        author = self.author
        reader = User.objects.create_user(username="reader")
        vote = reverse("questions:rate_question")
        self.assertEqual(self.client.post(vote).status_code, 401)
        self.client.force_login(reader)
        self.assertEqual(self.client.get(vote).status_code, 405)
        data = {"id": self.question.pk, "value": 1}
        self.assertEqual(self.client.post(vote, data).json(), {"rating": 2, "vote": 1})
        self.assertEqual(self.client.post(vote, data).status_code, 409)
        self.assertEqual(self.client.post(vote, {**data, "value": -1}).json()["rating"], 0)
        first, second = list(self.question.answers.order_by("pk")[:2])
        result = self.client.post(reverse("questions:rate_answer"), {"id": first.pk, "value": -1})
        self.assertEqual(result.json()["rating"], -1)
        mark = reverse("questions:mark_correct")
        payload = {"question_id": self.question.pk, "answer_id": first.pk, "correct": "true"}
        self.assertEqual(self.client.post(mark, payload).status_code, 403)
        self.client.force_login(author)
        self.assertEqual(self.client.post(mark, payload).status_code, 200)
        self.assertEqual(self.client.post(mark, {**payload, "answer_id": second.pk}).status_code, 200)
        self.assertEqual(self.question.answers.get(correct=True), second)

    def test_ajax_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.author)
        response = client.post(reverse("questions:rate_question"), {"id": self.question.pk, "value": 1})
        self.assertEqual(response.status_code, 403)
        self.assertIn("error", response.json())


class FillDbTests(TestCase):
    def test_exact_counts(self):
        call_command("fill_db", 2, verbosity=0)
        self.assertEqual(User.objects.count(), 2)
        self.assertEqual(Question.objects.count(), 20)
        self.assertEqual(Answer.objects.count(), 200)
        self.assertEqual(Tag.objects.count(), 2)
        self.assertEqual(QuestionLike.objects.count() + AnswerLike.objects.count(), 400)
