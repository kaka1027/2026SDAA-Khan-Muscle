"""Local fitness recommendation agent. Uses curated guidance and live inventory."""
from models.platform import require, now, parse


GUIDES = {
    'dumbbell': {
        'zh': ('哑铃基础力量', '选择能稳定控制的轻重量，先做徒手热身。', ['双脚与髋同宽站稳，收紧核心，手腕保持中立。','可从坐姿弯举开始：上臂贴近身体，缓慢屈肘，再有控制地下放。','先尝试1–2组，每组8–12次，组间休息60–90秒；动作变形就减重或结束。'], '不要甩动借力或憋气；不熟悉的动作请领队现场指导。'),
        'en': ('Dumbbell strength basics','Start with a light, controllable load after an unloaded warm-up.', ['Stand with feet hip-width apart, brace gently and keep wrists neutral.','Try a seated curl: keep upper arms close to your body, bend elbows slowly, then lower under control.','Try 1–2 sets of 8–12 comfortable repetitions, resting 60–90 seconds. Reduce the load or stop if form deteriorates.'],'Do not swing the weights or hold your breath. Ask the leader to demonstrate unfamiliar movements.')},
    'band': {
        'zh': ('弹力带入门', '检查带体是否裂纹或老化，选择低阻力。', ['双手握稳弹力带，肩膀放松，双脚站稳。','进行轻阻力拉开练习，手臂在舒适范围内打开，缓慢回到起点。','先尝试1–2组，每组8–12次，不追求最大拉伸幅度。'], '不要对准面部拉伸，不使用未经确认的门把或固定点。'),
        'en': ('Resistance band basics','Check for cracks or wear and choose light resistance.', ['Hold the band securely, relax your shoulders and stand steadily.','Perform a gentle pull-apart within a comfortable range, then return slowly.','Try 1–2 sets of 8–12 controlled repetitions; avoid maximal stretching.'],'Keep the band away from your face. Do not use unverified door handles or anchors.')},
    'mat': {
        'zh': ('训练垫与基础核心', '将垫子平铺在干燥防滑的地面，留出活动空间。', ['先做5分钟轻松走动和关节活动。','可从仰卧交替抬腿或四点跪姿伸展开始，保持自然呼吸，动作缓慢。','每次练习10–20秒或每侧5次，以无痛、稳定为准。'], '垫子不是保护跌落的器材；不做倒立或未经指导的高难度动作。'),
        'en': ('Exercise mat & core basics','Place the mat flat on a dry, non-slip surface with clear space around you.', ['Warm up with five minutes of easy walking and joint movement.','Try gentle supine marches or supported quadruped extensions, moving slowly and breathing normally.','Begin with 10–20 seconds or five repetitions per side, staying comfortable and stable.'],'A mat does not protect against falls. Avoid inversions or advanced movements without instruction.')},
    'poles': {
        'zh': ('登山杖使用', '检查锁扣、杖尖与腕带，平地握杖时肘部约呈直角。', ['在平坦地面练习交替点杖，与对侧脚协调前进。','上坡适当缩短、下坡适当延长，以能稳定控制为准。','保持与他人的距离，不将杖尖朝向他人。'], '登山杖不能代替攀登保护；陡坡、湿滑路面听从领队安排。'),
        'en': ('Trekking pole use','Check locks, tips and straps. On level ground, adjust for roughly a right angle at the elbow.', ['Practice alternating pole placement with the opposite foot on flat ground.','Shorten slightly uphill and lengthen slightly downhill only as needed for stable control.','Keep space between participants and point tips away from others.'],'Poles are not climbing protection. Follow your leader on steep or slippery terrain.')},
    'general': {
        'zh': ('器材取用与检查', '先核对资产编号、交接状态与器材说明。', ['请管辖领队示范器材的调节、锁定和正确握持方式。','从低强度开始，使用前后检查松动、裂纹和异常声音。','使用后清洁，按预约时间线下归还并由领队验收。'], '型号与说明不明确时不要自行尝试；头灯、背包属于辅助装备，不用于负重力量训练。'),
        'en': ('Equipment checks & handover','Confirm the asset number, condition and item instructions.', ['Ask the responsible leader to demonstrate adjustment, locking and safe handling.','Start gently and check for loose parts, cracks or unusual sounds before and after use.','Clean after use and return in person by the booking deadline for inspection.'],'Do not improvise if the model or instructions are unclear. Lamps and backpacks are accessories, not strength-training weights.')}
}


