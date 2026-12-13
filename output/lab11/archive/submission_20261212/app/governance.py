from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
import secrets

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_file, url_for
from PIL import Image

from core import RuleError, audit, db, now, recently_verified, require, write
import governance_model as model


bp = Blueprint("governance", __name__, url_prefix="/governance")
TYPES = {"ABSENCE": "缺席", "OVERDUE": "逾期归还", "DAMAGE": "装备损坏"}
SEVERITIES = {"MINOR": "轻微", "SERIOUS": "严重"}
STATES = {
    "EFFECTIVE": "生效", "REVOKED": "已撤销", "PENDING": "待审", "UPHELD": "已支持",
    "REJECTED": "已驳回", "CLOSED": "已关闭", "ACTIVE": "执行中", "EXPIRED": "已到期", "RELEASED": "已解除",
}
MAX_IMAGE = 5 * 1024 * 1024


def _admin():
    return g.user["role"] == "ADMIN" and g.user["status"] == "ACTIVE"


def _violation(con, violation_id):
    row = con.execute(
        "SELECT v.*, u.display_name FROM violations v JOIN users u ON u.id = v.user_id WHERE v.id = ?",
        (violation_id,),
    ).fetchone()
    if row is None or (row["user_id"] != g.user["id"] and not _admin()):
        abort(404)
    return row


def _owned_violation(con, violation_id):
    violation = _violation(con, violation_id)
    if violation["user_id"] != g.user["id"]:
        abort(403)
    return violation


def _reason():
    reason = request.form.get("reason", "").strip()
    if not reason or len(reason) > 2000:
        raise RuleError("请填写 1 到 2,000 字的具体说明。")
    return reason


def _severity():
    value = request.form.get("severity") or None
    if value is not None and value not in SEVERITIES:
        raise RuleError("请选择有效的违规分类。")
    return value


def _read_uploads():
    files = [item for item in request.files.getlist("images") if item.filename]
    if len(files) > 3:
        raise RuleError("每份申诉最多保存 3 张图片。")
    images = []
    for item in files:
        content = item.stream.read(MAX_IMAGE + 1)
        if not content or len(content) > MAX_IMAGE:
            raise RuleError("每张图片须非空且不超过 5 MiB。")
        try:
            with Image.open(BytesIO(content), formats=("JPEG", "PNG")) as image:
                media_type = Image.MIME[image.format]
                image.verify()
            with Image.open(BytesIO(content), formats=("JPEG", "PNG")) as image:
                image.load()
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            raise RuleError("请提供可以正常打开的 JPEG 或 PNG 图片。") from error
        images.append((content, media_type))
    return images


def _evidence_folder():
    return Path(current_app.config["DATABASE"]).resolve().parent / "appeal-evidence"


@contextmanager
def _write_evidence():
    saved = []
    try:
        with write() as con:
            yield con, saved
    except BaseException as error:
        for path in saved:
            path.unlink(missing_ok=True)
        if isinstance(error, OSError):
            raise RuleError("证据保存失败，请重试。", 503) from error
        raise


def _save_uploads(con, saved, appeal_id, timestamp, images):
    if not images:
        return
    count = con.execute("SELECT COUNT(*) FROM appeal_evidence WHERE appeal_id = ?", (appeal_id,)).fetchone()[0]
    if count + len(images) > 3:
        raise RuleError("每份申诉最多保存 3 张图片。")
    folder = _evidence_folder()
    folder.mkdir(exist_ok=True)
    for content, media_type in images:
        key = secrets.token_hex(24)
        path = folder / key
        with path.open("xb") as stream:
            saved.append(path)
            stream.write(content)
        con.execute(
            "INSERT INTO appeal_evidence (appeal_id, storage_key, media_type, size_bytes, added_at) VALUES (?, ?, ?, ?, ?)",
            (appeal_id, key, media_type, len(content), timestamp),
        )


@bp.get("")
@require()
def index():
    con = db()
    timestamp = now()
    is_admin = _admin()
    base = """SELECT v.*, u.display_name,
              EXISTS (SELECT 1 FROM appeals a WHERE a.violation_id = v.id AND a.status = 'PENDING') AS pending
              FROM violations v JOIN users u ON u.id = v.user_id"""
    if is_admin:
        records = con.execute(base + " ORDER BY pending DESC, v.id DESC").fetchall()
    else:
        records = con.execute(base + " WHERE v.user_id = ? ORDER BY v.id DESC", (g.user["id"],)).fetchall()
    restrictions = con.execute(
        "SELECT * FROM restrictions WHERE user_id = ? ORDER BY id DESC", (g.user["id"],)
    ).fetchall()
    return render_template(
        "governance/index.html", records=records, types=TYPES, states=STATES, admin=is_admin,
        restrictions=restrictions, severities=SEVERITIES,
        absence=model.absence_candidates(con, timestamp) if is_admin else (),
        damage=model.damage_candidates(con, timestamp) if is_admin else (),
    )


