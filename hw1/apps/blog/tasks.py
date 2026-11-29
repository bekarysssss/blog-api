from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.blog.models import Comment


@shared_task
def send_new_comment_notification(comment_id: int) -> None:
    comment = (
        Comment.objects.select_related('post', 'post__author', 'author')
        .filter(pk=comment_id)
        .first()
    )
    if comment is None:
        return

    post = comment.post
    post_author = post.author
    comment_author = comment.author

    send_mail(
        subject=f'Новый комментарий к посту «{post.title}»',
        message=(
            f'Здравствуйте, {post_author.first_name or post_author.email}!\n\n'
            f'Пользователь {comment_author.email} оставил комментарий к вашему посту «{post.title}»:\n'
            f'"{comment.body}"'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[post_author.email],
        fail_silently=False,
    )