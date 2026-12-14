"""Bilingual beginner guides for sports and shared equipment."""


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


SPORTS = {
    'hiking': {
        'name': ('轻徒步', 'Easy hiking'),
        'kit': (
            ('required', None, '防滑鞋、饮水', 'Shoes with good grip and drinking water'),
            ('optional', '登山杖', '登山杖', 'Trekking poles'),
        ),
        'steps': (
            ('确认集合点、路线和天气，检查随身物品。', 'Check the meeting point, route and weather. Pack what you need.'),
            ('集合后听领队介绍路线和节奏，做简单热身。', 'Listen to the leader’s route briefing and warm up together.'),
            ('跟队行进，湿滑路段和下坡放慢。用登山杖前请领队示范。', 'Stay with the group and slow down on slippery ground and descents. Ask the leader to demonstrate the poles before using them.'),
            ('慢走放松，检查随身物品。', 'Finish with an easy walk and check your belongings.'),
        ),
    },
    'walking': {
        'name': ('健走', 'Fitness walking'),
        'kit': (
            ('required', None, '舒适的运动鞋、饮水', 'Comfortable walking shoes and drinking water'),
            ('optional', None, '遮阳帽', 'Sun hat'),
        ),
        'steps': (
            ('选一条熟悉、路面平整的路线，备好饮水。', 'Pick a familiar, even route and bring water.'),
            ('先慢走几分钟，让呼吸和步幅逐渐进入节奏。', 'Start with a few minutes of easy walking to settle into your stride.'),
            ('加快到仍能说完整句子的速度。路口和人多处主动放慢。', 'Walk briskly at a pace that still lets you speak in full sentences. Slow down at crossings and in crowds.'),
            ('逐渐降速，停下后补水。', 'Ease back to a slow pace and drink water after finishing.'),
        ),
    },
    'strength': {
        'name': ('基础力量', 'Basic strength'),
        'kit': (
            ('required', None, '运动鞋、饮水', 'Exercise shoes and drinking water'),
            ('optional', '哑铃', '轻重量哑铃', 'Light dumbbells'),
            ('optional', '弹力带', '低阻力弹力带', 'Light resistance band'),
        ),
        'steps': (
            ('留出活动空间。准备徒手练习，或挑选能稳定控制的轻器材。', 'Clear enough space to move. Start with bodyweight or choose light equipment you can control.'),
            ('先徒手活动关节，按领队或指导者示范预演动作。', 'Move your joints gently and rehearse the movements without equipment.'),
            ('先练稳定的动作，再按需要加哑铃或弹力带。动作变形就减轻负担或休息。', 'Practise the movement first and add a dumbbell or band if needed. Reduce resistance or rest if your form starts to slip.'),
            ('放下器材，轻松走动并整理训练区。', 'Put the equipment down, walk easily for a moment and tidy the training area.'),
        ),
    },
    'core': {
        'name': ('核心训练', 'Core training'),
        'kit': (
            ('required', None, '平整防滑的训练空间', 'A level, non-slip area'),
            ('optional', '训练垫', '训练垫', 'Exercise mat'),
        ),
        'steps': (
            ('清出空间。如果动作需要在地面做，可铺好训练垫。', 'Clear the area and lay out a mat if you are doing floor exercises.'),
            ('先轻松走动，再做舒适范围内的关节活动。', 'Start with easy movement, then move your joints through a comfortable range.'),
            ('从稳定、缓慢的基础动作开始，保持正常呼吸，累了就停下来休息。', 'Start with slow, stable movements. Keep breathing normally and rest when you get tired.'),
            ('收尾时放松呼吸，起身前先坐稳。', 'Relax your breathing and sit upright for a moment before standing.'),
        ),
    },
}

SPORT_TYPES = tuple(SPORTS)


def equipment_category(equipment_type):
    value = equipment_type.casefold()
    categories = (
        ('dumbbell', ('哑铃', 'dumbbell')),
        ('band', ('弹力带', 'resistance band')),
        ('mat', ('训练垫', '瑜伽垫', 'exercise mat', 'yoga mat')),
        ('poles', ('登山杖', 'trekking pole', 'hiking pole')),
    )
    for key, names in categories:
        if (key == 'mat' and value == 'mat') or any(name in value for name in names):
            return key
    return 'general'


def read_guide(model, user, query):
    from models.platform import require

    require(user['active'], '账号已停用', 'FORBIDDEN', 403)
    lang = 'en' if query.get('lang') == 'en' else 'zh'
    english = lang == 'en'
    if 'equipment' in query:
        require(not ('activity_id' in query or 'sport' in query), '请选择一种指南')
        title, preparation, steps, caution = GUIDES[equipment_category(query['equipment'])][lang]
        return {'title': title, 'preparation': preparation, 'steps': steps, 'caution': caution}

    sport = query.get('sport')
    activity = None
    if 'activity_id' in query:
        activity_id = query['activity_id']
        require(activity_id.isascii() and activity_id.isdecimal() and len(activity_id) <= 19
                and 0 < int(activity_id) <= 2**63-1, '活动编号无效')
        item = model.activity_detail(user, int(activity_id))
        require(item['status'] in ('published', 'running'), '此活动暂无准备指南', 'NOT_FOUND', 404)
        activity = {key: item[key] for key in ('id', 'title', 'start', 'end', 'place', 'route', 'safety')}
        sport = sport or item['sport_type']
    require(sport is None or sport in SPORTS, '请选择有效运动类型')

    guide = None
    if sport:
        content = SPORTS[sport]
        guide = {
            'sport': sport,
            'name': content['name'][english],
            'kit': [{'priority': priority, 'catalog_type': catalog_type, 'name': (zh, en)[english]}
                    for priority, catalog_type, zh, en in content['kit']],
            'steps': [step[english] for step in content['steps']],
        }
    return {
        'sports': [{'id': key, 'name': item['name'][english]} for key, item in SPORTS.items()],
        'activity': activity,
        'guide': guide,
    }
