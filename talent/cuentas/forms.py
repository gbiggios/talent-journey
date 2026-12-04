from django import forms
from django.contrib.auth.forms import AuthenticationForm

from talent.colegios.models import Membresia


class EntrarForm(AuthenticationForm):
    username = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={"autofocus": True}))

    error_messages = {
        # Mismo mensaje exista o no la cuenta (no revela qué correos están registrados).
        "invalid_login": "Correo o contraseña incorrectos.",
        "inactive": "Correo o contraseña incorrectos.",
        "sin_colegio": "Tu cuenta no tiene acceso a ningún colegio activo. Contacta a tu colegio.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not Membresia.objects.vigentes().filter(usuario=user).exists():
            raise forms.ValidationError(self.error_messages["sin_colegio"], code="sin_colegio")
