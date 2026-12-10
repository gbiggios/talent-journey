from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm

from talent.colegios.models import Membresia


class RecuperarClaveForm(PasswordResetForm):
    """Como el de Django, pero incluye cuentas activas sin clave con una membresía vigente.

    Son los docentes importados de la v1 (spec 007, D51): no tienen clave y entran restableciéndola. Django
    las excluye porque suelen ser cuentas de SSO; aquí no hay SSO y las cuentas vaciadas (D56) quedan
    inactivas.
    """

    def get_users(self, email):
        cuentas = get_user_model()._default_manager.filter(email__iexact=email.strip(), is_active=True)
        for usuario in cuentas:
            if usuario.has_usable_password() or Membresia.objects.vigentes().filter(usuario=usuario).exists():
                yield usuario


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


class CodigoForm(forms.Form):
    codigo = forms.CharField(
        label="Código",
        max_length=20,
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "inputmode": "text", "autofocus": True}
        ),
        error_messages={"required": "Escribe el código."},
    )


class AltaInvitadoForm(forms.Form):
    """Alta de una cuenta nueva desde una invitación: la persona elige su nombre y su contraseña (A-20)."""

    nombre = forms.CharField(
        label="Tu nombre", max_length=120, error_messages={"required": "Escribe tu nombre."}
    )
    clave1 = forms.CharField(
        label="Contraseña", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )
    clave2 = forms.CharField(
        label="Repite la contraseña", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"})
    )

    def __init__(self, *args, email, **kwargs):
        self.email = email
        super().__init__(*args, **kwargs)

    def clean_nombre(self):
        nombre = " ".join(self.cleaned_data["nombre"].split())
        if not nombre:
            raise forms.ValidationError("Escribe tu nombre.")
        return nombre

    def clean(self):
        datos = super().clean()
        clave1, clave2 = datos.get("clave1"), datos.get("clave2")
        if clave1 and clave2 and clave1 != clave2:
            self.add_error("clave2", "Las contraseñas no coinciden.")
        elif clave1:
            Usuario = get_user_model()
            provisorio = Usuario(email=self.email, nombre=datos.get("nombre", ""))
            try:
                password_validation.validate_password(clave1, provisorio)
            except forms.ValidationError as error:
                self.add_error("clave1", error)
        return datos


class ClaveInvitadoForm(forms.Form):
    """Cuenta existente: confirma su contraseña para aceptar la invitación."""

    clave = forms.CharField(
        label="Tu contraseña actual", widget=forms.PasswordInput(attrs={"autocomplete": "current-password"})
    )
