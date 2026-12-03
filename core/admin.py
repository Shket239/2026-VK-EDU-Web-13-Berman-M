from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("nick", "user", "avatar")
    list_select_related = ("user",)
    search_fields = ("nick", "user__username", "user__email")
    list_filter = ("user__is_active",)
    autocomplete_fields = ("user",)


class ProfileInline(admin.StackedInline):
    model = Profile
    extra = 1


admin.site.unregister(User)


@admin.register(User)
class SiteUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
