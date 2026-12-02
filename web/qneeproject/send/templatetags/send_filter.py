from django import template
from django.core.signing import dumps

register = template.Library()

# ここを追加（views.py からインポートできるように定数として定義）
USER_SELECT_SALT = 'user-select-token'

@register.filter
def to_token_user(user_id):
    return dumps(user_id, salt=USER_SELECT_SALT)


# ここを追加（views.py からインポートできるように定数として定義）
ENTITY_SELECT_SALT = 'entity-select-token'

@register.filter
def to_token_entity(entity_id):
    return dumps(entity_id, salt=ENTITY_SELECT_SALT)


