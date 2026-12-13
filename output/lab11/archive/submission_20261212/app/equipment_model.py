import hashlib
import json
from datetime import datetime

from core import SHANGHAI, RuleError, audit, eligible, notify, now


ITEM_QUERY = """
SELECT i.*, o.borrower_id, o.registration_id, e.leader_id,
       p.name, p.asset_no, p.handover_location, u.display_name AS borrower_name,
       h.id AS handover_id, h.borrowed_at, h.actual_returned_at, h.returned_recorded_at,
       h.acceptance_completed_at, h.condition_code, h.condition_notes
FROM reservation_items i JOIN reservation_orders o ON o.id = i.order_id
JOIN equipment_instances e ON e.id = i.equipment_id
JOIN equipment_profile_versions p ON p.id = i.profile_version_id
JOIN users u ON u.id = o.borrower_id
LEFT JOIN handover_records h ON h.item_id = i.id
"""

ITEM_LABELS = {
    'PENDING_PICKUP': '待取用',
    'BORROWED': '借用中',
    'OVERDUE_NOT_RETURNED': '逾期未还',
    'COMPLETED': '已完成',
    'CANCELLED': '已取消',
}

EXCEPTIONS = {
    'MAINTENANCE': '装备维修，交接可能受影响',
    'RETIRED': '装备停用，交接可能受影响',
    'LOCKED': '装备暂时锁定',
    'LATE_HANDOVER': '前次借还可能影响交接',
}


def equipment(con, identifier):
    row = con.execute('SELECT * FROM equipment_instances WHERE id = ?', (identifier,)).fetchone()
    if row is None:
        raise RuleError('没有找到此装备。', 404)
    return row


def item(con, identifier):
    row = con.execute(ITEM_QUERY + ' WHERE i.id = ?', (identifier,)).fetchone()
    if row is None:
        raise RuleError('没有找到此预约明细。', 404)
    return row


def status_label(row, timestamp):
    if row['status'] == 'BORROWED':
        if row['actual_returned_at'] is not None:
            return '待验收'
        if timestamp > row['due_at']:
            return '逾期未还'
    return ITEM_LABELS[row['status']]


def get_limit(con):
    return con.execute("""
        SELECT * FROM settings_versions
        WHERE setting_key = 'INDEPENDENT_MAX_HOURS' AND superseded_at IS NULL
    """).fetchone()


def set_limit(con, hours, actor, timestamp):
    if not 1 <= hours <= 87600:
        raise RuleError('请输入 1 至 87600 之间的整数小时。')
    current = get_limit(con)
    con.execute('UPDATE settings_versions SET superseded_at = ? WHERE id = ?',
                (timestamp, current['id']))
    con.execute("""INSERT INTO settings_versions
        (setting_key,version_no,integer_value,changed_by,effective_at)
        VALUES ('INDEPENDENT_MAX_HOURS',?,?,?,?)""",
                (current['version_no'] + 1, hours, actor, timestamp))
    audit(con, 'equipment_settings', current['id'], '更新独立预约借期上限', str(hours))


