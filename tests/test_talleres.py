"""US3 · Talleres con horario (FR-011–FR-015, FR-019)."""

from django.urls import reverse

from talent.auditoria.models import Evento
from talent.catalogos.models import BloqueHorario, Sala, Taller
from talent.colegios.contexto import en_colegio
from talent.colegios.models import Membresia

from .conftest import crear_sala, entrar
from .fabricas import crear_anio, crear_estudiante, crear_taller, docente_de, inscribir


def _membresia(usuario, colegio):
    return Membresia.objects.get(usuario=usuario, colegio=colegio)


def _bloques(taller):
    with en_colegio(taller.colegio):
        return [
            (b.dia, f"{b.inicio:%H:%M}", f"{b.fin:%H:%M}")
            for b in BloqueHorario.objects.filter(taller=taller)
        ]


def _agregar(cliente, taller, dia, inicio, fin):
    url = reverse("talleres:agregar_bloque", kwargs={"pk": taller.pk})
    return cliente.enviar(url, {"dia": dia, "inicio": inicio, "fin": fin}, follow=True)


def test_crear_taller_y_agregar_horario(cliente, admin_a, docente_a, colegio_a):
    crear_anio(colegio_a)
    sala = crear_sala(colegio_a, "Sala de Música")
    entrar(cliente, admin_a)
    datos = {
        "nombre": "Orquesta",
        "objetivo": "Tocar en conjunto",
        "cupo": 20,
        "sala": sala.pk,
        "docente": _membresia(docente_a, colegio_a).pk,
    }
    respuesta = cliente.enviar(reverse("talleres:nuevo"), datos, follow=True)
    assert "Taller «Orquesta» creado" in respuesta.content.decode()
    with en_colegio(colegio_a):
        taller = Taller.objects.get()
    _agregar(cliente, taller, 1, "16:00", "17:30")
    _agregar(cliente, taller, 3, "16:00", "17:30")
    assert _bloques(taller) == [(1, "16:00", "17:30"), (3, "16:00", "17:30")]
    assert Evento.objects.filter(accion=Evento.Accion.HORARIO_AGREGADO).count() == 2


def test_objetivo_obligatorio_y_nombre_unico_por_anio(cliente, admin_a, docente_a, colegio_a):
    crear_anio(colegio_a)
    crear_taller(colegio_a, nombre="Orquesta")
    sala = crear_sala(colegio_a, "Sala B")
    entrar(cliente, admin_a)
    base = {
        "nombre": "orquesta ",
        "objetivo": "",
        "sala": sala.pk,
        "docente": _membresia(docente_a, colegio_a).pk,
    }
    sin_objetivo = cliente.enviar(reverse("talleres:nuevo"), base).content.decode()
    assert "Escribe el objetivo general" in sin_objetivo
    duplicado = cliente.enviar(reverse("talleres:nuevo"), {**base, "objetivo": "x"}).content.decode()
    assert "Ya existe un taller con ese nombre en este año." in duplicado


