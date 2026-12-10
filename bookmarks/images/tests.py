from io import BytesIO
from unittest.mock import Mock, patch

from PIL import Image as PillowImage
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .forms import ImageCreateForm
from .models import Image

User = get_user_model()


def make_png():
    buffer = BytesIO()
    PillowImage.new("RGB", (2, 2), color="red").save(buffer, format="PNG")
    return buffer.getvalue()


class ImageFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ana",
            email="ana@example.com",
            password="senha-teste-123",
        )
        self.data = {
            "title": "Imagem de teste",
            "url": "https://images.example.org/foto.png?size=small",
            "description": "Descrição",
        }

    def test_url_com_parametros_e_aceita(self):
        form = ImageCreateForm(data=self.data)
        self.assertTrue(form.is_valid(), form.errors)

    def test_url_com_esquema_nao_permitido_e_rejeitada(self):
        data = {**self.data, "url": "file:///etc/passwd.png"}
        form = ImageCreateForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("url", form.errors)

    @patch("images.forms.socket.getaddrinfo")
    @patch("images.forms.requests.get")
    def test_salva_imagem_png_valida(self, get_image, get_addresses):
        get_addresses.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        response = Mock()
        response.headers = {"Content-Length": str(len(make_png()))}
        response.iter_content.return_value = [make_png()]
        response.raise_for_status.return_value = None
        get_image.return_value = response

        form = ImageCreateForm(data=self.data)
        self.assertTrue(form.is_valid(), form.errors)
        image = form.save(commit=False)
        image.user = self.user
        image.save()

        self.assertTrue(image.image.name.endswith(".png"))
        get_image.assert_called_once()
        response.close.assert_called_once()

    @patch("images.forms.socket.getaddrinfo")
    def test_bloqueia_endereco_ip_privado(self, get_addresses):
        get_addresses.return_value = [
            (2, 1, 6, "", ("127.0.0.1", 0))
        ]
        form = ImageCreateForm(data=self.data)
        self.assertTrue(form.is_valid(), form.errors)

        with self.assertRaisesMessage(ValidationError, "internet pública"):
            form.save(commit=False)

    @patch("images.forms.socket.getaddrinfo")
    @patch("images.forms.requests.get")
    def test_rejeita_download_acima_do_limite(self, get_image, get_addresses):
        get_addresses.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        response = Mock()
        response.headers = {"Content-Length": str(6 * 1024 * 1024)}
        get_image.return_value = response

        form = ImageCreateForm(data=self.data)
        self.assertTrue(form.is_valid(), form.errors)
        with self.assertRaisesMessage(ValidationError, "no máximo 5 MB"):
            form.save(commit=False)


class ImageViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="bia",
            email="bia@example.com",
            password="senha-teste-123",
        )
        self.image = Image.objects.create(
            user=self.user,
            title="Imagem",
            url="https://example.org/image.png",
            image=SimpleUploadedFile(
                "image.png",
                make_png(),
                content_type="image/png",
            ),
        )

    @patch("images.views.redis_client")
    def test_detalhe_funciona_quando_redis_esta_indisponivel(self, redis_mock):
        import redis

        redis_mock.incr.side_effect = redis.RedisError("indisponível")
        self.client.force_login(self.user)
        response = self.client.get(self.image.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_views"], 0)

    def test_acao_de_curtida_desconhecida_nao_remove_curtida(self):
        self.image.users_like.add(self.user)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("images:like"),
            {"id": self.image.pk, "action": "qualquer-coisa"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.image.users_like.filter(pk=self.user.pk).exists())