def create_profile(con, equipment_id, actor, data, timestamp, submit):
    if equipment_id is None:
        equipment_id = con.execute('INSERT INTO equipment_instances(leader_id,created_at) VALUES (?,?)',
                                   (actor, timestamp)).lastrowid
    elif equipment(con, equipment_id)['leader_id'] != actor:
        raise RuleError('只能编辑本人管辖的装备。', 403)
    con.execute("""
        UPDATE equipment_reviews SET status='CLOSED', reviewed_at=?, decision_reason='新版资料替代'
        WHERE status='PENDING' AND profile_version_id IN
               (SELECT id FROM equipment_profile_versions WHERE equipment_id=?)
    """, (timestamp, equipment_id))
    con.execute("""UPDATE equipment_profile_versions SET status='CLOSED'
                   WHERE equipment_id=? AND status IN ('DRAFT','PENDING')""", (equipment_id,))
    con.execute('INSERT INTO equipment_types(name) VALUES (?) ON CONFLICT(name) DO NOTHING',
                (data['type_name'],))
    type_id = con.execute('SELECT id FROM equipment_types WHERE name = ?', (data['type_name'],)).fetchone()['id']
    version = con.execute(
        'SELECT coalesce(max(version_no),0) + 1 FROM equipment_profile_versions WHERE equipment_id = ?',
        (equipment_id,)).fetchone()[0]
    profile_id = con.execute("""INSERT INTO equipment_profile_versions
        (equipment_id,version_no,type_id,asset_no,name,description,handover_location,status,created_by,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (equipment_id, version, type_id, data['asset_no'], data['name'], data['description'],
         data['handover_location'], 'PENDING' if submit else 'DRAFT', actor, timestamp)).lastrowid
    con.executemany("""INSERT INTO equipment_service_windows
        (profile_version_id,weekday,opens_minute,closes_minute) VALUES (?,?,?,?)""",
        [(profile_id, day, data['opens_minute'], data['closes_minute']) for day in data['weekdays']])
    if submit:
        con.execute("""INSERT INTO equipment_reviews(profile_version_id,submitted_by,submitted_at,status)
                       VALUES (?,?,?,'PENDING')""", (profile_id, actor, timestamp))
    audit(con, 'equipment', equipment_id, '提交资料审核' if submit else '保存资料草稿',
          {'version': version})
    return equipment_id


def review_profile(con, profile_id, actor, decision, reason, timestamp):
    profile = con.execute("""SELECT p.*, e.leader_id FROM equipment_profile_versions p
        JOIN equipment_instances e ON e.id=p.equipment_id WHERE p.id=?""", (profile_id,)).fetchone()
    if profile is None or profile['status'] != 'PENDING':
        raise RuleError('该版本已经处理，或已被新版资料替代。', 409)
    if profile['created_by'] == actor or profile['leader_id'] == actor:
        raise RuleError('不能审核本人负责或提交的资料。', 403)
    if decision == 'APPROVED':
        conflict = con.execute("""SELECT 1 FROM equipment_instances
            WHERE current_asset_no=? AND id<>?""", (profile['asset_no'], profile['equipment_id'])).fetchone()
        if conflict:
            raise RuleError('该资产编号已用于其他装备。', 409)
        con.execute("""UPDATE equipment_instances SET current_approved_version_id=?,current_asset_no=?,
            status=CASE WHEN status='DRAFT' THEN 'ACTIVE' ELSE status END WHERE id=?""",
            (profile_id, profile['asset_no'], profile['equipment_id']))
    con.execute('UPDATE equipment_profile_versions SET status=? WHERE id=?', (decision, profile_id))
    con.execute("""UPDATE equipment_reviews SET status=?,reviewed_by=?,reviewed_at=?,decision_reason=?
        WHERE profile_version_id=? AND status='PENDING'""", (decision, actor, timestamp, reason, profile_id))
    audit(con, 'equipment', profile['equipment_id'], '审核装备资料',
          {'profile_id': profile_id, 'status': decision, 'reason': reason})
    notify(con, profile['created_by'], '装备资料审核结果', f"{profile['name']} · {reason}", True)
    return profile['equipment_id']


def in_service_window(con, profile_id, timestamp):
    local = datetime.fromtimestamp(timestamp, SHANGHAI)
    minute = local.hour * 60 + local.minute
    return con.execute("""SELECT 1 FROM equipment_service_windows
        WHERE profile_version_id=? AND weekday=? AND opens_minute<=? AND closes_minute>?""",
        (profile_id, local.isoweekday(), minute, minute)).fetchone() is not None


def pickup_deadline(row):
    return min(row['pickup_at'] + 7200, row['due_at'])


def availability(con, gear, pickup, due, timestamp, skip_item=0):
    profile = gear['current_approved_version_id']
    if profile is None:
        return 'EQUIPMENT_UNAPPROVED', '尚未通过审核'
    if gear['locked']:
        return 'EQUIPMENT_LOCKED', '已临时锁定'
    if gear['status'] != 'ACTIVE':
        return 'EQUIPMENT_UNAVAILABLE', '维修中或已停用'
    if not all(in_service_window(con, profile, moment) for moment in (pickup, due)):
        return 'OUTSIDE_SERVICE_WINDOW', '取还时间均须落在交接服务时间内'
    if con.execute("""SELECT 1 FROM reservation_items i JOIN handover_records h ON h.item_id=i.id
        WHERE i.equipment_id=? AND h.acceptance_completed_at IS NULL
        AND (h.actual_returned_at IS NOT NULL OR i.due_at<?)""", (gear['id'], timestamp)).fetchone():
        return 'HANDOVER_BLOCKED', '上一笔借出逾期或待验收'
    if con.execute("""SELECT 1 FROM reservation_items
        WHERE equipment_id=? AND id<>? AND occupancy_released_at IS NULL
        AND status IN ('PENDING_PICKUP','BORROWED','OVERDUE_NOT_RETURNED')
        AND (status<>'PENDING_PICKUP' OR min(pickup_at+7200,due_at)>?)
        AND pickup_at<? AND due_at>?""", (gear['id'], skip_item, timestamp, due, pickup)).fetchone():
        return 'TIME_CONFLICT', '时段已被预约，请调整时段或更换装备'
    return None


def registration_for_order(con, borrower, registration_id):
    row = con.execute("""SELECT r.id,a.starts_at,a.ends_at FROM registrations r
        JOIN activities a ON a.id=r.activity_id WHERE r.id=? AND r.user_id=?
        AND r.status IN ('REGISTERED','CHECKED_IN','COMPLETED')
        AND r.cancelled_at IS NULL AND r.activity_terminated_at IS NULL
        AND a.status IN ('PUBLISHED','IN_PROGRESS') AND a.terminated=0""",
        (registration_id, borrower)).fetchone()
    if row is None:
        raise RuleError('关联预约需要本人在有效活动中的有效报名。', 409)
    return row


def reserve(con, borrower, identifiers, pickup, due, registration_id, request_key, timestamp):
    payload = json.dumps([identifiers, pickup, due, registration_id], separators=(',', ':'))
    digest = hashlib.sha256(payload.encode()).hexdigest()
    prior = con.execute("""SELECT id,request_digest FROM reservation_orders
                           WHERE borrower_id=? AND request_key=?""", (borrower, request_key)).fetchone()
    if prior:
        if prior['request_digest'] != digest:
            raise RuleError('提交编号已用于其他预约内容，请刷新后重试。', 409)
        return prior['id']
    eligible(con, borrower)
    registration = None
    limit = None
    if registration_id is not None:
        registration = registration_for_order(con, borrower, registration_id)
        if pickup is None and due is None:
            pickup, due = registration['starts_at'], registration['ends_at']
    else:
        limit = get_limit(con)
    if pickup is None or due is None or pickup < timestamp or due <= pickup:
        raise RuleError('请选择完整借期。取用时间不得早于当前时间，应还时间须晚于取用时间。')
    if registration and (pickup > registration['starts_at'] or due < registration['ends_at']):
        raise RuleError('活动关联预约的借期必须覆盖活动全程。', 409)
    if limit and due - pickup > limit['integer_value'] * 3600:
        raise RuleError(f"独立借期不能超过 {limit['integer_value']} 小时。", 409)
    selected = [equipment(con, identifier) for identifier in identifiers]
    results = []
    failed = False
    for gear in selected:
        unavailable = availability(con, gear, pickup, due, timestamp)
        failed = failed or unavailable is not None
        label = gear['current_asset_no'] or f"装备 {gear['id']}"
        results.append(f"{label}：{unavailable[1] if unavailable else '该件条件通过'}")
    if failed:
        raise RuleError('整批预约未生效。' + '；'.join(results), 409)
    order_id = con.execute("""INSERT INTO reservation_orders
        (borrower_id,registration_id,limit_version_id,request_key,request_digest,created_at) VALUES (?,?,?,?,?,?)""",
        (borrower, registration_id, limit['id'] if limit else None, request_key, digest, timestamp)).lastrowid
    con.executemany("""INSERT INTO reservation_items
        (order_id,equipment_id,profile_version_id,pickup_at,due_at,status,status_changed_at)
        VALUES (?,?,?,?,?,'PENDING_PICKUP',?)""",
        [(order_id, gear['id'], gear['current_approved_version_id'], pickup, due, timestamp)
         for gear in selected])
    audit(con, 'reservation', order_id, '批量预约成功', {'equipment_ids': identifiers})
    return order_id


def cancel(con, row, timestamp, reason, actor=None):
    if row['status'] != 'PENDING_PICKUP':
        return False
    con.execute("""UPDATE reservation_items SET status='CANCELLED',occupancy_released_at=?,
        status_changed_at=?,cancelled_by=?,cancellation_reason=? WHERE id=?""",
        (timestamp, timestamp, actor, reason, row['id']))
    audit(con, 'reservation_item', row['id'], '取消单件预约', reason)
    notify(con, row['borrower_id'], '装备预约已取消', f"{row['name']} · {reason}")
    return True


def release_for_registration(con, registration_id, reason):
    timestamp = now()
    rows = con.execute(ITEM_QUERY + ' WHERE o.registration_id = ?', (registration_id,)).fetchall()
    for row in rows:
        if row['status'] == 'PENDING_PICKUP':
            cancel(con, row, timestamp, reason)
        elif row['status'] in ('BORROWED', 'OVERDUE_NOT_RETURNED'):
            body = f"{row['name']} 已实际借出。{reason}，请继续完成归还与验收。"
            for receiver in {row['borrower_id'], row['leader_id']}:
                notify(con, receiver, '关联活动或报名已取消', body, True)


def refresh_exceptions(con, equipment_id, timestamp):
    gear = equipment(con, equipment_id)
    rows = con.execute(ITEM_QUERY + " WHERE i.equipment_id=? AND i.status='PENDING_PICKUP'",
                       (equipment_id,)).fetchall()
    unsettled = con.execute("""SELECT 1 FROM reservation_items i
        JOIN handover_records h ON h.item_id=i.id WHERE i.equipment_id=?
        AND h.acceptance_completed_at IS NULL AND (h.actual_returned_at IS NOT NULL OR i.due_at<?)""",
        (equipment_id, timestamp)).fetchone()
    if gear['locked']:
        code = 'LOCKED'
    elif gear['status'] in ('MAINTENANCE', 'RETIRED'):
        code = gear['status']
    else:
        code = 'LATE_HANDOVER' if unsettled else None
    for row in rows:
        if row['exception_code'] == code:
            continue
        con.execute('UPDATE reservation_items SET exception_code=?,exception_marked_at=? WHERE id=?',
                    (code, timestamp if code else None, row['id']))
        if code:
            notify(con, row['borrower_id'], '装备可能无法交付', f"{row['name']} · {EXCEPTIONS[code]}", True)


def set_equipment_state(con, gear, actor, operation, reason, timestamp):
    if gear['current_approved_version_id'] is None:
        raise RuleError('装备应先通过资料审核。', 409)
    if operation in ('lock', 'unlock'):
        lock = int(operation == 'lock')
        if gear['locked'] == lock:
            return
        con.execute("""UPDATE equipment_instances SET locked=?,locked_by=?,locked_at=?,lock_reason=?
            WHERE id=?""", (lock, actor if lock else None, timestamp if lock else None,
                            reason if lock else None, gear['id']))
    else:
        if gear['status'] == operation:
            return
        con.execute('UPDATE equipment_instances SET status=? WHERE id=?', (operation, gear['id']))
    audit(con, 'equipment', gear['id'], '调整状态', {'operation': operation, 'reason': reason})
    refresh_exceptions(con, gear['id'], timestamp)


def substitute(con, row, replacement_id, actor, consent_reference, reason, timestamp):
    if row['status'] != 'PENDING_PICKUP' or timestamp >= pickup_deadline(row):
        raise RuleError('只能更换取用截止前、尚未借出的装备。', 409)
    if replacement_id == row['equipment_id']:
        raise RuleError('请选择另一件装备。')
    replacement = equipment(con, replacement_id)
    failure = availability(con, replacement, row['pickup_at'], row['due_at'], timestamp)
    if failure:
        raise RuleError(f'替代装备不可预约：{failure[1]}。', 409)
    if con.execute('SELECT 1 FROM reservation_items WHERE order_id=? AND equipment_id=?',
                   (row['order_id'], replacement['id'])).fetchone():
        raise RuleError('本预约单已包含这件替代装备。', 409)
    con.execute("""INSERT INTO equipment_substitutions(item_id,from_equipment_id,to_equipment_id,
        from_profile_version_id,to_profile_version_id,approved_by,consented_at,consent_reference,changed_at,reason)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (row['id'], row['equipment_id'], replacement['id'], row['profile_version_id'],
         replacement['current_approved_version_id'], actor, timestamp, consent_reference, timestamp, reason))
    con.execute("""UPDATE reservation_items SET equipment_id=?,profile_version_id=?,
        exception_code=NULL,exception_marked_at=NULL WHERE id=?""",
        (replacement['id'], replacement['current_approved_version_id'], row['id']))
    audit(con, 'reservation_item', row['id'], '更换装备', reason)
    notify(con, row['borrower_id'], '预约装备已更换', f"替代装备编号 {replacement['current_asset_no']}。", True)


