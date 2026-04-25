from flask import Blueprint, flash, redirect, render_template, request, url_for

from models import GymClass, Trainer, TrainerAssignment, db
from routes.member import admin_required


trainer_bp = Blueprint("trainer", __name__)


@trainer_bp.route("/trainers", methods=["GET", "POST"])
@admin_required
def trainers():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "create":
            name = request.form.get("name", "").strip()
            hours_worked = request.form.get("hours_worked", "").strip()

            if not name:
                flash("Trainer name is required.", "error")
                return redirect(url_for("trainer.trainers"))

            try:
                hours_value = float(hours_worked)
            except ValueError:
                flash("Hours worked must be a numeric value.", "error")
                return redirect(url_for("trainer.trainers"))

            if hours_value < 0:
                flash("Hours worked cannot be negative.", "error")
                return redirect(url_for("trainer.trainers"))

            trainer = Trainer.query.filter_by(name=name).first()
            if trainer:
                trainer.hours_worked = hours_value
                flash("Trainer hours updated successfully.", "success")
            else:
                trainer = Trainer(name=name, hours_worked=hours_value)
                db.session.add(trainer)
                flash("Trainer created successfully.", "success")

            db.session.commit()
            return redirect(url_for("trainer.trainers"))

        if action == "assign":
            trainer_id = request.form.get("trainer_id", "").strip()
            class_id = request.form.get("class_id", "").strip()

            if not trainer_id.isdigit() or not class_id.isdigit():
                flash("Please select a valid trainer and class.", "error")
                return redirect(url_for("trainer.trainers"))

            trainer = db.session.get(Trainer, int(trainer_id))
            gym_class = db.session.get(GymClass, int(class_id))
            if not trainer or not gym_class:
                flash("Trainer or class not found.", "error")
                return redirect(url_for("trainer.trainers"))

            existing = TrainerAssignment.query.filter_by(
                trainer_id=trainer.id,
                class_id=gym_class.id,
            ).first()
            if existing:
                flash("Trainer is already assigned to this class.", "error")
                return redirect(url_for("trainer.trainers"))

            assignment = TrainerAssignment(trainer_id=trainer.id, class_id=gym_class.id)
            db.session.add(assignment)
            db.session.commit()
            flash("Trainer assigned to class successfully.", "success")
            return redirect(url_for("trainer.trainers"))

    trainers_list = Trainer.query.order_by(Trainer.name.asc()).all()
    classes_list = GymClass.query.order_by(GymClass.name.asc()).all()
    assignments = TrainerAssignment.query.order_by(TrainerAssignment.id.desc()).all()
    return render_template(
        "trainers.html",
        trainers=trainers_list,
        classes=classes_list,
        assignments=assignments,
    )
