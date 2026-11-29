from django.urls import resolve, Resolver404

class ClearUserAddSessionMiddleware:
    # flag_frWhere を維持したいビュー（'アプリ名:URL名'）を列挙
    ALLOWED_VIEW_NAMES = {
        'accounts:userAdd_buyer',         # 1. 承認画面
        'accounts:permissionSets_buyer',  # 2. 権限設定画面
        'accounts:userAdd_seller',
        'accounts:permissionSets_seller',
        'accounts:buyUserAdd_admin',
        'accounts:permissionSets_admin',
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            # 'アプリ名:URL名' の形式で取得する（url_name ではなく view_name を使用）
            current_view_name = resolve(request.path_info).view_name
        except Resolver404:
            current_view_name = None

        # 定義した ALLOWED_VIEW_NAMES と比較する
        if current_view_name not in self.ALLOWED_VIEW_NAMES:
            request.session.pop('applyUser_id', None)
            request.session.pop('flag_frWhere', None)

        response = self.get_response(request)
        return response
