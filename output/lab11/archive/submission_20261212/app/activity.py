import csv
import io
from datetime import datetime, timedelta, timezone

from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, url_for

import activity_model as model
from core import RuleError, db, now, parse_time, require, write


bp = Blueprint('activity', __name__, url_prefix='/activities')
SHANGHAI = timezone(timedelta(hours=8))
LABELS = {
    'DRAFT': '草稿', 'PENDING_REVIEW': '待审核', 'PUBLISHED': '已发布', 'IN_PROGRESS': '进行中',
    'ENDED': '已结束', 'CANCELLED': '已取消', 'REGISTERED': '已报名', 'CHECKED_IN': '已签到',
    'COMPLETED': '已完成', 'ACTIVITY_TERMINATED': '活动中止', 'PENDING': '待处理',
    'APPROVED': '已批准', 'REJECTED': '已驳回', 'CLOSED': '已关闭',
    'EASY': '轻松', 'MODERATE': '中等', 'HARD': '较难',
    'CHECK_IN': '签到', 'COMPLETE': '确认完成', 'CORRECT': '补记或更正', 'ABSENCE_EVIDENCE': '缺席证据',
}


@bp.app_template_filter('activity_time')
def format_time(timestamp, pattern='%m月%d日 %H:%M'):
    return datetime.fromtimestamp(timestamp, SHANGHAI).strftime(pattern) if timestamp is not None else '—'


@bp.app_template_filter('activity_label')
def label(code):
    return LABELS.get(code, code)


def text_field(key, description, maximum=1000):
    value = request.form.get(key, '').strip()
    if not value or len(value) > maximum:
        raise RuleError(f'{description}必须填写，且最多 {maximum} 个字符。')
    return value


def capacity_field():
    value = request.form.get('capacity', '')
    if not value.isdecimal() or len(value) > 6 or int(value) < 1:
        raise RuleError('人数上限须为 1 至 999999 的整数。')
    return int(value)


def form_values():
    values = {
        key: text_field(key, label, length) for key, label, length in (
            ('title', '标题', 160), ('description', '说明', 2000), ('route', '路线', 2000),
            ('meeting_location', '集合地点', 300), ('difficulty', '难度', 20),
            ('safety_notes', '安全提示', 2000),
        )
    }
    if values['difficulty'] not in ('EASY', 'MODERATE', 'HARD'):
        raise RuleError('请选择有效的活动难度。')
    values['starts_at'] = parse_time(text_field('starts_at', '开始时间', 35))
    values['ends_at'] = parse_time(text_field('ends_at', '结束时间', 35))
    deadline = request.form.get('registration_deadline_at', '').strip()
    values['registration_deadline_at'] = parse_time(deadline) if deadline else values['starts_at']
    values['capacity'] = capacity_field()
    return values


def detail_link(activity_id):
    return redirect(url_for('activity.detail', activity_id=activity_id), code=303)


@bp.get('')
@require()
def index():
    timestamp = now()
    activities = model.list_activities(db(), g.user)
    return render_template('activity/index.html', activities=activities, current_status=model.current_status, timestamp=timestamp)


@bp.get('/<int:activity_id>')
@require()
def detail(activity_id):
    con = db()
    activity = model.get(con, activity_id)
    if activity is None:
        abort(404)
    actor = g.user
    manager = actor['status'] == 'ACTIVE' and actor['role'] == 'LEADER' and activity['leader_id'] == actor['id']
    admin = actor['status'] == 'ACTIVE' and actor['role'] == 'ADMIN'
    if not (manager or admin or model.is_public(activity) or activity['leader_id'] == actor['id']):
        abort(404)
    participants = con.execute(
        '''SELECT r.*, u.display_name FROM registrations r JOIN users u ON u.id=r.user_id
           WHERE r.activity_id=? AND (? OR r.user_id=?) ORDER BY r.id DESC''',
        (activity_id, manager or admin, actor['id']),
    ).fetchall()
    exceptions = con.execute(
        '''SELECT e.*, r.user_id, u.display_name FROM exception_requests e
           JOIN registrations r ON r.id=e.registration_id JOIN users u ON u.id=r.user_id
           WHERE r.activity_id=? AND (? OR r.user_id=?) ORDER BY e.id DESC''',
        (activity_id, manager or admin, actor['id']),
    ).fetchall()
    attendance = con.execute(
        '''SELECT f.*, u.display_name FROM attendance_records f JOIN registrations r ON r.id=f.registration_id
           JOIN users u ON u.id=r.user_id WHERE r.activity_id=? AND (? OR r.user_id=?) ORDER BY f.id DESC''',
        (activity_id, manager or admin, actor['id']),
    ).fetchall()
    reviews, capacities = [], []
    if manager or admin:
        reviews = con.execute('SELECT * FROM activity_reviews WHERE activity_id=? ORDER BY id DESC', (activity_id,)).fetchall()
        capacities = con.execute('SELECT * FROM capacity_change_requests WHERE activity_id=? ORDER BY id DESC', (activity_id,)).fetchall()
    timestamp = now()
    status = model.current_status(activity, timestamp)
    own_registration = next((row for row in participants if row['user_id'] == actor['id']
                             and row['status'] in ('REGISTERED', 'CHECKED_IN', 'COMPLETED')
                             and row['cancelled_at'] is None and row['activity_terminated_at'] is None), None)
    return render_template(
        'activity/detail.html', activity=activity, status=status, timestamp=timestamp, manager=manager, admin=admin,
        participants=participants, exceptions=exceptions, attendance=attendance, reviews=reviews, capacities=capacities,
        own_registration=own_registration, day=model.DAY,
    )


