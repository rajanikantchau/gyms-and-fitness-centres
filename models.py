from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash


db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    goal = db.Column(db.String(255), nullable=False)
    experience = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    memberships = db.relationship("Membership", back_populates="user", cascade="all, delete-orphan")
    registrations = db.relationship("Registration", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)


class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)

    memberships = db.relationship("Membership", back_populates="plan", cascade="all, delete-orphan")


class Membership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey("plan.id"), nullable=False)

    user = db.relationship("User", back_populates="memberships")
    plan = db.relationship("Plan", back_populates="memberships")


class GymClass(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    schedule = db.Column(db.String(120), nullable=False)

    registrations = db.relationship("Registration", back_populates="gym_class", cascade="all, delete-orphan")
    trainer_assignments = db.relationship(
        "TrainerAssignment",
        back_populates="gym_class",
        cascade="all, delete-orphan",
    )


class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("gym_class.id"), nullable=False)

    user = db.relationship("User", back_populates="registrations")
    gym_class = db.relationship("GymClass", back_populates="registrations")

    __table_args__ = (
        db.UniqueConstraint("user_id", "class_id", name="uq_user_class_registration"),
    )


class Trainer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    hours_worked = db.Column(db.Float, nullable=False, default=0)

    assignments = db.relationship("TrainerAssignment", back_populates="trainer", cascade="all, delete-orphan")


class TrainerAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(db.Integer, db.ForeignKey("trainer.id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("gym_class.id"), nullable=False)

    trainer = db.relationship("Trainer", back_populates="assignments")
    gym_class = db.relationship("GymClass", back_populates="trainer_assignments")

    __table_args__ = (
        db.UniqueConstraint("trainer_id", "class_id", name="uq_trainer_class_assignment"),
    )
