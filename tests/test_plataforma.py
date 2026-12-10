"""US5–US7 · Panel de plataforma, configuración, listas y claves (spec 009, FR-010 a FR-013)."""

from django.core import mail
from django.urls import reverse

from talent.auditoria.models import Evento
from talent.colegios.models import Membresia

from .conftest import DOCENTE, crear_usuario, entrar
from .fabricas import crear_anio, crear_estudiante, crear_taller, inscribir

# --- US5: panel de plataforma -------------------------------------------------------------------------------


def test_el_operador_ve_el_uso_sin_datos_de_estudiantes(cliente, operador, colegio_a, colegio_b):
    crear_estudiante(colegio_a, nombres="Martina")
    crear_estudiante(colegio_a, nombres="Tomás")
    crear_taller(colegio_a, anio=crear_anio(colegio_a))
    entrar(cliente, operador)
    html = cliente.get(reverse("admin:colegios_colegio_changelist")).content.decode()
    assert "2 / 1000" in html and "1 / 50" in html and "Aceptado" in html
    assert "Martina" not in html and "Tomás" not in html
    formulario = cliente.get(reverse("admin:colegios_colegio_change", args=[colegio_a.pk])).content.decode()
    assert 'value="eliminado"' not in formulario and "Iniciar modo soporte" in formulario


# --- US6: configuración -------------------------------------------------------------------------------------


def test_el_umbral_del_colegio(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("colegios:configuracion"), {"umbral_alerta": 80}, follow=True)
    assert "Umbral de alerta actualizado a 80 %." in respuesta.content.decode()
    assert Evento.objects.get(accion=Evento.Accion.CONFIGURACION_CAMBIADA).detalle == {
        "campo": "umbral_alerta",
        "antes": 75,
        "despues": 80,
    }
    assert cliente.get(reverse("reportes:general")).context["umbral"] == 80
    assert cliente.get(reverse("reportes:general"), {"umbral": 60}).context["umbral"] == 60
    assert (
        "Máximo 100 %."
        in cliente.enviar(reverse("colegios:configuracion"), {"umbral_alerta": 101}).content.decode()
    )


# --- US7: listas --------------------------------------------------------------------------------------------


def test_talleres_buscar_filtrar_paginar_y_cupo(cliente, admin_a, colegio_a):
    anio = crear_anio(colegio_a)
    for i in range(30):
        crear_taller(colegio_a, anio=anio, nombre=f"Orquesta {i:02d}")
    lleno = crear_taller(colegio_a, anio=anio, nombre="Coro", cupo=1)
    inscribir(lleno, crear_estudiante(colegio_a))
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("talleres:lista"), {"q": "orq"})
    pagina = respuesta.context["pagina"]
    assert pagina.paginator.count == 30 and len(pagina.object_list) == 25
    assert "?q=orq&amp;estado=todos&amp;page=2" in respuesta.content.decode()
    html = cliente.get(reverse("talleres:lista"), {"q": "coro"}).content.decode()
    assert "1 de 1" in html and "Lleno" in html
    assert (
        cliente.get(reverse("talleres:lista"), {"estado": "inactivos"}).context["pagina"].paginator.count == 0
    )


def test_personas_buscar_y_paginar(cliente, admin_a, colegio_a):
    for i in range(30):
        crear_usuario(f"monitor{i:02d}@ejemplo.cl", f"Monitor {i:02d}", (colegio_a, DOCENTE))
    entrar(cliente, admin_a)
    respuesta = cliente.get(reverse("personas:lista"), {"q": "monitor"})
    assert respuesta.context["pagina"].paginator.count == 30
    assert "?q=monitor&amp;page=2" in respuesta.content.decode()
    assert cliente.get(reverse("personas:lista"), {"q": "monitor 07"}).context["pagina"].paginator.count == 1


# --- US7: claves --------------------------------------------------------------------------------------------


def test_enviar_el_enlace_de_clave(cliente, admin_a, docente_a, colegio_a):
    entrar(cliente, admin_a)
    membresia = Membresia.objects.get(usuario=docente_a)
    respuesta = cliente.enviar(reverse("personas:enlace_clave", kwargs={"pk": membresia.pk}), follow=True)
    assert "Enviamos a docente.a@ejemplo.cl" in respuesta.content.decode()
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["docente.a@ejemplo.cl"]
    assert "/clave/recuperar/" in mail.outbox[0].body
    evento = Evento.objects.get(accion=Evento.Accion.CLAVE_ENLACE_ENVIADO)
    assert evento.recurso_id == str(membresia.pk)
    propia = Membresia.objects.get(usuario=admin_a)
    cliente.enviar(reverse("personas:enlace_clave", kwargs={"pk": propia.pk}))
    assert len(mail.outbox) == 1


def test_recuperar_la_clave_de_una_cuenta_sin_clave(cliente, colegio_a):
    importado = crear_usuario("importado@ejemplo.cl", "Importado", (colegio_a, DOCENTE))
    importado.set_unusable_password()
    importado.save()
    sin_colegio = crear_usuario("suelto@ejemplo.cl", "Suelto")
    sin_colegio.set_unusable_password()
    sin_colegio.save()
    for correo in ("importado@ejemplo.cl", "suelto@ejemplo.cl"):
        cliente.enviar(reverse("cuentas:recuperar"), {"email": correo})
    assert [m.to for m in mail.outbox] == [["importado@ejemplo.cl"]]
