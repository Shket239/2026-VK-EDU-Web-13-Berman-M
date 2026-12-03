from django.contrib.postgres.search import SearchVector


def question_search_vector():
    return SearchVector("title", "text", config="russian")
