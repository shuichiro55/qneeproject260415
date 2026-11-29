from django import template
from django.core.signing import dumps

register = template.Library()

@register.filter
def to_token(user_id):
    # 数値のまま渡し、URL安全なBase64＋署名付き文字列に変換
    # saltを指定することで、別の機能で発行されたトークンの流用を防ぐ
    return dumps(user_id, salt='user-select-token')