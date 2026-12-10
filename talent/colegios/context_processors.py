def colegio_activo(request):
    return {
        "colegio_activo": getattr(request, "colegio", None),
        "membresia_activa": getattr(request, "membresia", None),
        "soporte": getattr(request, "soporte", None),
    }
