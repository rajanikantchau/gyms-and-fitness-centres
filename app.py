from flask import Flask, redirect, render_template, session, url_for

from config import Config
from models import Plan, User, db
from routes.auth import auth_bp
from routes.classes import classes_bp
from routes.member import member_bp
from routes.trainer import trainer_bp


def seed_data():
    # Seed default plans and an admin account required for admin-only flows.
    if not Plan.query.filter_by(name="Basic").first():
        db.session.add(Plan(name="Basic", price=29.99))
    if not Plan.query.filter_by(name="Premium").first():
        db.session.add(Plan(name="Premium", price=59.99))

    admin_email = "admin@gym.local"
    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(
            name="Gym Admin",
            email=admin_email,
            goal="Manage gym operations",
            experience="Advanced",
            is_admin=True,
        )
        admin.set_password("Admin123!")
        db.session.add(admin)

    db.session.commit()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(member_bp)
    app.register_blueprint(classes_bp)
    app.register_blueprint(trainer_bp)

    @app.route("/")
    def index():
        if session.get("user_id"):
            return redirect(url_for("member.dashboard"))
        return render_template("index.html")

    with app.app_context():
        db.create_all()
        seed_data()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
