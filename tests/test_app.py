import os
import tempfile
import unittest

from app import create_app
from config import TestConfig
from models import GymClass, Membership, Plan, Registration, Trainer, TrainerAssignment, User, db


class GymAppTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        LocalTestConfig = type(
            "LocalTestConfig",
            (TestConfig,),
            {
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{self.db_path}",
                "SECRET_KEY": "test-secret-key",
            },
        )
        self.app = create_app(LocalTestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.temp_dir.cleanup()

    def register_user(self, email="member@example.com"):
        return self.client.post(
            "/register",
            data={
                "name": "Test Member",
                "email": email,
                "password": "secure123",
                "goal": "Weight Loss",
                "experience": "Beginner",
            },
            follow_redirects=True,
        )

    def login_user(self, email="member@example.com", password="secure123"):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def login_admin(self):
        return self.client.post(
            "/login",
            data={"email": "admin@gym.local", "password": "Admin123!"},
            follow_redirects=True,
        )

    def test_user_registration_valid(self):
        response = self.register_user()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Registration successful", response.data)

        with self.app.app_context():
            self.assertIsNotNone(User.query.filter_by(email="member@example.com").first())

    def test_user_registration_duplicate_email(self):
        self.register_user()
        response = self.register_user()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Email already registered", response.data)

    def test_login_success(self):
        self.register_user()
        response = self.login_user()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Login successful", response.data)
        self.assertIn(b"Welcome, Test Member", response.data)

    def test_login_failure(self):
        self.register_user()
        response = self.login_user(password="wrongpass")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid email or password", response.data)

    def test_view_membership_plans(self):
        self.register_user()
        self.login_user()
        response = self.client.get("/plans")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Basic", response.data)
        self.assertIn(b"Premium", response.data)

    def test_assign_plan_to_user(self):
        self.register_user()
        self.login_user()

        with self.app.app_context():
            plan = Plan.query.filter_by(name="Premium").first()

        response = self.client.post("/plans", data={"plan_id": str(plan.id)}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"plan assigned successfully", response.data)

        with self.app.app_context():
            user = User.query.filter_by(email="member@example.com").first()
            membership = Membership.query.filter_by(user_id=user.id, plan_id=plan.id).first()
            self.assertIsNotNone(membership)

    def test_add_class(self):
        self.login_admin()
        response = self.client.post(
            "/classes",
            data={"action": "add", "name": "Yoga", "schedule": "Monday 7:00 AM"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Class created successfully", response.data)

        with self.app.app_context():
            self.assertIsNotNone(GymClass.query.filter_by(name="Yoga").first())

    def test_register_for_class(self):
        self.login_admin()
        self.client.post(
            "/classes",
            data={"action": "add", "name": "Cardio", "schedule": "Tuesday 6:00 PM"},
            follow_redirects=True,
        )
        self.client.get("/logout", follow_redirects=True)

        self.register_user()
        self.login_user()

        with self.app.app_context():
            gym_class = GymClass.query.filter_by(name="Cardio").first()

        response = self.client.post(
            "/classes",
            data={"action": "register", "class_id": str(gym_class.id)},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Class registration successful", response.data)

        with self.app.app_context():
            user = User.query.filter_by(email="member@example.com").first()
            registration = Registration.query.filter_by(user_id=user.id, class_id=gym_class.id).first()
            self.assertIsNotNone(registration)

    def test_assign_trainer_to_class(self):
        self.login_admin()
        self.client.post(
            "/classes",
            data={"action": "add", "name": "Spin", "schedule": "Friday 8:00 AM"},
            follow_redirects=True,
        )
        self.client.post(
            "/trainers",
            data={"action": "create", "name": "Alex", "hours_worked": "20"},
            follow_redirects=True,
        )

        with self.app.app_context():
            trainer = Trainer.query.filter_by(name="Alex").first()
            gym_class = GymClass.query.filter_by(name="Spin").first()

        response = self.client.post(
            "/trainers",
            data={"action": "assign", "trainer_id": str(trainer.id), "class_id": str(gym_class.id)},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Trainer assigned to class successfully", response.data)

        with self.app.app_context():
            assignment = TrainerAssignment.query.filter_by(
                trainer_id=trainer.id,
                class_id=gym_class.id,
            ).first()
            self.assertIsNotNone(assignment)

    def test_invalid_input_handling(self):
        response = self.client.post(
            "/register",
            data={
                "name": "Invalid User",
                "email": "invalid@example.com",
                "password": "123",
                "goal": "Fitness",
                "experience": "Beginner",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Password must be at least 6 characters long", response.data)

    def test_non_admin_cannot_access_trainers(self):
        self.register_user()
        self.login_user()
        response = self.client.get("/trainers", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin access is required", response.data)


if __name__ == "__main__":
    unittest.main()
