"""Mis talleres: lo que ve el docente (spec 003, US5).

Solo sus talleres y, de sus inscritos, nombre y curso.
"""

from django.http import Http404
from django.shortcuts import render
from django.urls import path

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.colegios.permisos import obtener_del_colegio_o_404, requiere_rol

from .models import Taller
from .services.anios import anio_activo


@requiere_rol()
def lista(request):
    anio = anio_activo()
    talleres = (
        Taller.objects.filter(anio=anio, activo=True, docente__usuario=request.user)
        .select_related("sala")
        .prefetch_related("bloques")
        if anio
        else []
    )
    return render(request, "catalogos/mis_talleres/lista.html", {"anio": anio, "talleres": talleres})


@requiere_rol()
def detalle(request, pk):
    taller = obtener_del_colegio_o_404(request, Taller, pk)
    if taller.docente.usuario_id != request.user.pk:  # taller ajeno del mismo colegio: como si no existiera
        registrar_evento(
            Evento.Accion.ACCESO_ROL_DENEGADO,
            request=request,
            recurso=taller,
            resultado=Evento.Resultado.DENEGADO,
        )
        raise Http404
    # Solo nombre y curso: el docente no necesita RUT ni correo (minimización, plan §3).
    inscritos = (
        taller.inscripciones.filter(activa=True, estudiante__activo=True)
        .order_by("estudiante__apellidos", "estudiante__nombres")
        .values("estudiante__nombres", "estudiante__apellidos", "estudiante__curso")
    )
    return render(request, "catalogos/mis_talleres/detalle.html", {"taller": taller, "inscritos": inscritos})


app_name = "mis_talleres"
urlpatterns = [
    path("", lista, name="lista"),
    path("<uuid:pk>/", detalle, name="detalle"),
]
