"""
Validación y nombre de las imágenes de producto (M-09).

- Solo JPG, PNG y WEBP, comprobados abriendo el fichero con Pillow (el
  formato real del contenido, no la extensión que trae el nombre).
- Como máximo 2 MB.
- Se guardan en media/productos/ con un nombre aleatorio y la extensión
  del formato real: no se conserva el nombre original del usuario.
"""

import uuid

from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible
from PIL import Image

# Formato de Pillow → extensión con la que se guarda
FORMATOS_ADMITIDOS = {'JPEG': '.jpg', 'PNG': '.png', 'WEBP': '.webp'}
TIPOS_MIME_ADMITIDOS = 'image/jpeg,image/png,image/webp'
TAMANO_MAXIMO = 2 * 1024 * 1024  # 2 MB


def formato_real(fichero):
    """Formato de Pillow ('JPEG', 'PNG'...) del contenido, o None si no es una imagen válida."""
    contenido = getattr(fichero, 'file', fichero)
    try:
        contenido.seek(0)
        with Image.open(contenido) as imagen:
            formato = imagen.format
            imagen.verify()  # detecta ficheros truncados o corruptos
        return formato
    except Exception:  # Pillow lanza tipos muy distintos según el fallo
        return None
    finally:
        try:
            contenido.seek(0)
        except Exception:
            pass


def validar_imagen_producto(fichero):
    """Validador del campo Producto.imagen (formulario y admin de Django)."""
    if getattr(fichero, '_committed', False):
        return  # imagen ya guardada (p. ej. al editar otros campos): ya se validó al subirla

    if fichero.size > TAMANO_MAXIMO:
        raise ValidationError(
            'La imagen ocupa %(mb).1f MB; el máximo es 2 MB.',
            code='imagen_grande',
            params={'mb': fichero.size / (1024 * 1024)},
        )
    if formato_real(fichero) not in FORMATOS_ADMITIDOS:
        raise ValidationError(
            'Formato de imagen no admitido. Sube una imagen JPG, PNG o WEBP.',
            code='imagen_formato',
        )


@deconstructible
class RutaAleatoria:
    """upload_to: <carpeta>/<32 hex aleatorios><extensión del formato real>."""

    def __init__(self, carpeta):
        self.carpeta = carpeta

    def __call__(self, instance, filename):
        extension = FORMATOS_ADMITIDOS.get(formato_real(instance.imagen), '')
        return f'{self.carpeta}/{uuid.uuid4().hex}{extension}'

    def __eq__(self, otro):
        return isinstance(otro, RutaAleatoria) and otro.carpeta == self.carpeta
