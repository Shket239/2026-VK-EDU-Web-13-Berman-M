from core.models import Profile
from django.db.models import Count

from questions.models import Tag


def sidebar(request):
    return {
        "popular_tags": Tag.objects.popular(),
        "best_members": Profile.objects.select_related("user").annotate(
            activity=Count("user__questions")
        ).filter(activity__gt=0).order_by("-activity", "pk")[:5],
    }
