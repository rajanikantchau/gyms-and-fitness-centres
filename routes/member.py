from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from models import GymClass, Membership, Plan, Trainer, User, db


member_bp = Blueprint("member", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        if not session.get("is_admin"):
            flash("Admin access is required.", "error")
            return redirect(url_for("member.dashboard"))
        return view(*args, **kwargs)

    return wrapped_view


@member_bp.route("/dashboard")
@login_required
def dashboard():
    user = db.session.get(User, session["user_id"])
    if not user:
        abort(404)
    active_membership = (
        Membership.query.filter_by(user_id=user.id)
        .order_by(Membership.id.desc())
        .first()
    )
    registered_classes = [registration.gym_class for registration in user.registrations]
    all_classes = GymClass.query.order_by(GymClass.name.asc()).all()
    total_trainers = Trainer.query.count()
    plan_count = Plan.query.count()

    chart_labels = [gym_class.name for gym_class in all_classes] or ["No Classes"]
    chart_values = [len(gym_class.registrations) for gym_class in all_classes] or [0]

    engagement_labels = ["Your Classes", "Available Classes", "Plans", "Trainers"]
    engagement_values = [
        len(registered_classes),
        max(len(all_classes) - len(registered_classes), 0),
        plan_count,
        total_trainers,
    ]

    return render_template(
        "dashboard.html",
        user=user,
        active_membership=active_membership,
        registered_classes=registered_classes,
        total_classes=len(all_classes),
        total_trainers=total_trainers,
        total_plans=plan_count,
        chart_labels=chart_labels,
        chart_values=chart_values,
        engagement_labels=engagement_labels,
        engagement_values=engagement_values,
    )


@member_bp.route("/plans", methods=["GET", "POST"])
@login_required
def plans():
    plans_list = Plan.query.order_by(Plan.price.asc()).all()
    current_membership = (
        Membership.query.filter_by(user_id=session["user_id"])
        .order_by(Membership.id.desc())
        .first()
    )

    if request.method == "POST":
        plan_id = request.form.get("plan_id", "").strip()
        if not plan_id.isdigit():
            flash("Please select a valid membership plan.", "error")
            return render_template("plans.html", plans=plans_list, current_membership=current_membership)

        plan = db.session.get(Plan, int(plan_id))
        if not plan:
            flash("Selected plan was not found.", "error")
            return render_template("plans.html", plans=plans_list, current_membership=current_membership)

        membership = Membership(user_id=session["user_id"], plan_id=plan.id)
        db.session.add(membership)
        db.session.commit()

        flash(f"{plan.name} plan assigned successfully.", "success")
        return redirect(url_for("member.plans"))

    return render_template("plans.html", plans=plans_list, current_membership=current_membership)
