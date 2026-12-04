from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(f"{settings.ADMIN_URL}/", admin.site.urls),
    path("", include("talent.cuentas.urls")),
    path("", include("talent.colegios.urls")),
    path("salas/", include("talent.catalogos.urls")),
    path("personas/", include("talent.colegios.personas")),
]

handler403 = "talent.core.views.error_403"
handler404 = "talent.core.views.error_404"
handler500 = "talent.core.views.error_500"
