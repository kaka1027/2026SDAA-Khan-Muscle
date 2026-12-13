from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
WIDTH = 874
BOX_WIDTH = 236
BOX_HEIGHT = 70
X = (17, 319, 621)


def read_schema():
    tables = {}
    for row in (ROOT / "schema.txt").read_text(encoding="utf-8").splitlines():
        if row.startswith("# "):
            name, title, owner, rule = row[2:].split("|")
            assert name not in tables, name
            tables[name] = {"title": title, "owner": owner, "rule": rule, "fields": []}
        elif row:
            field, field_type, nullable, key, meaning = row.split("|")
            tables[name]["fields"].append((field, field_type, nullable, key, meaning))

    for name, table in tables.items():
        fields = table["fields"]
        assert len({field[0] for field in fields}) == len(fields), name
        assert any("PK" in field[3] for field in fields), name
        for column, field_type, nullable, key, meaning in fields:
            fk = re.search(r"FK ([a-z_]+)\.([a-z_]+)", key)
            if fk:
                source, target = fk.groups()
                referenced = next(field for field in tables[source]["fields"] if field[0] == target)
                assert "PK" in referenced[3] or "UQ" in referenced[3], (name, column, fk)
                assert field_type == referenced[1], (name, column, referenced)
            if "CK" in key and (match := re.fullmatch(r"V\((\d+)\)", field_type)):
                codes = re.findall(r"[A-Z][A-Z_]{2,}", meaning)
                assert all(len(code) <= int(match[1]) for code in codes), (name, column, codes)
    return tables


def node(name, column, y, *fields, external=False):
    return (name, X[column], y, fields, external)


def anchor(entry, side, shift=0):
    _, x, y, _, _ = entry
    return {
        "L": (x, y + BOX_HEIGHT / 2 + shift),
        "R": (x + BOX_WIDTH, y + BOX_HEIGHT / 2 + shift),
        "T": (x + BOX_WIDTH / 2 + shift, y),
        "B": (x + BOX_WIDTH / 2 + shift, y + BOX_HEIGHT),
    }[side]


def edge(nodes, left, left_side, left_count, right, right_side, right_count, via=(), shifts=(0, 0)):
    start = anchor(nodes[left], left_side, shifts[0])
    end = anchor(nodes[right], right_side, shifts[1])
    points = " ".join(f"{x},{y}" for x, y in (start, *via, end))
    markup = [f'<polyline points="{points}" fill="none" stroke="#466b70" stroke-width="1.7"/>']
    for (x, y), side, count in ((start, left_side, left_count), (end, right_side, right_count)):
        markup.append(f'<circle cx="{x}" cy="{y}" r="2.7" fill="#466b70"/>')
        if side == "T":
            x, y, align = x + 6, y - 6, "start"
        elif side == "B":
            x, y, align = x + 6, y + 15, "start"
        elif side == "L":
            x, y, align = x - 5, y - 5, "end"
        else:
            x, y, align = x + 5, y - 5, "start"
        markup.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" class="count">{escape(count)}</text>'
        )
    return "".join(markup)


def figure(number, heading, caption, entries, relations, height, tables):
    nodes = {entry[0]: entry for entry in entries}
    assert len(nodes) == len(entries)
    paths = "".join(edge(nodes, *relation) for relation in relations)
    boxes = []
    for name, x, y, visible_fields, external in entries:
        title = tables[name]["title"]
        field_map = {field[0]: field for field in tables[name]["fields"]}
        fields = []
        for field_name in visible_fields:
            field = field_map[field_name]
            markers = "/".join(marker for marker in ("PK", "FK", "UQ") if marker in field[3])
            fields.append(f"{markers} {field_name}".strip())
        line = " · ".join(fields)
        lines = [(line, 57)]
        if len(line) > 30 and len(fields) > 1:
            lines = [(" · ".join(fields[:-1]), 52), (fields[-1], 65)]
        keys = "".join(
            f'<text x="{x + 11}" y="{y + line_y}" class="entity-keys">{escape(line)}</text>'
            for line, line_y in lines
        )
        fill = "#eef4f3" if not external else "#f1f3f3"
        stroke = "#3f676a" if not external else "#869296"
        boxes.append(
            f'<rect x="{x}" y="{y}" width="{BOX_WIDTH}" height="{BOX_HEIGHT}" rx="5" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>'
            f'<text x="{x + 11}" y="{y + 20}" class="entity-title">{escape(title)}</text>'
            f'<text x="{x + 11}" y="{y + 38}" class="entity-name">{escape(name)}</text>'
            f'{keys}'
        )
    svg = f"""<svg viewBox="0 0 {WIDTH} {height}" xmlns="http://www.w3.org/2000/svg"
      role="img" aria-label="{escape(heading)}">
      <style>
      text {{ font-family: "Microsoft YaHei", sans-serif; fill: #1d3235; }}
      .count {{ font-family: Arial, sans-serif; font-weight: bold; font-size: 13px; }}
      .entity-title {{ font-size: 15px; font-weight: bold; }}
      .entity-name {{ font-family: Consolas, monospace; font-size: 14px; font-weight: bold; }}
      .entity-keys {{ font-family: Consolas, monospace; font-size: 12px; }}
      </style>
      {paths}{''.join(boxes)}</svg>"""
    (ROOT / f"er-{number}.svg").write_text(svg, encoding="utf-8")
    label = "总图" if number == 0 else f"图 {number}"
    return f'<figure><h3>{label} {heading}</h3>{svg}<figcaption>{caption}</figcaption></figure>'


