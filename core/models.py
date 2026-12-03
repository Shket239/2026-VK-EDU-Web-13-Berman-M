from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models


def avatar_path(instance, filename):
    return f"avatars/{uuid4().hex}{Path(filename).suffix.lower()}"


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                verbose_name="пользователь")
    nick = models.CharField("никнейм", max_length=40)
    avatar = models.ImageField(
        "аватар", upload_to=avatar_path, blank=True,
        validators=[FileExtensionValidator(["png", "jpg", "jpeg"])],
    )

    class Meta:
        verbose_name = "профиль"
        verbose_name_plural = "профили"

    @property
    def name(self):
        return self.nick or self.user.username

    @property
    def initials(self):
        return "".join(part[0].upper() for part in self.name.split()[:2])

    def __str__(self):
        return self.name
