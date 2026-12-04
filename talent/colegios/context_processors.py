def colegio_activo(request):
    return {
        "colegio_activo": getattr(request, "colegio", None),
        "membresia_activa": getattr(request, "membresia", None),
    }
