from django.utils.text import slugify

from apps.blog.models import Post
DEFAULT_SLUG = "post"

def build_unique_slug(title: str, taken: set[str]) -> str:
    base_slug: str = slugify(title) or DEFAULT_SLUG
    slug: str = base_slug
    number: int = 2
    while slug in taken:
        slug = f"{base_slug}-{number}"
        number += 1
    taken.add(slug)
    return slug


def make_unique_post_slug(title: str) -> str:
    base_slug: str = slugify(title) or DEFAULT_SLUG
    taken: set[str] = set(
        Post.objects.filter(slug__startswith=base_slug).values_list("slug", flat=True)
    )
    return build_unique_slug(title, taken)
