from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Booking, Computer, Game, GameSession, Product, Tariff, User

class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values(): field.widget.attrs["class"] = "form-control"

class RegisterForm(StyledFormMixin, UserCreationForm):
    class Meta: model = User; fields = ("username", "first_name", "last_name", "email", "phone", "password1", "password2")

class StaffForm(StyledFormMixin, UserCreationForm):
    class Meta: model = User; fields = ("username", "first_name", "last_name", "email", "phone", "role", "password1", "password2")
    def clean_role(self):
        role = self.cleaned_data["role"]
        if role not in (User.Role.ADMIN, User.Role.EMPLOYEE): raise forms.ValidationError("Выберите роль сотрудника.")
        return role

class AdminUserCreationForm(StyledFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = (
            "username", "first_name", "last_name", "email", "phone",
            "role", "balance", "is_blocked", "password1", "password2",
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = user.role in (User.Role.ADMIN, User.Role.EMPLOYEE)
        user.is_superuser = user.role == User.Role.ADMIN
        if commit:
            user.save()
        return user

class ComputerForm(StyledFormMixin, forms.ModelForm):
    class Meta: model = Computer; fields = "__all__"

class TariffForm(StyledFormMixin, forms.ModelForm):
    class Meta: model = Tariff; fields = "__all__"

class GameForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Game
        fields = "__all__"
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "executable_path": forms.TextInput(attrs={"placeholder": r"C:\Games\Game\game.exe"}),
        }
    computers = forms.ModelMultipleChoiceField(queryset=Computer.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"class": "form-select", "size": 8}))

class ProductForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "description", "photo", "price", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

class BookingForm(StyledFormMixin, forms.ModelForm):
    start_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    end_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    class Meta: model = Booking; fields = ("client", "computer", "start_at", "end_at")

class SeatClientForm(StyledFormMixin, forms.Form):
    client = forms.ModelChoiceField(queryset=User.objects.none(), label="Клиент")
    computer = forms.ModelChoiceField(queryset=Computer.objects.none(), label="Компьютер")
    tariff = forms.ModelChoiceField(queryset=Tariff.objects.none(), label="Тариф")

    def __init__(self, *args, client=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fixed_client = client
        self.fields["client"].queryset = User.objects.filter(role=User.Role.CLIENT, is_blocked=False).order_by("username")
        self.fields["computer"].queryset = Computer.objects.exclude(status=Computer.Status.REPAIR).order_by("number")
        self.fields["tariff"].queryset = Tariff.objects.filter(is_active=True).order_by("zone", "name")
        if client:
            active = GameSession.objects.filter(client=client, ended_at__isnull=True).first()
            computer_ids = list(Computer.objects.filter(status=Computer.Status.FREE).values_list("id", flat=True))
            if active:
                computer_ids.append(active.computer_id)
            self.fields["computer"].queryset = Computer.objects.filter(id__in=computer_ids).order_by("number")
            self.fields["client"].initial = client
            self.fields["client"].widget = forms.HiddenInput()

    def clean_client(self):
        return self.fixed_client or self.cleaned_data["client"]

    def clean(self):
        cleaned = super().clean()
        computer = cleaned.get("computer")
        tariff = cleaned.get("tariff")
        if computer and tariff and computer.zone != tariff.zone:
            raise forms.ValidationError("Тариф должен соответствовать зоне выбранного компьютера.")
        return cleaned
