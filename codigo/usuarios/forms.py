"""Formularios del módulo de usuarios (autenticación y gestión de cuentas)."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Usuario


class LoginForm(AuthenticationForm):
    """Formulario de inicio de sesión (RF-19).

    Usuario o correo + contraseña. Sin cuentas de demostración (regla de estilo).
    """
    username = forms.EmailField(
        label="Usuario o correo",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "correo@imm-sjr.gob.mx",
            "autocomplete": "username",
        }),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
        }),
    )

    error_messages = {
        "invalid_login": (
            "Correo electrónico o contraseña incorrectos, o su cuenta se encuentra inactiva. Verifique sus datos o comuníquese con Dirección / Coordinación."
        ),
        "inactive": (
            "Su cuenta se encuentra inactiva. Comuníquese con Dirección / Coordinación."
        )
    }


class UsuarioForm(forms.ModelForm):
    """Formulario para crear/editar cuentas de personal (RF-18, solo Dirección)."""

    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=False,
        help_text="Déjelo en blanco para mantener la contraseña actual.",
    )

    AREAS_CHOICES = [
        ("Recepción", "Recepción"),
        ("Trabajo Social", "Trabajo Social"),
        ("Psicología", "Psicología"),
        ("Asesoría Jurídica", "Asesoría Jurídica"),
        ("Personal de canalizaciones", "Personal de canalizaciones"),
        ("Dirección", "Dirección"),
    ]

    tipo_area = forms.ChoiceField(
        label="Rol / Área",
        choices=AREAS_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
        required=True,
    )

    class Meta:
        model = Usuario
        fields = [
            "nombre_empleado",
            "email",
            "password",
            "tipo_area",
            "estado_cuenta",
        ]
        widgets = {
            "nombre_empleado": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "estado_cuenta": forms.Select(attrs={"class": "form-select"}),
        }

    def save(self, commit=True):
        usuario = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            usuario.set_password(password)
        if commit:
            usuario.save()
        return usuario