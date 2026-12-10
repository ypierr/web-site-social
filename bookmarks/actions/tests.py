from django.contrib.auth import get_user_model
from django.test import TestCase

from actions.models import Action
from actions.utils import create_action
from images.models import Image

User = get_user_model()


class CreateActionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="carla",
            email="carla@example.com",
            password="senha-teste-123",
        )
        self.image = Image.objects.create(
            user=self.user,
            title="Imagem",
            url="https://example.org/image.jpg",
            image="images/image.jpg",
        )

    def test_registra_atividade_com_alvo(self):
        self.assertTrue(create_action(self.user, "curtiu", self.image))
        action = Action.objects.get()
        self.assertEqual(action.user, self.user)
        self.assertEqual(action.verb, "curtiu")
        self.assertEqual(action.target, self.image)

    def test_nao_repete_atividade_igual_no_mesmo_minuto(self):
        self.assertTrue(create_action(self.user, "curtiu", self.image))
        self.assertFalse(create_action(self.user, "curtiu", self.image))
        self.assertEqual(Action.objects.count(), 1)

    def test_aceita_atividades_com_alvos_diferentes(self):
        other_image = Image.objects.create(
            user=self.user,
            title="Outra imagem",
            url="https://example.org/other.jpg",
            image="images/other.jpg",
        )
        self.assertTrue(create_action(self.user, "curtiu", self.image))
        self.assertTrue(create_action(self.user, "curtiu", other_image))
        self.assertEqual(Action.objects.count(), 2)
