from . import mfa


def segundo_paso(request):
    """Mientras falte el segundo paso, el menú no ofrece páginas a las que aún no se puede entrar."""
    usuario = getattr(request, "user", None)
    pendiente = bool(
        usuario
        and usuario.is_authenticated
        and mfa.requiere_segundo_paso(usuario)
        and not mfa.sesion_verificada(request)
    )
    return {"segundo_paso_pendiente": pendiente}
