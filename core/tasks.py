from celery import shared_task
from django.core.cache import cache

from .sidebar import BEST_MEMBERS, POPULAR_TAGS, best_members, popular_tags


@shared_task(ignore_result=True)
def refresh_popular_tags():
    cache.set(POPULAR_TAGS, popular_tags())


@shared_task(ignore_result=True)
def refresh_best_members():
    cache.set(BEST_MEMBERS, best_members())
