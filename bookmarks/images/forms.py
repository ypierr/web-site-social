import ipaddress
import socket
from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import urlsplit

import requests
from PIL import Image as PillowImage, UnidentifiedImageError
from django import forms
from django.core.files.base import ContentFile
from django.utils.text import slugify

from .models import Image

MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png"}


class ImageCreateForm(forms.ModelForm):
    class Meta:
        model = Image
        fields = ["title", "url", "description"]
        widgets = {"url": forms.HiddenInput}

    def clean_url(self):
        url = self.cleaned_data["url"].strip()
        try:
            parsed = urlsplit(url)
        except ValueError as exc:
            raise forms.ValidationError("Informe um endereço de imagem válido.") from exc

        extension = PurePosixPath(parsed.path).suffix.lower()
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise forms.ValidationError("Informe um endereço HTTP ou HTTPS válido.")
        if parsed.username or parsed.password:
            raise forms.ValidationError("O endereço da imagem não pode conter credenciais.")
        if extension not in {".jpg", ".jpeg", ".png"}:
            raise forms.ValidationError(
                "O endereço precisa apontar para uma imagem JPG, JPEG ou PNG."
            )
        return url

    @staticmethod
    def _validate_public_host(hostname):
        try:
            addresses = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise forms.ValidationError(
                "Não foi possível localizar o servidor da imagem."
            ) from exc

        if not addresses:
            raise forms.ValidationError("O servidor da imagem não possui endereço válido.")

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if not ip.is_global:
                raise forms.ValidationError(
                    "O endereço da imagem precisa estar disponível na internet pública."
                )

    def _download_image(self, url):
        parsed = urlsplit(url)
        self._validate_public_host(parsed.hostname)

        response = None
        try:
            response = requests.get(
                url,
                stream=True,
                timeout=(3, 10),
                allow_redirects=False,
                headers={"User-Agent": "Bookmarks/1.0"},
            )
            response.raise_for_status()

            content_length = response.headers.get("Content-Length")
            if content_length:
                try:
                    declared_size = int(content_length)
                except (TypeError, ValueError) as exc:
                    raise forms.ValidationError(
                        "O servidor informou um tamanho de imagem inválido."
                    ) from exc
                if declared_size > MAX_IMAGE_SIZE:
                    raise forms.ValidationError("A imagem deve ter no máximo 5 MB.")

            content = bytearray()
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if not chunk:
                    continue
                content.extend(chunk)
                if len(content) > MAX_IMAGE_SIZE:
                    raise forms.ValidationError("A imagem deve ter no máximo 5 MB.")
        except requests.RequestException as exc:
            raise forms.ValidationError(
                "Não foi possível baixar a imagem informada."
            ) from exc
        finally:
            if response is not None:
                response.close()

        try:
            with PillowImage.open(BytesIO(content)) as downloaded_image:
                image_format = downloaded_image.format
                if downloaded_image.width * downloaded_image.height > 25_000_000:
                    raise forms.ValidationError("A resolução da imagem é muito grande.")
                downloaded_image.verify()
        except (UnidentifiedImageError, OSError) as exc:
            raise forms.ValidationError("O arquivo recebido não é uma imagem válida.") from exc

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise forms.ValidationError("A imagem precisa estar no formato JPG ou PNG.")

        return bytes(content), ALLOWED_IMAGE_FORMATS[image_format]

    def save(self, commit=True):
        image = super().save(commit=False)
        content, extension = self._download_image(self.cleaned_data["url"])
        filename = f"{slugify(image.title) or 'imagem'}.{extension}"
        image.image.save(filename, ContentFile(content), save=False)

        if commit:
            image.save()
            self.save_m2m()
        return image
