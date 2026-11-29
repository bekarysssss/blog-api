from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from django.core.cache import cache
from apps.auths.mixins import ValidateSerializerMixin
from apps.blog.mixins import PUBLISHED_STATUS, PostLookupMixin
from apps.blog.models import Category, Comment, Tag
from apps.blog.tasks import send_new_comment_notification
from apps.blog.permissions import IsAuthorOrStaffForDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    CommentWriteSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)

POSTS_PAGE_SIZE = 10


class PostPagination(PageNumberPagination):
    page_size = POSTS_PAGE_SIZE


CACHE_TTL = 60 * 15
CATEGORIES_CACHE_KEY = 'categories_list'
TAGS_CACHE_KEY = 'tags_list'


class CategoryViewSet(viewsets.ViewSet):
    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        data = cache.get(CATEGORIES_CACHE_KEY)
        if data is None:
            categories = Category.objects.all().order_by('name')
            data = CategorySerializer(categories, many=True).data
            cache.set(CATEGORIES_CACHE_KEY, data, timeout=CACHE_TTL)
        return Response(data, status=status.HTTP_200_OK)


class TagViewSet(viewsets.ViewSet):
    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        data = cache.get(TAGS_CACHE_KEY)
        if data is None:
            tags = Tag.objects.all().order_by('name')
            data = TagSerializer(tags, many=True).data
            cache.set(TAGS_CACHE_KEY, data, timeout=CACHE_TTL)
        return Response(data, status=status.HTTP_200_OK)


class PostViewSet(ValidateSerializerMixin, PostLookupMixin, viewsets.ViewSet):
    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        if self.action == 'comments':
            if self.request.method == 'GET':
                return [AllowAny()]
            return [IsAuthenticated()]
        if self.action in ('partial_update', 'destroy'):
            return [IsAuthenticated(), IsAuthorOrStaffForDelete()]
        return [IsAuthenticated()]

    def list(self, request: Request) -> Response:
        queryset = (
            self.get_posts_queryset()
            .filter(status=PUBLISHED_STATUS)
            .order_by('-created_at', '-id')
        )

        category_slug = request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        paginator = PostPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post_or_404(request, pk or '')
        serializer = PostDetailSerializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def create(self, request: Request) -> Response:
        serializer = self.validate_data(PostWriteSerializer, request.data)
        post = serializer.save(author=request.user)
        post = self.get_posts_queryset().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post_or_404(request, pk or '')
        self.check_object_permissions(request, post)
        serializer = self.validate_data(
            PostWriteSerializer,
            request.data,
            instance=post,
            partial=True,
        )
        serializer.save()
        post = self.get_posts_queryset().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_200_OK)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post_or_404(request, pk or '')
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get', 'post'], url_path='comments')
    def comments(self, request: Request, pk: str | None = None) -> Response:
        post = self.get_post_or_404(request, pk or '', published_only=True)

        if request.method == 'GET':
            queryset = (
                Comment.objects.filter(post=post)
                .select_related('author')
                .order_by('created_at', 'id')
            )
            serializer = CommentSerializer(queryset, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer = self.validate_data(CommentWriteSerializer, request.data)
        comment = serializer.save(author=request.user, post=post)
        send_new_comment_notification.delay(comment.id)
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)