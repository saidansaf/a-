from django.conf import settings


def site_preferences(request):
    return {
        "current_theme": getattr(request, "theme", "light"),
        "supported_languages": settings.LANGUAGES,
        "book_languages": settings.BOOK_LANGUAGES,
        "admin_telegram": settings.ADMIN_TELEGRAM_URL,
    }


def admin_messages(request):
    """Foydalanuvchining o'qilmagan administrator xabarlari.

    Shaxsiy xabarlar va hammaga yuborilgan e'lonlar birga qaytariladi.
    """
    if not request.user.is_authenticated:
        return {"unread_admin_messages": []}

    from django.db.models import Q

    from apps.accounts.models import AdminMessage

    # union() ishlatilmaydi: SQLite compound so'rov ichida ORDER BY ni qabul qilmaydi.
    read_ids = request.user.message_reads.values_list("message_id", flat=True)
    unread = (
        AdminMessage.objects.filter(Q(recipient=request.user) | Q(is_broadcast=True))
        .exclude(id__in=read_ids)
        .order_by("-created_at")[:5]
    )
    return {"unread_admin_messages": unread}
