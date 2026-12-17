from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.trainers.models import Trainer


def make_user(role, name):
    return User.objects.create_user(
        role=role,
        password="Training!2319",
        full_name=name,
        email=f"{name}@example.com",
        phone=f"+963{User.objects.count() + 1000}",
    )


class TrainerTestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.manager = make_user("MANAGER", "Manager")
        cls.employee = make_user("EMPLOYEE", "Employee")
        cls.trainer = Trainer.objects.create(user=make_user("TRAINER", "Omar"))
        cls.other = Trainer.objects.create(user=make_user("TRAINER", "Sara"))
        cls.url = f"/api/v1/trainers/{cls.trainer.id}"

    def request_as(self, user, method, url, data=None, expected=200):
        self.client.force_authenticate(user)
        response = getattr(self.client, method)(url, data, format="json")
        assert response.status_code == expected, response.data
        return response.data
