from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Prompt


class PromptForm(forms.ModelForm):
    class Meta:
        model = Prompt
        fields = ["title", "category", "body"]
        labels = {"title": "Judul", "category": "Kategori (opsional)", "body": "Prompt"}


class AccountForm(forms.Form):
    username = forms.CharField(
        label="Nama pengguna",
        max_length=150,
        validators=User._meta.get_field("username").validators,
    )
    email = forms.EmailField(label="Email", required=False)
    password = forms.CharField(
        label="Kata sandi baru", required=False, strip=False, widget=forms.PasswordInput
    )
    role = forms.ChoiceField(
        label="Peran", choices=[("member", "Anggota"), ("admin", "Admin")]
    )
    active = forms.BooleanField(label="Akun aktif", required=False, initial=True)

    def __init__(self, *args, account=None, **kwargs):
        self.account = account
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        users = (
            User.objects.exclude(pk=self.account.pk)
            if self.account
            else User.objects.all()
        )
        for key in ("username", "email"):
            if data.get(key) and users.filter(**{key + "__iexact": data[key]}).exists():
                self.add_error(key, "Sudah digunakan.")
        if not data.get("password") and not self.account:
            self.add_error("password", "Masukkan kata sandi.")
        if data.get("password"):
            try:
                validate_password(
                    data["password"],
                    User(
                        username=data.get("username", ""), email=data.get("email", "")
                    ),
                )
            except ValidationError as error:
                self.add_error("password", error)
        return data

    def save(self):
        data = self.cleaned_data
        user = self.account or User()
        user.username = data["username"]
        user.email = data["email"]
        user.is_staff = user.is_superuser = data["role"] == "admin"
        user.is_active = data["active"]
        if data["password"]:
            user.set_password(data["password"])
        user.save()
        return user