def borrow(con, row, actor, timestamp):
    if row['status'] in ('BORROWED', 'OVERDUE_NOT_RETURNED') and row['borrowed_at'] is not None:
        return
    if row['status'] != 'PENDING_PICKUP' or not row['pickup_at'] <= timestamp < pickup_deadline(row):
        raise RuleError('当前时间不在允许的取用时段内。', 409)
    gear = equipment(con, row['equipment_id'])
    if gear['locked'] or gear['status'] != 'ACTIVE':
        raise RuleError('装备当前不可借出，请协调更换。', 409)
    if not in_service_window(con, row['profile_version_id'], timestamp):
        raise RuleError('当前时间不在原约定的交接服务时间内。', 409)
    if con.execute("""SELECT 1 FROM reservation_items i JOIN handover_records h ON h.item_id=i.id
        WHERE i.equipment_id=? AND h.acceptance_completed_at IS NULL""", (gear['id'],)).fetchone():
        raise RuleError('上一笔借出尚未验收，不能再次借出。', 409)
    con.execute('INSERT INTO handover_records(item_id,borrowed_by,borrowed_at) VALUES (?,?,?)',
                (row['id'], actor, timestamp))
    con.execute("UPDATE reservation_items SET status='BORROWED',status_changed_at=? WHERE id=?",
                (timestamp, row['id']))
    audit(con, 'reservation_item', row['id'], '借出装备')


