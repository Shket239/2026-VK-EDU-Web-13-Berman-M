from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import Count, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.urls import reverse


class TagManager(models.Manager):
    def popular(self):
        return self.annotate(usage=Count("questions")).filter(usage__gt=0).order_by("-usage", "name")[:10]


class Tag(models.Model):
    name = models.CharField("название", max_length=40, unique=True)
    objects = TagManager()

    class Meta:
        verbose_name = "тег"
        verbose_name_plural = "теги"

    def __str__(self):
        return self.name


class RatedQuerySet(models.QuerySet):
    def with_rating(self):
        target = self.model._meta.model_name
        votes = self.model.likes.rel.related_model.objects.filter(**{target: OuterRef("pk")})
        totals = votes.order_by().values(target).annotate(total=Sum("value")).values("total")
        return self.annotate(rating=Coalesce(Subquery(totals), Value(0)))

    def with_author(self):
        return self.with_rating().select_related("author__profile")


class QuestionQuerySet(RatedQuerySet):
    def cards(self):
        answers = Answer.objects.filter(question=OuterRef("pk")).order_by()
        counts = answers.values("question").annotate(total=Count("pk")).values("total")
        return self.with_author().prefetch_related("tags").annotate(
            answer_count=Coalesce(Subquery(counts), Value(0)),
        )

    def newest(self):
        return self.order_by("-created_at", "-pk")

    def best(self):
        return self.with_rating().order_by("-rating", "-pk")

    def tagged(self, tag):
        return self.filter(tags=tag).best()


class Question(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                               verbose_name="автор", related_name="questions")
    title = models.CharField("заголовок", max_length=150)
    text = models.TextField("текст", validators=[MaxLengthValidator(5000)])
    tags = models.ManyToManyField(Tag, related_name="questions", verbose_name="теги", blank=True)
    created_at = models.DateTimeField("дата создания", auto_now_add=True)
    objects = QuestionQuerySet.as_manager()

    class Meta:
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"
        indexes = [models.Index(fields=["-created_at", "-id"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("questions:question", args=[self.pk])


class AnswerQuerySet(RatedQuerySet):
    def for_question(self, question):
        return self.with_author().filter(question=question).order_by("pk")


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers",
                                 verbose_name="вопрос")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                               verbose_name="автор", related_name="answers")
    text = models.TextField("текст", validators=[MaxLengthValidator(5000)])
    created_at = models.DateTimeField("дата создания", auto_now_add=True)
    correct = models.BooleanField("верный ответ", default=False)
    objects = AnswerQuerySet.as_manager()

    class Meta:
        verbose_name = "ответ"
        verbose_name_plural = "ответы"
        indexes = [models.Index(fields=["question", "id"])]
        constraints = [models.UniqueConstraint(fields=["question"], condition=models.Q(correct=True),
                                               name="one_correct_answer")]

    def __str__(self):
        return self.text[:80]


class Vote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             verbose_name="пользователь")
    value = models.SmallIntegerField("оценка", choices=[(1, "Лайк"), (-1, "Дизлайк")])

    class Meta:
        abstract = True

    def __str__(self):
        return str(self.get_value_display())


class QuestionLike(Vote):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="likes",
                                 verbose_name="вопрос")

    class Meta:
        verbose_name = "оценка вопроса"
        verbose_name_plural = "оценки вопросов"
        unique_together = [("question", "user")]
        constraints = [models.CheckConstraint(condition=models.Q(value__in=[-1, 1]), name="question_vote_value")]


class AnswerLike(Vote):
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name="likes",
                               verbose_name="ответ")

    class Meta:
        verbose_name = "оценка ответа"
        verbose_name_plural = "оценки ответов"
        unique_together = [("answer", "user")]
        constraints = [models.CheckConstraint(condition=models.Q(value__in=[-1, 1]), name="answer_vote_value")]
