from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"), path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"), path("dashboard/", views.dashboard, name="dashboard"), path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("computers/", views.computers, name="computers"), path("computers/add/", views.edit_computer, name="computer_add"),
    path("computers/<int:pk>/edit/", views.edit_computer, name="computer_edit"), path("computers/<int:pk>/delete/", views.delete_computer, name="computer_delete"),
    path("bookings/", views.bookings, name="bookings"), path("bookings/add/", views.add_booking, name="booking_add"),
    path("bookings/<int:pk>/cancel/", views.cancel_booking, name="booking_cancel"),
    path("sessions/", views.sessions, name="sessions"), path("sessions/seat/", views.seat_client, name="seat_client"), path("sessions/start/<int:computer_id>/", views.start_session, name="session_start"),
    path("sessions/<int:pk>/finish/", views.finish_session, name="session_finish"),
    path("tariffs/", views.tariffs, name="tariffs"), path("tariffs/add/", views.edit_tariff, name="tariff_add"), path("tariffs/<int:pk>/edit/", views.edit_tariff, name="tariff_edit"),
    path("clients/", views.clients, name="clients"), path("users/add/", views.add_user, name="user_add"), path("clients/<int:pk>/toggle/", views.toggle_client, name="client_toggle"),
    path("staff/", views.staff, name="staff"), path("staff/add/", views.add_staff, name="staff_add"), path("games/", views.games, name="games"), path("games/add/", views.edit_game, name="game_add"), path("games/<int:pk>/edit/", views.edit_game, name="game_edit"),
    path("library/", views.game_library, name="game_library"), path("library/<int:pk>/play/", views.play_game, name="game_play"),
    path("shop/", views.shop, name="shop"), path("products/", views.products, name="products"), path("shop/add/", views.edit_product, name="product_add"), path("shop/<int:pk>/edit/", views.edit_product, name="product_edit"), path("shop/<int:pk>/buy/", views.buy_product, name="product_buy"),
    path("finance/", views.finance, name="finance"), path("clients/<int:pk>/topup/", views.topup, name="topup"),
    path("reports/", views.reports, name="reports"), path("reports/export/", views.export_report, name="export_report"), path("profile/", views.profile, name="profile"), path("profile/seat/", views.client_seat, name="client_seat"),
]
