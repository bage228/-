import csv
import os
import subprocess
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from django import forms
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import AdminUserCreationForm, BookingForm, ComputerForm, GameForm, ProductForm, RegisterForm, SeatClientForm, StaffForm, TariffForm
from .models import Booking, Computer, Game, GameSession, Notification, Product, Purchase, StaffAction, Tariff, Transaction, User

def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.is_superuser or request.user.role in (User.Role.ADMIN, User.Role.EMPLOYEE): return view(request, *args, **kwargs)
        return HttpResponseForbidden("Недостаточно прав")
    return wrapper

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.is_superuser or request.user.role == User.Role.ADMIN: return view(request, *args, **kwargs)
        return HttpResponseForbidden("Доступ только администратору")
    return wrapper

def log_action(request, text):
    if request.user.is_authenticated and request.user.role != User.Role.CLIENT: StaffAction.objects.create(employee=request.user, action=text)

def home(request): return render(request, "home.html", {"computers": Computer.objects.count(), "tariffs": Tariff.objects.filter(is_active=True)[:3]})

def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(); login(request, user); return redirect("profile")
    return render(request, "form.html", {"form": form, "title": "Регистрация", "button": "Создать аккаунт"})

@login_required
def dashboard(request):
    if request.user.role == User.Role.CLIENT and not request.user.is_superuser: return redirect("profile")
    today = timezone.localdate(); month = today.replace(day=1)
    computers = Computer.objects.all(); total = computers.count(); busy = computers.filter(status=Computer.Status.BUSY).count()
    income_today = Transaction.objects.filter(created_at__date=today, amount__gt=0).aggregate(v=Sum("amount"))["v"] or 0
    context = {"total": total, "free": computers.filter(status=Computer.Status.FREE).count(), "busy": busy,
        "repair": computers.filter(status=Computer.Status.REPAIR).count(), "load": round(busy / total * 100) if total else 0,
        "active_clients": GameSession.objects.filter(ended_at__isnull=True).count(), "income_today": income_today,
        "month_income": Transaction.objects.filter(created_at__date__gte=month, amount__gt=0).aggregate(v=Sum("amount"))["v"] or 0,
        "recent_bookings": Booking.objects.select_related("client", "computer")[:7], "active_sessions": GameSession.objects.filter(ended_at__isnull=True).select_related("client", "computer")}
    return render(request, "dashboard.html", context)

@admin_required
def admin_panel(request):
    context = {
        "clients": User.objects.filter(role=User.Role.CLIENT).count(),
        "staff_count": User.objects.filter(role__in=[User.Role.ADMIN, User.Role.EMPLOYEE]).count(),
        "products": Product.objects.count(),
        "purchases": Purchase.objects.count(),
        "income_today": Transaction.objects.filter(created_at__date=timezone.localdate(), amount__gt=0).aggregate(v=Sum("amount"))["v"] or 0,
        "recent_actions": StaffAction.objects.select_related("employee")[:8],
    }
    return render(request, "admin_panel.html", context)

@staff_required
def computers(request): return render(request, "list.html", {"title": "Компьютеры", "kind": "computers", "items": Computer.objects.all()})
@admin_required
def edit_computer(request, pk=None):
    obj = get_object_or_404(Computer, pk=pk) if pk else None; form = ComputerForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid(): form.save(); log_action(request, f"Сохранён компьютер {form.instance}"); return redirect("computers")
    return render(request, "form.html", {"form": form, "title": "Редактирование ПК" if obj else "Новый компьютер", "button": "Сохранить"})
@admin_required
def delete_computer(request, pk):
    if request.method == "POST": get_object_or_404(Computer, pk=pk).delete()
    return redirect("computers")

@login_required
def bookings(request):
    qs = Booking.objects.select_related("client", "computer")
    if request.user.role == User.Role.CLIENT: qs = qs.filter(client=request.user)
    return render(request, "list.html", {"title": "Бронирования", "kind": "bookings", "items": qs})