def diagrams(tables):
    definitions = [
        (
            "集中数据库核心关联",
            "从活动报名、关联预约到线下借还和后续申诉，全都在同一个库里靠外键串起来；独立预约的报名外键留空。用户经角色授权后负责带队或管装备，责任移交、通知和审计则按后面的分图连到具体业务对象。",
            [
                node("users", 1, 18, "id"),
                node("activities", 0, 123, "id", "leader_id"),
                node("registrations", 1, 123, "id", "activity_id", "user_id"),
                node("violations", 2, 123, "id", "registration_id"),
                node("equipment_instances", 0, 228, "id", "leader_id"),
                node("reservation_orders", 1, 228, "id", "registration_id"),
                node("appeals", 2, 228, "id", "violation_id"),
                node("handover_records", 0, 333, "id", "item_id"),
                node("reservation_items", 1, 333, "id", "equipment_id"),
            ],
            [
                ("users", "B", "1", "registrations", "T", "0..*"),
                ("users", "L", "1", "activities", "T", "0..*", ((135, 53),)),
                ("users", "R", "1", "violations", "T", "0..*", ((739, 53),)),
                ("activities", "R", "1", "registrations", "L", "0..*"),
                ("registrations", "R", "0..1", "violations", "L", "0..*"),
                ("registrations", "B", "0..1", "reservation_orders", "T", "0..*"),
                ("violations", "B", "1", "appeals", "T", "0..*"),
                ("reservation_orders", "B", "1", "reservation_items", "T", "1..*"),
                ("equipment_instances", "R", "1", "reservation_items", "T", "0..*", ((285, 263), (285, 315), (351, 315)), (0, -86)),
                ("reservation_items", "L", "1", "handover_records", "R", "0..1"),
                ("reservation_items", "R", "0..1", "violations", "B", "0..*", ((586, 368), (586, 210), (653, 210)), (0, -86)),
            ],
            416,
        ),
        (
            "账号、会话与责任移交",
            "授权历史同时关联账号和角色。每次责任移交涉及交出和接收两位领队，清单按版本存下来；清单里的每一行只对应一个活动、一件装备或一条未完结的预约明细，目标实体见图 2 至图 4。",
            [
                node("roles", 0, 20, "code"),
                node("user_roles", 1, 20, "id", "user_id", "role_code"),
                node("sessions", 2, 20, "id", "user_id"),
                node("users", 1, 132, "id"),
                node("responsibility_transfers", 0, 244, "id", "from_leader_id"),
                node("verification_challenges", 1, 244, "id", "user_id"),
                node("auth_attempts", 2, 244, "id", "challenge_id"),
                node("transfer_items", 0, 356, "id", "transfer_id"),
            ],
            [
                ("roles", "R", "1", "user_roles", "L", "0..*"),
                ("users", "T", "1", "user_roles", "B", "0..*"),
                ("users", "R", "1", "sessions", "B", "0..*", ((739, 167),)),
                ("users", "B", "0..1", "verification_challenges", "T", "0..*"),
                ("verification_challenges", "R", "0..1", "auth_attempts", "L", "0..*"),
                ("users", "L", "1", "responsibility_transfers", "T", "0..*", ((135, 167),)),
                ("responsibility_transfers", "B", "1", "transfer_items", "T", "0..*"),
            ],
            443,
        ),
        (
            "活动、报名与例外",
            "每条报名都对应一场活动和一个用户账号，签到事实和例外申请跟着报名一起保存。关联预约通过报名 ID 挂接，取消后重新报名会生成新的报名 ID。",
            [
                node("activity_reviews", 0, 18, "id", "activity_id"),
                node("activities", 1, 18, "id", "leader_id"),
                node("capacity_change_requests", 2, 18, "id", "activity_id"),
                node("users", 0, 130, "id", external=True),
                node("registrations", 1, 130, "id", "activity_id", "user_id"),
                node("attendance_records", 0, 242, "id", "registration_id"),
                node("exception_requests", 1, 242, "id", "registration_id"),
                node("reservation_orders", 2, 242, "id", "registration_id", external=True),
            ],
            [
                ("activities", "L", "1", "activity_reviews", "R", "0..*"),
                ("activities", "R", "1", "capacity_change_requests", "L", "0..*"),
                ("activities", "B", "1", "registrations", "T", "0..*"),
                ("users", "R", "1", "registrations", "L", "0..*"),
                ("registrations", "B", "1", "exception_requests", "T", "0..*"),
                ("registrations", "B", "1", "attendance_records", "T", "0..*", ((351, 221), (135, 221)), (-86, 0)),
                ("registrations", "B", "0..1", "reservation_orders", "T", "0..*", ((523, 221), (739, 221)), (86, 0)),
            ],
            329,
        ),
        (
            "装备实例、资料与服务时间",
            "同一件装备可以有多版历史资料，当前已审过的版本由实例上的 current_approved_version_id 指向（首次过审前可为空）。管辖负责人和资料版本分开维护，预约明细则锁住下单时生效的那一版。",
            [
                node("equipment_types", 0, 18, "id"),
                node("equipment_profile_versions", 1, 18, "id", "equipment_id", "type_id"),
                node("equipment_instances", 2, 18, "id", "leader_id"),
                node("equipment_reviews", 0, 130, "id", "profile_version_id"),
                node("equipment_service_windows", 1, 130, "id", "profile_version_id"),
                node("reservation_items", 2, 130, "id", "profile_version_id", external=True),
            ],
            [
                ("equipment_types", "R", "1", "equipment_profile_versions", "L", "0..*"),
                ("equipment_profile_versions", "R", "0..*", "equipment_instances", "L", "1"),
                ("equipment_profile_versions", "B", "1", "equipment_reviews", "T", "0..*", ((351, 109), (135, 109)), (-86, 0)),
                ("equipment_profile_versions", "B", "1", "equipment_service_windows", "T", "0..*"),
                ("equipment_profile_versions", "B", "1", "reservation_items", "T", "0..*", ((523, 109), (739, 109)), (86, 0)),
            ],
            216,
        ),
        (
            "预约占用、换装与交接",
            "一张预约单至少包含一条预约明细，独立预约另外指向当时的借期配置版本。换装会同时记下新旧实物与版本；只有真正借出后才会建交接记录，后续的归还核查、时间更正和验收报损都挂在交接记录下。",
            [
                node("settings_versions", 0, 20, "id"),
                node("reservation_orders", 1, 20, "id", "limit_version_id"),
                node("equipment_instances", 2, 20, "id", external=True),
                node("equipment_substitutions", 0, 133, "id", "item_id"),
                node("reservation_items", 1, 133, "id", "order_id", "equipment_id"),
                node("handover_records", 2, 133, "id", "item_id"),
                node("damage_reports", 1, 246, "id", "handover_id"),
                node("return_corrections", 2, 246, "id", "handover_id"),
                node("return_review_requests", 0, 246, "id", "handover_id"),
            ],
            [
                ("settings_versions", "R", "0..1", "reservation_orders", "L", "0..*"),
                ("reservation_orders", "B", "1", "reservation_items", "T", "1..*"),
                ("equipment_instances", "B", "1", "reservation_items", "T", "0..*", ((739, 109), (523, 109)), (0, 86)),
                ("reservation_items", "L", "1", "equipment_substitutions", "R", "0..*"),
                ("reservation_items", "R", "1", "handover_records", "L", "0..1"),
                ("handover_records", "B", "0..1", "damage_reports", "T", "0..*", ((684, 232), (437, 232)), (-55, 0)),
                ("handover_records", "B", "1", "return_corrections", "T", "0..*"),
                ("handover_records", "B", "1", "return_review_requests", "T", "0..*", ((653, 224), (135, 224)), (-86, 0)),
            ],
            332,
        ),
        (
            "违规、限制依据、申诉与证据",
            "每条违规分别关联一条报名或一件预约明细。每轮 30 天限制锁死 3 条固定依据，单条违规在全历史里最多被用一次。例外、报损、申诉和核查图片均靠外键挂回原记录，详见 3.36 节和第 5 节。",
            [
                node("registrations", 0, 20, "id", external=True),
                node("violations", 1, 20, "id", "user_id"),
                node("reservation_items", 2, 20, "id", external=True),
                node("restrictions", 0, 132, "id", "user_id"),
                node("restriction_basis", 1, 132, "rank_no", "violation_id"),
                node("appeals", 2, 132, "id", "violation_id"),
                node("exception_requests", 0, 244, "id", external=True),
                node("attachments", 1, 244, "id", "appeal_id"),
                node("damage_reports", 2, 244, "id", external=True),
            ],
            [
                ("registrations", "R", "0..1", "violations", "L", "0..*"),
                ("reservation_items", "L", "0..1", "violations", "R", "0..*"),
                ("violations", "B", "1", "restriction_basis", "T", "0..1"),
                ("restrictions", "R", "1", "restriction_basis", "L", "3"),
                ("violations", "B", "1", "appeals", "T", "0..*", ((523, 111), (739, 111)), (86, 0)),
                ("exception_requests", "R", "0..1", "attachments", "L", "0..3"),
                ("appeals", "B", "0..1", "attachments", "T", "0..3", ((739, 223), (437, 223))),
                ("damage_reports", "L", "0..1", "attachments", "R", "0..3"),
            ],
            331,
        ),
        (
            "通知任务、请求与审计",
            "每条通知任务对应一位接收人；就算外部推送失败，站内消息也照常可读。审计日志、业务事件和清理记录都能凭请求编号反查，自动重试和管理员手动重试都会留下执行记录。",
            [
                node("users", 0, 20, "id", external=True),
                node("reminder_preferences", 1, 20, "user_id"),
                node("notifications", 2, 20, "id", "outbox_event_id"),
                node("request_records", 0, 133, "id"),
                node("outbox_events", 1, 133, "id", "recipient_id", "request_id"),
                node("notification_attempts", 2, 133, "id", "notification_id"),
                node("audit_logs", 0, 246, "id", "request_id"),
                node("business_events", 1, 246, "id", "request_id"),
                node("cleanup_records", 2, 246, "id", "request_id"),
            ],
            [
                ("users", "R", "1", "reminder_preferences", "L", "0..1"),
                ("users", "B", "1", "outbox_events", "T", "0..*", ((135, 110), (437, 110))),
                ("request_records", "R", "1", "outbox_events", "L", "0..*"),
                ("outbox_events", "T", "1", "notifications", "B", "0..1", ((523, 110), (653, 110)), (86, -86)),
                ("outbox_events", "R", "1", "notification_attempts", "L", "0..*"),
                ("notifications", "B", "0..1", "notification_attempts", "T", "0..*"),
                ("request_records", "B", "1", "audit_logs", "T", "0..*"),
                ("request_records", "B", "1", "business_events", "T", "0..*", ((190, 232), (437, 232)), (55, 0)),
                ("request_records", "B", "1", "cleanup_records", "T", "0..1", ((232, 224), (739, 224)), (97, 0)),
            ],
            332,
        ),
    ]
    return "".join(
        figure(number, *definition, tables)
        for number, definition in enumerate(definitions)
    )


