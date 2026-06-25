from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Booking, Computer, Game, GameSession, Notification, Product, Purchase, StaffAction, Tariff, Transaction, User

@admin.register(User)
class ClubUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Клуб", {"fields": ("role", "phone", "balance", "is_blocked")}),)
    list_display = ("username", "first_name", "role", "balance", "is_blocked", "is_active")

@admin.register(Computer)
class ComputerAdmin(admin.ModelAdmin): list_display = ("number", "zone", "status", "cpu", "gpu"); list_filter = ("zone", "status")
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin): list_display = ("client", "computer", "start_at", "end_at", "status"); list_filter = ("status",)
@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin): list_display = ("name", "zone", "kind", "price_per_hour", "is_active")
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "is_active", "created_at")
    list_filter = ("is_active",)

@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("client", "product", "price", "created_at")

admin.site.register([GameSession, Transaction, Game, Notification, StaffAction])
admin.site.unregister(Game)

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "is_active", "executable_path")
    list_filter = ("category", "is_active")
admin.site.site_header = "NEXUS Club — управление"
admin.site.site_title = "NEXUS Admin"
