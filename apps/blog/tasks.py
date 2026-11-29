from celery import shared_task

from django.conf import settings
from django.core.mail import send_mail
from apps.blog.models import Comment

@shared_task(name="send_new_comment_email")
def send_new_comment_email(comment_id: int) -> None:
    comment: Comment | None = (
        Comment.objects.select_related("post__author", "author")
        .filter(id=comment_id)
        .first()
    )
    if comment is None:
        return
    post = comment.post
    if post.author_id == comment.author_id:
        return

    send_mail(
        subject=f'New comment on "{post.title}"',
        message=(
            f"{comment.author.first_name} {comment.author.last_name} wrote:\n\n"
            f"{comment.body}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[post.author.email],
    )
