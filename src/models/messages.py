"""Stable notification payloads; text remains for legacy records and exports."""
import re

PATTERNS=[
    ('booking.timeout',r'^预约 #(\d+) 取用超时已取消$',('id',)),
    ('booking.cancelled',r'^预约 #(\d+) 已取消$',('id',)),
    ('booking.borrowed',r'^预约 #(\d+) 已借出$',('id',)),
    ('booking.returned',r'^预约 #(\d+) 已验收归还$',('id',)),
    ('loan.overdue',r'^预约 #(\d+) 逾期未归还$',('id',)),
    ('booking.risk',r'^预约 #(\d+)：(.*)$',('id','detail')),
    ('booking.link_cancelled',r'^关联报名取消：预约 #(\d+) 已取消$',('id',)),
    ('booking.link_return',r'^关联报名取消：预约 #(\d+) 已借出，请继续履行归还义务$',('id',)),
    ('violation.created',r'^违规记录 #(\d+)：([^，]+)，状态 ([^，]+)，(?:可在7天内申诉|首次查看详情后开始计算申诉期)$',('id','kind','status')),
    ('violation.reviewed',r'^违规 #(\d+) 核定为 ([^：]+)：(.*)$',('id','status','reason')),
    ('violation.revoked',r'^违规 #(\d+) 已撤销：(.*)$',('id','reason')),
    ('activity.approved',r'^活动 #(\d+) 审核通过$',('id',)),
    ('activity.rejected',r'^活动 #(\d+) 审核驳回：(.*)$',('id','reason')),
    ('activity.cancelled',r'^活动 #(\d+) 已取消/中止：(.*)$',('id','reason')),
    ('registration.cancelled',r'^报名 #(\d+) 已取消：(.*)$',('id','reason')),
    ('cancellation.reviewed',r'^例外取消申请 #(\d+) (已批准|已驳回|已关闭)：(.*)$',('id','status','reason')),
    ('capacity.reviewed',r'^活动 #(\d+) 名额调整已处理：(.*)$',('id','reason')),
    ('equipment.changed',r'^装备 #(\d+)：([^，]+)，(.*)$',('id','status','reason')),
    ('appeal.reviewed',r'^申诉 #(\d+) (已支持|已驳回)：(.*)$',('id','status','reason')),
    ('responsibility.transferred',r'^收到责任移交：(activities|equipment) #(\d+)$',('type','id')),
]
FIXED={'30天内有效违规达到3次，暂停新增业务30天':'credit.restricted','管理员更新了你的角色或账号状态':'account.changed'}


def payload(message):
    if message in FIXED:return FIXED[message],{}
    for key,pattern,names in PATTERNS:
        match=re.fullmatch(pattern,message,flags=re.DOTALL)
        if match:return key,dict(zip(names,match.groups()))
    return 'legacy.text',{'text':message}
