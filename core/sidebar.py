from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import F, Sum, Window
from django.db.models.functions import RowNumber
from django.utils import timezone

from questions.models import Answer, Question, Tag

POPULAR_TAGS = "sidebar:popular-tags"
BEST_MEMBERS = "sidebar:best-members"


def popular_tags():
    return list(Tag.objects.popular().values_list("name", flat=True))


def best_members():
    cutoff = timezone.now() - timedelta(days=7)
    scores = {}
    for model in (Question, Answer):
        ranked = model.objects.filter(created_at__gte=cutoff).values("pk", "author_id")
        ranked = ranked.annotate(score=Sum("likes__value", default=0)).annotate(
            rank=Window(
                expression=RowNumber(),
                partition_by=F("author_id"),
                order_by=[F("score").desc(), F("pk").asc()],
            ),
        ).filter(rank=1).order_by("-score", "author_id")[:10]
        for row in ranked:
            author_id, score = row["author_id"], row["score"]
            scores[author_id] = max(score, scores.get(author_id, score))

    ids = sorted(scores, key=lambda author_id: (-scores[author_id], author_id))[:10]
    users = User.objects.select_related("profile").in_bulk(ids)
    names = []
    for user in (users[pk] for pk in ids if pk in users):
        profile = getattr(user, "profile", None)
        names.append(profile.name if profile else user.username)
    return names


def sidebar(request):
    return {
        "popular_tags": cache.get_or_set(POPULAR_TAGS, popular_tags),
        "best_members": cache.get_or_set(BEST_MEMBERS, best_members),
    }
