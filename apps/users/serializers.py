from typing import Any

from django.contrib.auth import get_user_model, password_validation
from rest_framework.serializers import ModelSerializer, ValidationError, Serializer,EmailField, CharField
User = get_user_model()

INVALID_CREDENTIALS_MESSAGE = "Invalid email or password."
EMAIL_TAKEN_MESSAGE = "A user with this email already exists."

class UserSerializer(ModelSerializer):
    class Meta:
        model = User
        fields: list[str] = ("id", "email", "first_name", "last_name")

class UserRegisterSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email","password", "first_name", "last_name")
        read_only_fields = ("id",)
        extra_kwargs = {"password": {"write_only": True}}
    def validate_email(self, value: str) -> str:
        email: str = value.lower()
        if User.objects.filter(email=email).exists():
            raise ValidationError(EMAIL_TAKEN_MESSAGE)
        return email
    def validate_password(self, value: str) -> str:
        password_validation.validate_password(value)
        return value
    def create(self, validated_data: dict[str, Any]) -> Any:
        return User.objects.create_user(**validated_data)

class UserLoginSerializer(Serializer):
    email = EmailField()
    password = CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user = User.objects.filter(email=attrs["email"].lower()).first()
        if(
            user is None
            or not user.is_active
            or not user.check_password(attrs["password"])
        ):
            raise ValidationError(INVALID_CREDENTIALS_MESSAGE)
        attrs["user"] = user
        return attrs

class UserUpdateSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ("first_name", "last_name")