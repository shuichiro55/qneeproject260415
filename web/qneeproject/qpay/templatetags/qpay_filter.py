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


# ここを追加（views.py からインポートできるように定数として定義）
TX_SELECT_SALT = 'tx-select-token'

@register.filter
def to_token_tx(tx_id):
    # 数値のまま渡し、URL安全なBase64＋署名付き文字列に変換
    # saltを指定することで、別の機能で発行されたトークンの流用を防ぐ
    return dumps(tx_id, salt=TX_SELECT_SALT)


# ここを追加（views.py からインポートできるように定数として定義）
FORM_SELECT_SALT = 'form-select-token'

@register.filter
def to_token_form(form_id):
    # 数値のまま渡し、URL安全なBase64＋署名付き文字列に変換
    # saltを指定することで、別の機能で発行されたトークンの流用を防ぐ
    return dumps(form_id, salt=FORM_SELECT_SALT)


# ここを追加（views.py からインポートできるように定数として定義）
CLRINFO_SELECT_SALT = 'clrInfo-select-token'

@register.filter
def to_token_clrInfo(clrInfo_id):
    # 数値のまま渡し、URL安全なBase64＋署名付き文字列に変換
    # saltを指定することで、別の機能で発行されたトークンの流用を防ぐ
    return dumps(clrInfo_id, salt=CLRINFO_SELECT_SALT)
