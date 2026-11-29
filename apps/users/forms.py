from unfold.forms import UserChangeForm, UserCreationForm

from apps.users.models import User


class CustomUserCreationForm(UserCreationForm):
    """The "add user" form: email, names and the password twice."""

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")


class CustomUserChangeForm(UserChangeForm):
    """The "change user" form for our User (it has no username)."""

    class Meta:
        model = User
        fields = "__all__"
