"""Personas del colegio: membresías e invitaciones del colegio activo (spec 002, US5).

`Membresia` no hereda ColegioModel (el middleware la necesita para *establecer* el colegio
activo), así que aquí se acota explícitamente al colegio activo y un intento sobre otro colegio
responde 404 y queda auditado, igual que `obtener_del_colegio_o_404`.
"""

from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import path
from django.views.decorators.http import require_POST

from talent.auditoria.models import Evento
from talent.auditoria.services import registrar_evento
from talent.cuentas import invitaciones
from talent.cuentas.forms import RecuperarClaveForm
from talent.cuentas.models import DispositivoTOTP

from .models import Invitacion, Membresia
from .permisos import obtener_del_colegio_o_404, requiere_rol

ADMIN = Membresia.Rol.ADMIN_COLEGIO
POR_PAGINA = 25


class InvitarForm(forms.Form):
    email = forms.EmailField(
        label="Correo", error_messages={"required": "Escribe el correo.", "invalid": "Correo no válido."}
    )
    rol = forms.ChoiceField(label="Rol", choices=Membresia.Rol.choices, initial=Membresia.Rol.DOCENTE)


class NoPermitido(Exception):
    """La acción dejaría al colegio sin administración o afecta a la propia cuenta."""


# --- Servicio ---------------------------------------------------------------------------------------------


def membresias_del_colegio(request):
    return (
        Membresia.objects.filter(colegio=request.colegio)
        .select_related("usuario")
        .order_by("-activa", "usuario__nombre")
    )


def obtener_membresia_o_404(request, pk):
    membresia = membresias_del_colegio(request).filter(pk=pk).first()
    if membresia is None:
        if Membresia.objects.filter(pk=pk).exists():
            registrar_evento(
                Evento.Accion.ACCESO_OTRO_COLEGIO_DENEGADO,
                request=request,
                recurso_tipo="membresia",
                recurso_id=str(pk),
                resultado=Evento.Resultado.DENEGADO,
            )
        raise Http404
    return membresia


def cambiar_estado(request, membresia, activa):
    if membresia.activa == activa:
        return
    if not activa:
        if membresia.usuario_id == request.user.pk:
            raise NoPermitido("No puedes desactivar tu propia cuenta.")
        admins_activos = membresias_del_colegio(request).filter(rol=ADMIN, activa=True)
        if membresia.rol == ADMIN and admins_activos.count() <= 1:
            raise NoPermitido("El colegio debe tener al menos una persona administradora activa.")
    membresia.activa = activa
    membresia.save(update_fields=["activa"])
    accion = Evento.Accion.MEMBRESIA_REACTIVADA if activa else Evento.Accion.MEMBRESIA_DESACTIVADA
    registrar_evento(accion, request=request, recurso=membresia)


# --- Vistas -----------------------------------------------------------------------------------------------


@requiere_rol(ADMIN)
def lista(request, form=None):
    texto = request.GET.get("q", "").strip()
    membresias = membresias_del_colegio(request)
    for palabra in texto.split():
        membresias = membresias.filter(
            Q(usuario__nombre__icontains=palabra) | Q(usuario__email__icontains=palabra)
        )
    pagina = Paginator(membresias, POR_PAGINA).get_page(request.GET.get("page"))
    membresias = pagina.object_list
    con_mfa = set(
        DispositivoTOTP.objects.filter(
            usuario__in=[m.usuario_id for m in membresias], confirmado=True
        ).values_list("usuario_id", flat=True)
    )
    pendientes = Invitacion.objects.filter(aceptada_en__isnull=True, revocada_en__isnull=True)
    return render(
        request,
        "colegios/personas.html",
        {
            "membresias": membresias,
            "pagina": pagina,
            "q": texto,
            "filtros": urlencode({"q": texto}) if texto else "",
            "con_mfa": con_mfa,
            "invitaciones": pendientes,
            "form": form or InvitarForm(),
        },
    )


@requiere_rol(ADMIN)
@require_POST
def invitar(request):
    form = InvitarForm(request.POST)
    if form.is_valid():
        try:
            invitaciones.invitar(request, form.cleaned_data["email"], form.cleaned_data["rol"])
        except invitaciones.YaEsMiembro:
            form.add_error("email", "Esa persona ya es parte activa de tu colegio.")
        else:
            messages.success(request, f"Enviamos la invitación a {form.cleaned_data['email']}.")
            return redirect("personas:lista")
    return lista(request, form=form)


@requiere_rol(ADMIN)
@require_POST
def revocar_invitacion(request, pk):
    invitaciones.revocar(request, obtener_del_colegio_o_404(request, Invitacion, pk))
    messages.success(request, "Invitación revocada: el enlace ya no sirve.")
    return redirect("personas:lista")


@requiere_rol(ADMIN)
@require_POST
def reenviar_invitacion(request, pk):
    invitacion = obtener_del_colegio_o_404(request, Invitacion, pk)
    try:
        invitaciones.reenviar(request, invitacion)
    except invitaciones.InvitacionInvalida:
        messages.error(request, "Esa invitación ya no se puede reenviar.")
    else:
        messages.success(
            request, f"Reenviamos la invitación a {invitacion.email}. El enlace anterior ya no sirve."
        )
    return redirect("personas:lista")


def _estado(request, pk, activa):
    membresia = obtener_membresia_o_404(request, pk)
    try:
        cambiar_estado(request, membresia, activa)
    except NoPermitido as error:
        messages.error(request, str(error))
    else:
        texto = "reactivada" if activa else "desactivada: ya no puede entrar a este colegio"
        messages.success(request, f"{membresia.usuario.nombre}: membresía {texto}.")
    return redirect("personas:lista")


@requiere_rol(ADMIN)
@require_POST
def desactivar_membresia(request, pk):
    return _estado(request, pk, activa=False)


@requiere_rol(ADMIN)
@require_POST
def reactivar_membresia(request, pk):
    return _estado(request, pk, activa=True)


@requiere_rol(ADMIN)
@require_POST
def enlace_clave(request, pk):
    """Envía a la persona el correo de restablecimiento de clave (F-08); nunca se fija una clave ajena."""
    membresia = obtener_membresia_o_404(request, pk)
    if membresia.usuario_id == request.user.pk or not membresia.activa:
        messages.error(request, "Solo a otra persona con membresía activa.")
        return redirect("personas:lista")
    form = RecuperarClaveForm({"email": membresia.usuario.email})
    form.is_valid()
    form.save(
        request=request,
        use_https=request.is_secure(),
        email_template_name="correos/recuperar_clave.txt",
        subject_template_name="correos/recuperar_clave_asunto.txt",
    )
    registrar_evento(Evento.Accion.CLAVE_ENLACE_ENVIADO, request=request, recurso=membresia)
    messages.success(request, f"Enviamos a {membresia.usuario.email} el enlace para restablecer su clave.")
    return redirect("personas:lista")


app_name = "personas"

urlpatterns = [
    path("", lista, name="lista"),
    path("invitar/", invitar, name="invitar"),
    path("invitaciones/<uuid:pk>/revocar/", revocar_invitacion, name="revocar_invitacion"),
    path("invitaciones/<uuid:pk>/reenviar/", reenviar_invitacion, name="reenviar_invitacion"),
    path("membresias/<uuid:pk>/desactivar/", desactivar_membresia, name="desactivar_membresia"),
    path("membresias/<uuid:pk>/reactivar/", reactivar_membresia, name="reactivar_membresia"),
    path("membresias/<uuid:pk>/enlace-clave/", enlace_clave, name="enlace_clave"),
]
