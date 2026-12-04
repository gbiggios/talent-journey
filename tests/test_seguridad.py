"""US5 · Mensajes y errores en español, y protecciones del navegador (FR-020–FR-023)."""

import re

from django.test import RequestFactory
from django.urls import reverse

from talent.core.views import error_500

from .conftest import entrar


def test_cabeceras_de_seguridad(cliente, db):
    respuesta = cliente.get(reverse("cuentas:entrar"))
    csp = respuesta.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert re.search(r"script-src 'self' 'nonce-[\w\-+/=]+'", csp)
    assert "unsafe-inline" not in csp and "unsafe-eval" not in csp
    assert "frame-ancestors 'none'" in csp and "object-src 'none'" in csp
    assert respuesta.headers["X-Frame-Options"] == "DENY"
    assert respuesta.headers["Referrer-Policy"] == "same-origin"
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
    assert "camera=()" in respuesta.headers["Permissions-Policy"]


def test_el_nonce_de_la_cabecera_es_el_de_los_scripts(cliente, db):
    respuesta = cliente.get(reverse("cuentas:entrar"))
    nonce = re.search(r"'nonce-([^']+)'", respuesta.headers["Content-Security-Policy"]).group(1)
    scripts = re.findall(r"<script[^>]*>", respuesta.content.decode())
    assert scripts and all(f'nonce="{nonce}"' in s for s in scripts)


def test_sin_estilos_ni_scripts_en_linea_ni_recursos_externos(cliente, admin_a, sala_a):
    entrar(cliente, admin_a)
    for url in (reverse("colegios:panel"), reverse("salas:lista"), reverse("salas:nueva")):
        html = cliente.get(url).content.decode()
        assert " style=" not in html
        assert re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html) is None  # ningún <script> sin src
        for recurso in re.findall(r'(?:src|href)="([^"]+)"', html):
            assert not recurso.startswith(("http://", "https://", "//")), recurso


def test_pagina_404_en_espanol(cliente, db):
    respuesta = cliente.get("/no-existe/")
    assert respuesta.status_code == 404
    assert "No encontramos lo que buscas" in respuesta.content.decode()


def test_pagina_403_en_espanol(cliente, docente_a):
    entrar(cliente, docente_a)
    respuesta = cliente.get(reverse("salas:lista"))
    assert respuesta.status_code == 403
    assert "No tienes permiso" in respuesta.content.decode()


def test_formulario_vencido_muestra_pagina_propia(cliente, admin_a):
    entrar(cliente, admin_a)
    respuesta = cliente.post(reverse("salas:nueva"), {"nombre": "Sin token"})
    assert respuesta.status_code == 403
    assert "El formulario venció" in respuesta.content.decode()


def test_error_interno_sin_detalles_tecnicos():
    respuesta = error_500(RequestFactory().get("/"))
    html = respuesta.content.decode()
    assert respuesta.status_code == 500
    assert "Algo salió mal" in html
    assert "Traceback" not in html and "Exception" not in html


def test_interfaz_en_espanol_y_hora_de_chile(settings):
    assert settings.LANGUAGE_CODE == "es-cl"
    assert settings.TIME_ZONE == "America/Santiago"
