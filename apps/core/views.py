from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.books.models import Author, Book, Genre, Purchase, Review

from .middleware import DEFAULT_THEME, THEME_SESSION_KEY, VALID_THEMES

User = get_user_model()


def home_view(request):
    latest_books = Book.objects.filter(is_active=True).select_related("author").order_by("-created_at")[:6]
    top_books = (
        Book.objects.filter(is_active=True)
        .annotate(avg_rating=Avg("reviews__rating"), reviews_total=Count("reviews"))
        .order_by("-avg_rating")[:6]
    )
    stats = {
        "books_count": Book.objects.count(),
        "authors_count": Author.objects.count(),
    }
    return render(
        request,
        "core/home.html",
        {"latest_books": latest_books, "top_books": top_books, "stats": stats},
    )


def weather_view(request):
    """Ob-havo sahifasi. Ma'lumotlar butunlay brauzerda (JS) - geolokatsiya
    orqali Open-Meteo'dan bepul, kalitsiz olinadi."""
    return render(request, "core/weather.html")


def _keep_menu_open(url):
    """Manzilga #menu langarini qo'shadi.

    Tema yoki til almashtirilganda sahifa qayta yuklanadi va profil menyusi
    yopilib qolardi. Bu langar orqali menyu qayta ochiladi (static/js/main.js).
    """
    base = (url or "/").split("#")[0]
    return base + "#menu"


@require_POST
def toggle_theme_view(request):
    """Mavzuni almashtiradi.

    `theme` maydoni yuborilsa aynan o'sha mavzu o'rnatiladi (segment tugmalar),
    aks holda yorug' <-> qorong'i almashadi (oddiy tugma).
    """
    requested = request.POST.get("theme")
    if requested in VALID_THEMES:
        new_theme = requested
    else:
        current = request.theme if request.theme in VALID_THEMES else DEFAULT_THEME
        new_theme = "dark" if current == "light" else "light"
    request.session[THEME_SESSION_KEY] = new_theme
    if request.user.is_authenticated:
        request.user.theme = new_theme
        request.user.save(update_fields=["theme"])
    next_url = request.META.get("HTTP_REFERER", "/")
    return HttpResponseRedirect(_keep_menu_open(next_url))


@require_POST
def set_language_view(request):
    """Sarlavhadagi til tanlagichi. Tizimga kirgan bo'lsa User.language ga,
    aks holda LANGUAGE_COOKIE ga yoziladi (LocaleMiddleware o'qiydi)."""
    language = request.POST.get("language")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER", "/")

    if language not in dict(settings.LANGUAGES):
        return HttpResponseRedirect(next_url)

    response = HttpResponseRedirect(_keep_menu_open(next_url))
    if request.user.is_authenticated:
        request.user.language = language
        request.user.save(update_fields=["language"])
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME, language)
    return response


@require_POST
def mark_message_read_view(request, pk):
    """Administrator xabarini o'qilgan deb belgilaydi."""
    from apps.accounts.models import AdminMessage, MessageRead

    if request.user.is_authenticated:
        message = AdminMessage.objects.filter(pk=pk).first()
        if message:
            MessageRead.objects.get_or_create(message=message, user=request.user)
    return HttpResponseRedirect(request.META.get("HTTP_REFERER", "/"))


@staff_member_required
def admin_dashboard_view(request):
    stats = {
        "total_users": User.objects.count(),
        "total_sellers": User.objects.filter(role=Role.SELLER).count(),
        "total_buyers": User.objects.filter(role=Role.BUYER).count(),
        "total_authors": Author.objects.count(),
        "total_genres": Genre.objects.count(),
        "total_books": Book.objects.count(),
        "total_active_books": Book.objects.filter(is_active=True).count(),
        "total_purchases": Purchase.objects.count(),
        "total_reviews": Review.objects.count(),
        "total_sales_sum": sum(p.price_paid for p in Purchase.objects.all()),
    }
    recent_users = User.objects.order_by("-date_joined")[:15]
    top_sellers = (
        User.objects.filter(role=Role.SELLER)
        .annotate(books_total=Count("books"))
        .order_by("-books_total")[:10]
    )
    top_books = (
        Book.objects.annotate(avg_rating=Avg("reviews__rating"), reviews_total=Count("reviews"))
        .order_by("-reviews_total")[:10]
    )
    return render(
        request,
        "core/admin_dashboard.html",
        {
            "stats": stats,
            "recent_users": recent_users,
            "top_sellers": top_sellers,
            "top_books": top_books,
        },
    )
