from datetime import timedelta

import jwt
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from core.pagination import paginate
from core.views import handle_form
from .forms import AnswerForm, CorrectAnswerForm, QuestionForm, VoteForm
from .models import Answer, AnswerLike, Question, QuestionLike, Tag

def question_list(request, template, queryset, **context):
    cards = queryset.cards(request.user)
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


@require_http_methods(["GET", "POST"])
def question(request, question_id):
    question = get_object_or_404(Question.objects.cards(request.user), pk=question_id)
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    answers = Answer.objects.for_question(question, request.user)
    return handle_form(
        request, "questions/question.html", AnswerForm,
        lambda answer: redirect(answer.page_url(settings.ANSWERS_PER_PAGE)),
        form_options={"instance": Answer(question=question, author_id=request.user.pk)},
        question=question, page_obj=paginate(answers, request, settings.ANSWERS_PER_PAGE),
        answers_channel=Question.answer_channel(question.pk),
        websocket=settings.CENTRIFUGO_WS_URL if settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY else "",
    )


@require_GET
@never_cache
def connection_token(request):
    secret = settings.CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY
    if not secret:
        return JsonResponse({"error": "Обновления отключены."}, status=503)
    user_id = str(request.user.pk) if request.user.is_authenticated else "guest"
    token = jwt.encode({"sub": user_id, "exp": timezone.now() + timedelta(minutes=15)},
                       secret, algorithm="HS256")
    return JsonResponse({"token": token})


@require_GET
@never_cache
def answer_list(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    answers = Answer.objects.for_question(question, request.user)
    return render(request, "questions/includes/answer_list.html", {
        "question": question, "page_obj": paginate(answers, request, settings.ANSWERS_PER_PAGE),
        "pagination_path": question.get_absolute_url(),
    })


def search_input(request):
    return request.GET.get("q", "").strip()[:150]


@require_GET
def search(request):
    query = search_input(request)
    matches = Question.objects.search(query) if len(query) >= 2 else Question.objects.none()
    return question_list(request, "questions/search.html", matches, query=query)


@require_GET
def suggestions(request):
    query = search_input(request)
    matches = Question.objects.search(query).only("title")[:8] if len(query) >= 2 else []
    return JsonResponse({
        "suggestions": [{"title": item.title, "url": item.get_absolute_url()} for item in matches],
    })


@login_required
@require_http_methods(["GET", "POST"])
def ask(request):
    return handle_form(request, "questions/ask.html", QuestionForm, redirect,
                       form_options={"instance": Question(author=request.user)})


def ajax_form(request, form_class, action):
    if request.method != "POST":
        return JsonResponse({"error": "Используйте POST."}, status=405, headers={"Allow": "POST"})
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Войдите на сайт."}, status=401)
    form = form_class(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": "Проверьте параметры запроса."}, status=400)
    return action(request.user, **form.cleaned_data)


def rate(request, model, vote_model):
    def cast(user, id, value):
        target = model.objects.filter(pk=id).first()
        if target is None:
            return JsonResponse({"error": "Запись не найдена."}, status=404)
        rating = vote_model.cast(target, user, value)
        if rating is None:
            return JsonResponse({"error": "Эта оценка уже поставлена."}, status=409)
        return JsonResponse({"rating": rating, "vote": value})

    return ajax_form(request, VoteForm, cast)


def rate_question(request):
    return rate(request, Question, QuestionLike)


def rate_answer(request):
    return rate(request, Answer, AnswerLike)


def mark_correct(request):
    def mark(user, question_id, answer_id, correct):
        answer = Answer.objects.select_related("question").filter(pk=answer_id, question_id=question_id).first()
        if answer is None:
            return JsonResponse({"error": "Ответ к этому вопросу не найден."}, status=404)
        if answer.question.author_id != user.pk:
            return JsonResponse({"error": "Только автор вопроса может выбрать верный ответ."}, status=403)
        if not answer.question.mark_answer(answer, correct):
            return JsonResponse({"error": "Отметка уже обновлена. Перезагрузите страницу."}, status=409)
        return JsonResponse({"correct_answer": str(answer.pk) if correct else None})

    return ajax_form(request, CorrectAnswerForm, mark)
