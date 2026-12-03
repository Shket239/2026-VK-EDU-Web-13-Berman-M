from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import FileExtensionValidator
from django.db import transaction

from .models import Profile


class SignupForm(UserCreationForm):
    email = forms.EmailField(label="Email")
    nick = forms.CharField(label="Никнейм", max_length=40)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email", "nick")

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            Profile.objects.create(user=user, nick=self.cleaned_data["nick"])
        return user


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Email")
    avatar = forms.ImageField(
        label="Аватар",
        required=False,
        help_text="PNG или JPEG, до 2 МБ.",
        validators=[FileExtensionValidator(["png", "jpg", "jpeg"])],
        widget=forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg"}),
    )

    class Meta:
        model = Profile
        fields = ("email", "nick", "avatar")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["email"] = self.instance.user.email
        self.initial["nick"] = self.instance.name

    def clean_avatar(self):
        avatar = self.cleaned_data["avatar"]
        if "avatar" in self.files:
            if avatar.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Размер аватара не должен превышать 2 МБ.")
            if avatar.image.format not in {"PNG", "JPEG"}:
                raise forms.ValidationError("Загрузите изображение в формате PNG или JPEG.")
        return avatar

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.user.email = self.cleaned_data["email"]
        if commit:
            profile.user.save(update_fields=["email"])
            profile.save()
        return profile
