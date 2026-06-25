from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from club.models import Booking, Computer, Game, Tariff, Transaction, User

class Command(BaseCommand):
    help = "Создаёт демонстрационные данные NEXUS Club"
    def handle(self, *args, **kwargs):
        admin, _ = User.objects.get_or_create(username="admin", defaults={"first_name": "Алексей", "last_name": "Администратор", "email": "admin@nexus.local", "role": User.Role.ADMIN, "is_staff": True, "is_superuser": True})
        admin.set_password("admin123"); admin.save()
        employee, _ = User.objects.get_or_create(username="operator", defaults={"first_name": "Данияр", "role": User.Role.EMPLOYEE, "is_staff": True}); employee.set_password("operator123"); employee.save()
        clients = []
        for i, name in enumerate(["Арман", "Диана", "Илья", "Алина"], 1):
            u, _ = User.objects.get_or_create(username=f"client{i}", defaults={"first_name": name, "role": User.Role.CLIENT, "phone": f"+7 700 000 0{i}0{i}", "balance": Decimal(3000 + i*500)})
            u.set_password("client123"); u.save(); clients.append(u)
        specs = {"standard": ("Intel Core i5-13400F", "RTX 4060", "16 GB", "AOC 24\" 165Hz"), "vip": ("Intel Core i7-14700F", "RTX 4070 Super", "32 GB", "ASUS 27\" 240Hz"), "bootcamp": ("AMD Ryzen 7 7800X3D", "RTX 4080", "32 GB", "ZOWIE 24\" 360Hz")}
        for i in range(1, 19):
            zone = "standard" if i <= 10 else "vip" if i <= 15 else "bootcamp"; cpu, gpu, ram, monitor = specs[zone]
            Computer.objects.get_or_create(number=i, defaults={"zone": zone, "status": "repair" if i == 18 else "free", "cpu": cpu, "gpu": gpu, "ram": ram, "monitor": monitor})
        prices = [("Standard Day", "standard", "day", 800), ("Standard Night", "standard", "night", 600), ("VIP Pro", "vip", "day", 1400), ("VIP Night", "vip", "night", 1000), ("Bootcamp Team", "bootcamp", "package", 2000)]
        for name, zone, kind, price in prices: Tariff.objects.get_or_create(name=name, defaults={"zone": zone, "kind": kind, "price_per_hour": price})
        for name, cat in [("Counter-Strike 2", "Шутер"), ("Dota 2", "MOBA"), ("Valorant", "Шутер"), ("EA Sports FC 26", "Спорт"), ("Fortnite", "Battle Royale")]:
            game, _ = Game.objects.get_or_create(name=name, defaults={"category": cat}); game.computers.set(Computer.objects.all())
        now = timezone.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)
        for i, client in enumerate(clients[:3]): Booking.objects.get_or_create(client=client, computer=Computer.objects.get(number=i+1), start_at=now+timedelta(hours=i), defaults={"end_at": now+timedelta(hours=i+2)})
        for i, client in enumerate(clients): Transaction.objects.get_or_create(client=client, amount=Decimal(2000+i*500), kind=Transaction.Kind.TOPUP, description="Демонстрационное пополнение")
        self.stdout.write(self.style.SUCCESS("Демоданные готовы. admin/admin123, operator/operator123, client1/client123"))
