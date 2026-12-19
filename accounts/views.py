from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from accounts.forms import ContactForm, ProfileForm, RegistrationForm, SettingsForm
from accounts.models import StudentProfile
from notifications.services import log_activity


def home(request):
    return render(request, "public/home.html")


def about(request):
    return render(request, "public/about.html")


def features(request):
    return render(request, "public/features.html")


@require_http_methods(["GET", "POST"])
def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        request.session["contact_submission"] = {
            "name": saved.name,
            "email": saved.email,
            "subject": saved.subject,
            "message": saved.message,
        }
        request.session.modified = True
        messages.success(request, "Your message was received.")
        return redirect("contact_done")
    return render(request, "public/contact.html", {"form": form})


def contact_done(request):
    payload = request.session.pop("contact_submission", None)
    if payload is None:
        messages.info(request, "There is no contact submission waiting in this session.")
        return redirect("contact")
    request.session.modified = True
    return render(request, "public/contact_done.html", {"submission": payload})


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        request.session["registration_receipt"] = {
            "username": user.username,
            "email": user.email,
            "full_name": user.get_full_name(),
        }
        login(request, user)
        log_activity(user, "account.registered", user.username)
        messages.success(request, "Your account is ready.")
        return redirect("register_done")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def register_done(request):
    payload = request.session.pop("registration_receipt", None)
    if not payload:
        return redirect("dashboard")
    request.session.modified = True
    return render(request, "accounts/register_done.html", {"receipt": payload})


@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    profile_obj, _ = StudentProfile.objects.get_or_create(user=request.user)
    initial = {
        "first_name": request.user.first_name,
        "last_name": request.user.last_name,
        "email": request.user.email,
        "phone": profile_obj.phone,
        "college": profile_obj.college,
        "course": profile_obj.course,
        "bio": profile_obj.bio,
    }
    form = ProfileForm(request.POST or None, user=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request.user, "profile.updated", request.user.username)
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "accounts/profile.html", {"form": form, "profile": profile_obj})


@login_required
@require_http_methods(["GET", "POST"])
def settings_page(request):
    profile_obj, _ = StudentProfile.objects.get_or_create(user=request.user)
    form = SettingsForm(
        request.POST or None,
        user=request.user,
        initial={"notify_by_email": profile_obj.notify_by_email},
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Settings saved.")
        return redirect("settings")
    return render(request, "accounts/settings.html", {"form": form})
