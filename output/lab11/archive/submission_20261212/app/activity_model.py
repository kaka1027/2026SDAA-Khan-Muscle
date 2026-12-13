import json
from pathlib import Path

from core import RuleError, audit, eligible, notify


SCHEMA = Path(__file__).with_name('activity.sql').read_text(encoding='utf-8')
ACTIVE = "status IN ('REGISTERED', 'CHECKED_IN', 'COMPLETED') AND cancelled_at IS NULL AND activity_terminated_at IS NULL"
PUBLIC = ('PUBLISHED', 'IN_PROGRESS', 'ENDED', 'CANCELLED')
FIELDS = (
    'title', 'description', 'route', 'meeting_location', 'difficulty', 'safety_notes',
    'starts_at', 'ends_at', 'registration_deadline_at', 'capacity',
)
DAY = 24 * 60 * 60


def seed(con, leader_id, timestamp):
    entries = (
        ('白云山晨间徒步', '沿林荫步道结伴上山，适合初次参加户外活动的成员。',
         '南门 → 能仁寺 → 山顶广场', '白云山南门服务中心', 'EASY',
         '携带饮水，穿防滑鞋，途中跟随领队。', 4, 24, 'PUBLISHED'),
        ('海珠湿地定向走', '两人结伴完成步道定向路线，领队在起终点登记。',
         '北门 → 观鸟平台 → 北门', '海珠湿地北门入口', 'MODERATE',
         '遵守湿地开放边界，请勿离开步道。', 6, 18, 'PUBLISHED'),
        ('大学城绿道骑行', '沿绿道分组骑行，包含出发前的车况检查。',
         '中心湖 → 外环西路 → 中心湖', '中心湖入口广场', 'MODERATE',
         '佩戴头盔，控制车速，路口下车确认。', 8, 12, 'PUBLISHED'),
        ('火炉山周末健走', '练习基础登山节奏与小组照应。', '南门 → 山脊步道 → 南门',
         '火炉山南门入口', 'MODERATE', '雨天改期，按领队指引结伴下山。', 10, 20, 'PENDING_REVIEW'),
    )
    morning = (timestamp + 8 * 3600) // DAY * DAY + 3600
    for title, description, route, place, level, safety, days, capacity, status in entries:
        starts = morning + days * DAY
        activity_id = con.execute(
            '''INSERT INTO activities
               (leader_id, title, description, route, meeting_location, difficulty, safety_notes,
                starts_at, ends_at, registration_deadline_at, capacity, status, first_published_at,
                created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (leader_id, title, description, route, place, level, safety, starts, starts + 3 * 3600,
             starts - 3600, capacity, status, timestamp if status == 'PUBLISHED' else None,
             timestamp, timestamp),
        ).lastrowid
        if status == 'PENDING_REVIEW':
            add_review(con, activity_id, leader_id, timestamp)


def current_status(activity, timestamp):
    status = activity['status']
    if status in ('PUBLISHED', 'IN_PROGRESS'):
        if timestamp >= activity['ends_at']:
            return 'ENDED'
        if timestamp >= activity['starts_at']:
            return 'IN_PROGRESS'
    return status


def is_public(activity):
    return activity['status'] in PUBLIC and (activity['status'] != 'CANCELLED' or activity['first_published_at'] is not None)


def advance(con, timestamp):
    """Persist transitions. Eligibility also derives directly from the clock."""
    con.execute(
        '''UPDATE activities SET status='ENDED', closed_at=ends_at, updated_at=?
           WHERE status IN ('PUBLISHED', 'IN_PROGRESS') AND ends_at<=?''',
        (timestamp, timestamp),
    )
    con.execute(
        '''UPDATE activities SET status='IN_PROGRESS', updated_at=?
           WHERE status='PUBLISHED' AND starts_at<=? AND ends_at>?''',
        (timestamp, timestamp, timestamp),
    )
    con.execute(
        '''UPDATE capacity_change_requests SET status='CLOSED', reviewed_at=?,
               decision_reason='活动已开始，关闭待审减额申请'
           WHERE status='PENDING' AND activity_id IN (SELECT id FROM activities WHERE starts_at<=?)''',
        (timestamp, timestamp),
    )


def get(con, activity_id):
    return con.execute(
        '''SELECT a.*, u.display_name AS leader_name, a.capacity-COALESCE(r.used, 0) AS remaining
           FROM activities a JOIN users u ON a.leader_id=u.id
           LEFT JOIN (SELECT activity_id, count(*) AS used FROM registrations WHERE ''' + ACTIVE + '''
                      AND activity_id=? GROUP BY activity_id) r ON r.activity_id=a.id WHERE a.id=?''',
        (activity_id, activity_id),
    ).fetchone()


def list_activities(con, user):
    return con.execute(
        '''SELECT a.*, u.display_name AS leader_name, a.capacity-COALESCE(r.used, 0) AS remaining
           FROM activities a JOIN users u ON a.leader_id=u.id
           LEFT JOIN (SELECT activity_id, count(*) AS used FROM registrations WHERE ''' + ACTIVE + '''
                      GROUP BY activity_id) r ON r.activity_id=a.id
           WHERE a.status IN ('PUBLISHED', 'IN_PROGRESS', 'ENDED')
              OR (a.status='CANCELLED' AND a.first_published_at IS NOT NULL)
              OR a.leader_id=? OR ?='ADMIN'
           ORDER BY a.starts_at, a.id''',
        (user['id'], user['role']),
    ).fetchall()


def get_registration(con, registration_id):
    return con.execute('SELECT * FROM registrations WHERE id=?', (registration_id,)).fetchone()


def require_activity(con, activity_id):
    activity = get(con, activity_id)
    if activity is None:
        raise RuleError('活动不存在。')
    return activity


def require_owner(activity, actor):
    if actor['status'] != 'ACTIVE' or actor['role'] != 'LEADER' or activity['leader_id'] != actor['id']:
        raise RuleError('只有此活动的现任领队可以办理。')


def require_admin(actor, applicant_id):
    if actor['status'] != 'ACTIVE' or actor['role'] != 'ADMIN' or actor['id'] == applicant_id:
        raise RuleError('只有启用的管理员可以审核其他账号的申请。')


def save(con, values, actor, timestamp, activity_id=None):
    if actor['role'] != 'LEADER' or actor['status'] != 'ACTIVE':
        raise RuleError('需要启用的领队账号。')
    if values['starts_at'] <= timestamp:
        raise RuleError('开始时间必须晚于当前时间。')
    if values['ends_at'] <= values['starts_at']:
        raise RuleError('结束时间必须晚于开始。')
    if values['registration_deadline_at'] > values['starts_at']:
        raise RuleError('报名截止时间不能晚于开始。')
    data = tuple(values[field] for field in FIELDS)
    if activity_id is None:
        columns = ', '.join(FIELDS)
        placeholders = ', '.join('?' for _ in FIELDS)
        activity_id = con.execute(
            f'''INSERT INTO activities ({columns}, leader_id, status, created_at, updated_at)
                VALUES ({placeholders}, ?, 'DRAFT', ?, ?)''', (*data, actor['id'], timestamp, timestamp),
        ).lastrowid
        audit(con, 'activity', activity_id, 'CREATE_DRAFT')
        return activity_id
    activity = require_activity(con, activity_id)
    require_owner(activity, actor)
    if activity['status'] != 'DRAFT':
        raise RuleError('只有草稿可以编辑。')
    assignments = ', '.join(f'{field}=?' for field in FIELDS)
    con.execute(f'UPDATE activities SET {assignments}, updated_at=? WHERE id=?', (*data, timestamp, activity_id))
    audit(con, 'activity', activity_id, 'EDIT_DRAFT')
    return activity_id


def duplicate(con, activity_id, actor, timestamp):
    original = require_activity(con, activity_id)
    require_owner(original, actor)
    if original['status'] != 'CANCELLED' or original['starts_at'] <= timestamp:
        raise RuleError('只有在原活动开始前，才能从已取消活动复制草稿。')
    values = {field: original[field] for field in FIELDS}
    copied_id = save(con, values, actor, timestamp)
    con.execute('UPDATE activities SET source_activity_id=? WHERE id=?', (activity_id, copied_id))
    audit(con, 'activity', copied_id, 'COPY_CANCELLED', f'源活动 #{activity_id}')
    return copied_id


def add_review(con, activity_id, user_id, timestamp):
    snapshot = {key: value for key, value in dict(require_activity(con, activity_id)).items()
                if key in FIELDS or key == 'leader_id'}
    con.execute(
        '''INSERT INTO activity_reviews (activity_id, submitted_by, submitted_at, submitted_snapshot, status)
           VALUES (?, ?, ?, ?, 'PENDING')''',
        (activity_id, user_id, timestamp, json.dumps(snapshot, ensure_ascii=False)),
    )


def submit(con, activity_id, actor, timestamp):
    activity = require_activity(con, activity_id)
    require_owner(activity, actor)
    if activity['status'] != 'DRAFT' or activity['starts_at'] <= timestamp:
        raise RuleError('需提交尚未开始的活动草稿。')
    add_review(con, activity_id, actor['id'], timestamp)
    con.execute("UPDATE activities SET status='PENDING_REVIEW', updated_at=? WHERE id=?", (timestamp, activity_id))
    audit(con, 'activity', activity_id, 'SUBMIT_REVIEW')


def decisions(decision):
    if decision not in ('APPROVED', 'REJECTED'):
        raise RuleError('请选择批准或驳回。')


def review(con, activity_id, actor, timestamp, decision, reason):
    activity = require_activity(con, activity_id)
    require_admin(actor, activity['leader_id'])
    decisions(decision)
    pending = con.execute(
        "SELECT * FROM activity_reviews WHERE activity_id=? AND status='PENDING'", (activity_id,),
    ).fetchone()
    if activity['status'] != 'PENDING_REVIEW' or pending is None:
        raise RuleError('活动已经处理或已撤回。')
    if decision == 'APPROVED' and activity['starts_at'] <= timestamp:
        raise RuleError('活动已到开始时间，无法批准发布。')
    con.execute(
        'UPDATE activity_reviews SET status=?, reviewed_by=?, reviewed_at=?, decision_reason=? WHERE id=?',
        (decision, actor['id'], timestamp, reason, pending['id']),
    )
    status = 'PUBLISHED' if decision == 'APPROVED' else 'DRAFT'
    published_at = timestamp if status == 'PUBLISHED' else None
    con.execute(
        'UPDATE activities SET status=?, first_published_at=COALESCE(first_published_at, ?), updated_at=? WHERE id=?',
        (status, published_at, timestamp, activity_id),
    )
    audit(con, 'activity', activity_id, 'REVIEW_' + decision, reason)
    notify(con, activity['leader_id'], '活动审核结果', f"{activity['title']}：{reason}", True)


def withdraw(con, activity_id, actor, timestamp):
    activity = require_activity(con, activity_id)
    require_owner(activity, actor)
    if current_status(activity, timestamp) != 'PUBLISHED' or activity['capacity'] != activity['remaining']:
        raise RuleError('只有尚未开始且没有有效报名的已发布活动可以撤回。')
    close_capacity(con, activity_id, actor['id'], timestamp, '活动撤回草稿')
    con.execute("UPDATE activities SET status='DRAFT', updated_at=? WHERE id=?", (timestamp, activity_id))
    audit(con, 'activity', activity_id, 'WITHDRAW_PUBLICATION')


def close_capacity(con, activity_id, actor_id, timestamp, reason):
    con.execute(
        '''UPDATE capacity_change_requests SET status='CLOSED', reviewed_by=?, reviewed_at=?, decision_reason=?
           WHERE activity_id=? AND status='PENDING' ''', (actor_id, timestamp, reason, activity_id),
    )


def change_capacity(con, activity_id, actor, timestamp, capacity, reason):
    activity = require_activity(con, activity_id)
    require_owner(activity, actor)
    if current_status(activity, timestamp) != 'PUBLISHED' or capacity == activity['capacity']:
        raise RuleError('仅在已发布且尚未开始时调整人数上限。新上限须与原上限不同。')
    if capacity > activity['capacity']:
        con.execute('UPDATE activities SET capacity=?, updated_at=? WHERE id=?', (capacity, timestamp, activity_id))
        audit(con, 'activity', activity_id, 'INCREASE_CAPACITY', f"{activity['capacity']} → {capacity}，{reason}")
        return '人数上限已增加。'
    if con.execute("SELECT 1 FROM capacity_change_requests WHERE activity_id=? AND status='PENDING'", (activity_id,)).fetchone():
        raise RuleError('已有一份待处理的减额申请。')
    con.execute(
        '''INSERT INTO capacity_change_requests
           (activity_id, submitted_by, proposed_capacity, reason, status, submitted_at)
           VALUES (?, ?, ?, ?, 'PENDING', ?)''',
        (activity_id, actor['id'], capacity, reason, timestamp),
    )
    audit(con, 'activity', activity_id, 'REQUEST_CAPACITY_DECREASE', reason)
    return '减额申请已提交，审核前保持原人数上限。'


def review_capacity(con, activity_id, actor, timestamp, decision, reason):
    activity = require_activity(con, activity_id)
    require_admin(actor, activity['leader_id'])
    decisions(decision)
    pending = con.execute(
        "SELECT * FROM capacity_change_requests WHERE activity_id=? AND status='PENDING'", (activity_id,),
    ).fetchone()
    if pending is None or current_status(activity, timestamp) != 'PUBLISHED':
        raise RuleError('当前没有可处理的减额申请。')
    capacity = pending['proposed_capacity']
    if decision == 'APPROVED':
        if capacity < activity['capacity'] - activity['remaining']:
            decision = 'REJECTED'
            reason = '新上限低于当前有效报名人数。' + reason
        else:
            con.execute('UPDATE activities SET capacity=?, updated_at=? WHERE id=?', (capacity, timestamp, activity_id))
    con.execute(
        'UPDATE capacity_change_requests SET status=?, reviewed_by=?, reviewed_at=?, decision_reason=? WHERE id=?',
        (decision, actor['id'], timestamp, reason, pending['id']),
    )
    audit(con, 'activity', activity_id, 'CAPACITY_' + decision, reason)
    notify(con, activity['leader_id'], '活动减额审核结果', f"{activity['title']}：{reason}", True)


def register(con, activity_id, actor, timestamp):
    activity = require_activity(con, activity_id)
    eligible(con, actor['id'])
    if current_status(activity, timestamp) != 'PUBLISHED' or timestamp >= activity['registration_deadline_at']:
        raise RuleError('活动尚未开放报名或已截止。')
    if con.execute(
        f'SELECT 1 FROM registrations WHERE activity_id=? AND user_id=? AND {ACTIVE}', (activity_id, actor['id']),
    ).fetchone():
        raise RuleError('你已经有一条有效报名。')
    if activity['remaining'] <= 0:
        raise RuleError('活动已满员。')
    prior = con.execute(
        "SELECT id FROM registrations WHERE activity_id=? AND user_id=? AND status='CANCELLED'",
        (activity_id, actor['id']),
    )
    for registration in prior:
        close_exception(con, registration['id'], timestamp, '用户重新报名，关闭旧申请')
    registration_id = con.execute(
        '''INSERT INTO registrations (activity_id, user_id, status, registered_at, status_changed_at)
           VALUES (?, ?, 'REGISTERED', ?, ?)''',
        (activity_id, actor['id'], timestamp, timestamp),
    ).lastrowid
    audit(con, 'registration', registration_id, 'REGISTER', f'活动 #{activity_id}')


def close_exception(con, registration_id, timestamp, reason):
    result = con.execute(
        '''UPDATE exception_requests SET status='CLOSED', decided_at=?, decision_reason=?
           WHERE registration_id=? AND status='PENDING' ''', (timestamp, reason, registration_id),
    )
    if result.rowcount:
        registration = get_registration(con, registration_id)
        notify(con, registration['user_id'], '例外取消申请已关闭', reason, True)


def finish_registration(con, registration, activity, actor_id, timestamp, reason, terminated=False, notice='报名取消'):
    from equipment_model import release_for_registration

    registration_id = registration['id']
    if terminated:
        status = 'ACTIVITY_TERMINATED' if registration['status'] == 'REGISTERED' else registration['status']
        con.execute(
            '''UPDATE registrations SET status=?, activity_terminated_at=?, status_changed_at=?, closed_by=?,
                   closure_reason=? WHERE id=?''', (status, timestamp, timestamp, actor_id, reason, registration_id),
        )
    elif registration['status'] != 'COMPLETED':
        con.execute(
            '''UPDATE registrations SET status='CANCELLED', cancelled_at=?, status_changed_at=?, closed_by=?,
                   closure_reason=? WHERE id=?''', (timestamp, timestamp, actor_id, reason, registration_id),
        )
    close_exception(con, registration_id, timestamp, reason)
    release_for_registration(con, registration_id, reason)
    audit(con, 'registration', registration_id, 'TERMINATED' if terminated else 'CANCELLED', reason)
    notify(con, registration['user_id'], notice, f"{activity['title']}：{reason}", True)


def end_early(con, activity_id, actor, timestamp, reason):
    activity = require_activity(con, activity_id)
    if actor['role'] == 'ADMIN':
        require_admin(actor, activity['leader_id'])
    else:
        require_owner(activity, actor)
    status = current_status(activity, timestamp)
    if status not in ('DRAFT', 'PENDING_REVIEW', 'PUBLISHED', 'IN_PROGRESS') or timestamp >= activity['ends_at']:
        raise RuleError('活动已结束或已取消。')
    terminated = status == 'IN_PROGRESS'
    if not terminated and timestamp >= activity['starts_at']:
        raise RuleError('只能在计划开始前取消尚未开始的活动。')
    con.execute(
        '''UPDATE activities SET status=?, terminated=?, closed_at=?, closed_by=?, closure_reason=?, updated_at=?
           WHERE id=?''',
        ('ENDED' if terminated else 'CANCELLED', int(terminated), timestamp, actor['id'], reason, timestamp, activity_id),
    )
    con.execute(
        '''UPDATE activity_reviews SET status='CLOSED', reviewed_at=?, reviewed_by=?, decision_reason=?
           WHERE activity_id=? AND status='PENDING' ''', (timestamp, actor['id'], reason, activity_id),
    )
    close_capacity(con, activity_id, actor['id'], timestamp, reason)
    registrations = con.execute(f'SELECT * FROM registrations WHERE activity_id=? AND {ACTIVE}', (activity_id,)).fetchall()
    notice = '活动中止' if terminated else '活动取消'
    for registration in registrations:
        finish_registration(con, registration, activity, actor['id'], timestamp, reason, terminated, notice)
    notify(con, activity['leader_id'], notice, f"{activity['title']}：{reason}", True)
    audit(con, 'activity', activity_id, 'TERMINATE' if terminated else 'CANCEL', reason)


def ask_cancel(con, activity_id, actor, timestamp, reason):
    activity = require_activity(con, activity_id)
    registration = con.execute(
        f'SELECT * FROM registrations WHERE activity_id=? AND user_id=? AND {ACTIVE}', (activity_id, actor['id']),
    ).fetchone()
    if registration is None or registration['status'] != 'REGISTERED' or timestamp >= activity['starts_at']:
        raise RuleError('仅能在活动开始前处理本人尚未签到的有效报名。')
    if len(reason) > 1000:
        raise RuleError('理由最多 1000 个字符。')
    if activity['starts_at'] - timestamp >= DAY:
        finish_registration(con, registration, activity, actor['id'], timestamp, reason or '用户取消报名')
        return '报名已取消，未借出的关联预约已同步释放。'
    if not reason:
        raise RuleError('距活动开始不足 24 小时，申请例外取消时请填写理由。')
    if con.execute("SELECT 1 FROM exception_requests WHERE registration_id=? AND status='PENDING'", (registration['id'],)).fetchone():
        raise RuleError('这份报名已有等待处理的例外申请。')
    cursor = con.execute(
        "INSERT INTO exception_requests (registration_id, submitted_at, reason, status) VALUES (?, ?, ?, 'PENDING')",
        (registration['id'], timestamp, reason),
    )
    audit(con, 'exception', cursor.lastrowid, 'SUBMIT', reason)
    notify(con, actor['id'], '已提交例外取消申请', f"{activity['title']}：审核前报名仍然有效。", True)
    return '例外申请已提交。审核前报名仍有效。'


def review_exception(con, activity_id, exception_id, actor, timestamp, decision, reason):
    activity = require_activity(con, activity_id)
    request = con.execute('SELECT * FROM exception_requests WHERE id=?', (exception_id,)).fetchone()
    if request is None or request['status'] != 'PENDING':
        raise RuleError('例外申请不存在或已处理。')
    registration = get_registration(con, request['registration_id'])
    if registration['activity_id'] != activity_id:
        raise RuleError('申请与活动不匹配。')
    require_admin(actor, registration['user_id'])
    decisions(decision)
    if registration['status'] != 'REGISTERED' or activity['status'] == 'CANCELLED' or activity['terminated']:
        decision = 'CLOSED'
        reason = '报名已签到、结束或状态已变更。' + reason
    con.execute(
        'UPDATE exception_requests SET status=?, decided_by=?, decided_at=?, decision_reason=? WHERE id=?',
        (decision, actor['id'], timestamp, reason, exception_id),
    )
    if decision == 'APPROVED':
        finish_registration(con, registration, activity, actor['id'], timestamp, reason)
    audit(con, 'exception', exception_id, decision, reason)
    notify(con, registration['user_id'], '例外取消处理结果', f"{activity['title']}：{reason}", True)


def attendance(con, activity_id, registration_id, actor, timestamp, operation,
               occurred=None, outcome=None, reason=None, evidence=None):
    activity = require_activity(con, activity_id)
    require_owner(activity, actor)
    registration = get_registration(con, registration_id)
    if registration is None or registration['activity_id'] != activity_id or registration['status'] == 'CANCELLED':
        raise RuleError('该报名不存在、属于其他活动或已经取消。')
    state = current_status(activity, timestamp)
    original = None
    if operation == 'CHECK_IN':
        if state != 'IN_PROGRESS' or registration['status'] != 'REGISTERED':
            raise RuleError('只能在活动进行中为尚未签到的参与者登记签到。')
        occurred, outcome = timestamp, 'CHECKED_IN'
    elif operation == 'COMPLETE':
        if state != 'ENDED' or activity['terminated'] or registration['status'] != 'CHECKED_IN':
            raise RuleError('活动正常结束后，只能为已签到人员确认完成。')
        occurred, outcome = activity['ends_at'], 'COMPLETED'
    elif operation == 'CORRECT':
        if outcome not in ('REGISTERED', 'CHECKED_IN', 'COMPLETED') or not reason or not evidence:
            raise RuleError('更正须填写结果、理由和事实依据。')
        if state not in ('IN_PROGRESS', 'ENDED') or occurred is None:
            raise RuleError('只能更正已开始活动的参与事实。')
        end = activity['closed_at'] if activity['terminated'] else activity['ends_at']
        if not activity['starts_at'] <= occurred <= min(end, timestamp):
            raise RuleError('事实时间必须在活动开始与实际结束之间，且不能晚于当前。')
        if outcome == 'COMPLETED' and (state != 'ENDED' or activity['terminated'] or occurred != end):
            raise RuleError('仅可对正常结束的活动按计划结束时刻确认完成。')
        if outcome == 'REGISTERED' and activity['terminated']:
            outcome = 'ACTIVITY_TERMINATED'
        previous = con.execute(
            '''SELECT id FROM attendance_records WHERE registration_id=? AND operation<>'ABSENCE_EVIDENCE'
               ORDER BY id DESC LIMIT 1''', (registration_id,),
        ).fetchone()
        original = previous['id'] if previous else None
    elif operation == 'ABSENCE_EVIDENCE':
        if state != 'ENDED' or activity['terminated'] or registration['status'] != 'REGISTERED' or not evidence:
            raise RuleError('正常结束且无签到的活动报名方可提交缺席证据。')
        occurred, outcome = activity['ends_at'], None
    else:
        raise RuleError('未知的参与记录操作。')
    if operation in ('CORRECT', 'ABSENCE_EVIDENCE') and con.execute(
        '''SELECT 1 FROM attendance_records WHERE registration_id=? AND operation=? AND occurred_at=?
               AND result_status IS ? AND reason=? AND evidence_reference=? AND recorded_by=?''',
        (registration_id, operation, occurred, outcome, reason, evidence, actor['id']),
    ).fetchone():
        return
    con.execute(
        '''INSERT INTO attendance_records
           (registration_id, recorded_by, operation, original_record_id, occurred_at, recorded_at,
            result_status, reason, evidence_reference) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (registration_id, actor['id'], operation, original, occurred, timestamp, outcome, reason, evidence),
    )
    if outcome is not None:
        con.execute('UPDATE registrations SET status=?, status_changed_at=? WHERE id=?', (outcome, timestamp, registration_id))
    if outcome in ('CHECKED_IN', 'COMPLETED'):
        close_exception(con, registration_id, timestamp, '已有签到或完成记录')
    audit(con, 'registration', registration_id, operation, reason or '')
