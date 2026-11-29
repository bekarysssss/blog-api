from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers

from apps.blog.models import Category, Comment, Post, Tag

User = get_user_model()


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'first_name', 'last_name')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class PostListSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            'id',
            'title',
            'slug',
            'author',
            'category',
            'tags',
            'comments_count',
            'created_at',
        )


class PostDetailSerializer(PostListSerializer):
    body = serializers.CharField(source='content', read_only=True)

    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ('body', 'updated_at')


class PostWriteSerializer(serializers.ModelSerializer):
    body = serializers.CharField(source='content')

    class Meta:
        model = Post
        fields = ('title', 'body', 'category', 'tags', 'status')

    def _generate_unique_slug(self, title: str) -> str:
        base_slug = slugify(title) or 'post'
        slug = base_slug
        counter = 2
        while Post.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{counter}'
            counter += 1
        return slug

    def create(self, validated_data: dict) -> Post:
        tags = validated_data.pop('tags', [])
        validated_data['slug'] = self._generate_unique_slug(validated_data['title'])
        if 'status' in validated_data:
            validated_data['is_published'] = validated_data['status'] == 'published'
        post = Post.objects.create(**validated_data)
        if tags:
            post.tags.set(tags)
        return post

    def update(self, instance: Post, validated_data: dict) -> Post:
        if 'status' in validated_data:
            validated_data['is_published'] = validated_data['status'] == 'published'
        return super().update(instance, validated_data)


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'author', 'body', 'created_at')


class CommentWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ('body',)