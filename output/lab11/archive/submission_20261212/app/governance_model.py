from core import RuleError, audit, notify, now


RESTRICTION_PERIOD = 30 * 24 * 60 * 60
APPEAL_PERIOD = 7 * 24 * 60 * 60
RESTRICTION_THRESHOLD = 3


def _start_if_due(con, user_id, timestamp):
    basis = con.execute(
        """SELECT v.id FROM violations v
           WHERE v.user_id = ? AND v.status = 'EFFECTIVE'
             AND v.event_at > ? AND v.event_at <= ? AND v.effective_at <= ?
             AND NOT EXISTS (SELECT 1 FROM restriction_basis b WHERE b.violation_id = v.id)
           ORDER BY v.event_at, v.id LIMIT ?""",
        (user_id, timestamp - RESTRICTION_PERIOD, timestamp, timestamp, RESTRICTION_THRESHOLD),
    ).fetchall()
    if len(basis) != RESTRICTION_THRESHOLD:
        return False
    round_id = con.execute(
        "INSERT INTO restrictions (user_id, starts_at, ends_at) VALUES (?, ?, ?)",
        (user_id, timestamp, timestamp + RESTRICTION_PERIOD),
    ).lastrowid
    con.executemany(
        "INSERT INTO restriction_basis (restriction_id, rank_no, violation_id) VALUES (?, ?, ?)",
        [(round_id, rank_no, row["id"]) for rank_no, row in enumerate(basis, 1)],
    )
    audit(con, "restriction", round_id, "开始限制", f"账号 #{user_id}")
    notify(con, user_id, "报名与预约资格受限", "达到违规门槛，个人记录中可查看本轮依据和期限。", True)
    return True


def blocked(con, user_id, timestamp):
    current = con.execute(
        "SELECT id, ends_at FROM restrictions WHERE user_id = ? AND status = 'ACTIVE'", (user_id,)
    ).fetchone()
    if current is None:
        return False
    if timestamp < current["ends_at"]:
        return True
    con.execute(
        "UPDATE restrictions SET status = 'EXPIRED', closed_at = ends_at, closure_reason = ? WHERE id = ?",
        ("达到计划结束时间", current["id"]),
    )
    audit(con, "restriction", current["id"], "限制到期")
    if _start_if_due(con, user_id, current["ends_at"]):
        return blocked(con, user_id, timestamp)
    return False


def sync_restrictions(con, timestamp):
    expired = con.execute(
        "SELECT user_id FROM restrictions WHERE status = 'ACTIVE' AND ends_at <= ?", (timestamp,)
    ).fetchall()
    for row in expired:
        blocked(con, row["user_id"], timestamp)


def _record(con, violation_type, user_id, event_at, observed_at, evidence, *, registration_id=None,
            item_id=None, damage_report_id=None, confirmed_by=None, severity=None):
    already_blocked = blocked(con, user_id, observed_at)
    result = con.execute(
        """INSERT INTO violations
           (user_id, type, registration_id, reservation_item_id, damage_report_id, event_at,
            effective_at, confirmed_by, severity, evidence_summary)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING""",
        (user_id, violation_type, registration_id, item_id, damage_report_id, event_at,
         observed_at, confirmed_by, severity, evidence),
    )
    if result.rowcount == 0:
        return None
    violation_id = result.lastrowid
    audit(con, "violation", violation_id, "确认违规", evidence)
    notify(con, user_id, "有新的违规记录", f"请打开违规记录 #{violation_id} 查看依据和申诉期限。", True)
    if not already_blocked:
        _start_if_due(con, user_id, observed_at)
    return violation_id


def record_overdue(con, user_id, reservation_item_id, event_at, observed_at):
    if observed_at <= event_at:
        return None
    return _record(con, "OVERDUE", user_id, event_at, observed_at, "已实际借出并超过约定应还时间。",
                   item_id=reservation_item_id)


def _revoke(con, violation, reason, actor_id, timestamp):
    if violation["status"] != "EFFECTIVE":
        return False
    con.execute(
        """UPDATE violations SET status = 'REVOKED', revoked_at = ?, revoked_by = ?, revoked_reason = ?
           WHERE id = ?""",
        (timestamp, actor_id, reason, violation["id"]),
    )
    con.execute(
        """UPDATE appeals SET status = 'CLOSED', decided_at = ?, decision_reason = ?
           WHERE violation_id = ? AND status = 'PENDING'""",
        (timestamp, reason, violation["id"]),
    )
    restriction = con.execute(
        """SELECT r.id, r.ends_at FROM restrictions r JOIN restriction_basis b ON b.restriction_id = r.id
           WHERE b.violation_id = ? AND r.status = 'ACTIVE'""",
        (violation["id"],),
    ).fetchone()
    if restriction is not None and timestamp < restriction["ends_at"]:
        con.execute(
            "UPDATE restrictions SET status = 'RELEASED', closed_at = ?, closure_reason = ? WHERE id = ?",
            (timestamp, "原固定依据不足三条", restriction["id"]),
        )
        audit(con, "restriction", restriction["id"], "解除限制", reason)
        notify(con, violation["user_id"], "报名与预约限制已解除", "本轮原固定违规依据不足三条。", True)
    audit(con, "violation", violation["id"], "撤销违规", reason)
    notify(con, violation["user_id"], "违规记录已撤销", reason, True)
    return True