@login_required
def add_booking(request):
    if request.user.is_blocked: return HttpResponseForbidden("Профиль заблокирован")
    form = BookingForm(request.POST or None)
    if request.user.role == User.Role.CLIENT and not request.user.is_superuser:
        form.fields.pop("client", None)
    if request.method == "POST" and form.is_valid():
        booking = form.save(commit=False)
        if request.user.role == User.Role.CLIENT and not request.user.is_superuser: booking.client = request.user
        booking.full_clean(); booking.save(); messages.success(request, "Бронь создана")
        Notification.objects.create(user=booking.client, title="Бронирование создано", message=f"{booking.computer}, начало {booking.start_at:%d.%m.%Y %H:%M}")
        for admin in User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True)).distinct(): Notification.objects.create(user=admin, title="Новое бронирование", message=f"{booking.client} забронировал {booking.computer}")
        return redirect("bookings")
    return render(request, "form.html", {"form": form, "title": "Новое бронирование", "button": "Забронировать"})
@login_required
def cancel_booking(request, pk):
    qs = Booking.objects.all() if request.user.role != User.Role.CLIENT else Booking.objects.filter(client=request.user)
    booking = get_object_or_404(qs, pk=pk)
    if request.method == "POST": booking.status = Booking.Status.CANCELLED; booking.save(update_fields=["status"])
    return redirect("bookings")

@staff_required
def sessions(request): return render(request, "list.html", {"title": "Игровые сессии", "kind": "sessions", "items": GameSession.objects.select_related("client", "computer", "tariff")})

def seat_client_on_computer(client, computer, tariff):
    active = GameSession.objects.select_related("computer").filter(client=client, ended_at__isnull=True).first()
    occupied = GameSession.objects.filter(computer=computer, ended_at__isnull=True).exclude(client=client).exists()
    if occupied:
        raise ValidationError("Этот компьютер уже занят другим клиентом.")
    if active:
        if active.computer_id != computer.id:
            active.computer.status = Computer.Status.FREE
            active.computer.save(update_fields=["status"])
        active.computer = computer
        active.tariff = tariff
        active.save(update_fields=["computer", "tariff"])
        action = "moved"
    else:
        GameSession.objects.create(client=client, computer=computer, tariff=tariff)
        action = "started"
    computer.status = Computer.Status.BUSY
    computer.save(update_fields=["status"])
    return action

@staff_required
@transaction.atomic
def seat_client(request):
    form = SeatClientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            action = seat_client_on_computer(form.cleaned_data["client"], form.cleaned_data["computer"], form.cleaned_data["tariff"])
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            log_action(request, f"{'Пересажен' if action == 'moved' else 'Посажен'} клиент {form.cleaned_data['client']} за {form.cleaned_data['computer']}")
            messages.success(request, "Клиент пересажен." if action == "moved" else "Сессия запущена.")
            return redirect("dashboard")
    return render(request, "form.html", {"form": form, "title": "Посадить клиента за компьютер", "button": "Посадить / пересадить"})

@staff_required
def start_session(request, computer_id):
    computer = get_object_or_404(Computer, pk=computer_id)
    if request.method == "POST":
        form = SeatClientForm(request.POST, initial={"computer": computer})
        if form.is_valid():
            try:
                action = seat_client_on_computer(form.cleaned_data["client"], computer, form.cleaned_data["tariff"])
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                log_action(request, f"{'Пересажен' if action == 'moved' else 'Посажен'} клиент {form.cleaned_data['client']} за {computer}")
                return redirect("dashboard")
    else:
        form = SeatClientForm(initial={"computer": computer, "tariff": Tariff.objects.filter(zone=computer.zone, is_active=True).first()})
    form.fields["computer"].initial = computer
    form.fields["computer"].widget = forms.HiddenInput()
    form.fields["tariff"].queryset = Tariff.objects.filter(zone=computer.zone, is_active=True).order_by("name")
    return render(request, "form.html", {"form": form, "title": f"Посадить за {computer}", "button": "Посадить / пересадить"})
@staff_required
@transaction.atomic
def finish_session(request, pk):
    session = get_object_or_404(GameSession.objects.select_for_update(), pk=pk, ended_at__isnull=True)
    if request.method == "POST":
        session.ended_at = timezone.now(); session.cost = session.calculate_cost(); session.save()
        client = User.objects.select_for_update().get(pk=session.client_id); client.balance -= session.cost; client.save(update_fields=["balance"])
        Transaction.objects.create(client=client, amount=-session.cost, kind=Transaction.Kind.SESSION, description=f"Сессия {session.computer}")
        Notification.objects.create(user=client, title="Сессия завершена", message=f"Списано {session.cost} ₸ за {session.duration_minutes} мин.")
        session.computer.status = Computer.Status.FREE; session.computer.save(update_fields=["status"]); log_action(request, f"Завершена сессия #{session.pk}")
    return redirect("dashboard")

