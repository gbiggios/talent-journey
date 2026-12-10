"""Subidas de archivos solo en memoria (plan §6; spec 007, research R3).

Con los manejadores de Django, un archivo grande se escribe a un temporal en disco antes de que la vista pueda
rechazarlo. Este manejador guarda en memoria hasta `SUBIDA_MAX_BYTES` y, si se pasa, descarta el archivo y
marca la petición (`request.subida_excedida`) para que la vista muestre el mensaje.
"""

import io

from django.conf import settings
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.files.uploadhandler import FileUploadHandler, SkipFile


class SubidaEnMemoria(FileUploadHandler):
    def new_file(self, *args, **kwargs):
        super().new_file(*args, **kwargs)
        self.contenido = io.BytesIO()

    def receive_data_chunk(self, raw_data, start):
        if start + len(raw_data) > settings.SUBIDA_MAX_BYTES:
            self.request.subida_excedida = True
            raise SkipFile
        self.contenido.write(raw_data)

    def file_complete(self, file_size):
        self.contenido.seek(0)
        return InMemoryUploadedFile(
            file=self.contenido,
            field_name=self.field_name,
            name=self.file_name,
            content_type=self.content_type,
            size=file_size,
            charset=self.charset,
            content_type_extra=self.content_type_extra,
        )
