"""Mis talleres: lo que ve el docente (spec 003, US5).

Solo sus talleres y, de sus inscritos, nombre y curso.
"""

from datetime import timedelta

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import render
from django.urls import path
from django.utils import timezone

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.clases.services.clases import con_estado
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
        taller.inscripciones.filter(activa=True, estudiante__activo=True, estudiante__bloqueado=False)
        .order_by("estudiante__apellidos", "estudiante__nombres")
        .values("estudiante__nombres", "estudiante__apellidos", "estudiante__curso")
    )
    # Las clases hasta una semana adelante, de la más nueva a la más antigua (A-44).
    hasta = timezone.localdate() + timedelta(days=7)
    clases = con_estado(taller.clases.filter(fecha__lte=hasta).order_by("-fecha", "-inicio"))
    pagina = Paginator(clases, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "catalogos/mis_talleres/detalle.html",
        {"taller": taller, "inscritos": inscritos, "clases": pagina},
    )


app_name = "mis_talleres"
urlpatterns = [
    path("", lista, name="lista"),
    path("<uuid:pk>/", detalle, name="detalle"),
]
