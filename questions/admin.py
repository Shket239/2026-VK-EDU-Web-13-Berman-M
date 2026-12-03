from django.contrib import admin

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


class AnswerInline(admin.TabularInline):
    model = Answer
    fields = ("text", "author", "correct")
    readonly_fields = fields
    show_change_link = True
    can_delete = False
    extra = 0
    max_num = 0

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "created_at")
    list_select_related = ("author",)
    search_fields = ("title", "text", "author__username")
    list_filter = ("created_at",)
    autocomplete_fields = ("author", "tags")
    inlines = (AnswerInline,)


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("id", "question", "author", "correct", "created_at")
    list_select_related = ("question", "author")
    search_fields = ("text", "question__title", "author__username")
    list_filter = ("correct", "created_at")
    autocomplete_fields = ("question", "author")


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    list_filter = ("questions__created_at",)


class VoteAdmin(admin.ModelAdmin):
    search_fields = ("user__username",)
    list_filter = ("value",)
    list_select_related = True


@admin.register(QuestionLike)
class QuestionLikeAdmin(VoteAdmin):
    list_display = ("question", "user", "value")
    autocomplete_fields = ("question", "user")


@admin.register(AnswerLike)
class AnswerLikeAdmin(VoteAdmin):
    list_display = ("answer", "user", "value")
    autocomplete_fields = ("answer", "user")