@admin_required
def tariffs(request): return render(request, "list.html", {"title": "Тарифы", "kind": "tariffs", "items": Tariff.objects.all()})
@admin_required
def edit_tariff(request, pk=None):
    obj = get_object_or_404(Tariff, pk=pk) if pk else None; form = TariffForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid(): form.save(); return redirect("tariffs")
    return render(request, "form.html", {"form": form, "title": "Тариф", "button": "Сохранить"})
@staff_required
def clients(request): return render(request, "list.html", {"title": "Клиенты", "kind": "clients", "items": User.objects.filter(role=User.Role.CLIENT)})
@admin_required
def add_user(request):
    form = AdminUserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        log_action(request, f"Создан аккаунт {user.username} ({user.get_role_display()})")
        if user.role == User.Role.CLIENT:
            return redirect("clients")
        return redirect("staff")
    return render(request, "form.html", {"form": form, "title": "Новый аккаунт", "button": "Создать аккаунт"})
@admin_required
def toggle_client(request, pk):
    obj = get_object_or_404(User, pk=pk, role=User.Role.CLIENT)
    if request.method == "POST": obj.is_blocked = not obj.is_blocked; obj.save(update_fields=["is_blocked"])
    return redirect("clients")
@admin_required
def staff(request): return render(request, "list.html", {"title": "Сотрудники", "kind": "staff", "items": User.objects.filter(role__in=[User.Role.ADMIN, User.Role.EMPLOYEE]), "actions": StaffAction.objects.select_related("employee")[:10]})
@admin_required
def add_staff(request):
    form = AdminUserCreationForm(request.POST or None, initial={"role": User.Role.EMPLOYEE})
    if request.method == "POST" and form.is_valid():
        user = form.save(); log_action(request, f"Создан аккаунт {user.username} ({user.get_role_display()})")
        return redirect("clients" if user.role == User.Role.CLIENT else "staff")
    return render(request, "form.html", {"form": form, "title": "Новый аккаунт", "button": "Создать аккаунт"})
@staff_required
def games(request): return render(request, "list.html", {"title": "Игры и программы", "kind": "games", "items": Game.objects.prefetch_related("computers")})
@admin_required
def edit_game(request, pk=None):
    obj = get_object_or_404(Game, pk=pk) if pk else None; form = GameForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid(): form.save(); return redirect("games")
    return render(request, "form.html", {"form": form, "title": "Игра", "button": "Сохранить"})

@login_required
def game_library(request):
    games = Game.objects.filter(is_active=True).order_by("name")
    return render(request, "game_library.html", {"games": games})

@login_required
def play_game(request, pk):
    game = get_object_or_404(Game, pk=pk, is_active=True)
    if request.method != "POST":
        return redirect("game_library")
    if not game.executable_path:
        messages.error(request, "Для этой игры не указан путь запуска.")
        return redirect("game_library")
    path = os.path.expandvars(game.executable_path)
    if not os.path.exists(path):
        messages.error(request, f"Файл игры не найден: {game.executable_path}")
        return redirect("game_library")
    try:
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen([path], cwd=os.path.dirname(path) or None)
    except OSError as exc:
        messages.error(request, f"Не удалось запустить игру: {exc}")
    else:
        messages.success(request, f"Запуск игры: {game.name}")
    return redirect("game_library")

@login_required
def shop(request):
    qs = Product.objects.all() if request.user.role != User.Role.CLIENT or request.user.is_superuser else Product.objects.filter(is_active=True)
    purchases = request.user.purchases.select_related("product")[:10] if request.user.role == User.Role.CLIENT else Purchase.objects.select_related("client", "product")[:10]
    return render(request, "shop.html", {"products": qs, "purchases": purchases})

@admin_required
def products(request):
    return render(request, "products.html", {
        "products": Product.objects.all(),
        "purchases": Purchase.objects.select_related("client", "product")[:10],
    })

