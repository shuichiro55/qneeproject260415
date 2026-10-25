import json
#from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import ContractTemplate, Contract



def contract_editor(request):

  """契約書作成画面をレンダリング"""
  templates = ContractTemplate.objects.all().order_by('order')
  return render(request, 'contract/editor.html', {'templates': templates})


@csrf_exempt # 本番環境ではCSRFトークンをJS側で付与してください
def create_contract_api(request):

  """ JavaScriptからの契約書保存リクエストを処理するAPI """
  if request.method == 'POST':
    data = json.loads(request.body)
        
    # 簡易的に最初のユーザーを割り当て（要ロジック変更）
    from django.contrib.auth.models import User
    users = User.objects.all()
        
    contract = Contract.objects.create(
      title=data.get('title'),
      client=users[0], 
      contractor=users[1] if users.count() > 1 else users[0],
      amount=data.get('amount', 0),
      content=data.get('content'),
      status='sent' # 作成と同時に送信状態にする例
    )
    return JsonResponse({'status': 'success', 'contract_id': contract.id})

  return JsonResponse({'status': 'failed'}, status=400)
