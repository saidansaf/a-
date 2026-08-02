# Elektron Kutubxona

Django + Django REST Framework + PostgreSQL asosida qurilgan elektron kitoblar
oldi-sotdi platformasi (marketplace). Sotuvchilar elektron kitob qo'shadi,
xaridorlar sotib oladi, baholaydi va sharh qoldiradi.

## Asosiy imkoniyatlar

- Ro'yxatdan o'tish / kirish, birinchi kirishda **sotuvchi** yoki **sotib oluvchi**
  rolini tanlash.
- Uch tillilik interfeys: **o'zbekcha, ruscha, inglizcha** (Sozlamalar sahifasidan
  yoki header'dagi til tanlagichdan o'zgartiriladi). Kitoblarning o'z tili
  (sotuvchi belgilagan) alohida maydon.
- Ikki tema: **yorug' / qorong'i** (header'dagi tugma yoki Sozlamalar orqali).
- Sotuvchi: kitob qo'shish/tahrirlash/o'chirish, muallif qo'shish, o'z kitoblari
  ro'yxati, Excel/PDF eksport.
- Xaridor: katalogdan qidirish/filtrlash (til, janr, muallif, narx), sotib olish
  (ichki hamyon balansi orqali), 1-5 yulduz baho va sharh qoldirish, "Mening
  kutubxonam" bo'limi.
- **Kitobni brauzerda o'qish**: sotib olingan kitob saytning o'zida ochiladi
  (PDF.js), varaqlash, masshtab, butun ekran va klaviatura bilan boshqarish
  ishlaydi. To'xtagan sahifa saqlanadi - istalgan qurilmadan davom ettiriladi.
- **Sotuvchi kabineti**: daromad, sotilgan nusxalar, xaridorlar soni, oxirgi
  30 kunlik grafik, kitoblar kesimidagi jadval, oxirgi sotuvlar va savdo
  hisobotini Excel'ga yuklash.
- **Pul yechish**: sotuvchi balansdan kartaga pul yechish uchun so'rov
  yuboradi, administrator tasdiqlaydi yoki rad etadi.
- Admin: `#admin` bilan tugaydigan maxfiy kirish (`/boshqaruv-panel/kirish/`ga
  yo'naltiradi), statistika paneli (`/boshqaruv-panel/statistika/`) va to'liq
  Django admin (`/django-boshqaruv-x9f2/`).
- DRF orqali REST API (`/api/`): kitoblar, mualliflar, janrlar, sharhlar,
  xaridlar.
- **Izohlar**: har qanday ro'yxatdan o'tgan foydalanuvchi kitobni yoqtirishi,
  baholashi va izoh yozishi mumkin (sotib olish shart emas). Izohga javob
  yozish va izoh/javobni yoqtirish mumkin - javobga javob yozib bo'lmaydi.
- **AI yordamchi**: kitoblar haqida suhbat, kitob tavsifini avtomatik yozib
  berish va muqova uchun rasm generatsiya qilish.
- **Administrator boshqaruvi**: foydalanuvchini bloklash, o'chirish, shaxsiy
  xabar yuborish, hammaga e'lon tarqatish va parolni yangilash.
- **Parolni tiklash**: parolni unutgan foydalanuvchi email orqali tiklaydi.
  SMTP sozlanmagan bo'lsa, DEBUG rejimida havola ekranda ko'rsatiladi.
- **Hisobni to'ldirish**: xaridor balansini karta orqali to'ldiradi,
  to'ldirishlar tarixi saqlanadi.
- PostgreSQL ma'lumotlar bazasi.

## Pullik kitoblar qanday himoyalangan

Kitobning PDF fayli `media/` papkasida **turmaydi** - u yerdagi hamma narsa
manzilni bilgan har kimga ochiq bo'lardi. Fayllar `private_media/` ichida
saqlanadi va faqat quyidagi manzillar orqali beriladi:

| Manzil | Kim ochadi |
|---|---|
| `/kitoblar/<id>/fayl/` | kitobni sotib olgan xaridor, sotuvchining o'zi, administrator |
| `/kitoblar/<id>/yuklab-olish/` | o'sha odamlar (fayl sifatida saqlaydi) |
| `/xususiy-fayl/...` | faqat xodimlar (Django admin panelidagi havola uchun) |

Ruxsati bo'lmagan odamga `403` emas, `404` qaytariladi - u kitobning fayli
bor-yo'qligini ham bilmaydi. REST API ham faylga havola bermaydi: tashqaridan
faqat `has_file` maydoni ko'rinadi.

## Testlar

```
python manage.py test
```

Testlar asosan pullik kontent atrofidagi ruxsatlarni va pul harakatini
tekshiradi: kim faylni ocha oladi, xarid pulni to'g'ri o'tkazadimi, pul
yechish so'rovi balansni to'g'ri ushlab qoladimi va rad etilganda
qaytaradimi, kabinetdagi daromad to'g'ri hisoblanadimi.

## Tekshiruv buyruqlari

Nimadir ishlamasa, muammoni o'zi topib beradigan ikkita buyruq bor:

```
python manage.py check_db    # baza: ulanish, jadvallar, ma'lumotlar
python manage.py check_ai    # AI: .env, kalit, provayder, sinov so'rovi
```

## AI yordamchi va bepul API kaliti

Loyiha bir nechta bepul provayderni qo'llab-quvvatlaydi. Bittasini tanlab,
kalitni `.env` fayldagi `AI_API_KEY` ga qo'ying:

| Provayder | Kalit olish manzili | Izoh |
|---|---|---|
| **Gemini** (tavsiya) | https://aistudio.google.com/apikey | Bepul, saxiy limit |
| **Groq** | https://console.groq.com/keys | Bepul, juda tez |
| **OpenRouter** | https://openrouter.ai/keys | Bepul modellar bor |

```
AI_PROVIDER=gemini
AI_API_KEY=bu_yerga_kalitni_qoying
```

**Rasm generatsiyasi** Pollinations orqali ishlaydi va **kalit talab qilmaydi** -
hech narsa sozlamasangiz ham ishlaydi.

AI nima qila oladi: kitob tavsifini yozadi, janr va muallif haqida gapiradi,
kitob tanlashda maslahat beradi, sayt qanday ishlashini tushuntiradi.
AI saytga kitob qo'sha olmaydi - buni faqat sotuvchining o'zi qiladi.

## Administrator imkoniyatlari

`#admin` orqali kirgach `Foydalanuvchilar` bo'limida har bir foydalanuvchi
kartasini ochib:

- shaxsiy xabar yuborish (foydalanuvchi saytga kirganda ko'radi),
- hammaga e'lon tarqatish,
- bloklash / blokni olib tashlash (sabab bilan),
- hisobni o'chirish,
- yangi parol belgilash

mumkin.

> **Parol haqida:** mavjud parolni ko'rsatib bo'lmaydi - Django uni bir
> tomonlama shifrlab (hash) saqlaydi va uni ochish matematik jihatdan
> imkonsiz. Shuning uchun uning o'rniga yangi parol belgilash imkoniyati
> qo'yilgan: siz kiritgan parol saqlanadi va bir marta ekranda ko'rsatiladi.

## O'rnatish (Windows / PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
```

Agar PowerShell skript ishga tushirishni taqiqlasa, bir marta quyidagini bajaring:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

So'ng:

```powershell
python manage.py migrate
python manage.py seed_admin
python manage.py runserver
```

Standart holda loyiha **SQLite** bazasida ishlaydi — hech narsa o'rnatish yoki
sozlash shart emas. PostgreSQL'ga o'tish uchun `.env` faylida bitta qatorni
o'zgartirasiz (pastdagi bo'limga qarang).

## O'rnatish (Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env

python manage.py migrate
python manage.py seed_admin      # .env dagi ADMIN_USERNAME/ADMIN_PASSWORD bilan admin yaratadi
python manage.py runserver
```

Loyihani http://127.0.0.1:8000/ manzilidan ochish mumkin.

## PostgreSQL'ga o'tish

Loyiha PostgreSQL bilan to'liq ishlaydi. Ikki qadam kifoya.

Django `migrate` faqat jadvallarni yaratadi — bazaning o'zi va foydalanuvchi
oldindan mavjud bo'lishi kerak.

**1-qadam — `.env` faylida** `USE_SQLITE` ni `False` qiling.

**2-qadam — baza va foydalanuvchini yarating.** Eng oson yo'li:

```
python manage.py setup_db
```

Bu buyruq `postgres` administratorining parolini so'raydi (PostgreSQL
o'rnatilayotganda belgilangan parol) va `.env` dagi nomlar asosida bazani hamda
foydalanuvchini yaratadi. Takroran ishga tushirish xavfsiz — mavjud bo'lsa
tegmaydi.

Xohlasangiz, o'sha ishni `psql` orqali ham qilish mumkin:

```powershell
# Windows (versiya raqami sizdagiga qarab 16/17/18 bo'lishi mumkin)
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -f scripts\create_db.sql
```

```bash
# Linux / macOS
sudo -u postgres psql -f scripts/create_db.sql
```

**3-qadam:**

```
python manage.py migrate
python manage.py seed_admin
python manage.py runserver
```

> Tarjimalarning tayyor `.mo` fayllari loyiha ichida keladi, shuning uchun
> `compilemessages` buyrug'ini bajarish (va GNU gettext o'rnatish) **shart emas**.
> Faqat tarjima matnlarini o'zgartirsangizgina qayta kompilyatsiya kerak bo'ladi.

## Tez-tez uchraydigan xatolar

**PostgreSQL'ga ulanib bo'lmadi** — ko'pincha `kutubxona_db` bazasi yoki
`kutubxona_user` foydalanuvchisi hali yaratilmagan bo'ladi.
`python manage.py setup_db` buyrug'ini bajaring.

Eski Django versiyalarida bu xato rus tilidagi Windows'da tushunarsiz
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc2` ko'rinishida chiqardi.
Loyihada `apps/core/db/postgresql/` qobig'i bor — u endi xatoning asl matnini
va nima qilish kerakligini ko'rsatadi.

**`CommandError: Can't find msgfmt`** — GNU gettext o'rnatilmagan. `compilemessages`
buyrug'ini bajarmang, u kerak emas (yuqoridagi izohga qarang).

## Administrator kirishi

Bosh sahifa manzili oxiriga `#admin` qo'shilsa (masalan `http://127.0.0.1:8000/#admin`),
avtomatik ravishda maxfiy admin kirish sahifasiga yo'naltiradi. Standart login/parol
`.env` faylidagi `ADMIN_USERNAME` / `ADMIN_PASSWORD` orqali beriladi (`seed_admin`
buyrug'i ishga tushirilgandan keyin ishlaydi).

> **Xavfsizlik bo'yicha eslatma:** `.env` fayli `.gitignore`ga kiritilgan va
> repozitoriyga hech qachon push qilinmaydi. Productionda albatta yangi,
> qat'iy `SECRET_KEY` va admin parolini o'zgartiring.

## Loyiha tuzilishi

```
config/            # Django sozlamalari va asosiy URL'lar
apps/accounts/      # Foydalanuvchi modeli, ro'yxatdan o'tish/kirish, sozlamalar
apps/books/          # Kitob, Muallif, Janr, Sharh, Xarid modellari, DRF API, eksport
apps/core/           # Bosh sahifa, tema/til middleware, admin statistika
templates/          # HTML shablonlar
static/             # CSS/JS
static/vendor/pdfjs/ # PDF.js - kitobni brauzerda o'qish uchun
locale/             # uz/ru/en tarjimalar
media/              # ochiq fayllar: muqovalar, avatarlar
private_media/      # pullik kitob PDF'lari (to'g'ridan-to'g'ri berilmaydi)
```
