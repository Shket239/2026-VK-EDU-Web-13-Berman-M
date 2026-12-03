from django.urls import path
from . import views

app_name = "questions"
urlpatterns = [
    path("", views.index, name="index"),
    path("hot/", views.hot, name="hot"),
    path("tag/<str:tag>/", views.tag, name="tag"),
    path("question/<int:question_id>/", views.question, name="question"),
    path("ask/", views.ask, name="ask"),
    path("ajax/question-vote/", views.rate_question, name="rate_question"),
    path("ajax/answer-vote/", views.rate_answer, name="rate_answer"),
    path("ajax/correct-answer/", views.mark_correct, name="mark_correct"),
]
