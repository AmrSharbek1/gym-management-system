from django.db import transaction

from apps.accounts.models import User
from apps.trainers.exceptions import DuplicateResource
from apps.trainers.models import Trainer
from apps.trainers.services import trainer_create

from .base import TrainerTestCase, make_user


class TestTrainers(TrainerTestCase):
    root = "/api/v1/trainers"
    summary = root + "/me/summary"
    payload = dict(
        full_name="New Coach",
        email="NEW@example.com",
        phone="+963777777",
        initial_password="Str0ng!Weekend83",
    )

    def test_employee_can_filter_and_paginate(self):
        self.other.user.is_active = False
        self.other.user.save()
        for search in ("Oma", self.trainer.user.phone, "omar@"):
            result = self.request_as(
                self.employee, "get", self.root, {"search": search, "page_size": 1}
            )
            assert result["data"][0]["id"] == self.trainer.pk
            assert result["pagination"]["total_items"] == 1
        assert len(self.request_as(self.manager, "get", self.root)["data"]) == 2
        assert not self.request_as(
            self.manager, "get", self.root, {"is_active": "false"}
        )["data"][0]["is_active"]
        for data in ({"is_active": "bad"}, {"page": 0}, {"page_size": 101}):
            self.request_as(self.manager, "get", self.root, data, 400)

    def test_manager_creates_profile_and_hashed_password(self):
        data = self.request_as(self.manager, "post", self.root, self.payload, 201)[
            "data"
        ]
        trainer = Trainer.objects.get(pk=data["id"])
        assert data["role"] == "TRAINER"
        assert data["email"] == "new@example.com"
        assert trainer.user.check_password(self.payload["initial_password"])
        assert "initial_password" not in data

    def test_create_requires_valid_unique_data(self):
        for change in (
            {"email": "bad"},
            {"phone": ""},
            {"initial_password": ""},
            {"full_name": "x" * 256},
        ):
            self.request_as(self.manager, "post", self.root, self.payload | change, 400)
        for change in (
            {"email": self.manager.email.upper()},
            {"phone": self.employee.phone},
        ):
            result = self.request_as(
                self.manager, "post", self.root, self.payload | change, 409
            )
            assert result["error"]["code"] == "DUPLICATE_RESOURCE"

    def test_duplicate_account_rolls_back_both_records(self):
        with self.assertRaises(DuplicateResource), transaction.atomic():
            trainer_create(actor=self.manager, **self.payload)
            trainer_create(actor=self.manager, **self.payload)
        assert not User.objects.filter(email="new@example.com").exists()
        assert not Trainer.objects.filter(user__phone=self.payload["phone"]).exists()

    def test_staff_can_read_details(self):
        for actor in (self.manager, self.employee):
            data = self.request_as(actor, "get", self.url)["data"]
            assert data["assigned_trainee_count"] == 0
            assert data["user_id"] == self.trainer.user_id
        self.request_as(self.manager, "get", self.root + "/9999", expected=404)

    def test_update_only_personal_data(self):
        data = self.request_as(
            self.manager,
            "patch",
            self.url,
            {"email": self.trainer.user.email, "full_name": "Updated"},
        )["data"]
        assert data["full_name"] == "Updated"
        assert "assigned_trainee_count" not in data
        for change in ({}, {"role": "MANAGER"}, {"email": "bad"}, {"is_active": False}):
            self.request_as(self.manager, "patch", self.url, change, 400)
        self.request_as(
            self.manager, "patch", self.url, {"phone": self.employee.phone}, 409
        )
        self.request_as(
            self.manager, "patch", self.root + "/9999", {"full_name": "test"}, 404
        )

    def test_summary_is_scoped_to_authenticated_trainer(self):
        data = self.request_as(self.trainer.user, "get", self.summary)["data"]
        assert data == dict(
            trainer_id=self.trainer.pk,
            full_name="Omar",
            is_active=True,
            assigned_trainee_count=0,
        )
        self.request_as(
            make_user("TRAINER", "Missing"), "get", self.summary, expected=404
        )

    def test_role_and_authentication_errors(self):
        for method, url, user in [
            ("get", self.root, self.trainer.user),
            ("post", self.root, self.employee),
            ("get", self.url, self.trainer.user),
            ("patch", self.url, self.employee),
            ("get", self.summary, self.manager),
        ]:
            self.request_as(user, method, url, expected=403)
            self.request_as(None, method, url, expected=401)
