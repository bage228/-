from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from .models import Booking, Computer, GameSession, Tariff, User

class ClubLogicTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("client", password="pass", role="client")
        self.pc = Computer.objects.create(number=1, zone="standard", cpu="CPU", gpu="GPU", ram="16 GB", monitor="165 Hz")
        self.tariff = Tariff.objects.create(name="Day", zone="standard", kind="day", price_per_hour=Decimal("600"))
    def test_session_cost(self):
        session = GameSession(client=self.user, computer=self.pc, tariff=self.tariff, started_at=timezone.now()-timedelta(minutes=90), ended_at=timezone.now())
        self.assertEqual(session.calculate_cost(), Decimal("900.00"))
    def test_booking_overlap_is_rejected(self):
        start = timezone.now()+timedelta(hours=1); Booking.objects.create(client=self.user, computer=self.pc, start_at=start, end_at=start+timedelta(hours=2))
        overlap = Booking(client=self.user, computer=self.pc, start_at=start+timedelta(minutes=30), end_at=start+timedelta(hours=3))
        with self.assertRaises(ValidationError): overlap.full_clean()