@bp.route('/new', methods=['GET', 'POST'])
@require('LEADER')
def create():
    if g.user['status'] != 'ACTIVE':
        abort(403)
    if request.method == 'POST':
        with write() as con:
            activity_id = model.save(con, form_values(), g.user, now())
        flash('活动草稿已保存。', 'success')
        return detail_link(activity_id)
    return render_template('activity/form.html', activity=None)


@bp.route('/<int:activity_id>/edit', methods=['GET', 'POST'])
@require('LEADER')
def edit(activity_id):
    if request.method == 'POST':
        with write() as con:
            model.save(con, form_values(), g.user, now(), activity_id)
        flash('草稿已更新。', 'success')
        return detail_link(activity_id)
    activity = model.require_activity(db(), activity_id)
    model.require_owner(activity, g.user)
    if activity['status'] != 'DRAFT':
        raise RuleError('只有草稿可以编辑。')
    return render_template('activity/form.html', activity=activity)


@bp.post('/<int:activity_id>/submit')
@require('LEADER')
def submit(activity_id):
    with write() as con:
        model.submit(con, activity_id, g.user, now())
    flash('活动已送审。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/review')
@require('ADMIN')
def review(activity_id):
    with write() as con:
        model.review(con, activity_id, g.user, now(), request.form.get('decision'), text_field('reason', '审核理由'))
    flash('活动审核意见已保存。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/cancel')
@require('LEADER', 'ADMIN')
def cancel(activity_id):
    with write() as con:
        model.end_early(con, activity_id, g.user, now(), text_field('reason', '取消或中止原因'))
    flash('活动已关闭，并已处理相关报名与预约。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/withdraw')
@require('LEADER')
def withdraw(activity_id):
    with write() as con:
        model.withdraw(con, activity_id, g.user, now())
    flash('活动已撤回草稿。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/duplicate')
@require('LEADER')
def duplicate(activity_id):
    with write() as con:
        new_id = model.duplicate(con, activity_id, g.user, now())
    flash('已复制为新草稿，可编辑后提交审核。', 'success')
    return detail_link(new_id)


@bp.post('/<int:activity_id>/capacity')
@require('LEADER')
def capacity(activity_id):
    with write() as con:
        message = model.change_capacity(con, activity_id, g.user, now(), capacity_field(), text_field('reason', '调整原因'))
    flash(message, 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/capacity/review')
@require('ADMIN')
def review_capacity(activity_id):
    with write() as con:
        model.review_capacity(con, activity_id, g.user, now(), request.form.get('decision'), text_field('reason', '审核理由'))
    flash('减额处理结果已保存。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/register')
@require()
def register(activity_id):
    with write() as con:
        model.register(con, activity_id, g.user, now())
    flash('报名成功。需要装备时请从报名记录进入预约。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/registration/cancel')
@require()
def cancel_registration(activity_id):
    with write() as con:
        message = model.ask_cancel(con, activity_id, g.user, now(), request.form.get('reason', '').strip())
    flash(message, 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/exceptions/<int:exception_id>/review')
@require('ADMIN')
def review_exception(activity_id, exception_id):
    with write() as con:
        model.review_exception(con, activity_id, exception_id, g.user, now(),
                               request.form.get('decision'), text_field('reason', '审核理由'))
    flash('例外取消处理结果已保存。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/attendance/<int:registration_id>')
@require('LEADER')
def mark_attendance(activity_id, registration_id):
    operation = request.form.get('operation')
    occurred, result, reason, evidence = None, None, None, None
    if operation in ('CORRECT', 'ABSENCE_EVIDENCE'):
        reason = text_field('reason', '处理理由')
        evidence = text_field('evidence', '事实依据')
    if operation == 'CORRECT':
        occurred = parse_time(text_field('occurred_at', '实际发生时间', 35))
        result = request.form.get('result')
    with write() as con:
        model.attendance(con, activity_id, registration_id, g.user, now(), operation,
                         occurred, result, reason, evidence)
    flash('参与事实已保存。', 'success')
    return detail_link(activity_id)


@bp.post('/<int:activity_id>/export')
@require('LEADER')
def export(activity_id):
    with write() as con:
        activity = model.require_activity(con, activity_id)
        model.require_owner(activity, g.user)
        rows = con.execute(
            '''SELECT r.*, u.display_name FROM registrations r JOIN users u ON r.user_id=u.id
               WHERE r.activity_id=? ORDER BY r.id''', (activity_id,),
        ).fetchall()
        model.audit(con, 'activity', activity_id, 'EXPORT_ROSTER', f'已脱敏，{len(rows)} 条报名记录')
    data = io.StringIO(newline='')
    writer = csv.writer(data)
    writer.writerow(('报名编号', '显示名称', '报名状态', '报名时间'))
    for row in rows:
        name = row['display_name']
        if name.lstrip().startswith(('=', '+', '-', '@')) or name.startswith(('\t', '\r', '\n')):
            name = "'" + name
        writer.writerow((row['id'], name, label(row['status']), format_time(row['registered_at'], '%Y-%m-%d %H:%M:%S')))
    return Response(data.getvalue().encode('utf-8-sig'), content_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="activity-{activity_id}-roster.csv"'})
