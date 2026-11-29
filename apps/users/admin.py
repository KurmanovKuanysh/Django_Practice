from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.db.models import Count, QuerySet
from django.http import HttpRequest

from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import BooleanRadioFilter
from unfold.decorators import action, display
from unfold.forms import AdminPasswordChangeForm

from apps.users.forms import CustomUserChangeForm, CustomUserCreationForm
from apps.users.models import User


# Group uses the plain Django admin by default. Register it again with Unfold.
admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    """Group admin with the Unfold look."""


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    """User admin. Everything with `username` is replaced with `email`."""

    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    change_password_form = AdminPasswordChangeForm

    ordering = ("email",)
    list_display = (
        "display_header",
        "display_active",
        "display_staff",
        "posts_count",
        "date_joined",
    )
    list_filter = (
        ("is_active", BooleanRadioFilter),
        ("is_staff", BooleanRadioFilter),
    )
    list_filter_submit = True
    search_fields = ("email", "first_name", "last_name")
    readonly_fields = ("date_joined", "last_login")
    actions = ("activate_users", "deactivate_users")

    fieldsets = (
        (
            "Personal info",
            {"classes": ["tab"], "fields": ("email", "password", "first_name", "last_name")},
        ),
        (
            "Permissions",
            {
                "classes": ["tab"],
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            "Important dates",
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ["wide"],
                "fields": ("email", "first_name", "last_name", "password1", "password2"),
            },
        ),
    )

    def get_queryset(self, request: HttpRequest) -> QuerySet[User]:
        """Count posts in the database with one query."""
        return super().get_queryset(request).annotate(posts_total=Count("posts"))

    @display(description="User", header=True)
    def display_header(self, obj: User) -> list[str]:
        """Full name, email and initials in a circle."""
        return [obj.full_name, obj.email, obj.initials]

    @display(description="Active", label={"Active": "success", "Inactive": "danger"})
    def display_active(self, obj: User) -> str:
        return "Active" if obj.is_active else "Inactive"

    @display(description="Staff", label={"Staff": "info", "User": "warning"})
    def display_staff(self, obj: User) -> str:
        return "Staff" if obj.is_staff else "User"

    @display(description="Posts", ordering="posts_total")
    def posts_count(self, obj: User) -> int:
        return obj.posts_total

    @action(description="Activate selected users")
    def activate_users(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        count: int = queryset.update(is_active=True)
        self.message_user(request, f"{count} users activated.")

    @action(description="Deactivate selected users")
    def deactivate_users(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        count: int = queryset.exclude(id=request.user.id).update(is_active=False)
        self.message_user(request, f"{count} users deactivated.")