def record_return(con, row, actor, actual_returned_at, timestamp):
    from governance_model import record_overdue, revoke_mistaken_overdue

    if row['actual_returned_at'] == actual_returned_at:
        return
    if row['status'] not in ('BORROWED','OVERDUE_NOT_RETURNED') or row['actual_returned_at'] is not None:
        raise RuleError('当前交接不能录入实际交回。', 409)
    if not row['borrowed_at'] <= actual_returned_at <= timestamp:
        raise RuleError('实际交回时间不得早于借出或晚于录入时刻。')
    con.execute("""UPDATE handover_records SET actual_returned_at=?,return_recorded_by=?,returned_recorded_at=?
        WHERE item_id=?""", (actual_returned_at, actor, timestamp, row['id']))
    con.execute("UPDATE reservation_items SET status='BORROWED',status_changed_at=? WHERE id=?",
                (timestamp, row['id']))
    if actual_returned_at > row['due_at']:
        record_overdue(con, row['id'], row['borrower_id'], row['due_at'], timestamp)
    else:
        revoke_mistaken_overdue(con, row['id'], '实际交回未晚于应还时刻', timestamp, actor)
    audit(con, 'reservation_item', row['id'], '记录实际交回', {'actual_returned_at': actual_returned_at})
    refresh_exceptions(con, row['equipment_id'], timestamp)


