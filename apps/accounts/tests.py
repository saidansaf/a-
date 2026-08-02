"""Balans, pul yechish va rollar bilan bog'liq testlar."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, Withdrawal

User = get_user_model()


def make_user(username, role=Role.BUYER, balance="0"):
    user = User.objects.create_user(username=username, password="parol12345")
    user.role = role
    user.balance = Decimal(balance)
    user.save()
    return user


class WithdrawalRequestTests(TestCase):
    """Sotuvchining pul yechish so'rovi."""

    def setUp(self):
        self.seller = make_user("sotuvchi", Role.SELLER, "500000")
        self.url = reverse("accounts:withdrawal")
        self.client.force_login(self.seller)

    def _request(self, amount="150000"):
        return self.client.post(
            self.url, {"amount": amount, "card_number": "8600123456789012"}
        )

    def test_sorov_summani_balansdan_ushlab_qoladi(self):
        """Aks holda bir pulni bir necha marta so'rash mumkin bo'lardi."""
        self._request("150000")

        self.seller.refresh_from_db()
        self.assertEqual(self.seller.balance, Decimal("350000"))

        withdrawal = Withdrawal.objects.get(seller=self.seller)
        self.assertEqual(withdrawal.amount, Decimal("150000"))
        self.assertTrue(withdrawal.is_pending)

    def test_balansdan_kop_sorab_bolmaydi(self):
        self._request("900000")

        self.assertFalse(Withdrawal.objects.exists())
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.balance, Decimal("500000"))

    def test_juda_kichik_summa_qabul_qilinmaydi(self):
        self._request("500")
        self.assertFalse(Withdrawal.objects.exists())

    def test_ikkinchi_sorov_yuborib_bolmaydi(self):
        self._request("100000")
        self._request("100000")

        self.assertEqual(Withdrawal.objects.count(), 1)
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.balance, Decimal("400000"))

    def test_xaridor_pul_yecha_olmaydi(self):
        buyer = make_user("xaridor", Role.BUYER, "500000")
        self.client.force_login(buyer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_karta_raqami_maskalanadi(self):
        self._request("100000")
        self.assertEqual(Withdrawal.objects.get().card_masked, "**** 9012")


class WithdrawalDecisionTests(TestCase):
    """Administrator so'rovni ko'rib chiqadi."""

    def setUp(self):
        self.seller = make_user("sotuvchi", Role.SELLER, "500000")
        self.admin = User.objects.create_superuser("admin", password="parol12345")

        self.client.force_login(self.seller)
        self.client.post(
            reverse("accounts:withdrawal"),
            {"amount": "150000", "card_number": "8600123456789012"},
        )
        self.withdrawal = Withdrawal.objects.get()
        self.url = reverse("core:admin_withdrawal_decide", args=[self.withdrawal.pk])
        self.client.force_login(self.admin)

    def test_tasdiqlanganda_balans_ozgarmaydi(self):
        """Pul so'rov paytida yechilgan edi - ikkinchi marta yechilmasin."""
        self.client.post(self.url, {"decision": "approve"})

        self.withdrawal.refresh_from_db()
        self.seller.refresh_from_db()
        self.assertEqual(self.withdrawal.status, Withdrawal.Status.APPROVED)
        self.assertEqual(self.seller.balance, Decimal("350000"))

    def test_rad_etilganda_pul_qaytariladi(self):
        self.client.post(self.url, {"decision": "reject", "comment": "Karta xato"})

        self.withdrawal.refresh_from_db()
        self.seller.refresh_from_db()
        self.assertEqual(self.withdrawal.status, Withdrawal.Status.REJECTED)
        self.assertEqual(self.withdrawal.comment, "Karta xato")
        self.assertEqual(self.seller.balance, Decimal("500000"))

    def test_ikki_marta_tasdiqlab_bolmaydi(self):
        self.client.post(self.url, {"decision": "approve"})
        self.client.post(self.url, {"decision": "reject"})

        self.withdrawal.refresh_from_db()
        self.seller.refresh_from_db()
        self.assertEqual(self.withdrawal.status, Withdrawal.Status.APPROVED)
        self.assertEqual(self.seller.balance, Decimal("350000"))

    def test_oddiy_foydalanuvchi_qaror_qila_olmaydi(self):
        self.client.force_login(self.seller)
        self.client.post(self.url, {"decision": "approve"})

        self.withdrawal.refresh_from_db()
        self.assertTrue(self.withdrawal.is_pending)

    def test_sorovlar_royxati_faqat_administratorga(self):
        url = reverse("core:admin_withdrawals")

        self.client.force_login(self.seller)
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)


class TopUpTests(TestCase):
    def setUp(self):
        self.buyer = make_user("xaridor", Role.BUYER, "0")
        self.client.force_login(self.buyer)

    def test_hisob_toldiriladi(self):
        self.client.post(
            reverse("accounts:topup"),
            {"amount": "50000", "card_number": "8600123456789012", "card_expiry": "12/29"},
        )
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.balance, Decimal("50000"))

    def test_juda_kichik_summa_qabul_qilinmaydi(self):
        self.client.post(
            reverse("accounts:topup"),
            {"amount": "10", "card_number": "8600123456789012", "card_expiry": "12/29"},
        )
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.balance, Decimal("0"))
