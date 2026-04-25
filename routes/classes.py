from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models import GymClass, Registration, db
from routes.member import login_required


classes_bp = Blueprint("classes", __name__)


@classes_bp.route("/classes", methods=["GET", "POST"])
@login_required
def classes():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            if not session.get("is_admin"):
                flash("Only admins can create classes.", "error")
                return redirect(url_for("classes.classes"))

            name = request.form.get("name", "").strip()
            schedule = request.form.get("schedule", "").strip()

            if not name or not schedule:
                flash("Class name and schedule are required.", "error")
                return redirect(url_for("classes.classes"))

            gym_class = GymClass(name=name, schedule=schedule)
            db.session.add(gym_class)
            db.session.commit()
            flash("Class created successfully.", "success")
            return redirect(url_for("classes.classes"))

        if action == "register":
            class_id = request.form.get("class_id", "").strip()
            if not class_id.isdigit():
                flash("Please choose a valid class.", "error")
                return redirect(url_for("classes.classes"))

            gym_class = db.session.get(GymClass, int(class_id))
            if not gym_class:
                flash("Class not found.", "error")
                return redirect(url_for("classes.classes"))

            existing = Registration.query.filter_by(
                user_id=session["user_id"],
                class_id=gym_class.id,
            ).first()
            if existing:
                flash("You are already registered for this class.", "error")
                return redirect(url_for("classes.classes"))

            registration = Registration(user_id=session["user_id"], class_id=gym_class.id)
            db.session.add(registration)
            db.session.commit()
            flash("Class registration successful.", "success")
            return redirect(url_for("classes.classes"))

    classes_list = GymClass.query.order_by(GymClass.schedule.asc()).all()
    return render_template("classes.html", classes=classes_list)