def test_bloque_con_fin_antes_del_inicio(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    entrar(cliente, admin_a)
    assert "posterior a la de inicio" in _agregar(cliente, taller, 1, "17:00", "16:00").content.decode()
    assert _bloques(taller) == []


def test_choque_de_sala_nombra_el_taller(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    sala = crear_sala(colegio_a, "Sala de Música")
    crear_taller(colegio_a, nombre="Coro", sala=sala, bloques=[(1, "16:00", "17:00")])
    orquesta = crear_taller(colegio_a, nombre="Orquesta", sala=sala)
    entrar(cliente, admin_a)
    html = _agregar(cliente, orquesta, 1, "16:30", "17:30").content.decode()
    assert "La sala «Sala de Música» ya está ocupada" in html and "«Coro»" in html
    assert _bloques(orquesta) == []
    _agregar(cliente, orquesta, 1, "17:00", "18:00")  # solo se tocan: no chocan
    assert _bloques(orquesta) == [(1, "17:00", "18:00")]


def test_choque_de_docente(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    docente = docente_de(colegio_a)
    crear_taller(colegio_a, nombre="Ajedrez", docente=docente, bloques=[(2, "15:00", "16:00")])
    otro = crear_taller(colegio_a, nombre="Robótica", docente=docente)
    entrar(cliente, admin_a)
    html = _agregar(cliente, otro, 2, "15:30", "16:30").content.decode()
    assert "El docente ya dicta «Ajedrez»" in html


def test_cambiar_sala_a_una_ocupada_se_rechaza(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    ocupada = crear_sala(colegio_a, "Gimnasio")
    crear_taller(colegio_a, nombre="Básquetbol", sala=ocupada, bloques=[(4, "16:00", "17:00")])
    taller = crear_taller(colegio_a, nombre="Vóleibol", bloques=[(4, "16:00", "17:00")])
    entrar(cliente, admin_a)
    datos = {"nombre": "Vóleibol", "objetivo": "x", "sala": ocupada.pk, "docente": taller.docente_id}
    html = cliente.enviar(reverse("talleres:editar", kwargs={"pk": taller.pk}), datos).content.decode()
    assert "ya está ocupada" in html and "«Básquetbol»" in html


def test_cupo_no_baja_de_los_inscritos(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a, cupo=5)
    for _ in range(3):
        inscribir(taller, crear_estudiante(colegio_a))
    entrar(cliente, admin_a)
    datos = {
        "nombre": taller.nombre,
        "objetivo": "x",
        "cupo": 2,
        "sala": taller.sala_id,
        "docente": taller.docente_id,
    }
    html = cliente.enviar(reverse("talleres:editar", kwargs={"pk": taller.pk}), datos).content.decode()
    assert "no puede ser menor que los 3 inscritos" in html


def test_quitar_bloque(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a, bloques=[(1, "16:00", "17:00")])
    with en_colegio(colegio_a):
        bloque = BloqueHorario.objects.get(taller=taller)
    entrar(cliente, admin_a)
    cliente.enviar(reverse("talleres:quitar_bloque", kwargs={"pk": bloque.pk}))
    assert _bloques(taller) == []


def test_desactivar_y_reactivar(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    taller = crear_taller(colegio_a)
    entrar(cliente, admin_a)
    cliente.enviar(reverse("talleres:desactivar", kwargs={"pk": taller.pk}))
    taller.refresh_from_db()
    assert not taller.activo
    cliente.enviar(reverse("talleres:reactivar", kwargs={"pk": taller.pk}))
    taller.refresh_from_db()
    assert taller.activo


def test_reactivar_un_taller_que_ahora_choca_se_rechaza(cliente, admin_a, colegio_a):
    crear_anio(colegio_a)
    sala = crear_sala(colegio_a, "Taller")
    viejo = crear_taller(colegio_a, nombre="Viejo", sala=sala, bloques=[(5, "10:00", "11:00")])
    with en_colegio(colegio_a):
        Taller.objects.filter(pk=viejo.pk).update(activo=False)
    crear_taller(colegio_a, nombre="Nuevo", sala=sala, bloques=[(5, "10:00", "11:00")])
    entrar(cliente, admin_a)
    respuesta = cliente.enviar(reverse("talleres:reactivar", kwargs={"pk": viejo.pk}), follow=True)
    assert "«Nuevo»" in respuesta.content.decode()
    viejo.refresh_from_db()
    assert not viejo.activo


def test_solo_salas_y_personas_activas_como_opcion(cliente, admin_a, docente_a, colegio_a):
    crear_anio(colegio_a)
    crear_sala(colegio_a, "Sala Activa")
    inactiva = crear_sala(colegio_a, "Sala Cerrada")
    with en_colegio(colegio_a):
        Sala.objects.filter(pk=inactiva.pk).update(activa=False)
    Membresia.objects.filter(usuario=docente_a).update(activa=False)
    entrar(cliente, admin_a)
    html = cliente.get(reverse("talleres:nuevo")).content.decode()
    assert "Sala Activa" in html and "Sala Cerrada" not in html
    assert "Docente A" not in html and "Admin A" in html


def test_docente_no_gestiona_talleres(cliente, docente_a):
    entrar(cliente, docente_a)
    assert cliente.get(reverse("talleres:lista")).status_code == 403
