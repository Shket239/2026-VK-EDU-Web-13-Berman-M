from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_http_methods

from core.pagination import paginate
from core.views import render_form
from .models import Answer, Question, Tag

ANSWERS_PER_PAGE = 30


def question_list(request, template, queryset, **context):
    cards = queryset.cards()
    return render(request, template, {"page_obj": paginate(cards, request, 20), **context})


@require_GET
def index(request):
    return question_list(request, "questions/index.html", Question.objects.newest())


@require_GET
def hot(request):
    return question_list(request, "questions/hot.html", Question.objects.best())


@require_GET
def tag(request, tag):
    tag = get_object_or_404(Tag, name=tag)
    return question_list(request, "questions/tag.html", Question.objects.tagged(tag), tag=tag)


@require_GET
def question(request, question_id):
    question = get_object_or_404(Question.objects.cards(), pk=question_id)
    answers = Answer.objects.for_question(question)
    return render(request, "questions/question.html", {
        "question": question, "page_obj": paginate(answers, request, ANSWERS_PER_PAGE),
    })


@require_http_methods(["GET", "POST"])
def ask(request):
    return render_form(request, "questions/ask.html")
