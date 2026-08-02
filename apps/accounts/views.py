from django.conf import settings
from django.conf import settings as dj_settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import views as auth_views
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _

from apps.core.decorators import seller_required
from apps.core.middleware import THEME_SESSION_KEY

from .forms import (
    AdminLoginForm,
    LoginForm,
    RegisterForm,
    RoleSelectForm,
    SettingsForm,
    TopUpForm,
    WithdrawalForm,
)
from .models import Role, TopUp, User, Withdrawal


def register_view(request):
    if request.user.is_authenticated:
        return redirect("core:home")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, _("Ro'yxatdan muvaffaqiyatli o'tdingiz!"))
            return redirect("accounts:role_select")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


class LoginPageView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm

    def get_success_url(self):
        user = self.request.user
        if not user.role_chosen and not (user.is_staff or user.is_superuser):
            return reverse("accounts:role_select")
        return reverse("core:home")


def logout_view(request):
    auth_logout(request)
    messages.info(request, _("Tizimdan chiqdingiz."))
    return redirect("core:home")


@login_required
def role_select_view(request):
    if request.user.role_chosen:
        return redirect("core:home")
    if request.method == "POST":
        form = RoleSelectForm(request.POST)
        if form.is_valid():
            request.user.role = form.cleaned_data["role"]
            if request.user.role == Role.BUYER:
                request.user.balance = settings.DEFAULT_BUYER_BALANCE
            request.user.save()
            messages.success(request, _("Rolingiz saqlandi!"))
            return redirect("core:home")
    else:
        form = RoleSelectForm()
    return render(request, "accounts/role_select.html", {"form": form})


@login_required
def settings_view(request):
    if request.method == "POST":
        old_role = request.user.role
        form = SettingsForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save()
            # Xaridor rejimiga birinchi marta o'tganda boshlang'ich balans beriladi.
            if user.role == Role.BUYER and old_role != Role.BUYER and user.balance == 0:
                user.balance = settings.DEFAULT_BUYER_BALANCE
                user.save(update_fields=["balance"])
            request.session[THEME_SESSION_KEY] = user.theme
            response = redirect("accounts:settings")
            response.set_cookie(dj_settings.LANGUAGE_COOKIE_NAME, user.language)
            messages.success(request, _("Sozlamalar saqlandi."))
            return response
    else:
        form = SettingsForm(instance=request.user)
    return render(request, "accounts/settings.html", {"form": form})


class AdminLoginView(LoginView):
    """`#admin` orqali ochiladigan maxfiy administrator kirish sahifasi."""

    template_name = "accounts/admin_login.html"
    authentication_form = AdminLoginForm

    def get_success_url(self):
        return reverse("core:admin_dashboard")


@login_required
def topup_view(request):
    """Hisobni to'ldirish.

    Eslatma: haqiqiy to'lov tizimi ulanmagan (o'quv loyihasi). Karta raqami
    saqlanmaydi - faqat chek uchun oxirgi 4 raqam qoladi.
    """
    if request.method == "POST":
        form = TopUpForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            card = form.cleaned_data["card_number"]
            with transaction.atomic():
                request.user.balance += amount
                request.user.save(update_fields=["balance"])
                TopUp.objects.create(user=request.user, amount=amount, card_last4=card[-4:])
            messages.success(
                request,
                _("Hisobingiz %(amount)s so'mga to'ldirildi.") % {"amount": amount},
            )
            return redirect("accounts:topup")
    else:
        form = TopUpForm()

    return render(
        request,
        "accounts/topup.html",
        {"form": form, "history": TopUp.objects.filter(user=request.user)[:10]},
    )


@seller_required
def withdrawal_view(request):
    """Sotuvchining pul yechish so'rovi.

    Summa so'rov yuborilishi bilan balansdan ushlab qolinadi - aks holda
    bir pulni bir necha marta so'rash mumkin bo'lardi. Administrator rad
    etsa, pul avtomatik qaytariladi.
    """
    seller = request.user
    pending = seller.withdrawals.filter(status=Withdrawal.Status.PENDING).first()

    if request.method == "POST" and not pending:
        form = WithdrawalForm(request.POST, seller=seller)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            with transaction.atomic():
                # Balansni bazadan qayta o'qiymiz: forma tekshiruvidan keyin
                # xarid tushib, mablag' kamaygan bo'lishi mumkin.
                fresh = User.objects.select_for_update().get(pk=seller.pk)
                if fresh.balance < amount:
                    messages.error(request, _("Balansingizda buncha mablag' yo'q."))
                    return redirect("accounts:withdrawal")
                fresh.balance -= amount
                fresh.save(update_fields=["balance"])
                Withdrawal.objects.create(
                    seller=fresh, amount=amount, card_number=form.cleaned_data["card_number"]
                )
            messages.success(
                request,
                _("So'rov yuborildi. Administrator tasdiqlagach, pul kartangizga o'tkaziladi."),
            )
            return redirect("accounts:withdrawal")
    else:
        form = WithdrawalForm(seller=seller)

    return render(
        request,
        "accounts/withdrawal.html",
        {
            "form": form,
            "pending": pending,
            "history": seller.withdrawals.all()[:10],
            "min_amount": settings.WITHDRAWAL_MIN,
        },
    )


class PasswordResetRequestView(auth_views.PasswordResetView):
    """Parolni tiklash so'rovi.

    SMTP sozlangan bo'lsa xat yuboriladi. Sozlanmagan bo'lsa xat konsolga
    chiqadi - bunday holda DEBUG rejimida havolani ekranda ham ko'rsatamiz,
    aks holda loyihani lokal sinab ko'rib bo'lmasdi.
    """

    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.pop("password_reset_link", None)

        # Faqat DEBUG va SMTP sozlanmagan holatda: havolani ekranda ko'rsatamiz.
        if settings.DEBUG and not settings.EMAIL_CONFIGURED:
            email = form.cleaned_data["email"]
            user = User.objects.filter(email__iexact=email, is_active=True).first()
            if user:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                self.request.session["password_reset_link"] = self.request.build_absolute_uri(
                    reverse("accounts:password_reset_confirm", kwargs={"uidb64": uid, "token": token})
                )
        return response


class PasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["dev_link"] = self.request.session.pop("password_reset_link", None)
        context["email_configured"] = settings.EMAIL_CONFIGURED
        return context


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class PasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"
