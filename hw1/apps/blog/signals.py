from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.blog.models import Category, Tag
from apps.blog.views import CATEGORIES_CACHE_KEY, TAGS_CACHE_KEY

@receiver([post_save, post_delete], sender=Category)
def invalidate_categories_cache(sender, **kwargs) -> None:
    cache.delete(CATEGORIES_CACHE_KEY)

@receiver([post_save, post_delete], sender=Tag)
def invalidate_tags_cache(sender, **kwargs) -> None:
    cache.delete(TAGS_CACHE_KEY)

