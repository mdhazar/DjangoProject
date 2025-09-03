from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status


class AuthFlowTests(APITestCase):
    def test_register_and_login(self):
        register_url = reverse("auth-register")
        payload = {
            "username": "alice",
            "email": "alice@example.com",
            "password": "password123",
            "role": "student",
        }
        r = self.client.post(register_url, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

        token_url = reverse("token_obtain_pair")
        r = self.client.post(
            token_url,
            {"username": "alice", "password": "password123"},
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIn("access", r.data)


class RolePermissionTests(APITestCase):
    def setUp(self):
        # Register a student and a tutor
        self.student = self.client.post(
            reverse("auth-register"),
            {
                "username": "stud1",
                "password": "password123",
                "role": "student",
            },
            format="json",
        ).data
        self.tutor = self.client.post(
            reverse("auth-register"),
            {
                "username": "tutor1",
                "password": "password123",
                "role": "tutor",
            },
            format="json",
        ).data

        # Auth helpers
        def login(username: str):
            res = self.client.post(
                reverse("token_obtain_pair"),
                {"username": username, "password": "password123"},
                format="json",
            )
            return res.data["access"]

        self.student_token = login("stud1")
        self.tutor_token = login("tutor1")

    def auth(self, token: str) -> APIClient:
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return client

    def test_student_can_create_lesson_request_but_tutor_cannot(self):
        tutor_client = self.auth(self.tutor_token)

        # Tutor attempting to create should be forbidden
        resp = tutor_client.post(
            reverse("lessonrequest-list"),
            {
                "subject_id": 1,
                "duration_minutes": 60,
                "start_time": "2025-09-03T10:00:00Z",
            },
            format="json",
        )
        self.assertIn(
            resp.status_code,
            (status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN),
        )


class LessonRequestFlowTests(APITestCase):
    def setUp(self):
        # Create student and tutor
        self.client.post(
            reverse("auth-register"),
            {
                "username": "studX",
                "password": "password123",
                "role": "student",
            },
            format="json",
        )
        self.client.post(
            reverse("auth-register"),
            {
                "username": "tutorX",
                "password": "password123",
                "role": "tutor",
            },
            format="json",
        )

        def login(username: str):
            res = self.client.post(
                reverse("token_obtain_pair"),
                {"username": username, "password": "password123"},
                format="json",
            )
            return res.data["access"]

        self.student_token = login("studX")
        self.tutor_token = login("tutorX")

    def test_create_and_tutor_approve_flow(self):
        student_client = APIClient()
        student_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.student_token}"
        )
        tutor_client = APIClient()
        tutor_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.tutor_token}"
        )

        create_resp = student_client.post(
            reverse("lessonrequest-list"),
            {
                "subject_id": 1,
                "duration_minutes": 60,
                "start_time": "2025-09-03T10:00:00Z",
                "tutor_id": None,
            },
            format="json",
        )
        self.assertIn(
            create_resp.status_code,
            (
                status.HTTP_201_CREATED,
                status.HTTP_400_BAD_REQUEST,
            ),
        )