@admin_required
def edit_product(request, pk=None):
    obj = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        log_action(request, f"Сохранён товар {product.name}")
        return redirect("products")
    return render(request, "form.html", {"form": form, "title": "Товар", "button": "Сохранить"})

@login_required
@transaction.atomic
def buy_product(request, pk):
    if request.user.role != User.Role.CLIENT or request.user.is_blocked:
        return HttpResponseForbidden("Покупка недоступна")
    product = get_object_or_404(Product, pk=pk, is_active=True)
    client = User.objects.select_for_update().get(pk=request.user.pk)
    if request.method == "POST":
        if client.balance < product.price:
            messages.error(request, "Недостаточно средств на балансе.")
            return redirect("shop")
        client.balance -= product.price
        client.save(update_fields=["balance"])
        Purchase.objects.create(client=client, product=product, price=product.price)
        Transaction.objects.create(client=client, amount=-product.price, kind=Transaction.Kind.SHOP, description=f"Покупка: {product.name}")
        messages.success(request, f"Покупка оформлена: {product.name}")
    return redirect("shop")

@staff_required
def finance(request):
    today = timezone.localdate(); week = today - timedelta(days=6); month = today.replace(day=1); qs = Transaction.objects.select_related("client")
    income = lambda start: qs.filter(created_at__date__gte=start, amount__gt=0).aggregate(v=Sum("amount"))["v"] or 0
    chart = [{"day": (today-timedelta(days=i)).strftime("%d.%m"), "value": income(today-timedelta(days=i))} for i in range(6, -1, -1)]
    return render(request, "finance.html", {"items": qs[:50], "day": income(today), "week": income(week), "month": income(month), "chart": chart})
@staff_required
@transaction.atomic
def topup(request, pk):
    client = get_object_or_404(User.objects.select_for_update(), pk=pk, role=User.Role.CLIENT)
    if request.method == "POST":
        try: amount = Decimal(request.POST.get("amount", "0"))
        except InvalidOperation: amount = Decimal(0)
        if amount > 0: client.balance += amount; client.save(update_fields=["balance"]); Transaction.objects.create(client=client, amount=amount, kind=Transaction.Kind.TOPUP, description="Пополнение администратором")
    return redirect("clients")
@staff_required
def reports(request):
    return render(request, "reports.html", {"clients": User.objects.filter(role=User.Role.CLIENT).count(), "sessions": GameSession.objects.count(), "bookings": Booking.objects.count(), "revenue": Transaction.objects.filter(amount__gt=0).aggregate(v=Sum("amount"))["v"] or 0})
@staff_required
def export_report(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8"); response["Content-Disposition"] = 'attachment; filename="revenue.csv"'; response.write("\ufeff")
    writer = csv.writer(response); writer.writerow(["Дата", "Клиент", "Тип", "Сумма", "Описание"])
    for obj in Transaction.objects.select_related("client"): writer.writerow([timezone.localtime(obj.created_at).strftime("%d.%m.%Y %H:%M"), obj.client.username, obj.get_kind_display(), obj.amount, obj.description])
    return response
@login_required
@transaction.atomic
def client_seat(request):
    if request.user.role != User.Role.CLIENT or request.user.is_blocked:
        return HttpResponseForbidden("Недоступно")
    form = SeatClientForm(request.POST or None, client=request.user)
    form.fields["computer"].queryset = Computer.objects.exclude(status=Computer.Status.REPAIR).order_by("number")
    if request.method == "POST" and form.is_valid():
        try:
            action = seat_client_on_computer(request.user, form.cleaned_data["computer"], form.cleaned_data["tariff"])
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, "Вы пересели за другой компьютер." if action == "moved" else "Вы сели за компьютер.")
            return redirect("profile")
    return render(request, "form.html", {"form": form, "title": "Выбрать компьютер", "button": "Сесть / пересесть"})

@login_required
def profile(request):
    active_session = request.user.game_sessions.filter(ended_at__isnull=True).select_related("computer", "tariff").first()
    return render(request, "profile.html", {"active_session": active_session, "bookings": request.user.bookings.all()[:5], "sessions": request.user.game_sessions.select_related("computer", "tariff")[:10], "transactions": request.user.transactions.all()[:10]})
def error_404(request, exception): return render(request, "404.html", status=404)
