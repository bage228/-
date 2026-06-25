from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Администратор"
        EMPLOYEE = "employee", "Сотрудник"
        CLIENT = "client", "Клиент"
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.CLIENT, verbose_name="Роль")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Баланс")
    is_blocked = models.BooleanField(default=False, verbose_name="Заблокирован")
    def __str__(self): return self.get_full_name() or self.username

class Computer(models.Model):
    class Zone(models.TextChoices):
        STANDARD = "standard", "Standard"
        VIP = "vip", "VIP"
        BOOTCAMP = "bootcamp", "Bootcamp"
    class Status(models.TextChoices):
        FREE = "free", "Свободен"
        BUSY = "busy", "Занят"
        RESERVED = "reserved", "Забронирован"
        REPAIR = "repair", "На ремонте"
    number = models.PositiveIntegerField(unique=True, verbose_name="Номер")
    zone = models.CharField(max_length=12, choices=Zone.choices, verbose_name="Зона")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.FREE, verbose_name="Статус")
    cpu = models.CharField(max_length=120, verbose_name="Процессор")
    gpu = models.CharField(max_length=120, verbose_name="Видеокарта")
    ram = models.CharField(max_length=50, verbose_name="ОЗУ")
    monitor = models.CharField(max_length=120, verbose_name="Монитор")
    def __str__(self): return f"PC-{self.number:02d} / {self.get_zone_display()}"
    class Meta: ordering = ["number"]; verbose_name = "Компьютер"; verbose_name_plural = "Компьютеры"

class Tariff(models.Model):
    class Kind(models.TextChoices):
        DAY = "day", "Дневной"
        NIGHT = "night", "Ночной"
        PACKAGE = "package", "Пакетный"
    name = models.CharField(max_length=100, verbose_name="Название")
    zone = models.CharField(max_length=12, choices=Computer.Zone.choices, verbose_name="Зона")
    kind = models.CharField(max_length=12, choices=Kind.choices, verbose_name="Тип")
    price_per_hour = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена за час")
    package_hours = models.PositiveIntegerField(default=1, verbose_name="Часов в пакете")
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    def __str__(self): return f"{self.name} — {self.price_per_hour} ₸"
    class Meta: verbose_name = "Тариф"; verbose_name_plural = "Тарифы"

class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активна"
        COMPLETED = "completed", "Завершена"
        CANCELLED = "cancelled", "Отменена"
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings", limit_choices_to={"role": User.Role.CLIENT})
    computer = models.ForeignKey(Computer, on_delete=models.PROTECT, related_name="bookings")
    start_at = models.DateTimeField(verbose_name="Начало")
    end_at = models.DateTimeField(verbose_name="Окончание")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    def clean(self):
        if self.start_at and self.end_at and self.end_at <= self.start_at: raise ValidationError("Окончание должно быть позже начала.")
        overlap = Booking.objects.filter(computer=self.computer, status=self.Status.ACTIVE, start_at__lt=self.end_at, end_at__gt=self.start_at)
        if self.pk: overlap = overlap.exclude(pk=self.pk)
        if overlap.exists(): raise ValidationError("Компьютер уже забронирован на это время.")
    def __str__(self): return f"{self.client} — {self.computer}"
    class Meta: ordering = ["-start_at"]; verbose_name = "Бронирование"; verbose_name_plural = "Бронирования"

class GameSession(models.Model):
    client = models.ForeignKey(User, on_delete=models.PROTECT, related_name="game_sessions")
    computer = models.ForeignKey(Computer, on_delete=models.PROTECT, related_name="game_sessions")
    tariff = models.ForeignKey(Tariff, on_delete=models.PROTECT)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    @property
    def duration_minutes(self):
        end = self.ended_at or timezone.now()
        return max(0, int((end - self.started_at).total_seconds() // 60))
    def calculate_cost(self): return (Decimal(self.duration_minutes) / Decimal(60) * self.tariff.price_per_hour).quantize(Decimal("0.01"))
    class Meta: ordering = ["-started_at"]; verbose_name = "Игровая сессия"; verbose_name_plural = "Игровые сессии"

class Transaction(models.Model):
    class Kind(models.TextChoices):
        TOPUP = "topup", "Пополнение"
        SESSION = "session", "Оплата сессии"
        SHOP = "shop", "Покупка в магазине"
        REFUND = "refund", "Возврат"
    client = models.ForeignKey(User, on_delete=models.PROTECT, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Пополнение: плюс, списание: минус")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]; verbose_name = "Операция"; verbose_name_plural = "Финансы"

class Game(models.Model):
    name = models.CharField(max_length=120, unique=True)
    category = models.CharField(max_length=80)
    description = models.TextField(blank=True, verbose_name="Описание")
    photo = models.FileField(upload_to="games/", blank=True, verbose_name="Фото")
    executable_path = models.CharField(max_length=500, blank=True, verbose_name="Путь к игре")
    computers = models.ManyToManyField(Computer, related_name="games", blank=True)
    is_active = models.BooleanField(default=True)
    def __str__(self): return self.name
    class Meta: verbose_name = "Игра"; verbose_name_plural = "Игры"

class Product(models.Model):
    name = models.CharField(max_length=120, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    photo = models.FileField(upload_to="products/", blank=True, verbose_name="Фото")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    is_active = models.BooleanField(default=True, verbose_name="Доступен")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
    class Meta:
        ordering = ["name"]
        verbose_name = "Товар"
        verbose_name_plural = "Товары"

class Purchase(models.Model):
    client = models.ForeignKey(User, on_delete=models.PROTECT, related_name="purchases")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="purchases")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.client} · {self.product}"
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Покупка"
        verbose_name_plural = "Покупки"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=120)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]

class StaffAction(models.Model):
    employee = models.ForeignKey(User, on_delete=models.PROTECT, related_name="actions")
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]