def revoke_mistaken_overdue(con, reservation_item_id, timestamp, actor_id, reason):
    violation = con.execute(
        "SELECT * FROM violations WHERE reservation_item_id = ? AND type = 'OVERDUE'", (reservation_item_id,)
    ).fetchone()
    if violation is not None:
        return _revoke(con, violation, reason, actor_id, timestamp)
    return False


def absence_candidates(con, timestamp):
    return con.execute(
        """SELECT r.id AS source_id, r.user_id, u.display_name, a.title AS subject, a.ends_at AS event_at
           FROM registrations r JOIN activities a ON a.id = r.activity_id JOIN users u ON u.id = r.user_id
           WHERE a.status = 'ENDED' AND a.terminated = 0 AND a.ends_at <= ? AND r.status = 'REGISTERED'
             AND NOT EXISTS (SELECT 1 FROM exception_requests e
                             WHERE e.registration_id = r.id AND e.status IN ('PENDING', 'APPROVED'))
             AND NOT EXISTS (SELECT 1 FROM violations v WHERE v.registration_id = r.id AND v.type = 'ABSENCE')
           ORDER BY a.ends_at DESC, r.id DESC""",
        (timestamp,),
    ).fetchall()


def damage_candidates(con, timestamp):
    return con.execute(
        """SELECT d.id AS source_id, o.borrower_id AS user_id, u.display_name, e.current_asset_no AS subject,
                  h.acceptance_completed_at AS event_at, i.id AS item_id, d.description
           FROM damage_reports d JOIN handover_records h ON h.id = d.handover_id
           JOIN reservation_items i ON i.id = h.item_id AND i.equipment_id = d.equipment_id
           JOIN reservation_orders o ON o.id = i.order_id JOIN users u ON u.id = o.borrower_id
           JOIN equipment_instances e ON e.id = d.equipment_id
           WHERE h.condition_code = 'DAMAGED' AND h.acceptance_completed_at <= ?
             AND NOT EXISTS (SELECT 1 FROM violations v WHERE v.reservation_item_id = i.id AND v.type = 'DAMAGE')
           ORDER BY h.acceptance_completed_at DESC, d.id DESC""",
        (timestamp,),
    ).fetchall()


def confirm(con, category, source_id, evidence, severity, actor_id, timestamp):
    if category == "ABSENCE":
        candidates = absence_candidates(con, timestamp)
    elif category == "DAMAGE":
        candidates = damage_candidates(con, timestamp)
    else:
        raise RuleError("该违规类型不支持人工认定。")
    source = next((candidate for candidate in candidates if candidate["source_id"] == source_id), None)
    if source is None:
        raise RuleError("这条记录已处理，或暂不符合违规认定条件。")
    if category == "DAMAGE":
        evidence = f"报损说明：{source['description']}\n核查依据：{evidence}"
    return _record(con, category, source["user_id"], source["event_at"], timestamp, evidence,
                   registration_id=source_id if category == "ABSENCE" else None,
                   item_id=source["item_id"] if category == "DAMAGE" else None,
                   damage_report_id=source_id if category == "DAMAGE" else None,
                   confirmed_by=actor_id, severity=severity)


def mark_read(con, violation_id, user_id, timestamp):
    con.execute(
        "UPDATE violations SET first_read_at = ? WHERE id = ? AND user_id = ? AND first_read_at IS NULL",
        (timestamp, violation_id, user_id),
    )


def appeal_deadline(violation):
    if violation["first_read_at"] is not None:
        return violation["first_read_at"] + APPEAL_PERIOD
    return None


def can_appeal(violation, timestamp):
    deadline = appeal_deadline(violation)
    return violation["status"] == "EFFECTIVE" and deadline is not None and timestamp <= deadline


def create_appeal(con, violation, reason, timestamp):
    if not can_appeal(violation, timestamp):
        raise RuleError("请先打开违规详情，且须在原申诉期限内提交。")
    pending = con.execute(
        "SELECT id FROM appeals WHERE violation_id = ? AND status = 'PENDING'", (violation["id"],)
    ).fetchone()
    if pending is not None:
        raise RuleError("此违规已有关联待审申诉。")
    appeal_id = con.execute(
        "INSERT INTO appeals (violation_id, submitted_at, reason) VALUES (?, ?, ?)",
        (violation["id"], timestamp, reason),
    ).lastrowid
    audit(con, "appeal", appeal_id, "提交申诉")
    return appeal_id


def decide(con, violation, appeal_id, upheld, reason, actor_id, timestamp):
    if violation["status"] != "EFFECTIVE":
        raise RuleError("这条违规已撤销。")
    state = "UPHELD" if upheld else "REJECTED"
    result = con.execute(
        """UPDATE appeals SET status = ?, decided_by = ?, decided_at = ?, decision_reason = ?
           WHERE id = ? AND violation_id = ? AND status = 'PENDING'""",
        (state, actor_id, timestamp, reason, appeal_id, violation["id"]),
    )
    if result.rowcount == 0:
        raise RuleError("该申诉已处理。")
    audit(con, "appeal", appeal_id, "支持申诉" if upheld else "驳回申诉", reason)
    notify(con, violation["user_id"], "申诉裁决已发布", reason, True)
    if upheld:
        _revoke(con, violation, reason, actor_id, timestamp)


def set_severity(con, violation_id, severity, reason):
    row = con.execute("SELECT severity FROM violations WHERE id = ?", (violation_id,)).fetchone()
    if row["severity"] == severity:
        return
    con.execute("UPDATE violations SET severity = ? WHERE id = ?", (severity, violation_id))
    audit(con, "violation", violation_id, "调整违规分类", f"{row['severity'] or '未定'} → {severity}：{reason}")