def dictionary(tables):
    chunks = []
    for number, (name, table) in enumerate(tables.items(), start=1):
        rows = "".join(
            "<tr>" + "".join(f"<td>{escape(value)}</td>" for value in field) + "</tr>"
            for field in table["fields"]
        )
        chunks.append(
            f'<section class="dictionary"><h3>3.{number} {escape(table["title"])}'
            f' <code>{name}</code></h3><p><strong>{escape(table["owner"])}</strong>'
            f' · {escape(table["rule"])}</p>'
            '<table class="fields"><colgroup><col><col><col><col><col></colgroup>'
            '<thead><tr><th>字段</th><th>类型</th><th>空值</th><th>键与约束</th><th>用途</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></section>'
        )
    return "".join(chunks)


def main():
    tables = read_schema()
    body = (ROOT / "design.html").read_text(encoding="utf-8")
    body = body.replace("{{DIAGRAMS}}", diagrams(tables)).replace("{{TABLES}}", dictionary(tables))
    style = (ROOT / "style.css").read_text(encoding="utf-8")
    html = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<title>Lab 9 数据库设计</title>'
        f'<style>{style}</style></head><body><main>{body}</main></body></html>'
    )
    (ROOT / "lab9.html").write_text(html, encoding="utf-8")
    print(f"Validated {len(tables)} tables, {sum(len(table['fields']) for table in tables.values())} fields.")


if __name__ == "__main__":
    main()
