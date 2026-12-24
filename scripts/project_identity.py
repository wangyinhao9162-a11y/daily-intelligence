"""Conservative project identity across explicitly evidenced lifecycle stages."""
import hashlib
import re
from collect_news import title_key

STAGE_SUFFIX = re.compile(r'(?:公开招标公告|招标公告|采购公告|中标候选人公示|中标公示|中标结果公告|成交结果公告|正式开工|开工公告|建设公告|验收公告|投运公告|运营公告|正式立项|立项公告|竣工验收|通过验收|正式运营|招标|中标|验收|投运)$')
PROVINCES = ('北京','天津','河北','山西','内蒙古','辽宁','吉林','黑龙江','上海','江苏','浙江','安徽','福建','江西','山东','河南','湖北','湖南','广东','广西','海南','重庆','四川','贵州','云南','西藏','陕西','甘肃','青海','宁夏','新疆','香港','澳门','台湾')
UNKNOWN = {'','待核验','待原文核验','未知','—','未披露'}


def province_of(region):
    region = str(region or '').strip()
    return next((p for p in PROVINCES if region.startswith(p)), '')


def industry_of(title):
    for label, terms in [('算电协同', ('算电','算力')), ('虚拟电厂', ('虚拟电厂','需求响应')), ('储能', ('储能',)), ('电网数字化', ('电网','配网','台区','数字孪生')), ('新型电力系统', ('试点','新型电力系统','微电网'))]:
        if any(term in title for term in terms):
            return label
    return '其他'


def identity(row):
    title = str(row.get('project', ''))
    stem = STAGE_SUFFIX.sub('', re.sub(r'[（(](?:公告|公示|招标|中标)[^）)]*[）)]$', '', title).strip())
    region, owner = str(row.get('region', '')), str(row.get('owner', ''))
    # Only merge differing names when both the named owner and region are known.
    if region not in UNKNOWN and owner not in UNKNOWN and len(title_key(stem)) >= 6:
        identity_text = '|'.join((title_key(stem), title_key(region), title_key(owner)))
    else:
        identity_text = title_key(title) + '|' + title_key(region) + '|' + title_key(owner)
    return hashlib.sha256(identity_text.encode()).hexdigest()[:16]


def update_project(project, row, date, url, grade):
    fields = {k: row.get(k, '待核验') for k in ('project','region','owner','stage','budget','fit','tier_code')}
    # A new unverified headline cannot replace a previously evidenced stage.
    project.setdefault('timeline', []).append({'date': date, 'stage': fields['stage'], 'url': url, 'grade': grade, 'title': fields['project']})
    if not project.get('date') or fields['tier_code'] in ('A','B','D') or project.get('tier_code') not in ('A','B','D'):
        for key, value in fields.items():
            if value not in UNKNOWN or key not in project:
                project[key] = value
        project.update(date=date, url=url, grade=grade)
    project['last_seen'] = date
    project['province'] = province_of(project.get('region'))
    project['industry'] = industry_of(project.get('project', ''))
