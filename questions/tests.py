from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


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
        with self.assertNumQueries(5):
            self.assertEqual(self.client.get("/").status_code, 200)



class FillDbTests(TestCase):
    def test_exact_counts(self):
        call_command("fill_db", 2, verbosity=0)
        self.assertEqual(User.objects.count(), 2)
        self.assertEqual(Question.objects.count(), 20)
        self.assertEqual(Answer.objects.count(), 200)
        self.assertEqual(Tag.objects.count(), 2)
        self.assertEqual(QuestionLike.objects.count() + AnswerLike.objects.count(), 400)
