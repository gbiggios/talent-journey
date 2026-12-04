from django import forms


class SalaForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre de la sala",
        max_length=80,
        error_messages={
            "required": "Escribe el nombre de la sala.",
            "max_length": "El nombre puede tener hasta 80 caracteres.",
        },
    )

    def clean_nombre(self):
        nombre = " ".join(self.cleaned_data["nombre"].split())
        if not nombre:
            raise forms.ValidationError("Escribe el nombre de la sala.")
        return nombre