def report_damage(con, gear, actor, description, timestamp, handover_id=None):
    con.execute("""INSERT INTO damage_reports(equipment_id,handover_id,reported_by,reported_at,
        description,discovered_at) VALUES (?,?,?,?,?,?)""",
        (gear['id'], handover_id, actor, timestamp, description, timestamp))
    if gear['status'] != 'RETIRED':
        set_equipment_state(con, gear, actor, 'MAINTENANCE', description, timestamp)
    audit(con, 'equipment', gear['id'], '报损', description)


def accept(con, row, actor, condition, notes, timestamp):
    if row['status'] == 'COMPLETED' and row['condition_code'] == condition and (row['condition_notes'] or '') == notes:
        return
    if row['status'] != 'BORROWED' or row['actual_returned_at'] is None:
        raise RuleError('请先如实登记实际交回，再办理验收。', 409)
    if condition not in ('INTACT', 'DAMAGED') or (condition == 'DAMAGED' and not notes):
        raise RuleError('请选择验收结果，发现损坏时请填写具体说明。')
    con.execute("""UPDATE handover_records SET accepted_by=?,acceptance_completed_at=?,condition_code=?,
        condition_notes=? WHERE item_id=?""", (actor, timestamp, condition, notes, row['id']))
    con.execute("""UPDATE reservation_items SET status='COMPLETED',status_changed_at=?,occupancy_released_at=?
        WHERE id=?""", (timestamp, timestamp, row['id']))
    gear = equipment(con, row['equipment_id'])
    if condition == 'DAMAGED':
        report_damage(con, gear, actor, notes, timestamp, row['handover_id'])
    refresh_exceptions(con, gear['id'], timestamp)
    audit(con, 'reservation_item', row['id'], '完成验收', {'result': condition, 'notes': notes})


