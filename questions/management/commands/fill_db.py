from itertools import islice
from random import Random
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from faker import Faker

from core.models import Profile
from questions.models import Answer, AnswerLike, Question, QuestionLike, Tag

BATCH_SIZE = 2000


def bulk_rows(model, rows):
    iterator = iter(rows)
    while batch := list(islice(iterator, BATCH_SIZE)):
        yield from model.objects.bulk_create(batch, batch_size=BATCH_SIZE)


class Command(BaseCommand):
    help = "Добавить ratio пользователей, 10× вопросов, 100× ответов, ratio тегов и 200× оценок."

    def add_arguments(self, parser):
        parser.add_argument("ratio", type=int)

    @transaction.atomic
    def handle(self, *args, ratio, **options):
        if ratio < 2:
            raise CommandError("ratio должен быть не меньше 2: у каждого ответа нужны два разных голоса.")

        fake = Faker("ru_RU")
        random = Random()
        prefix = uuid4().hex[:12]
        names = [fake.name() for _ in range(ratio)]
        titles = [fake.sentence(nb_words=8) for _ in range(1000)]
        texts = [fake.paragraph(nb_sentences=4) for _ in range(2000)]

        users = list(bulk_rows(User, (
            User(username=f"demo_{prefix}_{i}", email=f"demo_{prefix}_{i}@example.test", password="!")
            for i in range(ratio)
        )))
        for _ in bulk_rows(Profile, (Profile(user=user, nick=name[:40]) for user, name in zip(users, names))):
            pass
        tag_ids = [tag.pk for tag in bulk_rows(Tag, (
            Tag(name=f"{fake.word()[:17]}-{prefix}-{i}") for i in range(ratio)
        ))]
        user_ids = [user.pk for user in users]
        question_ids = [question.pk for question in bulk_rows(Question, (
            Question(author_id=random.choice(user_ids), title=random.choice(titles)[:150],
                     text=random.choice(texts))
            for _ in range(ratio * 10)
        ))]
        through = Question.tags.through
        for _ in bulk_rows(through, (
            through(question_id=question, tag_id=tag)
            for question in question_ids
            for tag in random.sample(tag_ids, min(3, ratio))
        )):
            pass
        # Один голос на каждый вопрос, остальные распределяем между ответами.
        for _ in bulk_rows(QuestionLike, (
            QuestionLike(question_id=question, user_id=random.choice(user_ids), value=random.choice([-1, 1]))
            for question in question_ids
        )):
            pass
        for index, batch in enumerate(self.answers_in_batches(question_ids, user_ids, texts, random)):
            for _ in bulk_rows(AnswerLike, (
                AnswerLike(answer_id=answer.pk, user_id=user, value=random.choice([-1, 1]))
                for offset, answer in enumerate(batch)
                for user in random.sample(user_ids, 1 if (index * BATCH_SIZE + offset) % 10 == 0 else 2)
            )):
                pass
        self.stdout.write(self.style.SUCCESS(f"Добавлено {ratio} пользователей и {ratio * 200} оценок."))

    def answers_in_batches(self, question_ids, user_ids, texts, random):
        rows = (
            Answer(question_id=question, author_id=random.choice(user_ids), text=random.choice(texts))
            for question in question_ids
            for _ in range(10)
        )
        while batch := list(islice(rows, BATCH_SIZE)):
            yield Answer.objects.bulk_create(batch, batch_size=BATCH_SIZE)
