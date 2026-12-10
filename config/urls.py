from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(f"{settings.ADMIN_URL}/", admin.site.urls),
    path("", include("talent.cuentas.urls")),
    path("", include("talent.colegios.urls")),
    path("salas/", include("talent.catalogos.urls")),
    path("personas/", include("talent.colegios.personas")),
    path("anios/", include("talent.catalogos.anios")),
    path("estudiantes/carga/", include("talent.catalogos.carga")),
    path("estudiantes/", include("talent.catalogos.estudiantes")),
    path("talleres/", include("talent.catalogos.talleres")),
    path("mis-talleres/", include("talent.catalogos.mis_talleres")),
    path("calendario/", include("talent.clases.calendario")),
    path("clases/", include("talent.clases.clases")),
    path("planificaciones/", include("talent.clases.planificaciones")),
    path("reportes/", include("talent.reportes.views")),
    path("privacidad/", include("talent.privacidad.views")),
]

handler403 = "talent.core.views.error_403"
handler404 = "talent.core.views.error_404"
handler500 = "talent.core.views.error_500"
