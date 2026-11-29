from django.db.models import Count, QuerySet
from django.http import Http404
from rest_framework.request import Request

from apps.blog.models import Post

PUBLISHED_STATUS = 'published'

class PostLookupMixin:
    def get_posts_queryset(self) -> QuerySet[Post]:
        return (
            Post.objects.select_related('author', 'category')
            .prefetch_related('tags')
            .annotate(comments_count=Count('comments'))
        )

    def get_post_or_404(
            self,
            request: Request,
            pk: str,
            published_only: bool = False
    ) -> Post:
        if not str(pk).isdigit():
            raise Http404

        post = self.get_posts_queryset().filter(pk=int(pk)).first()
        if post is None:
            raise Http404

        if published_only and post.status != PUBLISHED_STATUS:
            raise Http404

        if post.status != PUBLISHED_STATUS:
            is_author = request.user.is_authenticated and post.author_id == request.user.id
            if not is_author:
                raise Http404

        return post