def sweep(con, timestamp):
    from governance_model import record_overdue

    expired = con.execute(ITEM_QUERY + """
        WHERE i.status='PENDING_PICKUP' AND min(i.pickup_at+7200,i.due_at)<=?
    """, (timestamp,)).fetchall()
    for row in expired:
        cancel(con, row, timestamp, '已到取用截止，尚未借出')
    overdue = con.execute(ITEM_QUERY + """
        WHERE i.status='BORROWED' AND i.due_at<? AND h.actual_returned_at IS NULL
    """, (timestamp,)).fetchall()
    for row in overdue:
        record_overdue(con, row['id'], row['borrower_id'], row['due_at'], timestamp)
        con.execute("UPDATE reservation_items SET status='OVERDUE_NOT_RETURNED',status_changed_at=? WHERE id=?",
                    (timestamp, row['id']))
        refresh_exceptions(con, row['equipment_id'], timestamp)


def seed(con, leader_id, timestamp):
    con.execute("""INSERT OR IGNORE INTO settings_versions(setting_key,version_no,integer_value,effective_at)
                   VALUES ('INDEPENDENT_MAX_HOURS',1,168,?)""", (timestamp,))
    equipment_data = (
        ('登山杖', 'GEAR-101', '铝合金登山杖', '适合低难度徒步。交接时请确认锁扣和杖尖护套。'),
        ('照明', 'GEAR-102', '充电式户外头灯', '三档调光，随灯包含 USB 充电线。'),
        ('防护', 'GEAR-103', '便携防雨罩', '适用于 30–45 L 登山包，交接时检查抽绳。'),
    )
    for type_name, asset_no, name, description in equipment_data:
        gear = con.execute('SELECT id FROM equipment_instances WHERE current_asset_no=?', (asset_no,)).fetchone()
        if gear:
            continue
        con.execute('INSERT OR IGNORE INTO equipment_types(name) VALUES (?)', (type_name,))
        type_id = con.execute('SELECT id FROM equipment_types WHERE name=?', (type_name,)).fetchone()[0]
        gear_id = con.execute("INSERT INTO equipment_instances(leader_id,status,created_at) VALUES (?,'ACTIVE',?)",
                              (leader_id, timestamp)).lastrowid
        revision = con.execute("""INSERT INTO equipment_profile_versions
            (equipment_id,version_no,type_id,asset_no,name,description,handover_location,status,created_by,created_at)
            VALUES (?,1,?,?,?,?,?,'APPROVED',?,?)""",
            (gear_id, type_id, asset_no, name, description, '校内户外活动器材室', leader_id, timestamp)).lastrowid
        con.execute('UPDATE equipment_instances SET current_asset_no=?,current_approved_version_id=? WHERE id=?',
                    (asset_no, revision, gear_id))
        con.executemany("""INSERT INTO equipment_service_windows
            (profile_version_id,weekday,opens_minute,closes_minute) VALUES (?,?,0,1440)""",
            [(revision, day) for day in range(1, 8)])
