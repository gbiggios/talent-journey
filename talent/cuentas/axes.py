"""Integración con django-axes: bloqueo por intentos fallidos (spec 002, research R4)."""

from django.shortcuts import render


def correo_normalizado(request, credentials):
    """axes cuenta los intentos por el correo normalizado (mayúsculas y espacios no evaden el límite)."""
    correo = (credentials or {}).get("username") or request.POST.get("username", "")
    return correo.strip().lower()


def respuesta_bloqueo(request, credentials, *args, **kwargs):
    return render(request, "cuentas/bloqueado.html", status=429)