@bp.get("/<int:violation_id>")
@require()
def detail(violation_id):
    with write() as con:
        violation = _violation(con, violation_id)
        timestamp = now()
        owner = violation["user_id"] == g.user["id"]
        if owner and violation["first_read_at"] is None:
            model.mark_read(con, violation_id, g.user["id"], timestamp)
            violation = _violation(con, violation_id)
        appeals = con.execute(
            "SELECT * FROM appeals WHERE violation_id = ? ORDER BY id DESC", (violation_id,)
        ).fetchall()
        images = con.execute(
            """SELECT e.id, e.appeal_id FROM appeal_evidence e JOIN appeals a ON a.id = e.appeal_id
               WHERE a.violation_id = ? ORDER BY e.id""", (violation_id,)
        ).fetchall()
        restrictions = con.execute(
            """SELECT r.* FROM restrictions r JOIN restriction_basis b ON b.restriction_id = r.id
               WHERE b.violation_id = ?""", (violation_id,)
        ).fetchall()
        return render_template(
            "governance/detail.html", violation=violation, appeals=appeals, images=images,
            restrictions=restrictions, types=TYPES, states=STATES, severities=SEVERITIES,
            owner=owner, admin=_admin(), deadline=model.appeal_deadline(violation),
            can_appeal=owner and model.can_appeal(violation, timestamp),
        )


@bp.post("/confirm/<category>/<int:source_id>")
@require("ADMIN")
def confirm(category, source_id):
    with write() as con:
        violation_id = model.confirm(con, category, source_id, _reason(), _severity(), g.user["id"], now())
    flash("违规已认定。", "success")
    return redirect(url_for("governance.detail", violation_id=violation_id), 303)


@bp.post("/<int:violation_id>/appeal")
@require()
def submit(violation_id):
    images = _read_uploads()
    with _write_evidence() as (con, saved):
        violation = _owned_violation(con, violation_id)
        timestamp = now()
        appeal_id = model.create_appeal(con, violation, _reason(), timestamp)
        _save_uploads(con, saved, appeal_id, timestamp, images)
    flash("申诉已提交。", "success")
    return redirect(url_for("governance.detail", violation_id=violation_id), 303)


@bp.post("/<int:violation_id>/appeal/<int:appeal_id>/evidence")
@require()
def supplement(violation_id, appeal_id):
    images = _read_uploads()
    if not images:
        raise RuleError("请选择要补充的图片。")
    with _write_evidence() as (con, saved):
        violation = _owned_violation(con, violation_id)
        timestamp = now()
        appeal = con.execute("SELECT status FROM appeals WHERE id = ? AND violation_id = ?",
                             (appeal_id, violation_id)).fetchone()
        if appeal is None or appeal["status"] != "PENDING" or not model.can_appeal(violation, timestamp):
            raise RuleError("只有原申诉期限内尚待审核的申诉可补充证据。")
        _save_uploads(con, saved, appeal_id, timestamp, images)
        audit(con, "appeal", appeal_id, "补充申诉图片", f"{len(images)} 张")
    flash("图片证据已补充。", "success")
    return redirect(url_for("governance.detail", violation_id=violation_id), 303)


@bp.get("/<int:violation_id>/evidence/<int:evidence_id>")
@require()
def evidence(violation_id, evidence_id):
    con = db()
    violation = _violation(con, violation_id)
    row = con.execute(
        """SELECT e.storage_key, e.media_type FROM appeal_evidence e JOIN appeals a ON a.id = e.appeal_id
           WHERE e.id = ? AND a.violation_id = ?""", (evidence_id, violation_id)
    ).fetchone()
    if row is None:
        abort(404)
    path = _evidence_folder() / row["storage_key"]
    if not path.is_file():
        abort(404)
    extension = ".png" if row["media_type"] == "image/png" else ".jpg"
    response = send_file(path, mimetype=row["media_type"], as_attachment=True, download_name=f"evidence-{evidence_id}{extension}")
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if _admin() and g.user["id"] != violation["user_id"]:
        with write() as transaction:
            audit(transaction, "appeal_evidence", evidence_id, "查看申诉证据")
    return response


@bp.post("/<int:violation_id>/appeal/<int:appeal_id>/decision")
@require("ADMIN")
def decide(violation_id, appeal_id):
    recently_verified()
    action = request.form.get("decision")
    if action not in ("uphold", "reject"):
        raise RuleError("请选择支持或驳回申诉。")
    with write() as con:
        violation = _violation(con, violation_id)
        model.decide(con, violation, appeal_id, action == "uphold", _reason(), g.user["id"], now())
    flash("申诉裁决已保存。", "success")
    return redirect(url_for("governance.detail", violation_id=violation_id), 303)


@bp.post("/<int:violation_id>/severity")
@require("ADMIN")
def severity(violation_id):
    with write() as con:
        _violation(con, violation_id)
        severity = _severity()
        if severity is None:
            raise RuleError("请选择轻微或严重。")
        model.set_severity(con, violation_id, severity, _reason())
    flash("违规分类已保存。", "success")
    return redirect(url_for("governance.detail", violation_id=violation_id), 303)
