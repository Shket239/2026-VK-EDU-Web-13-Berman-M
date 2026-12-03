from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.csrf import csrf_failure as default_csrf_failure
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ProfileForm, SignupForm
from .models import Profile


def handle_form(request, template, form_class, on_success, *, form_options=None, **context):
    form = form_class(request.POST if request.method == "POST" else None,
                      request.FILES if request.method == "POST" else None,
                      **(form_options or {}))
    if request.method == "POST" and form.is_valid():
        return on_success(form.save())
    return render(request, template, {"form": form, **context})


@require_http_methods(["GET", "POST"])
def signup(request):
    def signed_up(user):
        login(request, user)
        return redirect("questions:index")

    return handle_form(request, "core/signup.html", SignupForm, signed_up)


@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    profile = Profile.objects.filter(user=request.user).first() or Profile(user=request.user)
    return handle_form(request, "core/profile.html", ProfileForm,
                       lambda _: redirect("core:profile"), form_options={"instance": profile})


@require_POST
def signout(request):
    target = request.POST.get("next", "")
    logout(request)
    if url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
        return redirect(target)
    return redirect("questions:index")


def csrf_failure(request, reason=""):
    if request.path.startswith("/ajax/"):
        return JsonResponse({"error": "Проверка CSRF не пройдена. Обновите страницу."}, status=403)
    return default_csrf_failure(request, reason=reason)
