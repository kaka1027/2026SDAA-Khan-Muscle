'use strict';
// Presentation translations only: IDs, option values and user input remain unchanged.
const I18n = (() => {
  let language = 'zh-CN';
  try { language = localStorage.getItem('trail-language') === 'en' ? 'en' : 'zh-CN'; } catch {}
  const catalog = new Map();
  const pairs = `
准备好，下一次出发。|Ready for your next outing.
选好时间，再到交接点领取装备。|Choose your times, then collect your equipment at the handover point.
安排取还时间|Choose pickup and return times
北京时间 UTC+8|Beijing time UTC+8
取用时间|Pickup time
归还时间|Return time
检查时段冲突|Check time conflicts
选择时间后可检查装备是否可用。|Choose times to check equipment availability.
交接与预约须知|Handover and booking notes
装备介绍与使用提醒|Equipment details and usage tips
无需支付或押金|No payment or deposit
到现场由负责人核验预约并交接装备。|The equipment owner will verify your booking and hand over the equipment in person.
按时取用与归还|Collect and return on time
取用截止、应还时间及后续状态以预约记录为准。逾期未还的装备暂停新增预约。|Check your booking record for the pickup cutoff, return deadline and status. Equipment with an overdue return cannot accept new bookings.
多件装备一起确认|Multiple items are booked together
任一件冲突，整单不提交，不会产生部分占用。不同预约可首尾衔接。|If any item conflicts, no items are booked. Consecutive bookings may meet at their endpoints.
时间已更新，请重新检查可用性。|Times changed. Please check availability again.
归还时间需要晚于取用时间。|Return time must be later than pickup time.
正在检查所选时段…|Checking the selected times…
确认预约|Confirm booking
浏览正在招募的活动|Browse open activities
探索在役共享装备|Explore equipment in service
查看我的有效报名|View my active registrations
查看我的待取用装备|View my upcoming pickups
找一场活动|Find an activity
看看有什么|Explore the gear
打开我的行程|Open my plans
查看预约|View bookings
检查所选器械可用性|Check selected equipment availability
所选器械当前可预约；提交时仍会重新校验。|The selected equipment is available now. Availability is checked again on submission.
所选器械有冲突或不在服务时段，请调整时间或更换器械。|Some selected equipment is unavailable. Change the times or equipment.
其他器械（可选）|Additional equipment (optional)
加载更多|Load more
分页大小须为1至500|Page size must be between 1 and 500.
分页位置无效|Invalid page offset.
仅可联系未完成交接的借用人|Contact access is limited to outstanding equipment handovers.
activities|Activities
equipment|Equipment
registrations|Registrations
reservations|Bookings
notifications|Notifications
users|Users
violations|Violations
appeals|Appeals
restrictions|Restrictions
system|System
save_activity|Save activity
submit_activity|Submit activity
review_activity|Review activity
cancel_activity|Cancel activity
unpublish_activity|Unpublish activity
register|Register
cancel_registration|Cancel registration
checkin|Correct check-in
complete_registration|Complete registration
report_absence|Report absence
save_equipment|Save equipment
review_equipment|Review equipment
equipment_state|Change equipment status
reserve|Reserve equipment
cancel_reservation|Cancel booking
borrow|Confirm pickup
return|Accept return
review_violation|Review violation
review_appeal|Review appeal
manage_user|Manage user
transfer|Transfer responsibility
read_notification|Read notification
export_roster|Export roster
view_contact|View contact
initialize_admin|Initialize administrator
activity_clock|Advance activity status
pickup_timeout|Cancel expired pickup
loan_overdue|Mark overdue loan
scheduler_tick|Run scheduled task
先选择器械|Choose equipment first
选择器械后，再选择取还时间。|Choose equipment, then set pickup and return times.
下一步：选择时间|Next: choose times
上一页|Previous page
下一页|Next page
筛选记录|Filter records
取用时间 · 北京时间|Pickup time · Beijing time
归还时间 · 北京时间|Return time · Beijing time
查询可预约装备|Find available equipment
清除查询|Clear search
业务联系|Business contact
查看业务联系方式|View business contact
业务联系理由|Reason for contact
业务联系方式|Business contact details
签到状态|Attendance status
撤销签到|Revoke check-in
签到时间 · 北京时间|Check-in time · Beijing time
查询区间须在未来且开始早于结束|Choose a future interval with the start before the end.
交付风险已解除|Delivery risk resolved
请先处理缺席核定记录再更正签到|Resolve the absence record before correcting attendance.
签到目标状态无效|Invalid attendance status.
签到时间须在活动开始与当前时间之间|Check-in must fall between the activity start and the current time.
管理员账号须为邮箱|The administrator account must be an email address.
管理员已初始化|The administrator has already been initialized.
查看联系方式须提供3至200字业务理由|Provide a business reason of 3 to 200 characters.
仅可联系当前负责活动的有效报名者|Contact access is limited to active registrations for an activity you currently lead.
K教练，友好的虚构健身助手|Coach K, a friendly fictional fitness assistant
你好，我是 K 教练。|Hi, I’m Coach K.
告诉我你的目标、经验和时间。我会一起帮你选运动、找器材，把训练步骤讲清楚。|Tell me your goal, experience and available time. Let’s find your activities and equipment, and walk through the training steps together.
虚构角色 · 本地推荐助手|Fictional character · Local recommendation assistant
主导航|Main navigation
回到顶部|Back to top
看看如何开始|See how it works
每一步，都算数。|Every move counts.
查看我的行程|View my plans
从想练，|From intention.
到开始练。|To motion.
让器材、指导和伙伴，一路就位。|Your gear, guidance and people. All in place.
训练准备步骤|Training preparation steps
选目标|Find your focus
找到自己的节奏|Start at your own pace
选器材|Choose your gear
合适的，才是好的|Find what fits your session
学用法|Learn the moves
每一次动作都有底气|Move with confidence
今天，想怎样变强？|How will you grow today?
从力量、户外有氧到灵活与核心，为自己的状态选一个起点。|Strength, outdoor cardio, mobility or core. Find a starting point that feels right.
和运动助手一起规划|Plan with your fitness coach
好器材，不必独自拥有。|Great gear. Meant to be shared.
查看实际在役器材，选择借用时段；预约成功后，线下核验取用。|Explore in-service equipment and choose a time slot. Once booked, collect it in person.
去选择器材|Find your equipment
先学会，再练好。|Learn it. Then own it.
了解使用前检查、动作步骤与注意事项；取用时请领队现场示范。|Check the equipment, learn the steps and know the precautions. Ask your leader for a demonstration at pickup.
使用前，检查器材状态|Check the equipment before use
从可控的轻强度开始|Start light and stay in control
使用后，清洁并验收归还|Clean and return for inspection
查看使用指南|Explore equipment guides
下一步，|Your next move.
现在开始。|Starts now.
选一件器材，加入一次活动，把想法变成行动。|Pick your gear, join a session and put your plans in motion.
先问问运动助手|Ask your fitness coach

运动助手|Sports guide
Khan 运动助手|Khan Sports Guide
健身器材子菜单|Fitness equipment submenu
查看器材目录|Browse equipment
找 Khan|Ask Khan
找 Khan 带我入门|Get started with Khan
返回健身器材|Back to fitness equipment
出发前请提前备好所需器材。我们提供共享器材借用服务，您可先查询可借用器材清单、熟悉使用规范，再预约合适的取件与归还时间。|Please make sure you have the equipment you need before heading out. Our equipment loan service lets you check what’s available, review the usage guidelines, and book pickup and return times that work for you.
嗨，我是 Khan！第一次参加，或者想省点准备功夫？告诉我你想玩哪项运动，我来帮你理清要带什么、哪些器材可以借，以及到了现场先做哪一步。|Hi, I’m Khan! Trying a sport for the first time, or just want to make prep easier? Tell me what you’d like to try, and I’ll help you figure out what to bring, what you can borrow, and what to do first when you arrive.
白云山|Baiyun Mountain
大学城中心湖|University Town Central Lake
火炉山|Mount Huolu
场景参考图|Illustrative photo
器材参考图|Equipment reference photo
看准备清单和四步运动流程|See what to bring and the four steps
找可借器材、看用法、选时段|Find gear, see how to use it and choose a time
本场须知|Activity notes
待处理|To do
历史记录|History
待交接|Handover queue
交回录入时间|Time entered for receipt
事项详情|Task details
返回队列|Back to queue
当前队列没有记录|No records in this queue
暂无待处理事项|Nothing to process
交接筛选|Handover filters
尚未到约定取用时间|The pickup window has not started
未完成|Open
未来 24 小时应还|Due in the next 24 hours
等待管理员批准|Awaiting administrator approval
等待你确认清单|Awaiting your confirmation
处理意见|Review notes
字段|Field
当前生效资料|Current approved details
待审核版本|Version under review
活动审核|Activity review
器材审核|Equipment review
调整活动名额|Activity capacity change
申请人数|Requested capacity
预约交付异常|Handover issue
用户已同意换装|Replacement accepted by borrower
通知投递失败|Notification delivery failed
已尝试次数|Attempts
状态更新失败|Status update failed
等待接收人确认|Awaiting recipient confirmation
业务异常|Operational issues
调度与移交|Dispatch and transfers
活动与移交记录|Activities and transfer records
更换负责领队|Change the responsible leader
领队交接时，将活动、器材及未完结借还一并交给接任领队。接收方确认清单后，由管理员批准。|Transfer activities, equipment and open loans to an incoming leader. The leader confirms the list before an administrator approves it.
发起移交|Start transfer
设置独立预约借期|Set the standalone borrowing limit
规定单独借器材最多能借多久，仅影响设置后新建的独立预约。|Set the maximum duration for new equipment bookings made separately from activities.
设置借期|Set duration
暂停器材预约和借出|Pause equipment bookings and pickups
器材需要检查时，可临时锁定。锁定期间暂停新预约和借出，已预约未借出的用户会收到提醒。|Lock equipment while it needs inspection. New bookings and pickups pause, and users still waiting to collect it are notified.
管理锁定|Manage locks
管理证据保留|Manage evidence retention
记录课程复查结束时间，并在保留期届满后清理到期的证据附件。|Record when the course review ended and remove evidence attachments once their retention period expires.
管理证据|Manage evidence
查看未来 24 小时应还|See returns due within 24 hours
其他借还|Other loans
下一步|Next step
借出|Pickup
交回|Return
验收|Inspection
批量预约|Batch reservation
重试|Retry
交接进度|Handover progress
交接详情|Handover details
查看交接信息|View handover
查看这件|View item
查看这一批|View batch
件器材|items
请按约到场取用|Pick up at the scheduled time
现在可以到场取用|Pickup is open
已过取用截止|Pickup window closed
取用窗口已结束，系统将更新预约状态。|The pickup window has closed. The system will update this reservation.
请按时归还器材|Return the equipment on time
请尽快归还器材|Return the equipment as soon as possible
等待领队验收|Waiting for inspection
此件已验收|Item inspected
此件已取消|Item cancelled
到现场出示预约，由负责器材的领队核验并确认借出。|Show your reservation in person. The equipment leader checks it and confirms pickup.
把实物交给领队，由领队登记交回与验收。|Hand the equipment to the leader, who will record its return and inspection.
实物已交回，领队完成验收后会更新结果。|The equipment has been handed back. The leader will update the record after inspection.
可查看交回时间和验收结果。|View the return time and inspection result.
可查看原约定和取消原因。|View the original arrangement and cancellation reason.
已交回待验收|Returned, inspection pending
已验收|Inspected
超时未取 · 已取消|Pickup expired · Cancelled
已逾期|Overdue by
迟还|Returned late by
按时归还|Returned on time
验收发现损坏|Damage found during inspection
损坏责任待核定|Damage responsibility awaiting review
损坏责任已核定|Damage responsibility confirmed
损坏违规已撤销|Damage violation revoked
违规已撤销|Violation revoked
核实按时交回|On-time return verified
名额调整结果|Capacity change result
不能审核本人提交的名额申请|You cannot review your own capacity request.
不能审批本人提交的例外取消|You cannot decide your own cancellation request.
不能裁定本人提交的申诉|You cannot decide your own appeal.
不能核定涉及本人的违规|You cannot decide a violation involving yourself.
已报告损坏，待核查|Damage reported, awaiting review
逾期记录已撤销|Overdue violation revoked
历史记录未注明交回时间|Verified return time unavailable
历史记录未注明取消原因|Cancellation reason unavailable
原约定取用|Original pickup time
约定取用|Scheduled pickup
实际借出|Actual pickup
交回录入时间|Return logged at
取消时间|Cancelled at
交接地点待确认|Handover location to be confirmed
超时未取，预约已取消，时段已释放。|Pickup expired. The reservation was cancelled and the time slot released.
用户主动取消预约。|The borrower cancelled the reservation.
关联活动或报名取消，未借出的器材预约已取消。|The linked activity or registration was cancelled, so the uncollected reservation was cancelled.
交付异常，预约已取消。|The reservation was cancelled due to a handover issue.
正在加载借还记录…|Loading equipment loans…
暂时无法加载借还记录|Equipment loans could not be loaded
还没有借还历史|No loan history yet
当前没有待取用或归还的器材|No equipment to pick up or return
去看可借器材|Browse available equipment
待登记|Not recorded yet
未办理|Did not occur
下一场|Upcoming
报名管理|Manage registration
切换即将开始的活动|Switch upcoming activity
集合点地图|Meeting point map
放大地图|Zoom in
缩小地图|Zoom out
地图位置待确认|Map location to be confirmed
区域参考 · 集合点待确认|Area reference · exact meeting point unverified
广州|Guangzhou
正在加载集合点地图…|Loading the meeting point map…
地图暂不可用，请按文字地址集合。|Map unavailable. Use the meeting address shown.
器材借还|Equipment loans
报名时间|Registered on
活动结束|Activity ends
取用截止|Pickup deadline
应还时间|Return due
实际交回|Returned in person
验收完成|Inspection completed
展开|Expand
收起|Collapse
消息筛选|Filter messages
消息详情|Message details
当前已加载的消息中没有未读消息。|No unread messages in the records loaded so far.
返回消息列表|Back to notifications
标记已读|Mark as read
选择一条消息查看详情。|Choose a notification to read it.
设置与查询|Settings and lookup
预约取用超时|Pickup expired
预约已取消|Booking cancelled
器材已借出|Equipment checked out
器材已归还|Equipment returned
器材逾期未还|Equipment overdue
器材预约提醒|Equipment booking reminder
关联预约已取消|Linked booking cancelled
关联器材归还提醒|Linked equipment return reminder
违规记录|Violation record
信用限制|Standing restriction
活动审核通过|Activity approved
活动审核驳回|Activity rejected
活动取消或中止|Activity cancelled or stopped
报名已取消|Registration cancelled
例外取消处理结果|Cancellation exception decision
器材状态更新|Equipment status changed
申诉处理结果|Appeal decision
账号状态更新|Account updated
运动入门向导|Getting started with sports
看清要准备什么，以及到了现场怎么开始。|Find out what to bring and what to do when you arrive.
选择运动|Choose a sport
查看全部运动|View all sports
上一项运动|Previous sport
下一项运动|Next sport
山径行进与下坡准备|Trail walking and descents
从热身到稳定步频|Warm-up to a steady pace
热身、基础动作与器材|Warm-up, basic movements and gear
呼吸控制与稳定动作|Breathing and controlled movement
选择一项运动，查看准备清单和流程。|Choose a sport to see what to bring and what to do.
轻徒步|Easy hiking
健走|Fitness walking
核心训练|Core training
运动类型（选填）|Sport type (optional)
未指定|Unspecified
请选择有效运动类型|Choose a valid sport.
请选择一种指南|Choose one type of guide.
活动编号无效|Invalid activity ID.
此活动暂无准备指南|This activity has no preparation guide.
第一次参加？看准备指南|First time? See the preparation guide
← 返回活动详情|← Back to activity details
领队安全提示|Leader’s safety notes
本场活动的实际要求以领队说明为准。|Follow the leader’s instructions for this activity.
准备清单|What to bring
必备|Essential
可选|Optional
自备|Bring your own
可查看平台器材|Browse shared equipment
查看器材|View equipment
运动流程|What to do
准备|Get ready
热身|Warm up
正式进行|Get moving
收尾|Finish up
使用说明|How to use it
使用前检查|Before use
怎么用|How to use it
使用注意事项|Safety notes
正在加载指南…|Loading the guide…
重新加载指南|Reload guide
当前已加载的器材没有匹配项。可以继续加载。|No matches in the equipment loaded so far. Load more to keep looking.
当前没有匹配的器材。|No matching equipment at the moment.
训练时间须为15–120分钟|Session duration must be 15–120 minutes.
请选择有效训练目标和经验|Choose a valid training goal and experience level.
今天，怎么练？|What shall we train today?
选择目标和经验，获取活动、器材与使用指南。|Choose your goal and experience for activity recommendations and equipment guidance.
本地推荐助手：使用精选训练知识与系统实际库存，无需 API Key。|Local coach: curated exercise guidance and real inventory, with no API key required.
训练目标|Training goal
基础力量|Basic strength
户外有氧|Outdoor cardio
灵活与核心|Mobility & core
运动经验|Experience
刚刚开始|Just starting
规律运动|Regular exercise
可用时间（分钟）|Available time (minutes)
生成我的建议|Get my recommendations
选好目标，开始你的第一份运动计划。|Choose your goal to build your first exercise plan.
你的训练安排|Your session plan
热身|Warm-up
训练|Training
放松|Cool-down
推荐器材与使用指南|Recommended equipment & how to use it
可以参加的活动|Activities you can join
当前没有匹配的在役器材，可先进行轻松步行和徒手热身。|No matching equipment is in service. Consider gentle walking and an unloaded warm-up.
当前没有符合条件的开放活动，请稍后查看。|No matching activities are currently open. Check again later.
欢迎加入 K’s Muscle！这些带“教学演示”的行程与消息展示完整借还流程，均为虚构数据。|Welcome to K’s Muscle! Demo records illustrate the full booking and return process. All are fictional.
教学演示：核心稳定课程已完成，弹力带已验收归还。|Demo: core stability session completed; resistance band inspected and returned.
教学演示：周末循环训练已取消，未借出的关联器材预约同步取消。|Demo: weekend circuit cancelled; linked equipment awaiting pickup has also been cancelled.
教学演示：申诉已支持。核实按时归还，相关违规已撤销，不计入有效违规。|Demo: appeal upheld. On-time return verified; the revoked violation no longer counts against your standing.


加入 K’s Muscle|Join K’s Muscle
K's Muscle · 让每一份力量被共享|K's Muscle · Strength is better shared
借到好器材，|Gear up.
练出你的|Build your
下一步。|next chapter.
共享健身器材 · 预约运动活动 · 一起变强|Share equipment · Join activities · Get stronger together
你的力量，从这里开始|Your strength starts here
浏览活动|Browse activities
跳到主要内容|Skip to main content
K's Muscle 首页|K's Muscle home
器材|Gear
助手|Coach
行程|Plans
消息|Inbox
领队|Leader
管理|Admin
审计|Audit
借用合适的器材，加入运动计划，让每一次训练更有动力。|Find your gear, join an activity and bring fresh energy to every session.
器材共享。|Share the gear.
力量，不设限。|Own your strength.
装备共享。|Share the gear.
使用已验证的邮箱或手机号重置密码。|Reset your password with a verified email address or phone number.
获取验证码|Get verification code
验证并注册|Verify and sign up
验证联系方式|Verify contact information
6 位验证码|Six-digit verification code
验证备用联系方式|Verify a backup contact
关闭普通提醒|Mute routine reminders
开启普通提醒|Enable routine reminders
查看违规详情|View violation details
违规详情|Violation details
申请例外取消|Request cancellation exception
补充证据|Add evidence
报告损坏|Report damage
待验收|Awaiting inspection
已关闭|Closed
已批准|Approved
活动中止|Activity stopped
登记实物交回|Record physical return
更正交回时间|Correct return time
标记交接异常|Flag handover issue
编辑资料|Edit details
编辑装备资料|Edit equipment details
调整名额|Adjust capacity
处理换装提议|Respond to replacement
提议换装|Propose replacement
执行换装|Apply replacement
临时锁定装备|Temporarily lock equipment
解除锁定|Unlock
独立预约借期|Standalone booking duration
确认接收清单|Confirm transfer list
审批移交|Approve transfer
审核须填写理由|Enter a reason for the review.
不必拥有所有器材，也能开始认真训练。按时预约、线下取用，和伙伴一起把热爱练成日常。|You don’t need to own it all to give it your all. Reserve your gear, pick it up in person and build a stronger routine together.
探索健身器材|Explore fitness gear
选好器材，开始你的训练|Find your gear. Start your session.
一起动起来|Move together
找到你的节奏，也找到你的伙伴|Find your rhythm. Find your people.
今天，也要比昨天更强一点|A little stronger, every day
健身器材|Fitness equipment
共享器材|Shared equipment
活动与预约概览|Activities & bookings
正在招募|Open for registration
好器材，值得一起用。|Good gear is meant to be shared.
每一份努力，都在积累力量。|Every effort builds strength.
器材就位，你来开练|The gear is ready. Are you?
查看全部器材|View all equipment
按件预约 · 线下交接|Book by item · Pick up in person
预约器材 →|Reserve gear →

山野同行|Trail Together
普通用户|Member
活动领队|Activity leader
公司管理员|Administrator
管理员|Administrator
草稿|Draft
待审核|Pending review
已发布|Published
进行中|In progress
已结束|Ended
已取消|Cancelled
已报名|Registered
已签到|Checked in
已完成|Completed
在役|Available for service
维修中|Under maintenance
维修|Maintenance
已停用|Retired
待取用|Awaiting pickup
借用中|On loan
逾期未还|Overdue
已生效|Effective
已撤销|Revoked
已支持|Upheld
已驳回|Rejected
缺席|Absence
损坏|Damaged
完好|Good condition
发现活动|Discover activities
共享装备|Shared equipment
我的行程|My plans
消息与信用|Messages & standing
领队工作台|Leader workspace
管理控制台|Admin console
审计与统计|Audit & statistics
审计视图|Audit view
正在加载…|Loading…
本周统计|This week
本月统计|This month
操作审计|Audit log
统计明细|Statistics breakdown
（不含终点）|(end excluded)
已取消的报名计入成功报名总数。|Cancellations are included in total successful registrations.
变更前|Before
变更后|After
附加说明|Additional details
成功|Success
失败|Failed
没有符合条件的审计记录|No audit entries match these filters
操作人 ID|Actor ID
清除筛选|Clear filters
退出|Sign out
关闭|Close
下一段旅程，随时出发|Ready for your next adventure
每一件装备，都有下一段旅程。|Every piece of gear has another journey ahead.
每一次出发，都值得认真准备。|Every adventure deserves thoughtful preparation.
时间统一显示为北京时间 UTC+8|All times are Beijing time (UTC+8)
TRAIL TOGETHER · 让热爱自然的人同行|TRAIL TOGETHER · Bringing nature lovers together
线下交接 · 线上协同|In-person handover · Online coordination
把周末，交给山野|Make room for the outdoors
找到合适的路线，与志同道合的伙伴一起出发。|Find your route and explore with like-minded people.
山野有约，|The outdoors is calling.
轻装一起出发。|Travel light, together.
从城市绿道到山间小径，专业领队带队，共享装备随行。下一段好风景，等你加入。|From urban greenways to mountain trails, explore with a leader and shared gear. Your next adventure awaits.
探索共享装备|Explore shared gear
正在招募的活动|Open activities
发现下一段旅程 ↗|Find your next adventure ↗
在役共享装备|Equipment in service
按件预约 · 轻装出行|Reserve individual items · Travel light
我的有效报名|My active registrations
把期待写进行程|Put adventure on your calendar
我的待取用装备|My upcoming pickups
线下交接 · 出发有备|In-person handover · Adventure ready
精选户外活动|Featured activities
一起走，风景更有意义|Better views, shared together
全部|All
入门|Beginner
轻松|Easy
进阶|Intermediate
搜索活动|Search activities
搜索活动名称…|Search by activity name…
搜索感兴趣的活动…|Search for an activity…
人已报名|registered
查看活动 →|View activity →
暂时没有符合条件的活动，换个条件试试。|No matching activities. Try another filter.
少一点负担，多一点远方|Less baggage, more adventure
按实物资产预约；以提交时的时段校验结果为准。|Reserve individual items. Availability is confirmed when you submit.
预约装备|Reserve equipment
装备采用线下交接，无支付和押金。不同预约可首尾衔接；逾期未还的装备暂停新增预约。|Equipment is handed over in person, with no payment or deposit. Back-to-back bookings are allowed; overdue items cannot accept new bookings.
负责人：|Leader:
按实例 · 按时段预约|Individual items · Scheduled bookings
选择时段 →|Choose dates →
暂时没有在役装备|No equipment currently in service
我的行程与装备|My plans & equipment
报名不自动占用装备；请为你的行程单独完成装备预约。|Registration does not reserve equipment. Book gear separately for your trip.
活动报名|Activity registrations
报名 #|Registration #
活动详情|Activity details
取消报名|Cancel registration
关联装备|Book linked equipment
还没有报名记录，去发现一场活动吧。|No registrations yet. Discover an activity to get started.
装备预约与借还|Equipment bookings & loans
还没有装备预约|No equipment bookings yet
预约 #|Booking #
关联报名 #|Linked registration #
独立预约|Independent booking
取消预约|Cancel booking
确认借出|Confirm handover
归还验收|Inspect return
每个进展，都有回音|Stay in the loop
查看站内通知、违规依据与申诉处理结果。|View notifications, violation evidence and appeal decisions.
新增报名与预约受限：|New registrations and bookings restricted:
。归还、查询和申诉不受影响。|. Returns, record access and appeals remain available.
站内通知|Notifications
重要未读|Important unread
其他消息|Other messages
一键已读|Mark all as read
其他消息已标记为已读|Other messages marked as read
信用状态正常|Good standing
申诉结果|Appeal outcome
重要|Important
查看信用状态|Review credit standing
定位信用记录|Find related credit record
新增报名与预约受限|New registrations and bookings are restricted
当前信用状态|Current credit standing
归还、查询和申诉仍可办理。|Returns, inquiries and appeals remain available.
当前没有生效的信用限制。|There are no active credit restrictions.
违规记录与申诉|Violations and appeals
首次查看完整详情后开始计算 7 天申诉期。|The seven-day appeal period starts when you first open the full details.
申诉截止|Appeal deadline
限制期间|Restriction period
已读|Read
未读|Unread
暂时没有新消息|No messages yet
信用与申诉|Standing & appeals
发生于|Occurred on
申诉：|Appeal:
提交申诉|Submit appeal
暂无违规记录，请继续文明参与。|No violations recorded. Thank you for participating responsibly.
把每一次出发，安排妥当|Plan every adventure with care
活动组织、参与者管理与装备交接，集中处理。|Manage activities, participants and equipment handovers in one place.
创建活动|Create activity
我负责的活动|My activities
处理意见：|Review notes:
名单 / 签到|Roster / check-in
编辑|Edit
提交审核|Submit for review
下架修改|Unpublish & edit
取消 / 中止|Cancel / end early
复制为新草稿|Copy as new draft
先创建你的第一场活动|Create your first activity
我管辖的装备|My managed equipment
登记装备|Register equipment
修改重提|Edit & resubmit
更新状态|Update status
暂无管辖装备|No equipment assigned
装备交接队列|Equipment handovers
暂无交接记录|No handover records
有序协同，安心出发|Coordinate with confidence
审核发布内容，处理违规申诉，管理人员与责任移交。|Review submissions, resolve appeals and manage people and responsibilities.
待审核活动|Activities awaiting review
完整详情|Full details
审核|Review
当前没有待审核活动|No activities awaiting review
待审核装备|Equipment awaiting review
当前没有待审核装备|No equipment awaiting review
违规核定|Violation review
用户 #|User #
核定|Review
没有待核定违规|No violations awaiting review
申诉处理|Appeal review
申诉 #|Appeal #
违规 #|Violation #
裁定|Decide
没有待处理申诉|No pending appeals
人员与权限|People & permissions
启用|Enabled
停用|Disabled
管理权限|Manage access
调度异常与责任管理|Scheduling risks & responsibilities
移交活动 / 装备责任|Transfer activity / equipment responsibility
取消 / 中止活动|Cancel / end activity early
取消异常预约|Cancel at-risk booking
审计与业务统计|Audit & business statistics
按事件发生时间核对业务；周为周一至周日，月为自然月。|Statistics use event dates. Weeks run Monday–Sunday; months are calendar months.
查看本周统计|This week
查看本月统计|This month
查询操作审计|Search audit log
请选择统计周期，或按操作人、对象和时间查询审计。|Choose a reporting period, or search the audit log by actor, object and time.
活动说明|Description
路线|Route
集合地点|Meeting point
时间（北京时间）|Time (Beijing, UTC+8)
报名截止|Registration deadline
难度 / 名额 / 负责人|Difficulty / Capacity / Leader
安全须知|Safety information
距活动开始至少 24 小时可直接取消。开始前不足 24 小时可提交例外取消申请，由管理员裁定。报名成功后仍须单独预约装备。|Cancel directly at least 24 hours before the start. For a later cancellation, submit an exception request before the activity begins. An administrator will review it. Equipment must be booked separately.
你已报名，前往“我的行程”预约关联装备。|You are registered. Go to My plans to book linked equipment.
确认报名|Confirm registration
复制为新活动草稿|Copy as new activity draft
编辑活动草稿|Edit activity draft
创建活动草稿|Create activity draft
活动标题|Activity title
开始时间 · 北京时间|Start · Beijing time
结束时间 · 北京时间|End · Beijing time
报名截止 · 北京时间|Registration deadline · Beijing time
人数上限|Capacity
难度|Difficulty
安全提示|Safety notes
保存草稿|Save draft
修改装备并重新待审|Edit equipment & resubmit
唯一资产编号|Unique asset number
装备名称|Equipment name
装备类型|Equipment type
描述|Description
交接地点|Handover location
可服务开始 · 北京时间|Service starts · Beijing time
可服务结束 · 北京时间|Service ends · Beijing time
为活动预约装备|Book gear for activity
预约共享装备|Book shared equipment
关联活动：|Linked activity:
。时间须覆盖整个活动。|. The booking must cover the full activity.
取用时间 · 北京时间|Pickup · Beijing time
应还时间 · 北京时间|Return due · Beijing time
可多选；任一装备冲突时全部失败，不产生部分占用。|Select multiple items. If any item conflicts, none will be booked.
参与名单 ·|Participant roster ·
导出脱敏名单 CSV ↗|Export masked roster CSV ↗
登记签到|Check in
例外取消|Exception cancellation
更正签到|Correct check-in
确认完成|Confirm completion
提交缺席证据|Report absence
暂无报名|No registrations
关联装备准备情况|Linked equipment readiness
暂无关联装备预约|No linked equipment bookings
审核与处理|Review & decision
处理结果|Decision
批准 / 支持 / 生效|Approve / Uphold / Confirm
驳回 / 撤销|Reject / Revoke
处理理由|Decision reason
重新验证管理员密码|Confirm administrator password
签到记录|Check-in record
取消理由（不足24小时须由活动领队办理）|Cancellation reason (within 24 hours, the leader must process it)
操作说明 / 理由|Notes / reason
证据说明（由管理员核定后生效）|Evidence (effective after administrator review)
线下交接 · 确认借出|In-person handover · Confirm loan
借用人、实物核验与出借状态|Borrower verification, item inspection and loan condition
实物完好情况|Item condition
损坏（转维修并提交核定）|Damaged (maintenance and review required)
验收说明 / 损坏证据|Inspection notes / damage evidence
更新装备状态|Update equipment status
装备状态|Equipment status
状态说明|Status notes
管理用户 ·|Manage user ·
角色|Role
账号状态|Account status
责任移交|Transfer responsibility
对象类型|Object type
活动|Activity
装备|Equipment
对象 ID|Object ID
新领队|New leader
北京时间|Beijing time
至|to
（不含终点）|(end exclusive)
发布按首次发布时间；报名按成功记录（含后来取消）；借还按完成时间；违规按发生时间且当前生效。|Activities use first publication; registrations include later cancellations; loans use completion time; violations use event time and current effective status.
首次发布活动|First-published activities
成功报名人次|Successful registrations
其中已取消报名|Of which cancelled
完成借还|Completed loans
有效违规|Effective violations
新增用户|New users
查询审计|Search audit log
操作人 ID（可选）|Actor ID (optional)
预约|Booking
报名|Registration
申诉裁定|Appeal decision
对象 ID（可选）|Object ID (optional)
起始时间（可选，北京时间）|From (optional, Beijing time)
结束时间（可选，北京时间）|Until (optional, Beijing time)
最多显示最近500条匹配记录|Showing up to 500 most recent matching records
时间|Time
操作人|Actor
动作|Action
对象|Object
摘要|Summary
请求编号|Request ID
请求编号：|Request ID:
确认提交|Submit
操作成功|Operation successful
走进自然，|Step into nature.
让每一次出发|Every adventure,
都有伙伴。|better together.
发现户外活动 · 共享专业装备 · 安心结伴同行|Discover activities · Share gear · Explore together
户外健身活动与共享装备协同调度平台|Outdoor activities & shared equipment platform
加入山野同行|Join Trail Together
找回密码|Recover password
欢迎回来|Welcome back
教学环境支持一次性重置令牌。|The demo supports one-time password reset tokens.
登录后即可报名活动、预约装备，管理你的户外计划。|Sign in to join activities, book equipment and manage your outdoor plans.
登录|Sign in
注册|Sign up
你的姓名|Your name
邮箱 / 手机号|Email / phone number
密码（10–128位）|Password (10–128 characters)
创建账号|Create account
获取教学重置令牌|Get demo reset token
登录并探索|Sign in & explore
忘记密码|Forgot password
本机教学账号（须以 --demo 启动）|Local demo accounts (start with --demo)
注册成功，请登录|Account created. Please sign in.
重置密码|Reset password
本机教学验证通道，不代表已发送邮件或短信。|Local demo verification only. No email or SMS has been sent.
新密码（10–128位）|New password (10–128 characters)
时间必须包含时区|Times must include a timezone.
密码须为 10–128 位|Password must contain 10–128 characters.
记录不存在|Record not found.
账号已停用|This account is disabled.
信用受限期间不能新增报名、预约或取用；仍可归还及申诉|Your account is restricted from new registrations, bookings and pickups. Returns and appeals remain available.
仅负责此记录的领队可操作|Only the responsible leader can perform this action.
需要管理员权限|Administrator access required.
请重新验证管理员密码|Please confirm your administrator password.
请先登录|Please sign in first.
请输入邮箱或中国大陆手机号|Enter an email address or mainland Chinese phone number.
请输入姓名（最多40字）|Enter your name (up to 40 characters).
账号已存在|This account already exists.
账号或密码错误|Incorrect account or password.
当前未配置邮件通道，请联系管理员|Email delivery is not configured. Contact an administrator.
重置令牌无效或已过期|The reset token is invalid or expired.
需要领队权限|Leader access required.
请填写完整活动信息|Complete all activity fields.
活动须在未来开始，结束晚于开始，截止不晚于开始|The activity must start in the future, end after its start and close registration no later than its start.
人数上限须为1–10000|Capacity must be between 1 and 10,000.
仅草稿可编辑；发布后请先下架或取消重建|Only drafts can be edited. Unpublish or cancel and recreate a published activity.
不能审核本人活动|You cannot review your own activity.
仅可审核待审核活动|Only pending activities can be reviewed.
驳回须填写理由|Provide a reason for rejection.
活动开始时间已过，请驳回后修改|The start time has passed. Reject the activity so it can be updated.
仅未来活动草稿可提交|Only drafts with a future start time can be submitted.
仅无报名历史的已发布活动可下架修改|Only published activities with no registration history can be unpublished.
取消或中止须填写原因|Provide a reason for cancellation or early termination.
活动已结束或取消|The activity has ended or been cancelled.
活动尚未发布或报名已截止|The activity is not published or registration has closed.
活动已满员|The activity is full.
不足24小时，请联系活动领队办理例外取消|Less than 24 hours remain. Contact the activity leader for an exception cancellation.
例外取消须记录理由|Exception cancellations require a reason.
当前状态不能取消|Cancellation is not allowed in the current state.
已取消报名不可操作|Cancelled registrations cannot be changed.
活动开始后才可签到|Check-in is available after the activity starts.
签到或更正须填写说明|Provide a note for check-in or corrections.
活动当前不可签到|Check-in is not available for this activity.
当前状态不可签到|Check-in is not allowed in the current state.
活动结束后才可确认结果|Results can be confirmed after the activity ends.
仅签到者可确认完成|Only checked-in participants can be marked complete.
须提供未签到者的缺席证据|Provide absence evidence for a participant who has not checked in.
请填写完整装备信息|Complete all equipment fields.
服务开始须早于结束|The service start must precede its end.
资产编号重复|This asset number already exists.
仅待审核装备可编辑|Only equipment pending review can be edited.
请填写审核/状态变更说明|Provide review or status-change notes.
不可审核本人装备或非待审装备|You cannot review your own equipment or equipment not pending review.
装备状态无效|Invalid equipment status.
待审或停用装备不可变更|Pending or retired equipment cannot be changed.
重试标识格式无效|Invalid retry identifier.
同一重试标识不可用于不同请求|A retry identifier cannot be reused for a different request.
取用时间须在未来且早于归还时间|Pickup must be in the future and precede the return deadline.
请选择不重复的装备实例|Select equipment items without duplicates.
关联报名无效或不属于本人|The linked registration is invalid or belongs to another user.
预约区间须覆盖整个活动|The booking must cover the full activity.
装备未在役或超出服务时段|The item is not in service or the booking is outside its service window.
装备时段冲突或逾期未归还|The equipment has a conflicting booking or an overdue loan.
只能取消本人预约|You can only cancel your own bookings.
已借出装备须归还|Equipment already on loan must be returned.
不在可取用时段或预约已取消|Outside the pickup window, or the booking was cancelled.
装备不在役|The equipment is not in service.
实物尚未归还|The physical item has not been returned.
请记录实物及借用人核验说明|Record borrower verification and item inspection notes.
仅借用中的装备可归还|Only equipment on loan can be returned.
请填写完好情况与验收说明|Provide the item condition and inspection notes.
仅可核定待处理违规，须填写理由|Only pending violations can be reviewed. Provide a reason.
只能申诉本人违规|You can only appeal your own violations.
须在生效通知7天内填写申诉理由|Provide an appeal reason within seven days of the effective notice.
已提交申诉|An appeal has already been submitted.
须填写待处理申诉的裁定理由|Provide a decision reason for this pending appeal.
不可修改自己或其他管理员|You cannot modify your own account or another administrator.
角色或状态无效|Invalid role or account status.
领队尚有活动或装备责任，须先移交|Transfer the leader's activity and equipment responsibilities first.
移交类型无效|Invalid transfer type.
新负责人须为有效领队|The new owner must be an active leader.
无权限|Permission denied.
未知操作|Unknown operation.
统计区间无效|Invalid reporting period.
请求过于频繁，请5分钟后重试|Too many requests. Please try again in five minutes.
请求格式或CSRF检查失败|Invalid request format or failed CSRF check.
请求体须小于64KB|The request body must be smaller than 64 KB.
请求须为JSON对象|The request must be a JSON object.
接口不存在|Endpoint not found.
参数格式有误，请检查输入|Invalid parameters. Please check your input.
服务暂时异常，请凭请求编号联系管理员|The service is temporarily unavailable. Contact an administrator with the request ID.
密码已重置，所有旧会话已失效|Password reset. All previous sessions have been revoked.
教学通道：有效账号将返回一次性重置令牌|Demo channel: valid accounts receive a one-time reset token.
前序借用逾期，存在交付风险|A previous loan is overdue. Delivery may be affected.
装备维修或停用，请联系管理员取消；替换须另行征得同意|Equipment is under maintenance or retired. Contact an administrator to cancel; replacements require consent.
装备归还报损，等待维修|Damage reported on return. Awaiting maintenance.
取用超时自动取消|Automatically cancelled: pickup window expired.
关联报名取消|Linked registration cancelled.
30天内有效违规达到3次，暂停新增业务30天|Three effective violations within 30 days: new registrations and bookings are suspended for 30 days.
管理员更新了你的角色或账号状态|An administrator updated your role or account status.
已借出|Handed over
已验收归还|Return inspected and completed
取用超时已取消|Cancelled: pickup window expired
已取消/中止|Cancelled / ended early
用户取消|Cancelled by user
`;
  for (const line of pairs.trim().split('\n')) {
    if (!line.trim()) continue;
    const [zh, en] = line.split('|');
    catalog.set(zh, en);
  }
  const originals = new WeakMap();
  const attrs = new WeakMap();
  // Curated translations for bundled demo content. Never rewrite database values.
  const contentCatalog = new Map([
    ['力量入门 · 全身基础训练','Strength basics · Full-body session'],
    ['白云山 · 山脚热身徒步','Baiyun Mountain · Foothill hike'],
    ['大学城中心湖 · 湖畔健走','University Town Central Lake · Lakeside walk'],
    ['火炉山 · 南门森林徒步','Huolu Mountain · South Gate forest hike'],
    ['白云山风景区公交站','Baiyun Mountain Scenic Area bus stop'],
    ['白云山南门周边','Baiyun Mountain South Gate area'],
    ['大学城中心湖','University Town Central Lake'],
    ['火炉山南门周边','Huolu Mountain South Gate area'],
    ['广州自行车轮滑极限运动中心','Guangzhou Cycling and Roller Sports Centre'],
    ['火炉山森林公园南门停车场','Huolu Mountain Forest Park South Gate car park'],
    ['白云山风景区公交站 → 南门','Baiyun Mountain Scenic Area bus stop → South Gate'],
    ['广州自行车轮滑极限运动中心 → 中心湖环湖步道','Guangzhou Cycling and Roller Sports Centre → Central Lake loop'],
    ['火炉山森林公园南门停车场 → 南坡步道','Huolu Mountain Forest Park South Gate car park → South Slope trail'],
    ['教学演示：用于体验行程地图。','Demo activity for trying the itinerary map.'],
    ['请穿防滑鞋、自备饮水；雨天留意领队通知。','Wear shoes with good grip and bring drinking water. Check the leader’s updates if it rains.'],
    ['核心稳定 · 周中训练课','Core stability · Midweek session'],
    ['周末循环训练 · 已取消示例','Weekend circuit · Cancellation example'],
    ['教学演示：领队指导热身、分组训练与拉伸放松。','Demo: leader-guided warm-up, group training and cool-down stretches.'],
    ['热身区 → 力量训练区 → 拉伸区','Warm-up area → Strength zone → Stretching area'],
    ['校园运动中心 · 综合训练区','Campus Sports Centre · Training zone'],
    ['校园运动中心 · 器材借还处','Campus Sports Centre · Equipment desk'],
    ['请按自身能力选择重量，先热身；不适时立即停止并联系领队。','Warm up and choose weights appropriate to your ability. Stop and contact the leader if you feel unwell.'],
    ['可调节哑铃 · 2–10 kg','Adjustable dumbbell · 2–10 kg'],
    ['防滑训练垫','Non-slip exercise mat'],['力量训练弹力带','Strength resistance band'],
    ['哑铃','Dumbbell'],['训练垫','Exercise mat'],['弹力带','Resistance band'],
    ['教学演示：使用前检查，使用后清洁并由领队验收。','Demo: inspect before use, clean after use and return for leader inspection.'],
    ['教学演示：请携带预约记录到器材借还处取用。','Demo: bring your booking record to the equipment desk for pickup.'],
    ['教学演示：关联训练课程预约。','Demo: equipment booked for the linked training session.'],
    ['教学演示：已清洁，完好归还。','Demo: cleaned and returned in good condition.'],
    ['教学演示：活动取消，关联器材预约同步释放。','Demo: activity cancelled and linked equipment released.'],
    ['教学演示：迟还30分钟，实物完好。','Demo: returned 30 minutes late, in good condition.'],
    ['教学演示：已按时归还，原交接时间录入有误。','Demo: returned on time; the original handover time was entered incorrectly.'],
    ['教学演示：应还后30分钟归还，交接记录已核实。','Demo: returned 30 minutes late, verified against handover records.'],
    ['教学演示：系统原归还时间录入错误，申诉后撤销。','Demo: incorrect recorded return time; violation revoked following appeal.'],
    ['教学演示：核对签收记录确认按时归还，撤销本次违规。','Demo: receipt confirms an on-time return. This violation has been revoked.'],
    ['一起走进山野 · 白云山轻徒步','Into the hills · Baiyun Mountain hike'],
    ['湖畔晨行 · 发现城市另一面','Lakeside morning walk · A different side of the city'],
    ['山脊上的风 · 周末进阶计划','Ridge breeze · Weekend challenge'],
    ['南门 → 蒲谷 → 摩星岭 → 西门','South Gate → Pugu Valley → Moxing Summit → West Gate'],
    ['大学城绿道环线，全程 8 公里','University Town greenway loop · 8 km'],
    ['火炉山南坡 → 山顶 → 森林公园','Huolu Mountain south slope → Summit → Forest Park'],
    ['白云山南门游客中心','Baiyun Mountain South Gate Visitor Centre'],
    ['中心湖地铁站 B 出口','Central Lake Metro Station, Exit B'],
    ['火炉山森林公园南门','Huolu Mountain Forest Park South Gate'],
    ['把周末交给自然。跟随领队放慢脚步，结识一起出发的伙伴。','Spend your weekend in nature. Slow down with your leader and meet fellow explorers.'],
    ['请穿防滑鞋、自备饮水；雷雨天气取消，听从领队安排。','Wear non-slip shoes and bring drinking water. Activities are cancelled during thunderstorms. Follow your leader’s instructions.'],
    ['轻量登山杖 · 双杖','Lightweight trekking poles · Pair'],
    ['30L 轻徒步背包','30L hiking backpack'],
    ['户外充电头灯','Rechargeable outdoor headlamp'],
    ['碳纤维登山杖','Carbon-fibre trekking poles'],
    ['出发前由领队检查，使用后请清洁并线下归还。','Inspected by the leader before departure. Please clean after use and return in person.'],
    ['白云山南门装备交接点','Baiyun Mountain South Gate equipment handover point'],
    ['登山杖','Trekking poles'],['背包','Backpack'],['照明','Lighting'],
    ['林管理员','Administrator Lin'],['陈领队','Leader Chen'],['李同学','Member Li']
  ]);
  const codeTitles={activities:'活动',equipment:'装备',registrations:'报名',reservations:'预约',notifications:'通知',users:'用户',violations:'违规',appeals:'申诉',restrictions:'信用限制',system:'系统',save_activity:'保存活动',submit_activity:'提交活动',review_activity:'审核活动',cancel_activity:'取消活动',unpublish_activity:'下架活动',register:'报名',cancel_registration:'取消报名',checkin:'更正签到',complete_registration:'确认完成',report_absence:'提交缺席',save_equipment:'保存装备',review_equipment:'审核装备',equipment_state:'变更装备状态',reserve:'预约装备',cancel_reservation:'取消预约',borrow:'确认借出',return:'验收归还',review_violation:'核定违规',review_appeal:'裁定申诉',manage_user:'管理用户',transfer:'责任移交',read_notification:'阅读通知',export_roster:'导出名单',view_contact:'查看联系方式',initialize_admin:'初始化管理员',activity_clock:'推进活动状态',pickup_timeout:'取用超时取消',loan_overdue:'逾期核定',scheduler_tick:'系统调度'};
  function t(value) {
    if (language !== 'en') return codeTitles[value]||value;
    if (catalog.has(value)) return catalog.get(value);
    if (contentCatalog.has(value)) return contentCatalog.get(value);
    if (value.includes('\n')) return value.split('\n').map(t).join('\n');
    let match;
    if ((match=value.match(/^违规记录 #(\d+)：([^，]+)，状态 ([^，]+)，可在7天内申诉$/)))
      return `Violation #${match[1]}: ${t({overdue:'逾期未还',absence:'缺席',damage:'损坏'}[match[2]]||match[2])}, ${t({pending:'待审核',effective:'已生效',revoked:'已撤销'}[match[3]]||match[3])}. You may appeal within seven days.`;
    if ((match=value.match(/^关联报名取消：预约 #(\d+) (.*)$/)))
      return `Linked registration cancelled: booking #${match[1]} ${match[2]==='已取消'?'cancelled':'is on loan; it must still be returned'}.`;
    if ((match=value.match(/^预约 #(\d+)(?:：| )(.*)$/)))
      return `Booking #${match[1]}: ${t(match[2])}`;
    if ((match=value.match(/^活动 #(\d+) 审核(通过|驳回：)(.*)$/)))
      return `Activity #${match[1]} ${match[2]==='通过'?'approved':'rejected: '+match[3]}`;
    if ((match=value.match(/^(活动|报名) #(\d+) (已取消\/中止|已取消)：(.*)$/)))
      return `${match[1]==='活动'?'Activity':'Registration'} #${match[2]} ${t(match[3])}: ${t(match[4])}`;
    if ((match=value.match(/^装备 #(\d+)：([^，]+)，(.*)$/)))
      return `Equipment #${match[1]}: ${match[2]}, ${match[3]}`;
    if ((match=value.match(/^违规 #(\d+) 核定为 ([^：]+)：(.*)$/)))
      return `Violation #${match[1]} reviewed: ${match[2]}. ${match[3]}`;
    if ((match=value.match(/^申诉 #(\d+) (已支持|已驳回)：(.*)$/)))
      return `Appeal #${match[1]} ${t(match[2])}: ${match[3]}`;
    if ((match=value.match(/^收到责任移交：(activities|equipment) #(\d+)$/)))
      return `Responsibility transferred to you: ${match[1]} #${match[2]}`;
    // Only UI-generated numeric fragments; do not translate arbitrary user prose.
    return value.replace(/^(\d+\s*\/\s*\d+) 人已报名$/, '$1 registered')
      .replace(/^(报名|预约|用户|违规|申诉) #/, (_,kind)=>({报名:'Registration',预约:'Booking',用户:'User',违规:'Violation',申诉:'Appeal'}[kind])+' #')
      .replace(/^关联报名 #/, 'Linked registration #')
      .replace(/^发生于 /, 'Occurred on ')
      .replace(/^参与名单 · /, 'Participant roster · ')
      .replace(/^管理用户 · /, 'Manage user · ')
      .replace(/^请求编号：/, 'Request ID: ')
      .replace(/^统一密码：/, 'Shared password: ');
  }
  function notification(key,p,fallback=''){
    const state=value=>t({effective:'已生效',revoked:'已撤销',pending:'待审核',active:'在役',maintenance:'维修中',retired:'已停用',overdue:'逾期未还',absence:'缺席',damage:'损坏'}[value]||value);
    if(language!=='en'){
      if(key==='violation.created')return `违规 #${p.id} · ${state(p.kind)} · ${state(p.status)}${p.status==='effective'?'。首次查看完整违规详情后开始计算 7 天申诉期。':''}`;
      if(key==='violation.reviewed')return `违规 #${p.id} · ${state(p.status)}。${p.reason}`;
      return fallback;
    }
    const templates={
      'booking.timeout':()=>`Booking #${p.id}: pickup expired and the booking was cancelled.`,
      'booking.cancelled':()=>`Booking #${p.id}: cancelled.`,
      'booking.borrowed':()=>`Booking #${p.id}: checked out.`,
      'booking.returned':()=>`Booking #${p.id}: return accepted.`,
      'loan.overdue':()=>`Booking #${p.id}: return overdue.`,
      'booking.risk':()=>`Booking #${p.id}: ${t(p.detail)}`,
      'booking.link_cancelled':()=>`Linked registration cancelled: booking #${p.id} cancelled.`,
      'booking.link_return':()=>`Linked registration cancelled: booking #${p.id} remains on loan and must be returned.`,
      'violation.created':()=>`Violation #${p.id}: ${state(p.kind)}, ${state(p.status)}.${p.status==='effective'?' The seven-day appeal period starts when you first open the full violation details.':''}`,
      'violation.reviewed':()=>`Violation #${p.id}: ${state(p.status)}. ${p.reason}`,
      'violation.revoked':()=>`Violation #${p.id}: revoked. ${t(p.reason)}`,
      'activity.approved':()=>`Activity #${p.id}: approved.`,
      'activity.rejected':()=>`Activity #${p.id}: rejected. ${p.reason}`,
      'activity.cancelled':()=>`Activity #${p.id}: cancelled or stopped. ${p.reason}`,
      'registration.cancelled':()=>`Registration #${p.id}: cancelled. ${p.reason==='用户取消'?'Cancelled by user':p.reason}`,
      'cancellation.reviewed':()=>`Cancellation exception #${p.id}: ${t(p.status)}. ${p.reason}`,
      'capacity.reviewed':()=>`Activity #${p.id}: capacity change reviewed. ${p.reason}`,
      'equipment.changed':()=>`Equipment #${p.id}: ${state(p.status)}. ${p.reason}`,
      'appeal.reviewed':()=>`Appeal #${p.id}: ${p.status==='已支持'?'supported':'rejected'}. ${p.reason}`,
      'responsibility.transferred':()=>`Responsibility transferred: ${t(p.type)} #${p.id}`,
      'credit.restricted':()=> 'Three effective violations in 30 days: new bookings and registrations are restricted for 30 days.',
      'account.changed':()=> 'An administrator updated your role or account status.'
    };
    return templates[key]?templates[key]():t(fallback);
  }
  function content(value, locale=language) {
    return locale==='en' ? contentCatalog.get(value) || value : value;
  }
  function translateNode(node) {
    if (!originals.has(node)) originals.set(node, node.nodeValue);
    const original = originals.get(node);
    const trimmed = original.trim();
    const translated = node.parentElement?.closest('[data-user-content]')
      ? content(trimmed)
      : t(trimmed);
    if (node.nodeValue !== original.replace(trimmed, translated)) node.nodeValue = original.replace(trimmed, translated);
  }
  function apply(root = document.body) {
    observer.disconnect();
    for (const host of document.querySelectorAll('.topbar-tools,.auth-tabs,.dialog-head')) {
      if (!host.querySelector('[data-language]')) {
        const toggle = document.createElement('button');
        toggle.type = 'button'; toggle.dataset.language = ''; toggle.className = 'language-toggle';
        host.prepend(toggle);
      }
    }
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {acceptNode(node) {
      return node.parentElement?.closest('script,style,textarea,time[data-date],[data-notification],[data-content-key]') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    }});
    while (walker.nextNode()) translateNode(walker.currentNode);
    for (const element of root.querySelectorAll('[data-content-key]')) {
      element.textContent=content(element.dataset.contentKey)+(element.dataset.contentSuffix||'');
    }
    for(const element of root.querySelectorAll('[data-i18n-key]'))element.textContent=t(element.dataset.i18nKey);
    for(const element of root.querySelectorAll('[data-notification]')){
      try{element.textContent=notification(element.dataset.notification,JSON.parse(element.dataset.params||'{}'),element.dataset.fallback);}catch{}
    }
    for (const element of root.querySelectorAll('[placeholder],[aria-label],[title]')) {
      if (!attrs.has(element)) attrs.set(element, Object.fromEntries(['placeholder','aria-label','title'].filter(a=>element.hasAttribute(a)).map(a=>[a,element.getAttribute(a)])));
      for (const [name, value] of Object.entries(attrs.get(element))) element.setAttribute(name,t(value));
    }
    document.documentElement.lang = language;
    document.title = language === 'en' ? "K's Muscle · Fitness Equipment & Activities" : "K's Muscle · 健身器材借用与运动活动";
    for (const toggle of document.querySelectorAll('[data-language]')) {
      toggle.textContent = language === 'en' ? '中文' : 'EN';
      toggle.setAttribute('aria-label',language === 'en' ? 'Switch to Chinese' : '切换为英文');
    }
    window.Theme?.mount();
    observer.observe(document.body,{childList:true,subtree:true,characterData:true});
  }
  const observer = new MutationObserver(records=>{
    // A changed text node may be reused for a new toast/error.
    for (const record of records) if (record.type === 'characterData') originals.delete(record.target);
    apply();
  });
  document.addEventListener('click',event=>{
    if (!event.target.closest('[data-language]')) return;
    language = language === 'en' ? 'zh-CN' : 'en';
    try { localStorage.setItem('trail-language',language); } catch {}
    for(const element of document.querySelectorAll('time[data-date]'))element.textContent=new Intl.DateTimeFormat(language,{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(element.dateTime));
    for(const link of document.querySelectorAll('a[href^="/api/roster"]')){
      const url=new URL(link.href);url.searchParams.set('lang',language==='en'?'en':'zh-CN');link.href=url.pathname+url.search;
    }
    apply();
  });
  apply();
  return {t, content, notification, get language(){return language;}};
})();