def category(item):
    value=(item['type']+' '+item['name']).lower()
    for key, words in [('dumbbell',('哑铃','dumbbell')),('band',('弹力带','resistance band')),('mat',('训练垫','瑜伽垫','mat')),('poles',('登山杖','trekking'))]:
        if any(word in value for word in words): return key
    return 'general'


def recommend(model, user, data):
    goal=data.get('goal','strength'); level=data.get('level','beginner'); minutes=data.get('minutes',30)
    require(goal in ('strength','cardio','mobility') and level in ('beginner','regular'),'请选择有效训练目标和经验')
    require(type(minutes) is int and 15<=minutes<=120,'训练时间须为15–120分钟')
    lang='en' if data.get('language')=='en' else 'zh'
    snapshot=model.snapshot(user)
    priorities={'strength':['dumbbell','band','mat'],'cardio':['poles','mat','band'],'mobility':['mat','band','dumbbell']}[goal]
    inventory=[e for e in snapshot['equipment'] if e['status']=='active' and not e['locked'] and parse(e['available_from'])<=now()<parse(e['available_to'])]
    inventory.sort(key=lambda e:priorities.index(category(e)) if category(e) in priorities else 99)
    items=[]
    for e in inventory:
        if category(e) not in priorities:continue
        title,prep,steps,caution=GUIDES[category(e)][lang]
        items.append({'id':e['id'],'name':e['name'],'type':e['type'],'asset':e['asset'],'title':title,'preparation':prep,'steps':steps,'caution':caution})
        if len(items)==3:break
    activities=[a for a in snapshot['activities'] if a['status']=='published' and parse(a['start'])>now() and parse(a['deadline'])>now() and a['enrolled']<a['capacity']]
    if level=='beginner':activities=[a for a in activities if a['difficulty'] in ('入门','轻松')]
    words={'strength':('力量','核心','训练'),'cardio':('徒步','晨行','绿道','山'),'mobility':('拉伸','核心','稳定')}[goal]
    activities.sort(key=lambda a:(-sum(word in a['title']+' '+a['description'] for word in words),a['start']))
    warmup=5; cooldown=5; training=minutes-warmup-cooldown
    focus={'strength':('轻重量弯举或弹力带拉开','light curls or band pull-aparts'),'cardio':('平地快走，保持能说完整句子的强度','brisk walking at a pace that allows full sentences'),'mobility':('舒适范围关节活动与基础核心练习','comfortable joint movement and gentle core practice')}[goal][lang=='en']
    return {'mode':'local_curated','summary':('基于你的目标、经验与当前在役库存生成；推荐不代表时段已锁定。' if lang=='zh' else 'Based on your goal, experience and current in-service inventory. Recommendations do not reserve a time slot.'),
        'plan':({'warmup':f'{warmup}分钟轻松走动与关节活动','training':f'{training}分钟'+('低强度动作熟悉，先保证动作稳定' if level=='beginner' else '可控强度训练，组间充分休息'),'cooldown':f'{cooldown}分钟轻松活动与放松'} if lang=='zh' else {'warmup':f'{warmup} min of easy movement','training':f'{training} min of '+('gentle technique practice' if level=='beginner' else 'controlled exercise with adequate rest'),'cooldown':f'{cooldown} min of easy movement and recovery'}),
        'focus':focus,'equipment':items,'activities':[{'id':a['id'],'title':a['title'],'difficulty':a['difficulty'],'start':a['start']} for a in activities[:3]],
        'safety':('如有疼痛、眩晕或不适立即停止；有伤病或运动限制时先向专业人员确认适合的运动。器材指南不能替代现场示范。' if lang=='zh' else 'Stop for pain, dizziness or discomfort. If you have an injury or exercise restriction, consult a qualified professional first. These guides do not replace an in-person demonstration.')}
