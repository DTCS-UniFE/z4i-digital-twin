import logging

from app.decorators.require_login import login_required
from flask import Blueprint, render_template

logger = logging.getLogger(__name__)

bp = Blueprint("index", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("index.html")
