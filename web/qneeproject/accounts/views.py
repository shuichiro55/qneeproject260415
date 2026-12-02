from django.contrib.auth import logout, get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required

from django.contrib.auth.views import \
  LoginView, PasswordChangeView, \
  PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView

from .models import CustomUser, LegalEntity, \
  BankAccount, CorpInfo, AccountHistory, EventChoices

from qpay.models import QpayTx
from send.models import InvitationSets

from django.template.response import TemplateResponse
from django.urls import reverse, reverse_lazy

from django.conf import settings

from django.views import generic
from .form import \
  MyLoginForm, \
  UserCreateForm_buyer, UserCreateForm_seller, UserCreateForm_admin, \
  EntitySetForm_buyer, EntityCreateForm_buyer, PermissionUpdateForm_buyer,\
  EntitySetForm_seller, EntityCreateForm1_seller, EntityCreateForm2_seller, \
  PermissionUpdateForm_seller, PermissionUpdateForm_admin, \
  BankSelectForm, BankAccountForm, \
  AgreementConfirmForm_buyer, AgreementConfirmForm_seller, \
  MyPasswordChangeForm, ProfileEditForm_buyer, ProfileEditForm1_seller, ProfileEditForm2_seller, \
  InfoEvidenceForm, SendbackInfoForm_corpInfo, ReasonCommentForm, \
  AccountDeleteForm_user, AccountDeleteForm_entity


from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.core import signing
from django.core.signing import BadSignature, SignatureExpired
from django.http import HttpResponseBadRequest, HttpResponseRedirect, HttpResponseNotAllowed

from django.shortcuts import render, redirect, get_object_or_404

from django.contrib import messages
from django.core.mail import EmailMessage

import datetime
from datetime import date

from dateutil.relativedelta import relativedelta
from django.utils import timezone
from django.db.models import Sum

from zengin_code import Bank
from django.db.models import Q
import unicodedata, re
import json

from django.db import transaction

from django.core.paginator import Paginator
from django.core.exceptions import ObjectDoesNotExist

from django.urls import resolve # ページを離れたときセッションデータを削除するとき使う
from .templatetags.accounts_filter import \
  USER_SELECT_SALT, ENTITY_SELECT_SALT, TX_SELECT_SALT, CORPINFO_SELECT_SALT


# 以下は2025/02/14時点で参照されていない
#from django.test import TestCase
#from django.core.paginator import Paginator
#from django.core.exceptions import ValidationError
#from django.core.exceptions import PermissionDenied
#from django.contrib.auth.views import LogoutView
#from django.core.mail import send_mail # 使っている？
#from django import forms
#from django.shortcuts import redirect

UserModel = get_user_model()  #get_user_model は、settings.py で AUTH_USER_MODEL に指定されているモデルを取得する関数


class utils:
    
  def sendEmail_common(path, from_email, addList, context=None):

    if context == None: context ={}
    context['protocol'] = settings.PROTOCOL
    context['domain'] = settings.DOMAIN

    subject = render_to_string(path + '_subject.txt', context)
    message = render_to_string(path + '_message.txt', context)

    # .email_user(subject, message)
    if from_email is None or from_email == '':
      from_email = settings.DEFAULT_FROM_EMAIL

    recipient_list = addList
    #bcc =  ["toritoritorina@gmail.com"]  # BCCリスト
    email = EmailMessage(subject, message, from_email, recipient_list)
    email.send()

    return True

  def MakeBanksBranchesDict():

    dict_banks = {} 
    dict_bankCode_branches = {} 

    for bankCode in Bank.all:
      dict_banks.update({bankCode : Bank[bankCode].name})

      dict_branches = {} 
      for branchCode in Bank[bankCode].branches:
        dict_element = {
        'name': Bank[bankCode].branches[branchCode].name,
        'kana': Bank[bankCode].branches[branchCode].kana,
        'hira': Bank[bankCode].branches[branchCode].hira,
        'roma': Bank[bankCode].branches[branchCode].roma,
        }
        dict_branches.update({branchCode : dict_element})

      #dict_branches = dict(sorted(dict_branches.items()))

      #if bankCode == "0001" or bankCode == 1:
      #  print(dict_branches)

      dict_bankCode_branches.update({bankCode : dict_branches})

    return dict_bankCode_branches


  def MakeBanksDict():

    dict_banks = {} 

    for bankCode in Bank.all:
      dict_element = {
        'name': Bank[bankCode].name,
        'kana': Bank[bankCode].kana,
        'hira': Bank[bankCode].hira,
        'roma': Bank[bankCode].roma,
      }
      dict_banks.update({bankCode : dict_element})

      #dict_banks = sorted(dict_banks.items)
    #if bankCode == '0001':
    #  print(f'dict_banks={dict_banks}')

    return dict_banks
  

  def BankSearch(keyword):
  
    keyword = unicodedata.normalize('NFKC', keyword)

    dict_MatchedBank = {}
    
    for bankCode in Bank.all:
      #bank = Bank[code]
      bank = Bank[bankCode]

      if re.match(keyword, bankCode) or \
        bank.name.find(keyword) >= 0 or \
        bank.kana.find(keyword) >= 0 or \
        bank.hira.find(keyword) >= 0 or \
        bank.roma.find(keyword) >= 0: 

        dict_MatchedBank.update({ bankCode: bank.name })

    return dict_MatchedBank
  

  def BranchSearch(bankCode, keyword):
    
    keyword = unicodedata.normalize('NFKC', keyword)
    dict_MatchedBranch = {}
    
    branches = Bank[bankCode].branches

    for code in branches:
      #bank = Bank[code]
      branch = branches[code]

      if re.match(keyword, code) or\
        branch.name.find(keyword) >= 0 or\
        branch.kana.find(keyword) >= 0 or\
        branch.hira.find(keyword) >= 0 or\
        branch.roma.find(keyword) >= 0: 
        
        dict_MatchedBranch.update({ code: branch.name })

    return dict_MatchedBranch


  def BankCodeSearch(bankCode):
    
    for eachCode in Bank.all:
      #bank = Bank[code]
      bank = Bank[eachCode]

      if re.match(bankCode, eachCode): return bank.name
      
    return '該当データなし'

  def BranchCodeSearch(bankCode, branchCode):
    
    branches = Bank[bankCode].branches
  
    for eachCode in branches:
      #bank = Bank[code]
      branch = branches[eachCode]

      if re.match(branchCode, eachCode): return branch.name

    return '該当データなし'


# MyLoginView_sellerでロインした場合に通る想定
# MyLoginView_buyerでログインしたListViewに遷移される
def MyLoginRedirect(request):
  print(f'request.user={request.user} in MyLoginRedirect') #これは表示されない
  print(f'ここ通っている in MyLoginRedirect')               #これは表示されない

  #http_method_names = ['get']

  #email = request.user.personname

  #return reverse('accounts:mypage_seller', kwargs={'user_id':request.user.id})  
  return HttpResponseRedirect(reverse('accounts:mypage_seller'))
  #return HttpResponseRedirect(reverse('accounts:login_seller'))


class MyLoginView_buyer(LoginView):

  #redirect_authenticated_user=True,  "Trueの場合、ログイン済みユーザーはトップページ等にリダイレクト
  model = CustomUser
  form_class = MyLoginForm
  template_name='accounts/buyer/login.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    print(f'self.kwargs={self.kwargs} in get_context_data of MyLoginView_buyer')
    if 'afterLogin' in self.kwargs: context['afterLogin'] = self.kwargs['afterLogin']
    if 'token' in self.kwargs: context['token'] = self.kwargs['token']
    return context

  def get_success_url(self):

    print(f'通過1 self.request.user={self.request.user} get_success_url in MyLoginView_buyer')

    buyUser = UserModel.objects.get(email=self.request.user)
    buyEntity = LegalEntity.objects.get(pk=buyUser.entity_id)

    self.request.session['buyUser_id'] = buyUser.id
    self.request.session['buyEntity_id'] = buyEntity.id

    if buyUser.type1 != 1:
      message = "①入力情報又はログイン画面（パートナーorゲスト）が正しいか、②新規ご利用の場合は登録をお願いします。"
      messages.add_message(self.request, messages.ERROR, message) 
      logout(self.request)

      return reverse_lazy('accounts:login_buyer')

    # メールからのログイン後に画面の指定がある場合の処理
    # メールURLで指定され、login.htmlで維持した変数から値を取り出す
    afterLogin = self.request.POST.get('afterLogin', None)
    if afterLogin is not None and afterLogin != '':

      
      if self.request.POST['afterLogin'] == 'userAddApply':

        return reverse_lazy(
          'accounts:userAdd_buyer',
          kwargs={'token':self.request.POST['token']})
      
      if self.request.POST['afterLogin'] == 'qpayApprove':
        return reverse_lazy(
          'qpay:txApproveDetail_buyer',
          kwargs={'token': self.request.POST['token']})
      
      if self.request.POST['afterLogin'] == 'qpaySendback':
        return reverse_lazy(
          'qpay:txApproveDetail_buyer',
          kwargs={'token':self.request.POST['token']})
      
    else:

      return reverse_lazy('accounts:mypage_buyer')


class MyLoginView_seller(LoginView):

  #redirect_authenticated_user=True,  "Trueの場合、ログイン済みユーザーはトップページ等にリダイレクト
  model = CustomUser
  form_class = MyLoginForm
  template_name='accounts/seller/login.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    print(f'self.kwargs={self.kwargs} in get_context_data')
    if 'afterLogin' in self.kwargs: context['afterLogin'] = self.kwargs['afterLogin']
    if 'token' in self.kwargs: context['token'] = self.kwargs['token']

    return context

  
  def get_success_url(self):

    print(f'通過1 get_success_url in MyLoginView_seller')

    sellUser = UserModel.objects.get(email=self.request.user)
    sellEntity = LegalEntity.objects.get(pk=sellUser.entity_id)

    self.request.session['sellUser_id'] = sellUser.id
    self.request.session['sellEntity_id'] = sellEntity.id

    if sellUser.type1 != 2:
      message = "①入力情報又はログイン画面（パートナーorゲスト）が正しいか、②新規ご利用の場合は登録をお願いします。"
      messages.add_message(self.request, messages.ERROR, message) 
      logout(self.request)
      print(f'user.type1={sellUser.type1} in get_success_url in MyLoginView_seller')

      return reverse_lazy('accounts:login_seller')


    # メールからのログイン後に画面の指定がある場合の処理
    # メールURLで指定され、login.htmlで維持した変数から値を取り出す
    afterLogin = self.request.POST.get('afterLogin', None)
    if afterLogin is not None and afterLogin != '':

      #if self.request.POST['afterLogin'] == 'qpayApprove':
      #  return reverse_lazy(
      #    'qpay:txApproveDetailPre_seller',
      #    kwargs={'token': self.request.POST['token']})

      if self.request.POST['afterLogin'] == 'userAddApply':
        return reverse_lazy(
          'accounts:userAdd_seller',
          kwargs={'token':self.request.POST['token']})

      ## ★★ 20260720 テストが必要、txApproveDetail⇒tx
      if self.request.POST['afterLogin'] == 'qpaySendback':
        return reverse_lazy(
          'qpay:txReapply_seller', kwargs={})

      if self.request.POST['afterLogin'] == 'bankAccountSet':
        return reverse_lazy(
          'accounts:bankAccountCreate_before',
          kwargs={'token':self.request.POST['token']})

    else:

      return reverse_lazy('accounts:mypage_seller')


class MyLoginView_admin(LoginView):

  #redirect_authenticated_user=True,  "Trueの場合、ログイン済みユーザーはトップページ等にリダイレクト
  model = CustomUser
  form_class = MyLoginForm
  template_name='accounts/admin/login.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)

    if 'afterLogin' in self.kwargs: context['afterLogin'] = self.kwargs['afterLogin']
    if 'token' in self.kwargs: context['token'] = self.kwargs['token']
    return context

  def get_success_url(self):

    adminUser = UserModel.objects.get(email=self.request.user)
    adminEntity = LegalEntity.objects.get(pk=adminUser.entity_id,)
    self.request.session['adminUser_id'] = adminUser.id
    self.request.session['adminbuyEntity_id'] = adminEntity.id

    if adminUser.type1 != 3:
      message = "①ご入力情報又はログイン画面（パートナーorゲスト）が正しいか、②新規ご利用の場合は登録をお願いします。"
      messages.add_message(self.request, messages.ERROR, message) 
      logout(self.request)
      print(f'user.type1={adminUser.type1} in get_success_url in MyLoginView_admin')

      return reverse_lazy('accounts:login_admin')

    # メールからのログイン後に画面の指定がある場合の処理
    # メールURLで指定され、login.htmlで維持した変数から値を取り出す
    afterLogin = self.request.POST.get('afterLogin', None)
    if afterLogin is not None and afterLogin != '':

      if self.request.POST['afterLogin'] == 'userAddApply':

        return reverse_lazy(
          'accounts:buyUserAdd_admin',
          kwargs={'token':self.request.POST['token']})
        """「token」にはdumps(user.id)の値を確報 """

      if self.request.POST['afterLogin'] == 'corpInfoApply':

        return reverse_lazy(
          'accounts:corpInfoUpdate_admin',
          kwargs={'token':self.request.POST['token']})
        """「token」にはdumps(user.id)の値を確報 """

      if self.request.POST['afterLogin'] == 'txInbox':

        return reverse_lazy(
          'qpay:txInbox',
          kwargs={'token':self.request.POST['token']})
        #「token」にはdumps(tx.id)の値を格納

    else:

      return reverse_lazy('accounts:mypage_admin')


def MyLogoutView_buyer(request, **kwargs):
  print(f'pass in MyLogoutView_buyer')
  request.session.flush()
  logout(request)
  #return redirect('login_buyer')
  return HttpResponseRedirect(reverse('accounts:login_buyer'))

def MyLogoutView_seller(request, **kwargs):
  print(f'pass in MyLogoutView_seller')
  request.session.flush()
  logout(request)
  return HttpResponseRedirect(reverse('accounts:login_seller'))

def MyLogoutView_admin(request, **kwargs):
  print(f'pass in MyLogoutView_admin')
  request.session.flush()
  logout(request)
  return HttpResponseRedirect(reverse('accounts:login_admin'))


# 25/11/14 パスワードリセット用
class MyPasswordResetView_buyer(PasswordResetView):

  """パスワード変更用URLの送付ページ"""
  from_email='shuichiro.tomihari.201406@gmail.com'
  subject_template_name = 'accounts/buyer/mail/passwordReset_subject.txt'
  email_template_name = 'accounts/buyer/mail/passwordReset_message.txt'
  template_name = 'accounts/buyer/passwordReset.html'
  success_url = reverse_lazy('accounts:passwordResetDone_buyer')
  
  # PasswordResetFormでの項目はemail


class MyPasswordResetDoneView_buyer(PasswordResetDoneView):
    """パスワード変更用URLを送りましたページ"""
    template_name = 'accounts/buyer/passwordResetDone.html'


class MyPasswordResetConfirmView_buyer(LoginRequiredMixin, PasswordResetConfirmView):

  login_url = '/accounts/login_buyer/'
  template_name = 'accounts/buyer/passwordResetConfirm.html'

  def get_success_url(self):
    print(f'通過1 get_success_url in MyPasswordResetConfirm_buyer')   
    messages.add_message(self.request, messages.INFO, "パスワードの再設定が完了しました。") 
    return reverse_lazy('accounts:login_buyer')
  
    # SetPasswordFormでのfield
    # new_password1, new_password2 = SetPasswordMixin.create_password_fields(
    #   label1=_("New password"), label2=_("New password confirmation"))


# 25/11/14 パスワードリセット用
class MyPasswordResetView_seller(PasswordResetView):

  """パスワード変更用URLの送付ページ"""
  from_email='shuichiro.tomihari.201406@gmail.com'
  subject_template_name = 'accounts/seller/mail/passwordReset_subject.txt'
  email_template_name = 'accounts/seller/mail/passwordReset_message.txt'
  template_name = 'accounts/seller/passwordReset.html'
  success_url = reverse_lazy('accounts:passwordResetDone_seller')
  
  # PasswordResetFormでの項目はemail


class MyPasswordResetDoneView_seller(PasswordResetDoneView):
    """パスワード変更用URLを送りましたページ"""
    template_name = 'accounts/seller/passwordResetDone.html'


class MyPasswordResetConfirmView_seller(LoginRequiredMixin, PasswordResetConfirmView):

  login_url = '/accounts/login_seller/'
  template_name = 'accounts/seller/passwordResetConfirm.html'

  def get_success_url(self):
    print(f'通過1 get_success_url in MyPasswordResetConfirm_seller')   
    messages.add_message(self.request, messages.INFO, "パスワードの再設定が完了しました。") 
    return reverse_lazy('accounts:login_seller')
  
    # SetPasswordFormでのfield
    # new_password1, new_password2 = SetPasswordMixin.create_password_fields(
    #   label1=_("New password"), label2=_("New password confirmation"))


# 25/11/14 パスワードリセット用
class MyPasswordResetView_admin(PasswordResetView):

  """パスワード変更用URLの送付ページ"""
  from_email='shuichiro.tomihari.201406@gmail.com'
  subject_template_name = 'accounts/admin/mail/passwordReset_subject.txt'
  email_template_name = 'accounts/admin/mail/passwordReset_message.txt'
  template_name = 'accounts/admin/passwordReset.html'
  success_url = reverse_lazy('accounts:passwordResetDone_admin')
 
  # PasswordResetFormでの項目はemail

class MyPasswordResetDoneView_admin(PasswordResetDoneView):
    """パスワード変更用URLを送りましたページ"""
    template_name = 'accounts/admin/passwordResetDone.html'


class MyPasswordResetConfirmView_admin(LoginRequiredMixin, PasswordResetConfirmView):

  login_url = '/accounts/login_admin/'
  template_name = 'accounts/admin/passwordResetConfirm.html'

  def get_success_url(self):
    print(f'通過1 get_success_url in MyPasswordResetConfirm_admin')   
    messages.add_message(self.request, messages.INFO, "パスワードの再設定が完了しました。") 
    return reverse_lazy('accounts:login_admin')


# 25/05/17に追加
class MyPasswordChangeView_buyer(LoginRequiredMixin, PasswordChangeView):

  login_url = '/accounts/login_buyer/'

  """パスワード変更ビュー"""
  form_class = MyPasswordChangeForm
  template_name = 'accounts/buyer/passwordChange.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    user = UserModel.objects.get(email=self.request.user)
    context['user_id'] = user.id
    user_id = context['user_id'] 
    print(f'user_id = {user_id} get_context_data in MyPasswordChangeView_buyer')
    return context

  def get_success_url(self):
    print(f'通過1 get_success_url in MyPasswordChangeView_buyer')   
    messages.add_message(self.request, messages.INFO, "パスワードが変更されました") 
    return reverse_lazy('accounts:mypage_buyer')


# 25/05/17に追加
"""パスワード変更ビュー"""
class MyPasswordChangeView_seller(LoginRequiredMixin, PasswordChangeView):

  login_url = '/accounts/login_seller/'
  form_class = MyPasswordChangeForm
  template_name = 'accounts/seller/passwordChange.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    user = UserModel.objects.get(email=self.request.user)
    context['user_id'] = user.id
    user_id = context['user_id'] 
    print(f'user_id = {user_id} get_context_data in MyPasswordChangeView_seller')
    return context

  def get_success_url(self):
    print(f'通過1 get_success_url in MyPasswordChangeView_seller')   
    messages.add_message(self.request, messages.INFO, "パスワードが変更されました") 
    return reverse_lazy('accounts:mypage_seller')


# 25/05/17に追加
"""パスワード変更ビュー"""
class MyPasswordChangeView_admin(LoginRequiredMixin, PasswordChangeView):

  login_url = '/accounts/login_admin/'
  form_class = MyPasswordChangeForm
  template_name = 'accounts/admin/passwordChange.html'

  def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    user = UserModel.objects.get(email=self.request.user)
    context['user_id'] = user.id
    user_id = context['user_id'] 
    print(f'user_id = {user_id} get_context_data in MyPasswordChangeView_admin')
    return context

  def get_success_url(self):
    messages.add_message(self.request, messages.INFO, "パスワードが変更されました") 
    return reverse_lazy('accounts:mypage_admin')


class UserCreateView_buyer(generic.CreateView):

  model = CustomUser
  template_name = 'accounts/buyer/userCreate.html'
  form_class = UserCreateForm_buyer


  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    context = {
      'flag_step': 1,
      'form' : self.form_class,
    }
    return TemplateResponse(request, 'accounts/buyer/userCreate.html', context)  #ここでgetとするのは、おそらく親クラスでtemplate_nameを表示するように規定されている


  # CreateView（親クラス）で自動バリデーションが通ったときに実行される
  # ユーザーインスタンス生成・保存、type1,type2の登録、本登録用メールの発行を行う

  def post(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    form = self.form_class(request.POST)

    if form.is_valid():

      user = form.save(commit=False)

      user.is_active = False
      """ 参加承認が必要な場合は、承認された時点でアクティブに """
      """ 参加承認が不要な場合は、利用規約に同意した時点でアクティブに """
      """ アクティブにならないとログインができない """

      #user.email = self.request.user
      user.type1 = 1  # パートナー：1、ゲスト：2、Qnee：3で登録 25/04/27
      user.type2 = 2  # 個人：1、法人：2 25/04/27追加
      user.save()

      context1 = {
        'token': signing.dumps(user.id, salt=USER_SELECT_SALT), 'user': user} # 申請者のuser.idを維持する

      # --- 20261104修正: メール送信の例外処理を追加 --- 
      try:
        utils.sendEmail_common('accounts/buyer/mail/userTempRegister', '', [user.email], context1)
        print(f'context1={context1}, メールアドレス:{user.email} in UserCreateView_buyer def post after form.is_valid()')

        context2 = {
          'flag_step': 2,
        }
        return TemplateResponse(request, 'accounts/buyer/userCreate.html', context2)

      except Exception as e:
        print(f'Error occurred while sending email: {e}')

        # メール送信自体に失敗した場合の処理
        print(f"メール送信エラー: {e}")
        user.delete() # ロールバック（userデータを消去）

        messages.add_message(self.request, messages.ERROR,
          "メールの送信に失敗しました。アドレスに誤りがないか確認するか、しばらく経ってからお試しください。",)

        context = { "flag_step": 1, "form": form, }
        return render(request, "accounts/buyer/userCreate.html", context)

    else:
    
      print(f'ここ来てる2（def post if form.is_valid=FALSE in class UserCreateView_buyer）')
      messages.add_message(self.request, messages.ERROR, form.errors) 
      context = {
        'form' : form,
        'flag_step': 1,
      }
      return TemplateResponse(request, 'accounts/buyer/userCreate.html', context)


class UserCreateView_seller(generic.CreateView):

  model = CustomUser
  template_name = 'accounts/seller/userCreate.html'
  form_class = UserCreateForm_seller


  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    context = {
      'flag_step': 1,
      'form' : self.form_class,
    }
    return TemplateResponse(request, 'accounts/seller/userCreate.html', context)  #ここでgetとするのは、おそらく親クラスでtemplate_nameを表示するように規定されている


  # CreateView（親クラス）で自動バリデーションが通ったときに実行される
  # ユーザーインスタンス生成・保存、type1,type2の登録、本登録用メールの発行を行う

  def post(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    form = self.form_class(request.POST)

    if form.is_valid():

      user = form.save(commit=False)
   
      user.is_active = False
      """ 参加承認が必要な場合は、承認された時点でアクティブに """
      """ 参加承認が不要な場合は、利用規約に同意した時点でアクティブに """
      """ アクティブにならないとログインができない """

      #user.email = self.request.user
      user.type1 = 2  # パートナー：1、ゲスト：2、Qnee：3で登録 25/04/27
      user.save()

      context1 = {
        'token': signing.dumps(user.id, salt=USER_SELECT_SALT), 'user': user} # 申請者のuser.idを維持する

      # --- 20261104修正: メール送信の例外処理を追加 --- 
      try:
        utils.sendEmail_common('accounts/seller/mail/userTempRegister', '', [user.email], context1)
        print(f'context1={context1}, メールアドレス:{user.email} in UserCreateView_seller')

        context2 = {
          'flag_step': 2,
        }
        return TemplateResponse(request, 'accounts/seller/userCreate.html', context2)

      except Exception as e:
        print(f'Error occurred while sending email: {e}')

        # メール送信自体に失敗した場合の処理
        print(f"メール送信エラー: {e}")
        user.delete() # ロールバック（userデータを消去）

        messages.add_message(self.request, messages.ERROR,
          "メールの送信に失敗しました。アドレスに誤りがないか確認するか、しばらく経ってからお試しください。",)

        context = { "flag_step": 1, "form": form, }
        return render(request, "accounts/seller/userCreate.html", context)

    else: 
      print(f'ここ来てる2（def post if form.is_valid=FALSE in class UserCreateView_seller）')
      messages.add_message(self.request, messages.ERROR, form.errors) 

      context = {
        'flag_step': 1,
        'form' : form,
      }
      return render(request, 'accounts/seller/userCreate.html', context)  #ここでgetとするのは、おそらく親クラスでtemplate_nameを表示するように規定されている


class UserCreateView_admin(generic.CreateView):

  model = CustomUser
  template_name = 'accounts/admin/userCreate.html'
  form_class = UserCreateForm_admin

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    context = {
      'flag_step': 1,
      'form' : self.form_class,
    }
    return TemplateResponse(request, 'accounts/admin/userCreate.html', context)  #ここでgetとするのは、おそらく親クラスでtemplate_nameを表示するように規定されている


  # CreateView（親クラス）で自動バリデーションが通ったときに実行される
  # ユーザーインスタンス生成・保存、type1,type2の登録、本登録用メールの発行を行う

  def post(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    form = self.form_class(request.POST)

    if form.is_valid():

      user = form.save(commit=False)
      # adminの場合は、パスワードの設定時点でユーザー名を制定

      user.type1 = 3  # パートナー：1、ゲスト：2、Qnee：3で登録 25/04/27
      user.type2 = 2  # Qnee（法人）として登録

      user.canApproveAll = True
      user.canApproveQpay = True
      user.canApproveChg = True

      """ ★★ 260314 Qneeが承認したときに「is_active=True」とするように変える """
      user.is_active = True
      user.joined_at = timezone.now()

      entity, created = LegalEntity.objects.get_or_create(
        entityname='株式会社Qnee',
        type1=3, type2=2,)
      
      user.entity = entity
      user.save()

      context1 = {
        'token': signing.dumps(user.id, salt=USER_SELECT_SALT), 'user': user} # 申請者のuser.idを維持する

      # --- 20261104修正: メール送信の例外処理を追加 --- 
      try:
        utils.sendEmail_common('accounts/admin/mail/userTempRegister', '', [user.email], context1)
        print(f'context1={context1}, メールアドレス:{user.email} in UserCreateView_admin')

        context2 = {
          'flag_step': 2,
        }
        return TemplateResponse(request, 'accounts/admin/userCreate.html', context2)

      except Exception as e:
        print(f'Error occurred while sending email: {e}')

        # メール送信自体に失敗した場合の処理
        print(f"メール送信エラー: {e}")
        user.delete() # ロールバック（userデータを消去）

        messages.add_message(self.request, messages.ERROR,
          "メールの送信に失敗しました。アドレスに誤りがないか確認するか、しばらく経ってからお試しください。",)

        context = { "flag_step": 1, "form": form, }
        return render(request, "accounts/admin/userCreate.html", context)

    else:
  
      print(f'ここ来てる2（def post if form.is_valid=FALSE in class UserCreateView_admin）')
      print(form.errors)

      context2 = {
        'flag_step': 1,
        'form' : form,
      }
      return render(request, 'accounts/admin/userCreate.html', context2)  #ここでgetとするのは、おそらく親クラスでtemplate_nameを表示するように規定されている


"""25/01/01 メールで受領したURLがクリックされると本登録画面を表示"""

class EntityCreateView_buyer(generic.CreateView):

  #login_url = '/accounts/login_buyer/'
  form_class = EntityCreateForm_buyer
  timeout_seconds = getattr(settings, 'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)
  #dict_buyEntityname = dict((f, f) for idx, f in enumerate(LegalEntity.objects.filter(type1=1).values_list('entityname', flat=True), 1))
  

  def dispatch(self, request, *args, **kwargs):
  
    self.request.session['dict_buyEntityname'] = \
      dict((f, f) for idx, f in enumerate(LegalEntity.objects.filter(type1=1).values_list('entityname', flat=True), 1))
  
    """ 初回のマイグレーションの時のみ下記を採用する """
    #dict_buyEntityname = {'Qnee','Qnee'}
    # 「flat=True」はリスト、「flat=False」はタプル
  
    return super().dispatch(request, *args, **kwargs)
  

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    """（ビューにおいて）GETリクエストを受け取ったときに呼び出される（実践Django P121）"""
    """ 処理：パートナーに送られたメールのURLをクリックされた時点で呼ばれる """

    """ def getでは、メールから本登録に進む場合に呼ばれ、
      ①新規パートナー登録か、②既存パートナーにユーザー追加を選択するテンプレートを送る """

    try:
      # メール内のURLから<token>（暗号化されたuser_id）を取り出す（kwargsはdict型）
      token = self.kwargs.get('token', None)
      user_id = signing.loads(
        token, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      print(f'token = {token}, user_id = {user_id} in def get of EntitySetView_buyer')
      user = UserModel.objects.get(pk=user_id)

    except UserModel.DoesNotExist:
      message = "ユーザー情報がございません。ユーザー登録をお願いいたします。"
      messages.add_message(self.request, messages.WARNING, message) 
      return TemplateResponse(request,'accounts/buyer/login.html', {'form':MyLoginForm}) 

    except SignatureExpired:  # 時間切れ

      # ★★ 250824 テスト未了。メルアド重複で登録不可にならないようUserオブジェクトを削除
      UserModel.objects.get(email=self.request.user).delete()
      message = "規定の時間を超えたため、再度、お手続きをお願いいたします"
      messages.add_message(self.request, messages.WARNING, message)

      return TemplateResponse(request,'accounts/buyer/login.html', {'form':MyLoginForm}) 

    except BadSignature:      # tokenが間違っている
      return HttpResponseBadRequest()


    # 仮登録が完了し、メールからのリンクにより本登録を開始した時点
    #user.is_active = True #Trueにしないとログインできない

    user.save()
    self.user_id = user.id
    print(f'self.user_id = {self.user_id}')

    dict_buyEntityname = self.request.session.get('dict_buyEntityname')
    #print(f'dict_buyEntityname={dict_buyEntityname} def get in EntityCreateView_buyer')

    init_dict = {
      #'personname': '',
      #'email': user.email,
      #'tel_user': "",
    }
    context = {
      'flag_step': 1,
      'user': user,
      'form': EntitySetForm_buyer(initial=init_dict),
      'temporal_buyEntityname': "",
      # コメント(25/06/08)：Selectボックスで未選択であることを示す。選択後はページ移動でデータ保持するために使う
      'dict_buyEntityname': dict_buyEntityname,
      'json_buyEntityname': json.dumps(dict_buyEntityname),
    }

    print(f'ここ来てる1 request.user={request.user} email={user.email} type2={user.type2}（get in class EntityCreateView_buyer）')
        
    return TemplateResponse(request, 'accounts/buyer/entitySet.html', context)


  def post(self, request, *args, **kwargs):

    next1 = self.request.POST.get('next1', None)
    next2 = self.request.POST.get('next2', None)
    # next1は、新規entityを登録する際の処理種別
    # next2は、既存entityにuser追加する際の処理種別

    print(f'pass-1 self.request.POST.get(next2)={next2} in def post next1 EntityCreateView_buyer')
    """ 新規のパートナー登録をする処理 """
    if next1 != None:

      context = {}
      if next1.find('ToCreateEntity') >= 0:

        token_user_id = next1.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        context = {
          'flag_step': 1,
          'user': user,
          'form': self.form_class,
        }
        # ★★ Entityは郵便番号、代表者の他、住所を登録するようにする 25/08/01
        return TemplateResponse(self.request, 'accounts/buyer/entityCreate.html', context)


      """ 入力内容を確認する画面 """
      if next1.find('ToConfirm') >= 0:

        token_user_id = next1.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        form = self.form_class(request.POST)
        # 260103 nextCaseを追加（①パートナー追加と②ユーザー追加に分ける）
        # 260301 ユーザー追加の場合はEntitySetform_buyerを利用（nextCaseをなくした）

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          cleaned_data = form.cleaned_data

          init_dict = {
            'entityname' : cleaned_data['entityname'],
            'representative' : cleaned_data['representative'],
            'tel_entity' : cleaned_data['tel_entity'],
            
            'zip_entity' : cleaned_data['zip_entity'],
            'address1' : cleaned_data['address1'],
            'address2' : cleaned_data['address2'],
            'address3' : cleaned_data['address3'],

            'lastname' : cleaned_data['lastname'],
            'lastname_kana' : cleaned_data['lastname_kana'],
            'firstname' : cleaned_data['firstname'],
            'firstname_kana' : cleaned_data['firstname_kana'],
            'tel_user' : cleaned_data['tel_user'],
            'department' : cleaned_data['department'],
            'title' : cleaned_data['title'],
          }
          context = {
            'flag_step': 2,
            'user': user,
            'form' : self.form_class(initial=init_dict),
          }         
          return TemplateResponse(
            self.request, 'accounts/buyer/entityCreate.html', context)

        else: #バリデーションエラーの時に通る

          print(f'ここ来てる3（def post after if not form.is_valid in class EntityCreateView_buyer）')
          return TemplateResponse(self.request, 'accounts/buyer/entityCreate.html',
            {'flag_step': 1, 'user':user, 'form':form, })


      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if next1.find('BackToInput') >= 0:

        token_user_id = next1.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id) 

        form = self.form_class(request.POST)

        context = {
          'flag_step': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/buyer/entityCreate.html', context)


      if next1.find('ToSave') >= 0: # 確認した内容をデータベースに登録

        token_user_id = next1.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)        
        user = UserModel.objects.get(pk=user_id) 

        entity = LegalEntity.objects.create()
        entity.entityname = self.request.POST['entityname']
        #entity.entityname = form.entityname 
        # この式はエラー（'EntityCreateForm_buyer' object has no attribute 'entityname'）

        entity.representative = self.request.POST['representative']
        entity.tel_entity = self.request.POST['tel_entity']
        entity.zip_entity = self.request.POST['zip_entity']
        entity.address1 = self.request.POST['address1']
        entity.address2 = self.request.POST['address2']
        entity.address3 = self.request.POST['address3']

        # type1、type2はCustomUserとLegalEntityで双方で管理
        # type1；発注者／受注者、type2：個人／法人
        entity.type1 = user.type1  
        entity.type2 = user.type2

        # 251221 定期配信の初期設定（sendのInvitationSets（in models.py）生成、関連付け）
        mailSets = InvitationSets.objects.create()
        mailSets.buyEntity = entity
        mailSets.save()

        entity.save()
       
        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user', None)
        user.department = self.request.POST.get('department', None)
        user.title = self.request.POST.get('title', None)

        user.entity = entity

        user.canApproveAll = False
        user.canApproveChg = False
        user.canApproveQpay = False
        # 【留意】 「False」とし、AgreementConfirmView_buyerにおいて、
        # パートナ一１人目の場合は「True」、２人目以降は権限者が「True/False」を設定

        # ★★ 250824 Qneeに登録を承認するプロセスを入れる（Qneeでis_active=Trueにする）
        # ★★ 250824 Qneeに申請が見れるようにする

        # user.is_active = True
        
        user.save()

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in EntityCreateView_buyer）')
        print(f'entity.id = {entity.id}（post ==create after form.is_valid in EntityCreateView_buyer）')

        context = {
          'flag_step': 1, # agreementConfirmのflag
          'user': user,
          'entity': entity,
        }
        return TemplateResponse(self.request, 'accounts/buyer/agreementConfirm.html', context)
      

    """ 登録済みパートナーに追加する処理 """

    if next2 != None:

      if next2.find('ToStopProcess') >= 0: # プロセスと止める
        messages.error(self.request, "ユーザー登録の手続きを終了しました。")
        logout(request)
        return HttpResponseRedirect(reverse('accounts:login_buyer'))


      if next2.find('ToConfirm') >= 0:  # 登録済みパートナーにユーザー追加

        token_user_id = next2.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds) 
        user = UserModel.objects.get(pk=user_id)

        form = EntitySetForm_buyer(request.POST)

        # ★★ 250914 バリデーション（エンティティが選ばれているかを含む）を対応

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          #temporal_buyEntityname = self.request.POST.get('entityname', None)
          #print(f'temporal_buyEntityname={temporal_buyEntityname} post if next2.find(ToConfirm)>=0: EntityCreateView_buyer')

          cleaned_data = form.cleaned_data 
          entityname = cleaned_data['entityname']
          print(f'cleaned_data[entityname]={entityname}')
          entity = LegalEntity.objects.get(entityname=cleaned_data['entityname'])

          init_dict = {
            #'entityname' : entity.entityname, テンプレートではentityで渡す
            'lastname' : cleaned_data['lastname'],
            'firstname' : cleaned_data['firstname'],
            'lastname_kana' : cleaned_data['lastname_kana'],
            'firstname_kana' : cleaned_data['firstname_kana'],
            'tel_user' : cleaned_data['tel_user'],
            'department' : cleaned_data['department'],
            'title' : cleaned_data['title'],
          }
          context = {
            'flag_step': 2,
            'user': user,
            'entity': entity,
            'form' : form, #EntitySetForm_buyer(initial=init_dict),
          }
          return TemplateResponse(self.request, 'accounts/buyer/entitySet.html', context)  # 確認画面に行く

        else:

          dict_buyEntityname = self.request.session.get('dict_buyEntityname')

          context = {
            'flag_step': 1,
            'NewOrNot': 'not',
            'user': user,
            #'entity': entity,
            'form' : form, #EntitySetForm_buyer(initial=init_dict),
            'dict_buyEntityname': dict_buyEntityname,
            'json_buyEntityname': json.dumps(dict_buyEntityname),
          }
          return TemplateResponse(self.request, 'accounts/buyer/entitySet.html', context)  # 確認画面に行く


      if next2.find('BackToInput') >= 0:

        form = EntitySetForm_buyer(request.POST)  # form_class=EntityCreateForm_buyer

        token_user_id = next2.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        token_sellEntity_id = next2.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        entity = LegalEntity.objects.get(pk=sellEntity_id)

        dict_buyEntityname = self.request.session.get('dict_buyEntityname')

        context = {
          'flag_step': 1,
          'NewOrNot': 'not', # new側は使っていない
          'user': user,
          'entity': entity,
          'form': form,
          'temporal_buyEntityname': entity.entityname,
          # Note(25/06/08)：選択済み内容をページ移動後も維持するために使う（初期は空欄）
          'dict_buyEntityname': dict_buyEntityname,
          'json_buyEntityname': json.dumps(dict_buyEntityname),
        }
        return TemplateResponse(request, 'accounts/buyer/entitySet.html', context)


      if next2.find('ToSave&Apply') >= 0: # entitySet.htmlの「flag_step==2」の後（登録データ確認後）

        form = EntitySetForm_buyer(request.POST)  # form_class=EntityCreateForm_buyer

        token_user_id = next2.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        token_sellEntity_id = next2.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        entity = LegalEntity.objects.get(pk=sellEntity_id)

        #temporal_buyEntityname = self.request.POST.get('temporal_buyEntityname', "")
        #entity = LegalEntity.objects.get(entityname=temporal_buyEntityname)

        user.entity = entity
        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user', None)
        user.department = self.request.POST.get('department', None)
        user.title = self.request.POST.get('title', None)

        print(f'user.department={user.department}')
        print(f'user.title={user.title}')
        
        # user.entity = entity
        # ★★ 250824 ユーザー追加が承認された時点で対応

        user.save()

        context = {
          'flag_step': 1,
          'user': user,
          'entity': entity,
        }
        return render(self.request, 'accounts/buyer/agreementConfirm.html', context)

      print(form.errors)
      print(f'ここまで来てる6 例外（post in class EntityCreateView_buyer）')


" 25/01/08 利用規約に同意するためのビュー  "
class AgreementConfirmView_buyer(LoginRequiredMixin, generic.CreateView):

  login_url = '/accounts/login_buyer/'
  model = LegalEntity
  form_class = AgreementConfirmForm_buyer
  template_name = 'accounts/buyer/agreementConfirm.html'

  ## このgetメソッドは開発時に利用するためのもの　24/01/08
  ## 通常時は、EntityCreateViewのpostメソッド内から呼び出される
  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    try:

      token_user_id = self.kwargs.get('token_user_id')
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      user = UserModel.objects.get(pk=user_id)

      token_entity_id = self.kwargs.get('token_entity_id')
      entity_id = signing.loads(
        token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      entity = LegalEntity.objects.get(pk=entity_id)

    except UserModel.DoesNotExist:
      messages.add_message(self.request,
        messages.DANGER, "ユーザー情報がありません。ユーザー登録をお願いいたします。")
      return TemplateResponse(request,'accounts/buyer/login.html', {'form':MyLoginForm}) 

    """ エンティティの一人目か。一人目はQneenに申請、以降はパートナーに申請 """
    flag_firstPerson = 0
    if UserModel.objects.filter(
      ~Q(pk=user.id)
      & Q(entity=entity)
      & Q(canApproveAll=True)).exists():
      
      flag_firstPerson = 1

    context = {
      'flag_step': 1,
      'flag_firstPerson': flag_firstPerson,
      'user': user,
      'entity': entity,
    }
    return TemplateResponse(request, 'accounts/buyer/agreementConfirm.html', context) 


  def post(self, request, *args, **kwargs):
  
    checkValue = self.request.POST.get('checkConsent', None)  
    buttonValue = self.request.POST.get('next', None) 

    print(f'checkValue={checkValue}')
    print(f'buttonValue={buttonValue}')

    if buttonValue.find('ToAgree') >= 0:

      token_applyUser_id = buttonValue.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.get(pk=applyUser_id)

      token_buyEntity_id = buttonValue.split('|')[2]
      buyEntity_id = signing.loads(
        token_buyEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      buyEntity = LegalEntity.objects.get(pk=buyEntity_id)
      
      print(f'applyUser.email={applyUser.email}')
      print(f'applyUser.personname={applyUser.personname}')
      print(f'applyUser.tel_user={applyUser.tel_user}')
      print(f'applyUser.department={applyUser.department}')
      print(f'applyUser.title={applyUser.title}')

      if checkValue == 'ToAgree': # 規約同意にチェックされた場合

        if buyEntity.termsConsent == False:
          buyEntity.termsConsent =  True
          buyEntity.termsConsent_at = timezone.now()

        if buyEntity.sourcingConsent == False:
          buyEntity.sourcingConsent =  True
          buyEntity.sourcingConsent_at = timezone.now()


        applyUser.termsConsent = True
        applyUser.termsConsent_at = timezone.now()

        applyUser.status = 1
        applyUser.status_char = '承認待ち'

        buyEntity.save(); applyUser.save()

        """ ★★ 25/02/19編集（テストは未済み）""" 
        """ 「canApproveAll=True」「canApproveChg=True」の人に承認依頼する """
        """ ただし、一人目の場合はQneeが承認するようにする """

        buyApprovers = UserModel.objects.filter(
          ~Q(pk=applyUser.id) & Q(entity=buyEntity)
          & Q(is_active=True)
          & (Q(canApproveAll=True) | Q(canApproveChg=True)))

        #queryset_users = UserModel.objects.prefetch_related('entitys').filter(entitys=entity.id, is_buyUser_ApproveAll=True)

        # データ取得参考（https://noauto-nolife.com/post/django-foreignkey-related-name/）

        # 一人目のユーザーの場合（参加を承認するユーザーがいない場合）⇒Qneeが承認する
        if buyApprovers.first() is None: 

          adminApprovers = UserModel.objects.filter(
            Q(type1=3) & (Q(canApproveAll=True) | Q(canApproveChg=True)))

          for approver in adminApprovers:

            context1 = {
              'afterLogin': 'userAddApply',
              'approver': approver,
              'token': signing.dumps(applyUser.id, salt=USER_SELECT_SALT), } # 申請者のuser.idを維持する
            utils.sendEmail_common('accounts/buyer/mail/userAddApplyToAdmin', '', [approver.email], context1)

          #messages.add_message(request, messages.SUCCESS,
          #  "キユーニーにパートナー登録の申請をしました。")

          context = {'flag_step': 2,}
          return TemplateResponse(self.request,
            'accounts/buyer/agreementConfirm.html', context)


        else:   # パートナー内の権限者に参加申請する

          print(f'pass2 approvers.first() != None in def post AgreementConfirmView_buyer')
          print(f'pass2 approvers[0].email={buyApprovers[0].email}')

          for approver in buyApprovers:

            context1 = {
              'afterLogin': 'userAddApply',
              'approver': approver,
              'token': signing.dumps(applyUser.id, salt=USER_SELECT_SALT), } # 申請者のuser.idを維持する
            utils.sendEmail_common('accounts/buyer/mail/userAddApply', '', [approver.email], context1)
 
            print(f'pass1 approver.email={approver.email}（EntityCreateView_buyer, post, checkbox==agree)')

            context2 = {'flag_step': 3,}
            return TemplateResponse(self.request, 'accounts/buyer/agreementConfirm.html', context2)
      
      else:  # 同意チェックがされていない場合（チェックしていない場合はボタンが押せない）

        messages.error(request, 
          "「利用規約に同意します。」のチェックボックスにチェックがありません。", extra_tags='no check')

        context = {
          'flag_step': 1,
          'applyUser': applyUser,
          'buyEntity': buyEntity,
        }
        return render(self.request, 'accounts/buyer/agreementConfirm.html', context)


    if buttonValue.find('ToDisagree') >= 0:

      messages.error(request, "手続きを終了しました。またの機会によろしくお願いいたします。", extra_tags='no check')

      token_user_id = buttonValue.split('|')[1]
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      if UserModel.objects.filter(pk=user_id).exists():
        UserModel.objects.get(pk=user_id).delete()

      token_entity_id = buttonValue.split('|')[2]
      entity_id = signing.loads(
        token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      if LegalEntity.objects.filter(pk=entity_id).exists():
        LegalEntity.objects.get(pk=entity_id).delete()

      return TemplateResponse(request,'accounts/buyer/login.html', {'form':MyLoginForm}) 

    return HttpResponseBadRequest()  # 基本的にはここには来ない


class EntityCreateView_seller(generic.CreateView):

  """（ビューにおいて）GETリクエストを受け取ったときに呼び出される（実践Django P121）"""
  """ 処理：ゲストに送られたメールのURLをクリックされた時点で呼ばれる """

  """ def getでは、メールから本登録に進む場合に呼ばれ、
      ①新規ゲスト登録か、②既存ゲストにユーザー追加を選択するテンプレートを送る """

  template_name = 'accounts/seller/entityCreate.html'
  timeout_seconds = getattr(settings, 'ACTIVATION_TIMEOUT_SECONDS', 60*60*72)

  #dict_sellEntityname = dict((f, f) for idx, f in enumerate(LegalEntity.objects.filter(type1=2,type2=2).values_list('entityname', flat=True), 1))
  #パートナー新規登録後に2人目のユーザーを追加しても反映されないため没

  def dispatch(self, request, *args, **kwargs):
  
    self.request.session['dict_sellEntityname'] = \
      dict((f, f) for idx, f in enumerate(LegalEntity.objects.filter(type1=2,type2=2).values_list('entityname', flat=True), 1))
  
    """ 初回のマイグレーションの時のみ下記を採用する """
    #dict_sellEntityname = {'Qnee','Qnee'}
    # 「flat=True」はリスト、「flat=False」はタプル
  
    return super().dispatch(request, *args, **kwargs)


  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    try:
      # メール内のURLから<token>（暗号化されたuser_id）を取り出す（kwargsはdict型）
      token = self.kwargs.get('token', None)
      user_id = signing.loads(
        token, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      user = UserModel.objects.get(pk=user_id)
      print(f'token = {token}, user_id = {user_id} in def get of EntityCreateView_seller')

    except UserModel.DoesNotExist:
      
      UserModel.objects.get(email=self.request.user).delete()
      messages.add_message(self.request,
        messages.WARNING, "ユーザー情報がありません。ユーザー登録をお願いします。") 
      return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm}) 

    except SignatureExpired:  # 時間切れ

      # ★★ 250824 テスト未了。メルアド重複で登録不可にならないようUserオブジェクトを削除
      UserModel.objects.get(email=self.request.user).delete()
      messages.add_message(self.request,
        messages.WARNING, "規定の時間を超えたため、再度、お手続きをお願いいたします")
      return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm}) 

    except BadSignature:      # tokenが間違っている
      return HttpResponseBadRequest()
    

    # 仮登録が完了し、メールからのリンクにより本登録を開始した時点
    user.is_active = False # 参加承認が得られた時点でTrueにする
    user.save()

    dict_sellEntityname = self.request.session.get('dict_sellEntityname')

    print(f'ここ来てる1 self.request.user={self.request.user} email={user.email} type2={user.type2}（get in class EntityCreateView_seller）')

    if user.type2 == 1: # 個人の場合

      context = {
        'flag_step': 1,
        'user': user,
        'form': EntityCreateForm1_seller(),
      }
      # ★★ userの住所を登録するようにする 25/09/23

      return TemplateResponse(self.request, 'accounts/seller/entityCreate.html', context)


    if user.type2 == 2: # 法人の場合

      init_dict = {
        'email': user.email,
        #'personname': '',
        'tel_user': "",
      }
      context = {
        'flag_step': 1,
        'user': user,
        'form': EntitySetForm_seller(initial=init_dict),
        'temporal_sellEntityname': "",
        # コメント(25/06/08)：Selectボックスで未選択であることを示す。選択後はページ移動でデータ保持するために使う
        'dict_sellEntityname': dict_sellEntityname,
        'json_sellEntityname': json.dumps(dict_sellEntityname),
      }
      print(f'ここ来てる2 self.request.user={self.request.user} email={user.email} type2={user.type2}（get in class EntityCreateView_seller）')
     
      return TemplateResponse(request, 'accounts/seller/entitySet.html', context)


  def post(self, request, *args, **kwargs):

    #user = UserModel.objects.get(email=self.request.user) 

    next1_indiv = self.request.POST.get('next1_indiv', None)

    next1_corp = self.request.POST.get('next1_corp', None)
    next2_corp = self.request.POST.get('next2_corp', None)
    # next1_corpは、新規entityを登録する際の処理種別
    # next2_corpは、既存entityにuser追加する際の処理種別


    """ 個人用の処理 """

    if next1_indiv != None:

      token_user_id = next1_indiv.split('|')[1]
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      user = UserModel.objects.get(pk=user_id)

      form = EntityCreateForm1_seller(request.POST)
      
      if next1_indiv.find('ToConfirm') >= 0:

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          #cleaned_data = form.cleaned_data 
    
          #init_dict = {
          #  'lastname' : cleaned_data['lastname'],
          #  'firstname' : cleaned_data['firstname'],
          #  'lastname_kana' : cleaned_data['lastname_kana'],
          #  'firstname_kana' : cleaned_data['firstname_kana'],

          #  'tel_user' : cleaned_data['tel_user'],
          #  'zip_user' : cleaned_data['zip_user'],
          #  'address1' : cleaned_data['address1'],
          #  'address2' : cleaned_data['address2'],
          #  'address3' : cleaned_data['address3'],
          #}
          context = {
            'flag_step': 2,
            'user': user,
            'form' : form,  #self.form_class(initial=init_dict),
          }
          return TemplateResponse(
            self.request, 'accounts/seller/entityCreate.html', context)
        

        else: #バリデーションエラーの時に通る

          # 入力値にエラーがあった場合の処理（必要に応じて）
          print(form.errors)
          print(f'ここ来てる3（def post after if not form.is_valid in class EntityCreateView_seller）')
          return TemplateResponse(self.request, 'accounts/seller/entityCreate.html',
            {'flag_step': 1, 'user':user, 'form':form})


      if next1_indiv.find('ToSave') >= 0: # 確認した内容をデータベースに登録

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user')
        user.zip_user = self.request.POST.get('zip_user')

        entity = LegalEntity.objects.create()

        entity.entityname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        #　entity.entityname = form.entityname 
        # 上式はエラー（'EntityCreateForm_buyer' object has no attribute 'entityname'）

        entity.tel_entity = self.request.POST.get('tel_user')
        entity.zip_entity = self.request.POST.get('zip_user')
        entity.address1 = self.request.POST.get('address1')
        entity.address2 = self.request.POST.get('address2')
        entity.address3 = self.request.POST.get('address3')

        # type1、type2はCustomUserとLegalEntityで双方で管理
        # type1；発注者／受注者、type2：個人／法人
        entity.type1 = user.type1  
        entity.type2 = user.type2

        entity.save()

        user.entity = entity

        user.canApproveAll = False
        user.canApproveChg = False
        user.canApproveQpay = False
        # 【留意】 「False」とし、AgreementConfirmView_sellerにおいて、
        # 利用規約に同意した時点（二人目以降は追加承認がなされた後）に
        # 各権限を「True」、status=1（申請中）とする

        # ★★ 2500927 ゲストの場合はQneeの承認はなし（パートナーと異なる）

        user.is_active = False

        user.save()

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in EntityCreateView_seller）')
        print(f'entity.id = {entity.id}（post ==create after form.is_valid in EntityCreateView_seller）')

        context = {
          'flag_step': 1, # agreementConfirm.htmlのflag
          'user': user,
          'entity': entity,
        }
        return render(self.request, 'accounts/seller/agreementConfirm.html', context)


      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if next1_indiv.find('BackToInput') >= 0:

        context = {
          'flag_step': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/seller/entityCreate.html', context)


    """ 法人用の処理 """

    if next1_corp != None:

      token_user_id = next1_corp.split('|')[1]
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      user = UserModel.objects.get(pk=user_id) 
      
      # ★★ 250930 これは新規ゲスト作成のときにいる？
      #form = self.form_class(request.POST)

      """ （法人用）新規のゲスト登録をする処理 """

      print(f'pass0 if ToCreateEntity')

      # 入力するための画面を表示する
      if next1_corp.find('ToCreateEntity') >= 0:
        
        init_dict = {}
        context = {
          'flag_step': 1,
          'user': user,
          'form': EntityCreateForm2_seller(initial=init_dict),
        }
        # ★★ Entityの住所を登録するようにする 25/09/23

        return render(self.request, 'accounts/seller/entityCreate.html', context)


      #form = self.form_class(request.POST, userType2=user.type2)
      form = EntityCreateForm2_seller(request.POST)

      if next1_corp.find('ToConfirm') >= 0:
      
        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          #cleaned_data = form.cleaned_data
          #address1 =cleaned_data['address1']
          #print(f'address1={address1}')

          #init_dict = {
          #  'entityname' : cleaned_data['entityname'],
          #  'representative' : cleaned_data['representative'],
          #  'tel_entity' : cleaned_data['tel_entity'],
          #  'zip_entity' : cleaned_data['zip_entity'],
          #  'address1' : cleaned_data['address1'],
          #  'address2' : cleaned_data['address2'],
          #  'address3' : cleaned_data['address3'],

          #  'lastname' : cleaned_data['lastname'],
          #  'lastname_kana' : cleaned_data['lastname_kana'],
          #  'firstname' : cleaned_data['firstname'],
          #  'firstname_kana' : cleaned_data['firstname_kana'],
          #  'tel_user' : cleaned_data['tel_user'],
          #  'department' : cleaned_data['department'],
          #  'title' : cleaned_data['title'],
          #}

          context = {
            'flag_step': 2,
            'user': user,
            'form' : form, # EntityCreateForm2_seller(initial=init_dict),
          }         
          return TemplateResponse(
            self.request, 'accounts/seller/entityCreate.html', context)
        

        else: #バリデーションエラーの時に通る

          print(f'pass3 form.errors={form.errors}（def post if not form.is_valid in class EntityCreateView_seller）')
          return TemplateResponse(self.request, 'accounts/seller/entityCreate.html',
            {'flag_step': 1, 'user':user, 'form':form})


      if next1_corp.find('ToSave') >= 0: # 確認した内容をデータベースに登録

        entity = LegalEntity.objects.create()

        # ★★ 250923 法人の処理として記載。このうえに個人の処理を入れる
        entity.entityname = self.request.POST['entityname']
        #　entity.entityname = form.entityname 
        # 上式はエラー（'EntityCreateForm_buyer' object has no attribute 'entityname'）

        entity.representative = self.request.POST.get('representative')
        entity.tel_entity = self.request.POST.get('tel_entity')
        entity.zip_entity = self.request.POST.get('zip_entity')
        entity.address1 = self.request.POST.get('address1')
        entity.address2 = self.request.POST.get('address2')
        entity.address3 = self.request.POST.get('address3')
        
        # type1、type2はCustomUserとLegalEntityで双方で管理
        # type1；発注者／受注者、type2：個人／法人
        entity.type1 = user.type1  
        entity.type2 = user.type2

        user.entity = entity

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user')
        user.department = self.request.POST.get('department')
        user.title = self.request.POST.get('title')

        user.entity = entity

        user.canApproveAll = False
        user.canApproveChg = False
        user.canApproveQpay = False
        # 【留意】 ここでは「False」とし、後続のAgreementConfirmView_sellerにおいて、
        # 1人目の場合は3つとも「True」、2人目以降はゲスト権限者が「True/False」を設定
        # （パートナーと運用が異なる）

        user.is_active = False

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in EntityCreateView_seller）')
        print(f'entity.id = {entity.id}（post ==create after form.is_valid in EntityCreateView_seller）')

        entity.save()
        user.save()
        # saveが途中にあるとコードが途中で止まったとき、
        # インスタンスが生成されたままになるため最後にsaveは最後にしている

        context = {
          'flag_step': 1, # agreementConfirm.htmlのflag
          'user': user,
          'entity': entity,
        }
        return render(self.request, 'accounts/seller/agreementConfirm.html', context)


      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if next1_corp.find('BackToInput') >= 0:

        token_user_id = next1_corp.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        context = {
          'flag_step': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/seller/entityCreate.html', context)


    """ （法人用）登録済みゲストに追加する処理 """

    if next2_corp != None:

      print(f'next2_corp={next2_corp} def post of EntityCreateView_seller')

      if next2_corp.find('ToStopProcess') >= 0: # プロセスと止める
        messages.error(self.request, "ユーザー登録の手続きを終了しました。")
        logout(request)
        return HttpResponseRedirect(reverse('accounts:login_seller'))
      

      if next2_corp.find('ToConfirm') >= 0:  # 登録済みパートナーにユーザー追加

        form = EntitySetForm_seller(request.POST) # form_class=EntityCreateForm_seller

        token_user_id = next2_corp.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        # ★★ 250914 バリデーション（エンティティが選ばれているかを含む）を対応
        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          #temporal_sellEntityname = self.request.POST.get('name_SellerSelect', None)
          #sellEntity = LegalEntity.objects.get(entityname=temporal_sellEntityname)
 
          cleaned_data = form.cleaned_data 
          entityname = cleaned_data['entityname']
          print(f'cleaned_data[entityname]={entityname}')
          # 確認用
          entityname2 = self.request.POST.get('entityname', None)
          print(f'self.request.POST.get(entityname)={entityname2} def post if next2_corp==ToConfirm in EntityCreateView_seller')
          entity = LegalEntity.objects.get(entityname=cleaned_data['entityname'])

          init_dict = {
            #'entityname' : entity.entityname,　テンプレートにはentityで渡す
            'lastname' : cleaned_data['lastname'],
            'lastname_kana' : cleaned_data['lastname_kana'],
            'firstname' : cleaned_data['firstname'],
            'firstname_kana' : cleaned_data['firstname_kana'],
            'tel_user' : cleaned_data['tel_user'],
            'department' : cleaned_data['department'],
            'title' : cleaned_data['title'],
          }
          context = {
            'flag_step': 2,
            'user': user,
            'entity': entity,
            'form' : EntitySetForm_seller(initial=init_dict),
          }
          return render(self.request, 'accounts/seller/entitySet.html', context)  # 確認画面に行く

        else: #バリデーションエラーの時に通る

          print(f'ここ来てる4（def post after if not form.is_valid in class EntityCreateView_seller）')
          entityname = self.request.POST.get('entityname')
          entity = LegalEntity.objects.get(entityname=entityname)
          dict_sellEntityname = self.request.session.get('dict_sellEntityname')

          context = {
            'flag_step': 1,
            'selectedValue': 'AddToEntity',
            'user': user,
            'entity': entity,
            'form' : form,
            'temporal_sellEntityname': entity.entityname,
            # コメント(25/06/08)：Selectボックスで未選択であることを示す。選択後はページ移動でデータ保持するために使う
            'dict_sellEntityname': dict_sellEntityname,
            'json_sellEntityname': json.dumps(dict_sellEntityname),

          }
          return TemplateResponse(self.request, 'accounts/seller/entitySet.html', context)


      if next2_corp.find('BackToInput') >= 0:

        form = EntitySetForm_seller(request.POST)  # form_class=EntityCreateForm_seller

        token_user_id = next2_corp.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id) 

        token_entity_id = next2_corp.split('|')[2]
        entity_id = signing.loads(
          token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        entity = LegalEntity.objects.get(pk=entity_id)
        dict_sellEntityname = self.request.session.get('dict_sellEntityname')

        context = {
          'selectedValue': 'AddToEntity',
          'flag_step': 1,
          'user': user,
          'entity': entity,
          'form': form,
          'temporal_sellEntityname': entity.entityname,
          # Note(25/06/08)：選択済み内容をページ移動後も維持するために使う（初期は空欄）
          'dict_sellEntityname': dict_sellEntityname,
          'json_sellEntityname': json.dumps(dict_sellEntityname),
        }
        return TemplateResponse(request, 'accounts/seller/entitySet.html', context)


      if next2_corp.find('ToSave&Apply') >= 0: 
      # entitySet.htmlの「flag_step==2」の後（登録データ確認後）

        form = EntitySetForm_seller(request.POST)  # form_class=EntityCreateForm_buyer

        token_user_id = next2_corp.split('|')[1]
        user_id = signing.loads(
          token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        user = UserModel.objects.get(pk=user_id)

        token_entity_id = next2_corp.split('|')[2]
        entity_id = signing.loads(
          token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        entity = LegalEntity.objects.get(pk=entity_id)

        #user.personname = self.request.POST.get('personname', None)
        user.entity = entity

        # 名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user')
        user.department = self.request.POST.get('department')
        user.title = self.request.POST.get('title')

        print(f'user.department={user.department}')
        print(f'user.title={user.title}')

        # user.entity = entity # ★★ 250824 ユーザー追加が承認された時点で対応

        user.save()

        context = {
          'flag_step': 1,
          'user': user,
          'entity': entity,
        }
        return render(self.request, 'accounts/seller/agreementConfirm.html', context)

      print(form.errors)
      print(f'ここまで来てる6 例外（post in class EntityCreateView_seller）')



"""25/01/10 利用規約に同意するためのビュー"""
class AgreementConfirmView_seller(LoginRequiredMixin, generic.UpdateView):

  login_url = '/accounts/login_seller/'
  model = LegalEntity
  form_class = AgreementConfirmForm_seller
  template_name = 'accounts/seller/agreementConfirm.html'

  ## このgetメソッドは開発時に利用するためのもの　24/01/08
  ## 通常時は、EntityCreateViewのpostメソッド内から呼び出される
  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    try:
      
      token_user_id = self.kwargs.get('token_user_id')
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      user = UserModel.objects.get(pk=user_id)

      token_entity_id = self.kwargs.get('token_entity_id')
      entity_id = signing.loads(
        token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      entity = LegalEntity.objects.get(pk=entity_id)

    except UserModel.DoesNotExist:
      message = "申し訳ありませんが、ユーザー情報が確認できません。"
      messages.add_message(self.request, messages.INFO, message) 
      return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm()}) 

    """ 法人の場合のエンティティの二人目以降はゲスト企業に申請 """
    flag_firstPerson = 0
    if UserModel.objects.filter(
      ~Q(pk=user.id)
      & Q(entity=entity)
      & Q(canApproveAll=True)).exists():
      
      flag_firstPerson = 1

    context = {
      'flag_step': 1,
      'flag_firstPerson': flag_firstPerson,
      'user': user,
      'entity': entity,
    }
    return TemplateResponse(request, 'accounts/seller/agreementConfirm.html', context) 


  def post(self, request, *args, **kwargs):

    checkValue = request.POST.get('checkConsent', None)  
    buttonValue = self.request.POST.get('next', None) 

    if buttonValue.find('ToAgree') >= 0:

      print(f'buttonValue={buttonValue}')

      token_applyUser_id = buttonValue.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.get(pk=applyUser_id)

      token_entity_id = buttonValue.split('|')[2]
      entity_id = signing.loads(
        token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      sellEntity = LegalEntity.objects.get(pk=entity_id)

      if checkValue == 'ToAgree':  # 規約同意にチェックされた場合

        if sellEntity.termsConsent == False:
          sellEntity.termsConsent = True
          sellEntity.termsConsent_at = timezone.now()

        applyUser.termsConsent = True
        applyUser.termsConsent_at = timezone.now()

        #entity.email = user.email

        applyUser.save(); sellEntity.save()

        if applyUser.type2 == 1: # 個人ゲストの場合は承認受けず

          applyUser.canApproveAll = True
          applyUser.canApproveChg = True
          applyUser.canApproveQpay = True

          applyUser.status = 3 # （承認不要なため、）承認済みにする
          applyUser.status_char = '承認不要'

          applyUser.entity = sellEntity
          applyUser.is_active = True

          applyUser.save()

          messages.add_message(self.request,
            messages.SUCCESS, "ご登録ありがとうございます。ログインしてご利用いただけます。")

          return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm()})


        if applyUser.type2 == 2: # 法人ゲストの場合

          """ ★★ 25/06/14追加（テストは未済み） 
             「canApproveAll=True」「canApproveChg=True」の人に承認依頼する """
          
          approvers = UserModel.objects.filter(
            ~Q(pk=applyUser.id) & Q(entity=sellEntity)
          & Q(is_active=True)
          & (Q(canApproveAll=True) | Q(canApproveChg=True)))
    
          if approvers.first() is None: # 一人目のユーザーの場合（参加を承認するユーザーがいない場合）
          
            applyUser.canApproveAll = True
            applyUser.canApproveChg = True
            applyUser.canApproveQpay = True

            applyUser.status = 3 # 承認不要なので
            applyUser.status_char = '承認不要'
            applyUser.is_active = True #ここでログインできるようになる

            applyUser.entity = sellEntity
            applyUser.save()

            #context2 = {'flag_step': 2,}
            #return TemplateResponse(self.request, 'accounts/seller/agreementConfirm.html', context2)

            messages.add_message(self.request,
              messages.SUCCESS, "ご登録ありがとうございます。ログインしてご利用いただけます。")

            return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm}) 


          else:   # ゲスト内の権限者に参加申請する

            current_site = get_current_site(self.request)
            domain = current_site.domain

            for approver in approvers:

              applyUser.status = 1 # 申請済み・承認前のステータスに変更
              applyUser.status_char = '承認待ち'
              applyUser.save()

              context1 = {
                'afterLogin': 'userAddApply',
                'approver': approver,
                'token': signing.dumps(applyUser.id, salt=USER_SELECT_SALT),
              }
              utils.sendEmail_common(
                'accounts/seller/mail/userAddApply', '',  [approver.email], context1)

              #messages.add_message(request, messages.SUCCESS, 'ユーザーの追加登録の申請を行いました.')
              #テンプレート上にメッセージがでるので不要

              print(f'pass1 approver.email={approver.email}（EntityCreateView_seller, post, checkbox==agree)')

              context2 = {'flag_step': 2,}
              return TemplateResponse(self.request, 'accounts/seller/agreementConfirm.html', context2)


        else:  # 同意チェックがされていない場合（チェックしていない場合はボタンが押せない）

          messages.error(request, "「利用規約に同意します」のチェックボックスにチェックがありません。", extra_tags='no check')

          context = {
            'flag_step': 1,
            'applyUser': applyUser,
            'sellEntity': sellEntity,
          }
          return render(self.request, 'accounts/seller/agreementConfirm.html', context)


    if buttonValue.find('ToDisagree') >= 0:

      messages.error(request, "手続きを終了しました。またの機会によろしくお願いいたします。", extra_tags='no check')

      token_user_id = buttonValue.split('|')[1]
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      if UserModel.objects.filter(pk=user_id).exists():
        UserModel.objects.get(pk=user_id).delete()

      token_entity_id = buttonValue.split('|')[2]
      entity_id = signing.loads(
        token_entity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
      if LegalEntity.objects.filter(pk=entity_id).exists():
        LegalEntity.objects.get(pk=entity_id).delete()

      return TemplateResponse(request,'accounts/seller/login.html', {'form':MyLoginForm}) 

#
#    return HttpResponseBadRequest()  # 基本的にはここには来ない
#
#
#class UserAddPreView_buyer(LoginRequiredMixin, generic.TemplateView):
#
#  " 案内されたメールからアプリに入ってユーザー追加の承認をする場合の入口 "
#  " tokenをapplyUser_idに変換して、UserAddView_buyerを呼ぶ "
#
#  login_url = '/accounts/login_buyer/'
#  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)
#
#def get(self, request, *args, **kwargs):
#
#    try:
#        token_applyUserID = self.kwargs.get('token')
#        applyUser_id = loads(token_applyUserID, max_age=self.timeout_seconds)
#        # セッションに保存（ブラウザのCookie経由でサーバー側が安全に保持）
#        self.request.session['applyUser_id'] = applyUser_id
#    except (SignatureExpired, BadSignature):
#        return HttpResponseBadRequest()
#
#    # URLにIDを含めない
#    return HttpResponseRedirect(reverse_lazy('accounts:userAdd_buyer'))
  

class UserAddView_buyer(LoginRequiredMixin, generic.TemplateView):
  
  """ 承認者がユーザー参加を承認するためのビュー """
  """ ビューの呼ばれかたは下記①② """
  """ ① 承認者が受領したメール内のリンクから処理（flag_frWhere==1） """
  """ （メールは申請者が利用規約に同意後（AgreementConfirmView）に送付）"""
  """ ② 承認者のユーザーページの各種設定から（flag_frWhere==2） """
  """ 最終編集 260320 """

  login_url = '/accounts/login_buyer/'
  model = CustomUser
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)


  """ 承認者が受領したメール内のリンクから呼ばれる """
  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    try:
      token_applyUserID = self.kwargs.get('token')
      applyUser_id = signing.loads(
        token_applyUserID, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      
      self.request.session['applyUser_id'] = applyUser_id

    except BadSignature:
        return HttpResponseBadRequest("不正なリクエストです。")
    
    except SignatureExpired:
        return HttpResponseBadRequest("時間切れです。")
    
    loginUser = UserModel.objects.get(email=self.request.user)
    applyUser_id = self.request.session.get('applyUser_id', None)

    if applyUser_id is not None:
      applyUser = get_object_or_404(
        UserModel.objects.select_related('entity'),
        pk=applyUser_id, 
        entity=loginUser.entity
      )
      
      # もしPOST処理時にも applyUser_id を使う場合は pop ではなく get にする
      # self.request.session['applyUser_id'] = applyUser_id 

      self.request.session['flag_frWhere'] = 1
      context = {
        'loginUser': loginUser,
        'applyUser': applyUser,
      }
      return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)

    
    else:
      """ mypage経由で来る場合（セッションにapplyUser_idが保存されていない場合） """

      self.request.session['flag_frWhere'] = 2

      applyUsers =UserModel.objects.filter(
        Q(entity=loginUser.entity) & (Q(status=1) | Q(status=-3))
        ).order_by('-created_at')
      
      # 確認用
      cnt_applyUsers =UserModel.objects.filter(
        Q(entity=loginUser.entity) & (Q(status=1) | Q(status=-3))
        ).count()
      print(f'cnt_applyUsers={cnt_applyUsers} in UserAddView_buyer')

      context = {
        'loginUser': loginUser,
        'applyUsers': applyUsers,
        'form': ReasonCommentForm()
      }
      return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)


  def post(self, request, **kwargs):
    
    next = self.request.POST.get('next', '')

    """ 参加承認画面の「権限編集」が押されたとき """
    if next.find('ToEditPermission') >=0:

      token_editedUser_id = next.split('|')[1]
      editedUser_id = signing.loads(
        token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      editedUser = UserModel.objects.get(pk=editedUser_id)

      context = {
        'flag_scene': 'whenJoining',
        # 権限設定側（PermissionSetsView、def post）でユーザー参加承認時と認識
        'editedUser': editedUser,
        'form': PermissionUpdateForm_buyer(),
      }
      return TemplateResponse(request, 'accounts/buyer/permissionUpdate.html', context)


    loginUser = UserModel.objects.get(email=self.request.user)    
    applyUser_id = self.request.session.get('applyUser_id', None)
    applyUser = UserModel.objects.get(pk=applyUser_id)   

    """ 参加承認画面の「承認」が押されたとき """
    if next.find('ToApproveUser') >= 0:
      print(f'pass1 if ToApproveUser in UserAddView_buyer')

      if applyUser.status == 1 or applyUser.status == -3:
        print(f'pass1')

        # 1人目に「すべての権利」に権限がない場合はエラーとする
        if UserModel.objects.filter(
          Q(entity=applyUser.entity)
          & Q(is_active=True)
          & Q(canApproveAll=True)).count() == 0 \
          and applyUser.canApproveAll == False:

          messages.add_message(self.request,
            messages.ERROR, "「すべての権利」を持つ人が1人は必要です。") 

          if self.request.session.get('flag_frWhere') == 1:
            context = {
              'loginUser': loginUser,
              'applyUser': applyUser, }     
            return TemplateResponse(
              request, 'accounts/buyer/userAdd.html', context)

          # mypageから処理する場合は、全ユーザーの状況を表示する
          if self.request.session.get('flag_frWhere') == 2:

            applyUsers =UserModel.objects.filter(
              Q(entity=loginUser.entity)
              & (Q(status=1) | Q(status=-3))).order_by('-created_at')
            # 申請中＋否認済みのものが対象

            context = {
              'loginUser': loginUser,
              'applyUsers': applyUsers,
            }
            return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)


        applyUser.status = 3
        applyUser.status_char = '承認済み'

        applyUser.is_active = True #ここでログインできるようになる
        applyUser.joined_at = timezone.now()

        applyUser.save()

        # ここからは申請者に参加が認められたことを伝えるメール送信
        utils.sendEmail_common('accounts/buyer/mail/userAddReplyYes', '', [applyUser.email])

        messages.add_message(self.request,
          messages.SUCCESS, "あなたの承認で新しいユーザーが加わりました。") 

        # ユーザー参加のパートナーに承認後、履歴をとる 261112追加
        acchist = AccountHistory.objects.create(
          type1=applyUser.type1, type2=applyUser.type2,
          event_type=EventChoices.JOINED,
          email_backup=applyUser.email, 
          personname_backup=applyUser.personname,
          entityname_backup=applyUser.entity.entityname,
          operator_type1=1, # 処理者がパートナーを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,)
        acchist.save()

        # メールからアプリに入る場合、対象データだけの処理結果を表示
        if self.request.session.get('flag_frWhere') == 1:

          context = {
            'loginUser': loginUser,
            'applyUser': applyUser,
          }
          return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)

        # mypageから処理する場合は、全ユーザーの状況を表示する
        if self.request.session.get('flag_frWhere') == 2:

          applyUsers =UserModel.objects.filter(
            Q(entity=loginUser.entity)
            & (Q(status=1) | Q(status=-3))).order_by('-created_at')
          # 申請中＋否認済みのものが対象

          context = {
            'loginUser': loginUser,
            'applyUsers': applyUsers, }
          return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)
        

      else: # ここは通らないはず（承認ボタンが2重に押された場合は通る）

        if loginUser.status == 3:
          messages.add_message(self.request, messages.ERROR, "既に承認ボタンが押されています。") 
        if loginUser.status == -3:
          messages.add_message(self.request, messages.ERROR, "既に否認がなされています。") 
        
        loginUser = UserModel.objects.get(email=self.request.user)

        # メールからアプリに入る場合、対象データだけの処理結果を表示
        if self.request.session.get('flag_frWhere') == 1:
          context = {
            'loginUser': loginUser,
            'applyUser': applyUser, }     
          return TemplateResponse(
            request, 'accounts/buyer/userAdd.html', context)

        # mypageから処理する場合は、全ユーザーの状況を表示する
        if self.request.session.get('flag_frWhere') == 2:

          applyUsers =UserModel.objects.filter(
            Q(entity=loginUser.entity)
            & (Q(status=1) | Q(status=-3))).order_by('-created_at')
          # 申請中＋否認済みのものが対象

          context = {
            'loginUser': loginUser,
            'applyUsers': applyUsers,
          }
          return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)


    if next.find('ToRefuseUser') >= 0:
      print(f'pass2 if ToRefuseUser in UserAddView_buyer')

      form_ReasonComment = ReasonCommentForm(self.request.POST)

      applyUser.status = -3
      applyUser.status_char = "パートナー否認済み"
      applyUser.save()

      # 初期値として空の辞書またはデフォルト値を設定
      context = {'message': ''} 

      if form_ReasonComment.is_valid():
        cleaned_data = form_ReasonComment.cleaned_data  # date ではなく data に修正

        check = cleaned_data['reason_check']
        if check == True:
          print('pass1 after if check == checked')
          message = cleaned_data['reason_comment']
          context = { 'message': message }
      else:
        # 入力値にエラーがあった場合の処理（必要に応じて）
        print(form_ReasonComment.errors)

      # 否認されたことを通知する
      utils.sendEmail_common('accounts/buyer/mail/userAddReplyNo', '', [applyUser.email], context)
      
      # ユーザー参加のパートナーによる否認後、履歴をとる 261112追加
      acchist = AccountHistory.objects.create(
        type1=applyUser.type1, type2=applyUser.type2,
        event_type=EventChoices.REJECTED,
        email_backup=applyUser.email, 
        personname_backup=applyUser.personname,
        entityname_backup=applyUser.entity.entityname,
        operator_type1=1, # 処理者がパートナーを示す
        operator_backup=loginUser.personname + "/" + loginUser.email,)
      acchist.save()

      applyUser.delete()

      # メールからアプリに入る場合、対象データだけの処理結果を表示
      if self.request.session.get('flag_frWhere') == 1:
        print(f'pass2-1 if ToRefuseUser & flag_frWhere==1, applyUser.in UserAddView_buyer')
        context = {
          'loginUser': loginUser,
        }     
        return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)


      # mypageから処理する場合は、全ユーザーの状況を表示する
      if self.request.session.get('flag_frWhere') == 2:
        loginUser = UserModel.objects.get(email=self.request.user)

        applyUsers =UserModel.objects.filter(
          Q(entity=loginUser.entity)
          & (Q(status=1) | Q(status=-3))).order_by('-created_at')

        context = {
          'loginUser': loginUser,
          'applyUsers': applyUsers,
        }
        return TemplateResponse(request, 'accounts/buyer/userAdd.html', context)    
    
    print(f'pass2 本当はここは通らないんだけど！ in UserAddView_buyer')

    
    
#" 案内されたメールからアプリに入ってユーザー追加の承認をする場合の入口 "
#" tokenをapplyUser_idに変換して、UserAddView_sellerを呼ぶ "
#class UserAddPreView_seller(LoginRequiredMixin, generic.TemplateView):
#
#  login_url = '/accounts/login_seller/'
#  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)
#
#  def get(self, request, *args, **kwargs):
#
#    try:
#      token_applyUserID = self.kwargs.get('token')    # URLから<token>（暗号化されたuser_id）を取り出す（kwargsはdict型）   
#      applyUser_id = loads(token_applyUserID, max_age=self.timeout_seconds)
#      self.request.session['applyUser_id'] = applyUser_id
#      
#    except SignatureExpired:
#      return HttpResponseBadRequest()
#
#    #tokenが間違っている
#    except BadSignature:
#      return HttpResponseBadRequest()
#
#    return HttpResponseRedirect(
#      reverse_lazy('accounts:userAdd_seller', kwargs={'applyUser_id': applyUser_id}))


" ゲスト内でユーザーを追加する場合の処理 "
class UserAddView_seller(LoginRequiredMixin, generic.CreateView):

  """ 承認者がユーザー参加を承認するためのビュー """
  """ ビューの呼ばれる方は２種類 """
  """ ① 承認者が受領したメール内のリンクから処理（flag_frWhere==1） """
  """ （メールは申請者が利用規約に同意後（AgreementConfirmView）に送付）"""
  """ ② 承認者のユーザーページの各種設定から（flag_frWhere==2） """
  """ 承認者（self.request.user）、申請者の二者のidを維持する必要あり """
  """ 最終編集 260322 """

  login_url = '/accounts/login_seller/'
  model = CustomUser
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)


  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    try:
      token_applyUserID = self.kwargs.get('token')
      applyUser_id = signing.loads(
        token_applyUserID, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      self.request.session['applyUser_id'] = applyUser_id

    except BadSignature:
        return HttpResponseBadRequest("不正なリクエストです。")
    
    except SignatureExpired:
        return HttpResponseBadRequest("時間切れです。")

  
    loginUser = UserModel.objects.get(email=self.request.user)
    applyUser_id = self.request.session.get('applyUser_id', None)

    if applyUser_id is not None:

      applyUser = get_object_or_404(
        UserModel.objects.select_related('entity'),
        pk=applyUser_id, 
        entity=loginUser.entity
      )


      self.request.session['flag_frWhere'] = 1 # メール内のURLから処理を行う場合
      context = {
        'loginUser': loginUser,
        'applyUser': applyUser,
      }
      return TemplateResponse(request, 'accounts/seller/userAdd.html', context)

    else:
      """ mypage経由で来る場合（セッションにapplyUser_idが保存されていない場合） """

      print(f'pass1 get except in UserAddView_seller')

      self.request.session['flag_frWhere'] = 2 # mypage.htmlから処理を行う場合

      applyUsers =UserModel.objects.filter(
        Q(entity=loginUser.entity)
        & (Q(status=1) | Q(status=-3))).order_by('-created_at')


      context = {
        # 'flag_frWhere': 2,
        'loginUser': loginUser,
        'applyUsers': applyUsers,
      }
      return TemplateResponse(request, 'accounts/seller/userAdd.html', context)
     

  def post(self, request, **kwargs):

    next = self.request.POST.get('next', None)
    print(f'pass post1 next={next} in UserAddView_seller')

    if next.find('ToEditPermission') >=0: # リストで選択されたユーザーの設定を表示する

      token_editedUser_id = next.split('|')[1]
      editedUser_id = signing.loads(
        token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      editedUser = UserModel.objects.get(pk=editedUser_id)

      context = {
        'flag_scene': 'whenJoining',
        'editedUser': editedUser,
        'form': PermissionUpdateForm_seller(),
      }
      return TemplateResponse(request, 'accounts/seller/permissionUpdate.html', context)
    
    if next.find('ToApproveUser') >= 0:

      loginUser = UserModel.objects.get(email=self.request.user)

      token_applyUser_id = next.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.get(pk=applyUser_id)

      #sellEntity = LegalEntity.objects.get(pk=applyUser.entity_id)

      if applyUser.status == 1 or applyUser.status == -3:

        # 1人目に「すべての権利」に権限がない場合はエラーとする
        if UserModel.objects.filter(
          Q(entity=applyUser.entity)
          & Q(is_active=True)
          & Q(canApproveAll=True)).count() == 0 \
          and applyUser.canApproveAll == False:

          messages.add_message(self.request,
            messages.ERROR, "「すべての権利」を持つ人が1人は必要です。") 

          if self.request.session.get('flag_frWhere') == 1:
            context = {
              'loginUser': loginUser,
              'applyUser': applyUser, }     
            return TemplateResponse(
              request, 'accounts/seller/userAdd.html', context)

          # mypageから処理する場合は、全ユーザーの状況を表示する
          if self.request.session.get('flag_frWhere') == 2:

            applyUsers =UserModel.objects.filter(
              Q(entity=loginUser.entity)
              & (Q(status=1) | Q(status=-3))).order_by('-created_at')
            # 申請中＋否認済みのものが対象

            context = {
              'loginUser': loginUser,
              'applyUsers': applyUsers,
            }
            return TemplateResponse(request, 'accounts/seller/userAdd.html', context)


        applyUser.status = 3    # ゲスト内でユーザー追加が承認された時点
        applyUser.status_char = '承認済み'
        applyUser.is_active = True #ここでログインできるようになる

        applyUser.save()

        utils.sendEmail_common('accounts/seller/mail/userAddReplyYes', '',  [applyUser.email])

        messages.add_message(self.request,
          messages.SUCCESS, "あなたの承認で新しいユーザーが加わりました。") 

        # ユーザー参加のゲストによる承認後、履歴をとる 261112追加
        acchist = AccountHistory.objects.create(
          type1=applyUser.type1, type2=applyUser.type2,
          event_type=EventChoices.JOINED,
          email_backup=applyUser.email, 
          personname_backup=applyUser.personname,
          entityname_backup=applyUser.entity.entityname,
          operator_type1=2, # 処理者がゲストを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,)
        acchist.save()

        #return TemplateResponse(request, 'accounts/seller/mypage.html')
        
        # メールからアプリに入る場合、対象データだけの処理結果を表示
        if self.request.session.get('flag_frWhere') == 1:

          context = {
            'loginUser': loginUser,
            'applyUser': applyUser,
          }
          return TemplateResponse(request, 'accounts/seller/userAdd.html', context)

        # mypageから処理する場合は、全ユーザーの状況を表示する
        if self.request.session.get('flag_frWhere') == 2:

          applyUsers =UserModel.objects.filter(
            Q(entity=loginUser.entity)
            & (Q(status=1) | Q(status=-3))).order_by('-created_at')
          # 申請中＋否認済みのものが対象

          context = {
            'loginUser': loginUser,
            'applyUsers': applyUsers, }
          return TemplateResponse(request, 'accounts/seller/userAdd.html', context)



      else: # 基本ここは通らないはず（2重に承認ボタンが押されると通る）

        if loginUser.status == 3:
          messages.add_message(self.request, messages.ERROR, "既に承認ボタンが押されています。") 
        if loginUser.status == -3:
          messages.add_message(self.request, messages.ERROR, "既に否認がなされています。") 

        if self.request.session.get('flag_frWhere') == 1:
          context = {
            'loginUser': loginUser,
            'applyUser': applyUser,
          }     
          return TemplateResponse(request, 'accounts/seller/userAdd.html', context)

        if self.request.session.get('flag_frWhere') == 2:
          loginUser = UserModel.objects.get(email=self.request.user)

          applyUsers =UserModel.objects.filter(
            Q(entity=loginUser.entity)
            & (Q(status=1) | Q(status=-3))).order_by('-created_at')

          context = {
            'loginUser': loginUser,
            'applyUsers': applyUsers,
          }
          return TemplateResponse(request, 'accounts/seller/userAdd.html', context)    
  

    if next.find('ToRefuseUser') >= 0:

      loginUser = UserModel.objects.get(email=self.request.user)

      applyUser_id = next.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.get(pk=applyUser_id)
      #sellEntity = LegalEntity.objects.get(pk=applyUser.entity_id)

      applyUser.status = -3
      applyUser.status_char = "否認済み"
      applyUser.save()

      # 否認されたことを通知する
      utils.sendEmail_common('accounts/seller/mail/userAddReplyNo', '', [applyUser.email])

      # ユーザー参加のゲストによる否認後、履歴をとる 261112追加
      acchist = AccountHistory.objects.create(
        type1=applyUser.type1, type2=applyUser.type2,
        event_type=EventChoices.REJECTED,
        email_backup=applyUser.email, 
        personname_backup=applyUser.personname,
        entityname_backup=applyUser.entity.entityname,
        operator_type1=2, # 処理者がゲストを示す
        operator_backup=loginUser.personname + "/" + loginUser.email,)
      acchist.save()

      if self.request.session.get('flag_frWhere') == 1:
        context = {
          #'form': form,
          'loginUser': loginUser,
          'applyUser': applyUser,
        }
        return TemplateResponse(request, 'accounts/seller/userAdd.html', context)


      if self.request.session.get('flag_frWhere') == 2:
        loginUser = UserModel.objects.get(email=self.request.user)

        applyUsers =UserModel.objects.filter(
          Q(entity=loginUser.entity)
          & (Q(status=1) | Q(status=-3))).order_by('-created_at')

        context = {
          #'form': self.form_class(),
          'loginUser': loginUser,
          'applyUsers': applyUsers,
        }
        return TemplateResponse(request, 'accounts/seller/userAdd.html', context)    



#class BuyUserAddPreView_admin(LoginRequiredMixin, generic.TemplateView):
#
#  " 案内されたメールからアプリに入ってユーザー追加の承認をする場合の入口 "
#  " tokenをapplyUser_idに変換して、BuyUserAddView_adminを呼ぶ "
#
#  login_url = '/accounts/login_admin/'
#  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)
#
#
#  def get(self, request, *args, **kwargs):
#  
#    try:
#      token_applyUserID = self.kwargs.get('token')    # URLから<token>（暗号化されたuser_id）を取り出す（kwargsはdict型）   
#      applyUser_id = loads(token_applyUserID, max_age=self.timeout_seconds)
#      self.request.session['applyUser_id'] = applyUser_id
#
#    except SignatureExpired:
#      return HttpResponseBadRequest()
#
#    #tokenが間違っている
#    except BadSignature:
#      return HttpResponseBadRequest()
#
#    return HttpResponseRedirect(
#      reverse_lazy('accounts:buyUserAdd_admin', kwargs={'applyUser_id': applyUser_id}))
  

class BuyUserAddView_admin(LoginRequiredMixin, generic.TemplateView):

  """ パートナーの一人目の参加についてQneeが承認するためのビュー。"""
  """ ① 承認者が受領したメール内のリンクから処理（flag_frWhere==1） """
  """ （メールは申請者が利用規約に同意後（AgreementConfirmView）に送付）"""
  """ ② 承認者のユーザーページの各種設定から（flag_frWhere==2） """

  """ 最終編集 260501 """

  login_url = '/accounts/login_admin/'
  model = CustomUser


  """ 承認者が受領したメール内のリンクから呼ばれる """
  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)

    applyUser_id = self.request.session.get('applyUser_id', None)

    if applyUser_id is not None:
      applyUser = get_object_or_404(
        UserModel.objects.select_related('entity'),
        pk=applyUser_id, 
        entity=loginUser.entity
      )
      print(f'applyUser={applyUser} applyUser.status={applyUser.status} def get in BuyUserAddView_admin')

      self.request.session['flag_frWhere'] = 1
      context = {
        'loginUser': loginUser,
        'applyUser': applyUser,
      }
      return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)

    
    else:
      """ mypage経由で来る場合（セッションにapplyUser_idが保存されていない場合） """

      self.request.session['flag_frWhere'] = 2

      applyUsers =UserModel.objects.select_related('entity').filter(
        Q(type1=1) & (Q(status=1) | Q(status=-3))).order_by('-created_at')
      
      # 確認用
      cnt_applyUsers =UserModel.objects.filter(
        Q(type1=1) & (Q(status=1) | Q(status=-3))).count()
      print(f'cnt_applyUsers={cnt_applyUsers} in BuyUserAddView_admin')
      print(f'applyUsers={applyUsers} in BuyUserAddView_admin')


      context = {
        'loginUser': loginUser,
        'applyUsers': applyUsers,
      }
      return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)


  def post(self, request, **kwargs):

    next = self.request.POST.get('next', '')

    if next.find('ToEditPermission') >=0: # リストで選択されたユーザーの設定を表示する

      token_editedUser_id = next.split('|')[1]
      editedUser_id = signing.loads(
        token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      editedUser = UserModel.objects.get(pk=editedUser_id)
      print(f'editedUser={editedUser} in BuyUserAddView_admin')

      context = {
        'flag_scene': 'whenJoining', # flag_sceneは権限を更新するときの場面のフラグ
        'editedUser': editedUser,
        'form': PermissionUpdateForm_admin(), 
      }
      return TemplateResponse(request, 'accounts/admin/permissionUpdate.html', context)
    

    if next.find('ToApproveUser') >= 0:
      print(f'pass1 ここ通っているのか in BuyUserAddView_admin')

      loginUser = UserModel.objects.get(email=self.request.user)

      token_applyUser_id = next.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.select_related('entity').get(pk=applyUser_id)
      #buyEntity = LegalEntity.objects.get(pk=applyUser.entity_id)

      if applyUser.status == 1 or applyUser.status == -3:

        # 1人目に「すべての権利」に権限がない場合はエラーとする
        if UserModel.objects.filter(
          ~Q(pk=applyUser.id) & Q(entity=applyUser.entity)
          & Q(is_active=True)
          & Q(canApproveAll=True)).count() >= 1:

          messages.add_message(self.request, messages.ERROR,
            "１人目のユーザーは「すべての権限」に権限をつけてください。") 

          if self.request.session.get('flag_frWhere') == 1:
            context = {
              'loginUser': loginUser,
              'applyUser': applyUser,
            }     
            return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)


          if self.request.session.get('flag_frWhere') == 2:

            applyUsers =UserModel.objects.filter(
              Q(type1=1) & (Q(status=1) | Q(status=-3))).order_by('-created_at')

            context = {
              'loginUser': loginUser,
              'applyUsers': applyUsers,
            }
            return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)    
     
        
        applyUser.status = 3
        applyUser.status_char = '承認済み'

        applyUser.is_active = True #ここでログインできるようになる
        applyUser.joined_at = timezone.now()

        applyUser.save()

        # ここからは申請者に参加が認められたことを伝えるメール送信
        utils.sendEmail_common('accounts/admin/mail/buyUserAddReplyYes', '', [applyUser.email])

        messages.add_message(self.request, messages.SUCCESS,
          applyUser.entity.entityname + "が、新しいパートナーとなりました。") 

        # パートナー参加のQnee承認後、履歴をとる 261112追加
        acchist = AccountHistory.objects.create(
          type1=applyUser.type1, type2=applyUser.type2,
          event_type=EventChoices.JOINED,
          email_backup=applyUser.email, 
          personname_backup=applyUser.personname,
          entityname_backup=applyUser.entity.entityname,
          operator_type1=3, # 処理者がQneeを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,)
        acchist.save()

        if self.request.session.get('flag_frWhere') == 1:
          context = {
            'loginUser': loginUser,
            'applyUser': applyUser,
          }     
          return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)


        if self.request.session.get('flag_frWhere') == 2:
          #loginUser = UserModel.objects.get(email=self.request.user)

          applyUsers =UserModel.objects.filter(
            Q(type1=1) & (Q(status=1) | Q(status=-3))).order_by('-created_at')

          context = {
           'applyUsers': applyUsers,
          }
          return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)
        #return TemplateResponse(request, 'accounts/admin/mypage.html')

      else: # 承認後を含む、承認対象ではない場合はここを通る

        #messages.add_message(self.request,
        #  messages.WARNING, "承認対象データはありません。") 

        if self.request.session.get('flag_frWhere') == 1:
          context = {
            'loginUser': loginUser,
            'applyUser': applyUser,
          }     
          return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)


        if self.request.session.get('flag_frWhere') == 2:
          #loginUser = UserModel.objects.get(email=self.request.user)

          applyUsers =UserModel.objects.filter(
            Q(type1=1) & (Q(status=1) | Q(status=-3))).order_by('-created_at')

          context = {
            'loginUser': loginUser,
            'applyUsers': applyUsers,
          }
          return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)    


    if next.find('ToRefuseUser') >= 0:

      print(f'pass1 nextValue={next} after if next=ToRefuseUser def post BuyUserAddView_admin')
      loginUser = UserModel.objects.get(email=self.request.user)

      token_applyUser_id = next.split('|')[1]
      applyUser_id = signing.loads(
        token_applyUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      applyUser = UserModel.objects.get(pk=applyUser_id)

      applyUser.status = -3
      applyUser.status_char = "Qnee否認済み"

      applyUser.save()

      # 否認されたことを通知する
      utils.sendEmail_common('accounts/admin/mail/buyUserAddReplyNo', '', [applyUser.email])

      # 承認者が申請メールからアプリに入る場合（個別申請データのみ表示）
      if self.request.session.get('flag_frWhere') == 1:
        context = {
          'loginUser': loginUser,
          'applyUser': applyUser,
        }     
        return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)


      # マイページからアプリに入る場合（承認申請データをすべて表示）
      if self.request.session.get('flag_frWhere') == 2:
        #loginUser = UserModel.objects.get(email=self.request.user)

        applyUsers =UserModel.objects.filter(
          Q(type1=1) & (Q(status=1) | Q(status=-3))).order_by('-created_at')

        context = {
          'loginUser': loginUser,
          'applyUsers': applyUsers,
        }
        return TemplateResponse(request, 'accounts/admin/buyUserAdd.html', context)    
    
    print(f'pass2 本当はここは通らないんだけど！ in BuyUserAddView_admin')


class AccountDeleteView_buyer(LoginRequiredMixin, generic.TemplateView):

  """ ユーザーが退会をするためのビュー """
  """ ビューの呼ばれる方は２種類 """
  """ 未対応 ① ユーザーが受領するメール内のリンクから対応するとき（flag_frWhere==1） """
  """ ② ユーザーの各種設定から対応するとき（flag_frWhere==2） """

  model = CustomUser
  template_name = 'accounts/buyer/accountDelete.html' # TemplateViewの標準的な指定方法
  login_url = '/accounts/login_buyer/'  # LoginRequiredMixinで弾かれたとの遷移画面

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)
    members = UserModel.objects.filter(entity=loginUser.entity)
    cnt_members = members.count()

    print(f'pass-0 def get in AccountDeleteView_buyer')

    """ 個人の退会する場合 """
    if loginUser.type2 == 1:

      context = {
        'loginUser': loginUser,
        'cnt_members': cnt_members,
        'form_entity': AccountDeleteForm_entity(),
      }
      return TemplateResponse(request, 'accounts/buyer/accountDelete_indiv.html', context)

    if loginUser.type2 == 2:
      others = UserModel.objects.filter(~Q(pk=loginUser.id), entity=loginUser.entity)
      cnt_authorizedOthers = UserModel.objects.filter(
        ~Q(pk=loginUser.id), entity=loginUser.entity, canApproveAll=True).count()

      print(f'こことおるでしょ！ cnt_authorizedOthers={cnt_authorizedOthers}')

      context = {
        'loginUser': loginUser,
        'others': others,
        'cnt_members': cnt_members,
        'cnt_authorizedOthers': cnt_authorizedOthers,
        'form_entity': AccountDeleteForm_entity(), # form_entityはエンティティ削除が伴う退会
        'form_user': AccountDeleteForm_user(), # form_userはユーザーのみ退会（エンティティは残る）
      }
      return TemplateResponse(request, 'accounts/buyer/accountDelete.html', context)


  def post(self, request, **kwargs):

    btnAction = self.request.POST.get('actionBtn', '')
    print(f'pass0 btnAction={btnAction} if ToDeleteUser in AccountDeleteView_buyer')    

    if 'ToDeleteUser&Entity' in btnAction:

      """ ユーザーとエンティティの双方を削除する場合 """

      print(f'pass1 after if ToDeleteUser&Entity in btnAction in AccountDeleteView_buyer')

      form_entity = AccountDeleteForm_entity(self.request.POST)
      loginUser = UserModel.objects.get(email=self.request.user)

      if form_entity.is_valid():

        selectedValue = form_entity.cleaned_data.get('entityReason_radio')
        if selectedValue == 'other':
          print(f'pass2 after if form.is_valid==True in AccountDeleteView_buyer')
          reason = form_entity.cleaned_data['reason_comment']
        else:
          reason = dict(form_entity.fields['entityReason_radio'].choices).get(selectedValue)
        print(f'reason={reason} in AccountDeleteView_buyer')
        
        message = form_entity.cleaned_data['message']
        print(f'message={message} in AccountDeleteView_buyer')

      else:
        # 入力値にエラーがあった場合の処理（必要に応じて）
        print(form_entity.errors)
        return TemplateResponse(request,
          'accounts/buyer/accountDelete.html', 
          { 'cnt_members': 1, 'form_entity': form_entity }
        )

      # 削除処理後の処理者へのメール・メッセージ用に退避
      request.session['savedData'] = {
        "MeOrOther": "other",
        "target": "entity&user",
        "loginPersonname": loginUser.personname,
        "loginUserEmail": loginUser.email,
        "targetPersonname": loginUser.personname,
        "targetEntityname": loginUser.entity.entityname,
      }
      savedData = request.session.get('savedData', {})

      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        if loginUser.type2 == 2:

          """ 法人のメンバーが一人であることを確認（そのはずだが念のため） """
          if UserModel.objects.filter(entity=loginUser.entity).count() == 1:

            # ユーザー・エンティティを削除前に履歴をとる
            AccountHistory.objects.create(
              type1=loginUser.type1, type2=loginUser.type2,
              event_type=EventChoices.WITHDRAWN, 
              email_backup=loginUser.email, 
              personname_backup=loginUser.personname,
              entityname_backup=loginUser.entity.entityname,
              operator_type1=2, # 処理者がゲストを示す
              operator_backup=loginUser.personname + "/" + loginUser.email,
              reason=reason, message=message)

            loginUser.entity.delete()
            # entity(LegalEntityへのForeignKey)を削除
            # entityの定義は「on_delete=CASCADE」であり、entity削除でloginUserも削除

        else:
          messages.add_message(request, messages.ERROR,
            "他メンバーが存在します。パートナーの退会の前に他メンバーの登録抹消をお願いします。")
          return TemplateResponse(request,
            'accounts/buyer/accountDelete.html', {'form_entity': form_entity})

      transaction.on_commit(
        # 登録抹消したことを処理者に伝える
        lambda: utils.sendEmail_common(
          'accounts/buyer/mail/accountDeleteDone', '', [savedData.get('loginUserEmail')], {})
      )

      messages.add_message(request, messages.SUCCESS,
        savedData.get('targetPersonname') + "さんの退会、"
        + savedData.get('targetEntityname') + "様の登録抹消が完了しました。")

      return TemplateResponse(request,
          'accounts/buyer/accountDeleteDone.html', {})


    if 'ToDeleteMe' in btnAction:

      """ エンティティは削除せず、ユーザーだけ削除する場合（from accountDelete.html） """
      """ 法人登録でログインユーザーのみ退会する場合（targetUser=loginUser） """

      print(f'pass0 if ToDeleteMe in AccountDeleteView_buyer')
      form_user = AccountDeleteForm_user(self.request.POST)

      loginUser = UserModel.objects.get(email=self.request.user)

      token_targetUser_id = btnAction.split('|')[1]
      targetUser_id = signing.loads(
        token_targetUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)

      try:
        targetUser = UserModel.objects.get(pk=targetUser_id)
      except ObjectDoesNotExist:
        messages.add_message(request, messages.ERROR, "対象のユーザーは既に削除されています。")
        return redirect("accounts:login_buyer") # 設定画面などへ戻す


      # 削除後も「すべての権限」を持つユーザーが1人以上残るか確認
      has_other_approver = UserModel.objects.filter(
        ~Q(pk=targetUser.id),
        entity=targetUser.entity,
        canApproveAll=True
      ).exists()

      if not has_other_approver:
        messages.error(request, "退会前に、他のユーザーに「すべての権限」を付与してください。")
        return TemplateResponse(request, "accounts/buyer/settings.html")

      # 削除処理後に備えてデータ退避
      request.session['savedData'] = {
        "MeOrOther": "me",
        "target": "user",
        "loginPersonname": loginUser.personname,
        "loginUserEmail": loginUser.email,
        "targetPersonname": targetUser.personname,
      }
      savedData = request.session.get('savedData',{})

      if form_user.is_valid():

        selectedValue = form_user.cleaned_data.get('userReason_radio')
        if selectedValue == 'other':
          print(f'pass2 after if form.is_valid==True in AccountDeleteView_buyer')
          reason = form_user.cleaned_data['reason_comment']
        else:
          reason = dict(form_user.fields['userReason_radio'].choices).get(selectedValue)
        print(f'reason={reason} in AccountDeleteView_buyer')
        
        message = form_user.cleaned_data['message']

      else:
        # 入力値にエラーがあった場合の処理（必要に応じて）
        print(form_user.errors)

        return TemplateResponse(request,
          'accounts/buyer/accountDelete.html', {'form_user': form_user, })


      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        # ユーザー・アカウント削除前に履歴をとる
        AccountHistory.objects.create(
          type1=targetUser.type1, type2=targetUser.type2,
          event_type=EventChoices.WITHDRAWN, 
          email_backup=targetUser.email, 
          personname_backup=targetUser.personname,
          entityname_backup=targetUser.entity.entityname,
          operator_type1=2, # 処理者がゲストを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,
          reason=reason, message=message)

        targetUser.delete()
     
      transaction.on_commit(
        lambda: utils.sendEmail_common(
          'accounts/buyer/mail/accountDeleteDone', '',
          [savedData.get('loginUserEmail')], {})
      )

      messages.add_message(request, messages.SUCCESS,
        savedData.get('targetPersonname') + "さんの退会処理が完了しました。") 

      response = render(request, "accounts/buyer/accountDeleteDone.html", {})

      # レンダリングが終わった後にログアウト処理を行う
      if targetUser_id == loginUser.id:
        logout(request)

      return response


    if 'ToDeleteOther' in btnAction:

      """ エンティティは削除せず、ユーザーだけ削除する場合（from accountDelete.html） """
      """ 法人登録で他メンバーを抹消する場合（targetUser≠loginUser） """

      print(f'pass0 if ToDeleteOther in AccountDeleteView_buyer')

      loginUser = UserModel.objects.get(email=self.request.user)

      token_targetUser_id = btnAction.split('|')[1]
      targetUser_id = signing.loads(
        token_targetUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)

      try:
        targetUser = UserModel.objects.get(pk=targetUser_id)
      except ObjectDoesNotExist:
        messages.add_message(request, messages.ERROR, "対象のユーザーは既に削除されています。")
        return redirect("accounts:settings_buyer") # 設定画面などへ戻す

      # ユーザー退会により権限者が不在とならないようにする
      if UserModel.objects.filter(
        ~Q(pk=targetUser.id), entity=targetUser.entity, canApproveAll=True).exists() == False:
        messages.add_message(request, messages.ERROR,
          "退会前に、他のユーザーに「すべての権限」を付与してください。")
        
        return TemplateResponse(request, 'accounts/buyer/settings.html')

      request.session['savedData'] = {
        "MeOrOther": "other",
        "target": "user",
        "loginPersonname": loginUser.personname,
        "loginUserEmail": loginUser.email,
        "targetPersonname": targetUser.personname,
      }
      savedData = request.session.get('savedData',{})

      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        # ユーザー・アカウント削除前に履歴をとる
        AccountHistory.objects.create(
          type1=targetUser.type1, type2=targetUser.type2,
          event_type=EventChoices.WITHDRAWN,
          email_backup=targetUser.email, 
          personname_backup=targetUser.personname,
          entityname_backup=targetUser.entity.entityname,
          operator_type1=2, # 処理者がゲストを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,)

        targetUser.delete()

        # 登録抹消したことを処理者に伝える
      
      transaction.on_commit(
        lambda: utils.sendEmail_common(
          'accounts/buyer/mail/accountDeleteDone', '',
          [savedData.get('loginUserEmail')], {})
      )

      messages.add_message(request, messages.SUCCESS,
        savedData.get('targetPersonname') + "さんの退会処理が完了しました。") 

      #return HttpResponseRedirect(
      #  reverse_lazy('accounts:accountDelete_buyer'))

      return render(request, "accounts/buyer/accountDeleteDone.html", {})


    print(f'pass どのボタンアクションにも該当せず！ in AccountDeleteView_buyer')



class AccountDeleteView_seller(LoginRequiredMixin, generic.TemplateView):

  """ ユーザーが退会をするためのビュー """
  """ ビューの呼ばれる方は２種類 """
  """ 未対応 ① ユーザーが受領するメール内のリンクから対応するとき（flag_frWhere==1） """
  """ ② ユーザーの各種設定から対応するとき（flag_frWhere==2） """

  login_url = '/accounts/login_seller/'  # LoginRequiredMixinで弾かれたとの遷移画面
  model = CustomUser
  template_name = 'accounts/seller/accountDelete.html' # TemplateViewの標準的な指定方法

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)
    members = UserModel.objects.filter(entity=loginUser.entity)
    cnt_members = members.count()

    print(f'pass-0 def get in AccountDeleteView_seller')

    """ 個人の退会する場合 """
    if loginUser.type2 == 1:

      context = {
        'loginUser': loginUser,
        'cnt_members': cnt_members,
        'form_entity': AccountDeleteForm_entity(),
      }
      return TemplateResponse(request, 'accounts/seller/accountDelete_indiv.html', context)

    if loginUser.type2 == 2:
      others = UserModel.objects.filter(~Q(pk=loginUser.id), entity=loginUser.entity)
      cnt_authorizedOthers = UserModel.objects.filter(
        ~Q(pk=loginUser.id), entity=loginUser.entity, canApproveAll=True).count()

      print(f'こことおるでしょ！ cnt_authorizedOthers={cnt_authorizedOthers}')

      context = {
        'loginUser': loginUser,
        'others': others,
        'cnt_members': cnt_members,
        'cnt_authorizedOthers': cnt_authorizedOthers,
        'form_entity': AccountDeleteForm_entity(), # form_entityはエンティティ削除が伴う退会
        'form_user': AccountDeleteForm_user(), # form_userはユーザーのみ退会（エンティティは残る）
      }
      return TemplateResponse(request, 'accounts/seller/accountDelete_corp.html', context)


  def post(self, request, **kwargs):

    btnAction = self.request.POST.get('actionBtn', '')
    print(f'pass0 btnAction={btnAction} if ToDeleteUser in AccountDeleteView_seller')    

    if 'ToDeleteEntity&User' in btnAction:

      """ ユーザーとエンティティの双方を削除する場合 """
      """ ① 個人登録している場合（from accountDelete_indiv.html） """
      """ ② 法人登録でメンバーが一人の場合（from accountDelete_corp.html） """

      print(f'pass1 after if ToDeleteUser&Entity in btnAction in AccountDeleteView_seller')

      form_entity = AccountDeleteForm_entity(self.request.POST)
      loginUser = UserModel.objects.get(email=self.request.user)

      if form_entity.is_valid():

        selectedValue = form_entity.cleaned_data.get('entityReason_radio')
        if selectedValue == 'other':
          print(f'pass2 after if form.is_valid==True in AccountDeleteView_seller')
          reason = form_entity.cleaned_data['reason_comment']
        else:
          reason = dict(form_entity.fields['entityReason_radio'].choices).get(selectedValue)
        print(f'reason={reason} in AccountDeleteView_seller')
        
        message = form_entity.cleaned_data['message']
        print(f'message={message} in AccountDeleteView_seller')

      else:
        # 入力値にエラーがあった場合の処理（必要に応じて）
        print(form_entity.errors)
        if loginUser.type2 == 1:
          return TemplateResponse(request,
            'accounts/seller/accountDelete_indiv.html', {'form_entity': form_entity})
        else:
          return TemplateResponse(request,
            'accounts/seller/accountDelete_corp.html', 
            { 'cnt_members': 1, 'form_entity': form_entity }
          )

      # データ削除後の処理のためにデータ退避
      request.session['savedData'] = {
        'type2': loginUser.type2,
        'target': 'entity&user',
        'loginPersonname': loginUser.personname,
        'loginUserEmail': loginUser.email,
        'targetPersonname': loginUser.personname,
        'targetEntityname': loginUser.entity.entityname,
      }
      savedData = request.session.get('savedData',{})

      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        if loginUser.type2 == 1:

          # ユーザー・エンティティを削除前に履歴をとる
          AccountHistory.objects.create(
            type1=loginUser.type1, type2=loginUser.type2,
            event_type=EventChoices.WITHDRAWN,
            email_backup=loginUser.email, 
            personname_backup=loginUser.personname,
            entityname_backup=loginUser.entity.entityname,
            operator_type1=2, # 処理者がゲストを示す
            operator_backup=loginUser.personname + "/" + loginUser.email,
            reason=reason, message=message)
      
          loginUser.entity.delete()
          # entity(LegalEntityへのForeignKey)を削除
          # entityの定義は「on_delete=CASCADE」であり、entity削除でloginUserも削除

        elif loginUser.type2 == 2:

          """ 法人のメンバーが一人であることを確認（そのはずだが念のため） """
          if UserModel.objects.filter(entity=loginUser.entity).count() == 1:

            # ユーザー・エンティティを削除前に履歴をとる
            AccountHistory.objects.create(
              type1=loginUser.type1, type2=loginUser.type2,
              event_type=EventChoices.WITHDRAWN, 
              email_backup=loginUser.email, 
              personname_backup=loginUser.personname,
              entityname_backup=loginUser.entity.entityname,
              operator_type1=2, # 処理者がゲストを示す
              operator_backup=loginUser.personname + "/" + loginUser.email,
              reason=reason, message=message)

            loginUser.entity.delete()
            # entity(LegalEntityへのForeignKey)を削除
            # entityの定義は「on_delete=CASCADE」であり、entity削除でloginUserも削除

        else:
          messages.add_message(request, messages.ERROR,
            "他メンバーが存在します。パートナーの退会の前に他メンバーの登録抹消をお願いします。")
          return TemplateResponse(request,
            'accounts/seller/accountDelete_corp.html',
            {'form_entity': form_entity})

      transaction.on_commit(
        # 登録抹消したことを処理者に伝える
        lambda: utils.sendEmail_common(
          'accounts/seller/mail/accountDeleteDone', '',
          [savedData.get('loginUserEmail')], {})
      )

      if savedData.get('type2') == 1:
        messages.add_message(request, messages.SUCCESS,
          savedData.get('targetPersonname') + "さんの退会処理が完了しました。")
      if savedData.get('type2') == 2:
        messages.add_message(request, messages.SUCCESS,
          savedData.get('targetPersonname') + "さんの退会、"
          + savedData.get('targetEntityname') + "様の登録抹消が完了しました。")


      return TemplateResponse(request,
          'accounts/seller/accountDeleteDone.html', {})


    if 'ToDeleteMe' in btnAction:

      """ エンティティは削除せず、ユーザーだけ削除する場合（from accountDelete_corp.html） """
      """ 法人登録でログインユーザーのみ退会する場合（targetUser=loginUser） """

      print(f'pass0 if ToDeleteMe in AccountDeleteView_seller')
      form_user = AccountDeleteForm_user(self.request.POST)

      loginUser = UserModel.objects.get(email=self.request.user)

      token_targetUser_id = btnAction.split('|')[1]      
      targetUser_id = signing.loads(
        token_targetUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      targetUser = UserModel.objects.get(pk=targetUser_id)

      # 削除後も「すべての権限」を持つユーザーが1人以上残るか確認
      has_other_approver = UserModel.objects.filter(
        ~Q(pk=targetUser.id),
        entity=targetUser.entity,
        canApproveAll=True
      ).exists()

      if not has_other_approver:
        messages.error(request, "退会前に、他のユーザーに「すべての権限」を付与してください。")
        return TemplateResponse(request, "accounts/seller/settings.html")

      # データ削除後の処理のためにデータ退避
      request.session['savedData'] = {
        'type2': loginUser.type2,
        'target': 'user',
        'MeOrOther': 'me',
        'loginPersonname': loginUser.personname,
        'loginUserEmail': loginUser.email,
        'targetPersonname': targetUser.personname,
        'targetEntityname': targetUser.entity.entityname,
      }

      savedData = request.session.get('savedData',{})
      if form_user.is_valid():

        selectedValue = form_user.cleaned_data.get('userReason_radio')
        if selectedValue == 'other':
          print(f'pass2 after if form.is_valid==True in AccountDeleteView_seller')
          reason = form_user.cleaned_data['reason_comment']
        else:
          reason = dict(form_user.fields['userReason_radio'].choices).get(selectedValue)
        print(f'reason={reason} in AccountDeleteView_seller')
        
        message = form_user.cleaned_data['message']

      else:
        # 入力値にエラーがあった場合の処理（必要に応じて）
        print(form_user.errors)
        if loginUser.type2 == 1:
          return TemplateResponse(request,
            'accounts/seller/accountDelete_indiv.html', {'form_user': form_user})
        if loginUser.type2 == 2:
          return TemplateResponse(request,
            'accounts/seller/accountDelete_corp.html', {'form_user': form_user, })

      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        # ユーザー・アカウント削除前に履歴をとる
        AccountHistory.objects.create(
          type1=targetUser.type1, type2=targetUser.type2,
          event_type=EventChoices.WITHDRAWN, 
          email_backup=targetUser.email, 
          personname_backup=targetUser.personname,
          entityname_backup=targetUser.entity.entityname,
          operator_type1=2, # 処理者がゲストを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,
          reason=reason, message=message)

        targetUser.delete()
     
      transaction.on_commit(
        lambda: utils.sendEmail_common(
          'accounts/seller/mail/accountDeleteDone', '',
          [savedData.get('loginUserEmail')], {})
      )

      messages.add_message(request, messages.SUCCESS,
        savedData.get('targetPersonname') + "さんの退会処理が完了しました。") 

      response = render(request, 
        "accounts/seller/accountDeleteDone.html", {})

      # レンダリングが終わった後にログアウト処理を行う
      if targetUser_id == loginUser.id:
        logout(request)

      return response


    if 'ToDeleteOther' in btnAction:

      """ エンティティは削除せず、ユーザーだけ削除する場合（from accountDelete_corp.html） """
      """ 法人登録で他メンバーを抹消する場合（targetUser≠loginUser） """

      print(f'pass0 if ToDeleteOther in AccountDeleteView_seller')

      loginUser = UserModel.objects.get(email=self.request.user)

      token_targetUser_id = btnAction.split('|')[1]
      targetUser_id = signing.loads(
        token_targetUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      targetUser = UserModel.objects.get(pk=targetUser_id)

      # ユーザー退会により権限者が不在とならないようにする
      if UserModel.objects.filter(
        ~Q(pk=targetUser.id), entity=targetUser.entity, canApproveAll=True).exists() == False:
        messages.add_message(request, messages.ERROR,
          "退会前に、他のユーザーに「すべての権限」を付与してください。")
        
        return TemplateResponse(request, 'accounts/seller/settings.html')


      request.session['savedData'] = {
        'type2': loginUser.type2,
        'target': 'user',
        'MeOrOther': 'other',
        'loginPersonname': loginUser.personname,
        'loginUserEmail': loginUser.email,
        'targetPersonname': targetUser.personname,
        'targetEntityname': targetUser.entity.entityname,
      }
      savedData = request.session.get('savedData',{})

      # トランザクション開始（DB操作の整合性を保証）
      with transaction.atomic():

        # ユーザー・アカウント削除前に履歴をとる
        AccountHistory.objects.create(
          type1=targetUser.type1, type2=targetUser.type2,
          event_type=EventChoices.WITHDRAWN,
          email_backup=targetUser.email, 
          personname_backup=targetUser.personname,
          entityname_backup=targetUser.entity.entityname,
          operator_type1=2, # 処理者がゲストを示す
          operator_backup=loginUser.personname + "/" + loginUser.email,)

        targetUser.delete()
      
      transaction.on_commit(
        # 登録抹消したことを処理者に伝える
        lambda: utils.sendEmail_common(
          'accounts/seller/mail/accountDeleteDone', '',
          [savedData.get('loginUserEmail')], {})
      )

      messages.add_message(request, messages.SUCCESS,
        savedData.get('targetPersonname') + "さんの退会処理が完了しました。") 

      #return HttpResponseRedirect(
      #  reverse_lazy('accounts:accountDelete_seller'))

      return render(request, "accounts/seller/accountDeleteDone.html", {})


    print(f'pass どのボタンアクションにも該当せず！ in AccountDeleteView_seller')


""" ① mypageから「ユーザーごとの権限」を確認・編集する """
""" ② ユーザー追加時の権限設定の対応（def postでの対応） """
class PermissionSetsView_buyer(LoginRequiredMixin, generic.View):

  login_url = '/accounts/login_buyer/'
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=loginUser.entity_id)
    print(f'loginUser.id={loginUser.id}')
    print(f'loginUser.entity_id={loginUser.entity_id}')

    #entityUsers = entity.entity_users.all()
    entityUsers = UserModel.objects.filter(
      Q(entity=entity) & (Q(status=3) | Q(status=-3)))
    # 既にユーザー追加が承認・否認されたデータを抽出

    context = {
      'loginUser': loginUser,
      'entity': entity,
      'entityUsers': entityUsers,
    }
    return TemplateResponse(request, 'accounts/buyer/permissionList.html', context)


  def post(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体


    """ permmisionUpdata.htmlにおける「編集終わり」の後の処理 """
    next1 = self.request.POST.get('next1', None)
    if next1 != None:
      print(f'next1={next1}')
      print(f'self.timeout_seconds={self.timeout_seconds}')
      if next1.find('Edit') >=0: # リストで選択されたユーザーの設定を表示する


        
        #print('--- デバッグ情報 ---')
        #print('POST時 SECRET_KEY先頭10文字:', settings.SECRET_KEY[:10])
        #print('POST時 USER_SELECT_SALT:', repr(USER_SELECT_SALT))
#
        ## 届いたトークンを、今の設定で再生成したトークンと比較（または復号テスト）
        #try:
        #    print('saltあり復号テスト:', loads(token, salt=USER_SELECT_SALT))
        #except Exception as e:
        #    print('saltあり復号失敗:', type(e), e)
#
        #try:
        #    print('saltなし復号テスト:', loads(token))
        #except Exception as e:
        #    print('saltなし復号失敗:', type(e), e)
        #print('--------------------')  


        try:
          # 1. 最大1回だけ分割し、トークン内の「_」による分断を防ぐ
          _, token = next1.split('|', 1)

          print(f'抽出されたtoken = {token}')

          # 2. saltあり・なしのどちらで作られたトークンか判定する
          for s in [USER_SELECT_SALT, ENTITY_SELECT_SALT,None]:
            try:
                val = signing.loads(token, salt=s)
                print(f'【成功】salt={repr(s)} で復号できました -> 値={val}')
            except Exception as e:
                print(f'【失敗】salt={repr(s)} -> {type(e).__name__}: {e}')

          # 3. 本来の復号処理
          editedUser_id = signing.loads(
            token,
            salt=USER_SELECT_SALT,
            max_age=self.timeout_seconds
          )
          # 2. dumps() と同じ salt を指定して復号する
          editedUser_id = signing.loads(
            token,
            salt=USER_SELECT_SALT,
            max_age=self.timeout_seconds
          )
        except SignatureExpired as e:
            print(f'【期限切れ】SignatureExpired: {e}')
            messages.error(request, 'セッションの有効期限が切れました。再度選択してください。')
            return redirect('accounts:permissionSets_buyer')
        except BadSignature as e:
            print(f'【署名不一致】BadSignature: {e}')
            messages.error(request, '不正なリクエストです（署名不一致）。')
            return redirect('accounts:permissionSets_buyer')
        except ValueError as e:
            print(f'【形式エラー】ValueError: {e}')
            messages.error(request, '不正なデータ形式です。')
            return redirect('accounts:permissionSets_buyer')


        editedUser = UserModel.objects.get(pk=editedUser_id)

        init_dict = {
        } # テンプレートでは「editedUser」の情報を基にJavaScriptでトグルを操作
        context = {
          'editedUser': editedUser,
          'form': PermissionUpdateForm_buyer(initial=init_dict),
        }
        return TemplateResponse(request, 'accounts/buyer/permissionUpdate.html', context)


    next2 = self.request.POST.get('next2', None)

    if next2 != None:

      " 下記２パターンに対応 "
      " ① PermissionSet：マイページからの権限変更 "
      " ② PermissionSetWhenJoining：ユーザー追加時の権限設定 "

      if next2.find('PermissionSet') >= 0: # ①②共通

        token_editedUser_id = next2.split('|')[1]
        editedUser_id = signing.loads(
          token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        editedUser = UserModel.objects.get(editedUser_id)

        loginUser = UserModel.objects.get(email=self.request.user)

        char_canApproveAll = self.request.POST.get('canApproveAll', None)
        char_canApproveChg = self.request.POST.get('canApproveChg', None)
        char_canApproveQpay = self.request.POST.get('canApproveQpay', None)


        if next2.find('WhenJoining') >= 0: # 新規ユーザー追加のとき

          cnt_canApproveAll = UserModel.objects.filter(
            entity=editedUser.entity, is_active=True, canApproveAll=True).count()

          # 唯一の権限者の権限を無くそうとしたときはエラー
          # マイページから来たときと条件が異なることに留意
          if cnt_canApproveAll == 0 and \
            editedUser.canApproveAll == False:

              messages.add_message(self.request,
                messages.ERROR, '「すべての権限」を一人以上に付与してください。') 
        
              context = {
                'editedUser': editedUser,
                'form': PermissionUpdateForm_buyer(),
              }
              return TemplateResponse(request, 'accounts/buyer/permissionUpdate.html', context)


          if char_canApproveAll == "True":
            editedUser.canApproveAll = True
          else: editedUser.canApproveAll = False

          if char_canApproveChg == "True":
            editedUser.canApproveChg = True
            print(f'pass1 canApproveChg={char_canApproveChg}')
          else:
            editedUser.canApproveChg = False
            print(f'pass2 canApproveChg={char_canApproveChg}')


          if char_canApproveQpay == "True":
            editedUser.canApproveQpay = True
          else: editedUser.canApproveQpay = False

          editedUser.save()

          return HttpResponseRedirect(
            reverse_lazy(
              'accounts:userAdd_buyer',
              kwargs={'token': signing.dumps(editedUser.id, salt=USER_SELECT_SALT)})) 


        else:
          """ マイページの設定画面からの場合（from settings.html） """

          cnt_canApproveAll = UserModel.objects.filter(
            entity=editedUser.entity, is_active=True, canApproveAll=True).count()

          # 唯一の権限者の権限を無くそうとしたときはエラー
          # ユーザー参加時の場合と条件が異なることに留意
          if editedUser.canApproveAll == True and cnt_canApproveAll == 1:
            if char_canApproveAll != "True":
              messages.add_message(self.request,
                messages.ERROR, '「すべての権限」を一人以上に付与してください。') 
        
              context = {
                'editedUser': editedUser,
                'form': PermissionUpdateForm_buyer(),
              }
              return TemplateResponse(request, 'accounts/buyer/permissionUpdate.html', context)


          if char_canApproveAll == "True":
            editedUser.canApproveAll = True
          else: editedUser.canApproveAll = False

          if char_canApproveChg == "True":
            editedUser.canApproveChg = True
            print(f'pass1 canApproveChg={char_canApproveChg}')
          else:
            editedUser.canApproveChg = False
            print(f'pass2 canApproveChg={char_canApproveChg}')


          if char_canApproveQpay == "True":
            editedUser.canApproveQpay = True
          else: editedUser.canApproveQpay = False

          editedUser.save()

          entity = LegalEntity.objects.get(pk=editedUser.entity_id)
          entityUsers = entity.entity_users.all()

          context = {
            'loginUser': loginUser,  # 承認・変更の権限があるかを確認
            'entityUsers': entityUsers,
          }
          return TemplateResponse(request, 'accounts/buyer/permissionList.html', context)



""" mypageから「ユーザーごとの権限」を確認・編集する """
class PermissionSetsView_seller(LoginRequiredMixin, generic.View):

  login_url = '/accounts/login_seller/'
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=loginUser.entity_id)
    print(f'loginUser.id={loginUser.id}')
    print(f'loginUser.entity_id={loginUser.entity_id}')
    #entityUsers = entity.entity_users.all()
    entityUsers = UserModel.objects.filter(
      Q(entity=entity) & (Q(status=3) | Q(status=-3)))
    # 既にユーザー追加が承認・否認されたデータを抽出

    context = {
      'loginUser': loginUser,
      'entity': entity,
      'entityUsers': entityUsers,
    }
    return TemplateResponse(request, 'accounts/seller/permissionList.html', context)


  def post(self, request):  #selfはメソッドを呼んだインスタンス自体

    next1 = self.request.POST.get('next1', None)

    if next1 != None:

      if next1.find('Edit') >=0: # リストで選択されたユーザーの設定を表示する

        token_editedUser_id = next1.split('|')[1]
        editedUser_id = signing.loads(
          token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        editedUser = UserModel.objects.get(pk=editedUser_id)

        char_canApproveAll = editedUser.canApproveAll
        char_canApproveChg = editedUser.canApproveChg
        char_canApproveQpay = editedUser.canApproveQpay

        init_dict = {
        } # テンプレートでは「editedUser」の情報を基にJavaScriptでトグルを操作
        context = {
          'editedUser': editedUser,
          'form': PermissionUpdateForm_seller(initial=init_dict),
        }
        return TemplateResponse(request, 'accounts/seller/permissionUpdate.html', context)


    next2 = self.request.POST.get('next2', None)
    form = PermissionUpdateForm_seller(self.request.POST)
    form.is_valid() # canApproveAll=Trueの人が一人はいるかバリデーションする

    if next2 != None:

      if next2.find('PermissionSet') >= 0: # 選択されたユーザーの設定を更新

        token_editedUser_id = next2.split('|')[1]
        editedUser_id = signing.loads(
          token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        editedUser = UserModel.objects.get(pk=editedUser_id)

        char_canApproveAll = self.request.POST.get('canApproveAll', None)
        char_canApproveChg = self.request.POST.get('canApproveChg', None)
        char_canApproveQpay = self.request.POST.get('canApproveQpay', None)

        """ 「canApproveAll==True」の権限者を一人は残すようにする """
        cnt_canApproveAll = UserModel.objects.filter(entity=editedUser.entity, canApproveAll=True).count()

        if editedUser.canApproveAll == True and cnt_canApproveAll == 1:
          if char_canApproveAll != "True":
            messages.add_message(self.request,
              messages.WARNING, 'すべてに権限を持つ管理者が一人は必要です。') 

            context = {
              'editedUser': editedUser,
              'form': PermissionUpdateForm_seller(),
            }
            return TemplateResponse(request, 'accounts/seller/permissionUpdate.html', context)


        if char_canApproveAll == "True":
          editedUser.canApproveAll = True
        else: editedUser.canApproveAll = False

        if char_canApproveChg == "True":
          editedUser.canApproveChg = True
        else: editedUser.canApproveChg = False

        if char_canApproveQpay == "True":
          editedUser.canApproveQpay = True
        else: editedUser.canApproveQpay = False

        editedUser.save()

        loginUser = UserModel.objects.get(email=self.request.user)

        if next2.find('WhenJoining') == -1: # 通常の権限変更の場合
        
          entity = LegalEntity.objects.get(pk=editedUser.entity_id)
          entityUsers = entity.entity_users.all()

          context = {
            'loginUser': loginUser,
            'entityUsers': entityUsers,
          }
          return TemplateResponse(request, 'accounts/seller/permissionList.html', context)

        else:  # ユーザー参加承認時の権限設定の場合
    
          return HttpResponseRedirect(
            reverse_lazy('accounts:userAdd_seller', kwargs={'applyUser_id': editedUser.id}))



""" mypageから「ユーザーごとの権限」を確認・編集する """
class PermissionSetsView_admin(LoginRequiredMixin, generic.View):

  login_url = '/accounts/login_admin/'
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    loginUser = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=loginUser.entity_id)
    print(f'loginUser.id={loginUser.id}')
    print(f'loginUser.entity_id={loginUser.entity_id}')

    #entityUsers = entity.entity_users.all()
    entityUsers = UserModel.objects.filter(
      Q(entity=entity), (Q(status=3) | Q(status=-3)))
    # ユーザー追加のステータスが承認・否認のものを抽出

    context = {
      'loginUser': loginUser,
      'entity': entity,
      'entityUsers': entityUsers,
    }
    return TemplateResponse(request, 'accounts/admin/permissionList.html', context)


  def post(self, request):  #selfはメソッドを呼んだインスタンス自体

    next1 = self.request.POST.get('next1', None)

    if next1 != None:

      if next1.find('Edit') >=0: # リストで選択されたユーザーの設定を表示する

        token_editedUser_id = next1.split('|')[1]
        editedUser_id = signing.loads(
          token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        editedUser = UserModel.objects.get(pk=editedUser_id)

        char_canApproveAll = editedUser.canApproveAll
        char_canApproveChg = editedUser.canApproveChg
        char_canApproveQpay = editedUser.canApproveQpay

        init_dict = {
        }
        context = {
          'editedUser': editedUser,
          'form': PermissionUpdateForm_admin(initial=init_dict),
        }
        return TemplateResponse(request, 'accounts/admin/permissionUpdate.html', context)


    next2 = self.request.POST.get('next2', None)
    form = PermissionUpdateForm_admin(self.request.POST)
    form.is_valid() # canApproveAll=Trueの人が一人はいるかバリデーションする

    if next2 != None:

      if next2.find('PermissionSet') >= 0: # 選択されたユーザーの設定を更新
        print(f'pass1 next2={next2} if next2.find(PermissionSet) def post in PermissionSettinsView_admin')

        token_editedUser_id = next2.split('|')[1]
        editedUser_id = signing.loads(
          token_editedUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        editedUser = UserModel.objects.get(pk=editedUser_id)
        print(f'editedUser={editedUser} in PermissionSetsView_admin')

        char_canApproveAll = self.request.POST.get('canApproveAll', None)
        char_canApproveChg = self.request.POST.get('canApproveChg', None)
        char_canApproveQpay = self.request.POST.get('canApproveQpay', None)

        """ 「すべて」権限者を一人は残すようにする """
        cnt_canApproveAll = UserModel.objects.filter(
          entity=editedUser.entity, canApproveAll=True).count()

        if editedUser.canApproveAll == True and cnt_canApproveAll == 1:
          if char_canApproveAll != "True":
            message = "「すべて」の権限者が一人は必要です。"
            messages.add_message(self.request, messages.WARNING, message) 

            context = {
              'editedUser': editedUser,
              'form': PermissionUpdateForm_admin(),
            }
            return TemplateResponse(request, 'accounts/admin/permissionUpdate.html', context)

        if char_canApproveAll == "True":
          editedUser.canApproveAll = True
        else: editedUser.canApproveAll = False

        if char_canApproveChg == "True":
          editedUser.canApproveChg = True
          print(f'pass3 canApproveChg=True')
        else:
          editedUser.canApproveChg = False
          print(f'pass4 canApproveChg=False')


        if char_canApproveQpay == "True":
          editedUser.canApproveQpay = True
        else: editedUser.canApproveQpay = False

        editedUser.save()

        loginUser = UserModel.objects.get(email=self.request.user)
        if next2.find('WhenJoining') == -1: # 通常の権限変更の場合
    
          entity = LegalEntity.objects.get(pk=editedUser.entity_id)
          entityUsers = entity.entity_users.all()

          context = {
            'loginUser': loginUser,
            'entityUsers': entityUsers,
          }
          return TemplateResponse(request, 'accounts/admin/permissionList.html', context)


        else: # ユーザーの参加承認における権限設定

          return HttpResponseRedirect(
            reverse_lazy('accounts:buyUserAdd_admin', kwargs={'applyUser_id': editedUser.id}))



"""ログインした後に呼ばれるビュー"""
class MyPageView_admin(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_admin/'
  model = CustomUser
  template_name = "accounts/admin/mypage.html"
  
  def get(self, request, *args, **kwargs):
    if request.method != "GET":
      return HttpResponseNotAllowed("GET")

    loginUser_id = self.request.session['adminUser_id']  
    loginUser = UserModel.objects.get(pk= loginUser_id)

    # 「URLパラメーターがある場合」と「ない場合（ログインから）」に分ける   
    #try:
    #  user = UserModel.objects.get(pk=self.kwargs['user_id'])
    #except:
    #  print(f'request.user={request.user} def get in MyPageView_admin')
    #  user = UserModel.objects.get(email=self.request.user) 
  
    if loginUser.type1 != 3:

      if loginUser.type1 == 1:
        message = "パートナーで登録されています。パートナーでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return HttpResponseRedirect(reverse('accounts:login', 1))

      if loginUser.type1 == 2:
        message = "ゲストで登録されています。ゲストでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return HttpResponseRedirect(reverse('accounts:login', 2))


    # ①前払い未処理の件数を抽出
    if loginUser.canApproveAll == True or loginUser.canApproveQpay == True:
      cnt_toBePayed_qpay = QpayTx.objects.filter(
        Q(txStatus=3) | Q(txStatus=-5)).count()
      
    else: cnt_toBePayed_qpay = 0

    print(f'cnt_toBePayed_qpay={cnt_toBePayed_qpay} in MyPageView_admin')
  
    
    # パートナーからのユーザー追加の承認依頼の件数を抽出
    if loginUser.canApproveAll == True or loginUser.canApproveChg == True:
      cnt_toBeApproved_add = UserModel.objects.filter(
        Q(type1=1) & (Q(status=1) | Q(status=-3))).count()
    else: cnt_toBeApproved_add = 0
    print(f'cnt_toBeApproved_add={cnt_toBeApproved_add}')

    # 会社情報更新の申請中（status=1）の件数を抽出
    if loginUser.canApproveAll == True or loginUser.canApproveChg == True:
      cnt_toBeApproved_info = CorpInfo.objects.filter(status=1).count()
    else: cnt_toBeApproved_info = 0

    return TemplateResponse(
      request, "accounts/admin/mypage.html", 
      {
        "loginUser": loginUser,
        "cnt_toBePayed_qpay": cnt_toBePayed_qpay,
        "cnt_toBeApproved_add": cnt_toBeApproved_add,
        "cnt_toBeApproved_info": cnt_toBeApproved_info,
      }) 



"""ログインした後に呼ばれるビュー"""
class MyPageView_buyer(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_buyer/'
  model = CustomUser
  template_name = "accounts/buyer/mypage.html"
  
  def get(self, request, *args, **kwargs):

    if request.method != "GET":
      return HttpResponseNotAllowed("GET")

    # 「URLパラメーターがある場合」と「ない場合（ログインから）」に分ける   
    if 'token_user_id' in self.kwargs:

      token_user_id = self.kwargs.get('token_user_id')
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      loginUser = UserModel.objects.get(pk=user_id)

    else:
      if self.request.user.is_authenticated:
        loginUser = UserModel.objects.get(email=self.request.user) 
      else:
        print(f'ログイン出来てません。 def get in MyPageView_buyer')

    print(f'request.user={self.request.user} def get in MyPageView_buyer')
    if loginUser.type1 != 1:

      if loginUser.type1 == 2:
        message = "ゲストで登録されています。ゲストでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return TemplateResponse(request, "accounts/seller/login.html", {'form':MyLoginForm})

      if loginUser.type1 == 3:
        message = "スタッフで登録されています。スタッフでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return TemplateResponse(request, "accounts/admin/login.html", {'form':MyLoginForm})


    " 前払いの「承認待ち」のデータの件数を抽出 "
    if loginUser.canApproveAll == True or loginUser.canApproveQpay == True:

      cnt_toBeApproved_qpay = QpayTx.objects.filter(
        Q(buyEntity=loginUser.entity)
        & (Q(txStatus=1) | Q(txStatus=-3) | Q(txStatus=4))).count()
      
    else: cnt_toBeApproved_qpay = 0

    # ユーザー追加の「承認待ち」「否認」のデータの件数を抽出
    if loginUser.canApproveAll == True or loginUser.canApproveChg == True:
      cnt_toBeApproved_add = UserModel.objects.filter(
        Q(entity=loginUser.entity)
        & (Q(status=1) | Q(status=-3))).count()
      
    else: cnt_toBeApproved_add = 0

    # 会社情報の申請に「差戻」があった場合にフラグを立てる
    flag_sendback = 0
    if loginUser.canApproveAll == True or loginUser.canApproveChg == True:
      if CorpInfo.objects.filter(
        applyEntity=loginUser.entity, status=2).exists():
        flag_sendback = 1

    print(f'cnt_toBeApproved_qpay = {cnt_toBeApproved_qpay} in get of MypageView_buyer')
    print(f'cnt_toBeApproved_add = {cnt_toBeApproved_add} in get of MypageView_buyer')
    print(f'flag_sendback = {flag_sendback} in get of MypageView_buyer')

    " 今月、どのくらい前払いされた件数・金額がるかを表示するため "
    firstOfThisMonth = date.today().replace(day=1)
    firstOfNextMonth = firstOfThisMonth + relativedelta(months=+1)

    query_tx = QpayTx.objects.filter(
      buyEntity=loginUser.entity,
      txStatus__gte = 5,
      advanced_at__gte = firstOfThisMonth,
      advanced_at__lt = firstOfNextMonth)

    cnt_advanced = query_tx.count
    paybacked_at = (date.today() + relativedelta(months=+1)).replace(day=7)
    totalAdvanceAmount = query_tx.aggregate(Sum('advance_amount'))

    return TemplateResponse(
      request, "accounts/buyer/mypage.html",
      {
        'loginUser': loginUser,
        #'buyEntity': buyEntity,
        'cnt_advanced': cnt_advanced, # 前払いされた件数
        'totalAdvancedAmount': totalAdvanceAmount,
        'paybacked_at': paybacked_at,
        'cnt_toBeApproved_qpay': cnt_toBeApproved_qpay, 
        'cnt_toBeApproved_add': cnt_toBeApproved_add,
        'flag_sendback': flag_sendback,
      }
    ) 


"""ログインした後に呼ばれるビュー"""
class MyPageView_seller(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_seller/'
  model = CustomUser
  template_name = "accounts/seller/mypage.html"
  
  def get(self, request, *args, **kwargs):

    if request.method != "GET":
      return HttpResponseNotAllowed("GET")

    # 後者の場合は、request.userがAdminから切り替わっていない場合がある！
    # 前のページの情報は認識できないのか？  

    # 「URLパラメーターがある場合」と「ない場合（ログインから）」に分ける   
    try:
      token_user_id = self.kwargs.get('token_user_id')
      user_id = signing.loads(
        token_user_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
      loginUser = UserModel.objects.get(pk=user_id)

    except:
      print(f'request.user={request.user} def get in MyPageView_seller')
      loginUser = UserModel.objects.get(email=self.request.user) 

    if loginUser.type1 != 2:

      if loginUser.type1 == 1:
        message = "パートナーで登録されています。パートナーでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return TemplateResponse(request, "accounts/buyer/login.html", {'form':MyLoginForm})

      if loginUser.type1 == 3:
        message = "スタッフで登録されています。スタッフでログインして下さい。"
        messages.add_message(request, messages.INFO, message) 
        logout(request)
        return TemplateResponse(request, "accounts/admin/login.html", {'form':MyLoginForm})

    " 前払いの「承認待ち」のデータの件数を抽出 "
    if loginUser.canApproveAll == True or loginUser.canApproveQpay == True:

      cnt_toBeReapplied_qpay = QpayTx.objects.filter(
        Q(sellEntity=loginUser.entity) & Q(txStatus=2)).count()
      
    else: cnt_toBeReapplied_qpay = 0
    print(f'loginUser.Entity={loginUser.entity}')
    print(f'cnt_toBeReapplied_qpay={cnt_toBeReapplied_qpay}')

    txs = QpayTx.objects.filter(Q(sellEntity=loginUser.entity))
    for tx in txs:
      print(f'tx.txStatus={tx.txStatus}')

    # ユーザー追加の未処理（承認待ち）データを抽出
    if loginUser.canApproveAll == True or loginUser.canApproveChg == True:
      cnt_toBeApproved_add = UserModel.objects.filter(
        Q(entity=loginUser.entity)
        & (Q(status=1) | Q(status=-3))).count()
    else: cnt_toBeApproved_add = 0

    return TemplateResponse(
      request, "accounts/seller/mypage.html",
      {
        'loginUser': loginUser,
        #'sellEntity': sellEntity,
        'cnt_toBeApproved_add': cnt_toBeApproved_add,
        'cnt_toBeReapplied_qpay': cnt_toBeReapplied_qpay,
      }
    ) 



""" ゲストがメールにあるリンクから口座登録する場合に利用するビュー """
class BankAccountCreateView_before(LoginRequiredMixin, generic.TemplateView):

  login_url = '/accounts/login_seller/'
  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*24)

  def get(self, request, *args, **kwargs):
      
    token = self.kwargs.get('token')  #kwargsはdict型
    print(f'token={token} def get in class BankAccountCreateView_before')
    
    try:
      tx_id = signing.loads(
        token, salt=TX_SELECT_SALT, max_age=self.timeout_seconds)
      print(f'tx_id={tx_id}, def get in class BankAccountCreateView_before')

    except SignatureExpired:
      return HttpResponseBadRequest()

    except BadSignature:  # tokenが間違っている場合
      return HttpResponseBadRequest()

    return HttpResponseRedirect(reverse('accounts:bankAccountCreate', kwargs={'tx_id': tx_id}))
  

class BankAccountCreateView(LoginRequiredMixin, generic.CreateView):

  login_url = '/accounts/login_seller/'
  model = BankAccount
  #form_class = BankSelectForm
  #template_name='accounts/seller/bankAccountCreate1.html'
  dict_banks =utils.MakeBanksDict()
  dict_bankCode_branches = utils.MakeBanksBranchesDict()

  def get(self, request, *args, **kwargs):

    print(f'self.request.user={self.request.user}')
    sellUser = UserModel.objects.get(email=self.request.user) 

    init_dict = {}

    # ★★ 250721 MyPageから設定するときはエンティティを選べるようにする
    # settings_sellerから呼ばれた後の対応ができていない

    # tx_idが指定されているかで処理を分ける
    # tx_idを指定する意味は下記2つ
    # ①パートナーが前払いの承認時に口座未設定のことを認識すること
    # ②ユーザーが複数ゲストに参加可能とした場合にゲストを特定しなくて済む

    token = self.kwargs.get('token') # メール経由でくる場合
    token_tx_id = self.kwargs.get('token_tx_id')  #マイページ経由でくる場合

    if token:

      try:
        tx_id = signing.loads(
          token, salt=TX_SELECT_SALT, max_age=self.timeout_seconds)
      except SignatureExpired:
        return HttpResponseBadRequest("時間切れです")
      except BadSignature:
        return HttpResponseBadRequest("不正なリクエストです")

    elif token_tx_id:
      tx_id = signing.loads(
        token_tx_id, salt=TX_SELECT_SALT, max_age=self.timeout_seconds
      )
    else:
      # ケース2: tokenもtoken_tx_idも渡されなかった場合
      return HttpResponseBadRequest("不正なリクエストです")
    
    tx = QpayTx.objects.get(pk=tx_id)
    sellEntity = LegalEntity.objects.get(pk=tx.sellEntity_id)

    print(f'pass1 def get in BankAccountV')
    if BankAccount.objects.filter(entity=sellEntity).exists(): # 受取口座が設定済みの場合

      cnt = BankAccount.objects.filter(entity=sellEntity).count()
      print(f'bankaccount count = {cnt}')
      print(f'pass2 def get in BankAccountV')
      ba = BankAccount.objects.get(entity=sellEntity)
      print(f'ba.bankCode={ba.bankCode}')
      print(f'ba.bankName={ba.bankName}')
      print(f'ba.branchCode={ba.branchCode}')
      print(f'ba.branchName={ba.branchName}')

      context = {
        'sellUser': sellUser,
        'sellEntity': sellEntity,
        'ba': ba,
      }
      # 既存口座を表示のうえ、新しい口座を設定を選択する画面をレンダリング
      return render(request, 'accounts/seller/bankAccountCreate1.html', context)

    else:
    # entity.bankAccount_flag == 0のとき（受取口座が未設定の場合）

      context = {
        'flag_step': 1,
        'sellUser': sellUser,
        'sellEntity': sellEntity,

        'form_bankSelect' : BankSelectForm(),
        'json_banks': json.dumps(self.dict_banks),
        'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
      }

      return render(request, 'accounts/seller/bankAccountCreate2.html', context)
      

  def post(self, request, *args, **kwargs):

    # 既に口座設定済みの方の処理
    WhichAccount = self.request.POST.get('WhichAccount', '')
    if WhichAccount:

      if WhichAccount.find('ThisAccount') >= 0:
        print(f'pass1 WhichAccount={WhichAccount}')
        return HttpResponseRedirect(reverse_lazy('accounts:mypage_seller'))
      

      if WhichAccount.find('NewAccount') >= 0:
      
        print(f'pass2 別の口座設定 WhichAccount={WhichAccount} post in BankAccountCreateView')

        token_sellUser_id = WhichAccount.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id) 

        token_sellEntity_id = WhichAccount.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        context = {
          'flag_step': 1,
          'sellUser': sellUser,
          'sellEntity': sellEntity,

          'form_bankSelect' : BankSelectForm(),
          'json_banks': json.dumps(self.dict_banks),
          'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
        }
        return render(request, "accounts/seller/bankAccountCreate2.html", context)


    # 検索ボタン（金融機関 or 支店）を押したときの処理。条件にマッチするデータ（辞書型）を返す
    search = self.request.POST.get('name_Search', '')
    print(f'search={search}')
  
    if search != None:

      if search.find('BankSearch') >= 0 or search.find('BranchSearch') >= 0:

        token_sellUser_id = search.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id) 

        token_sellEntity_id = search.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        bankSearchInput = self.request.POST['name_bankSearchInput']
        branchSearchInput = self.request.POST.get('name_branchSearchInput', None)
        bankCode = self.request.POST.get('bankSelect')
        branchCode = self.request.POST.get('branchSelect')

        dict_MatchedBank = {}; choices_bank = None
        #print(f'pass0 dict_MatchedBank={dict_MatchedBank}')
        if bankSearchInput != "":
          dict_MatchedBank = utils.BankSearch(bankSearchInput)
          choices_bank = [('', '金融機関を選択してください')] + [
            (code, f'{code} {name}') for code, name in dict_MatchedBank.items()]
          #print(f'pass1 dict_MatchedBank={dict_MatchedBank}')
        else:
          messages.add_message(request, messages.WARNING, "キーワードが設定されていません。")

        dict_MatchedBranch = {}; choices_branch = None
        if bankCode and bankCode != "":        
          dict_MatchedBranch = utils.BranchSearch(bankCode, branchSearchInput)
          choices_branch = [('', '支店を選択してください')] + [
            (code, f'{code} {name}') for code, name in dict_MatchedBranch.items()]
        else:
          messages.add_message(request, messages.WARNING, "金融機関と支店を選択してください。")
 
        init_dict = {
          'bankSelect': bankCode,
          'branchSelect': branchCode,
        }
        form_bankSelect = BankSelectForm(initial=init_dict)

        if choices_bank: form_bankSelect.fields['bankSelect'].choices = choices_bank
        if choices_branch: form_bankSelect.fields['branchSelect'].choices = choices_branch

        context = {
          "flag_step": 1,
          'sellUser': sellUser,
          'sellEntity': sellEntity,

          'form_bankSelect': form_bankSelect,
          #'bankCode': bankCode,
          #'bankCode': self.request.POST.get('bankCode', None),
          'bankSearchInput': bankSearchInput,
          'branchSearchInput': branchSearchInput,
          'dict_MatchedBank': dict_MatchedBank,
          'dict_MatchedBranch': dict_MatchedBranch,
          'json_banks': json.dumps(self.dict_banks),
          'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
        }
        return  TemplateResponse(self.request, "accounts/seller/bankAccountCreate2.html", context)


    next = self.request.POST.get('next', '')   # POST.getはミドルウェア機能 
    if next:

      if next.find('ToInputAccount') >= 0: # 口座名義・番号を入力する処理

        token_sellUser_id = next.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id)

        token_sellEntity_id = next.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        form_bankSelect = BankSelectForm(self.request.POST)
        print(f'self.request.POST={self.request.POST}')

        #bankCode = self.request.POST.get('bankSelect-bankSelect')
        #branchCode = self.request.POST.get('bankSelect-branchSelect')
        #print(f'bankSelect-bankSelect={bankCode} bankSelect-branchSelect={branchCode}')

        bankCode = self.request.POST.get('bankSelect')
        branchCode = self.request.POST.get('branchSelect')
        print(f'bankSelect={bankCode} branchSelect={branchCode}')

        if bankCode and bankCode != "":
          dict_MatchedBank = utils.BankSearch(self.request.POST['name_bankSearchInput'])
          choices_bank = [('', '金融機関を選択してください')] + [
            (code, f'{code} {name}') for code, name in dict_MatchedBank.items()
          ]
          form_bankSelect.fields['bankSelect'].choices = choices_bank
          #print(f'dict_MatchedBank={dict_MatchedBank}')
          #print(f'choices_bank={choices_bank}')

        if bankCode and bankCode != "" and \
           branchCode and branchCode != "" :

          branchSearchInput = self.request.POST['name_branchSearchInput']
          dict_MatchedBranch = {}
          dict_MatchedBranch = utils.BranchSearch(bankCode, branchSearchInput)
          choices_branch = [('', '支店を選択してください')] + [
            (code, f'{code} {name}') for code, name in dict_MatchedBranch.items()
          ]
          form_bankSelect.fields['branchSelect'].choices = choices_branch

        print(f'pass0 next=ToInputAccount if form_bankSelect.is_valid')
        if form_bankSelect.is_valid():

          print(f'pass1 next=ToInputAccount if form_bankSelect.is_valid==True')
          cleaned_data = form_bankSelect.cleaned_data
          bankCode = cleaned_data['bankSelect']
          branchCode = cleaned_data['branchSelect']
          
          bankName = utils.BankCodeSearch(bankCode)
          branchName = utils.BranchCodeSearch(bankCode, branchCode)

          print(f'bankCode={bankCode} BankAccountCreateV, post, next==ToInput')
          print(f'branchCode={branchCode} BankAccountCreateV, post, next==ToInput')
          print(f'bankName={bankName} BankAccountCreateV, post, next==ToInput')
          print(f'branchName={branchName} BankAccountCreateV, post, next==ToInput')

          init_dict = {
            'bankCode': bankCode,
            'bankName': bankName,
            'branchCode': branchCode,
            'branchName': branchName,
          }
          form_bankAccount = BankAccountForm(initial=init_dict)

          context = {
            'flag_step': 2,
            'sellUser': sellUser,
            'sellEntity': sellEntity,
            'form_bankAccount': form_bankAccount,
          }
          return render(self.request, "accounts/seller/bankAccountCreate2.html", context)
        
        else:  # 「form_bankSelect.is_valid() == False」のとき

          print(form_bankSelect.errors)

          bankSearchInput = self.request.POST.get('name_bankSearchInput', None)
          dict_MatchedBank = {}
          if bankSearchInput != "":
            dict_MatchedBank = utils.BankSearch(bankSearchInput)

          branchSearchInput = self.request.POST.get('name_branchSearchInput', None)
          dict_MatchedBranch = {}
          if branchSearchInput != "":
            dict_MatchedBranch = utils.BranchSearch(bankCode, branchSearchInput)

          context = {
            'flag_step': 1,
            'sellUser': sellUser,
            'sellEntity': sellEntity,

            'form_bankSelect' : form_bankSelect,
            'bankSearchInput': bankSearchInput,
            'branchSearchInput': branchSearchInput,
            'dict_MatchedBank': dict_MatchedBank,
            'dict_MatchedBranch': dict_MatchedBranch,
            'json_banks': json.dumps(self.dict_banks),
            'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
          }
          return render(self.request, "accounts/seller/bankAccountCreate2.html", context)


      if next.find('ToConfirm') >= 0:

        token_sellUser_id = next.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id) 

        token_sellEntity_id = next.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)
        print(f'next={next}')

        form_bankAccount = BankAccountForm(self.request.POST)

        if form_bankAccount.is_valid():

          context = {
            'flag_step': 3,
            'sellUser': sellUser,
            'sellEntity': sellEntity,
            'form_bankAccount': form_bankAccount,
          }
          return TemplateResponse(request, "accounts/seller/bankAccountCreate2.html", context)

        else:

          context = {
            'flag_step': 2,
            'sellUser': sellUser,
            'sellEntity': sellEntity,
            'form_bankAccount': form_bankAccount,
          }
          return render(request, "accounts/seller/bankAccountCreate2.html", context)


      if next.find('BackToSelect') >= 0:

        token_sellUser_id = next.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id) 

        token_sellEntity_id = next.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        #init_dict = {         
        #  'bankSelect': self.request.POST.get('bankSelect', None),
        #  'branchSelect': self.request.POST.get('branchSelect', None),
        #}

        bankCode = self.request.POST.get('bankCode', None)
        branchCode = self.request.POST.get('branchCode', None)

        init_dict = {
          'bankSelect': bankCode,
          'branchSelect': branchCode,
        }
        print(f'bankCode={bankCode} if next.find(BackToSelect) BankAccountCreageView')
        dict_MatchedBank = utils.BankSearch(bankCode) 
        dict_MatchedBranch = utils.BranchSearch(bankCode, branchCode)

        context = {
          'flag_step': 1,
          'sellUser': sellUser,
          'sellEntity': sellEntity,

          'form_bankSelect' : BankSelectForm(initial=init_dict),
          'dict_MatchedBank': dict_MatchedBank,
          'dict_MatchedBranch': dict_MatchedBranch,
          'json_banks': json.dumps(self.dict_banks),
          'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
        }
        return render(request, 'accounts/seller/bankAccountCreate2.html', context)   


      if next.find('Register') >= 0: # 口座名義・番号を登録する処理

        token_sellUser_id = next.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id)

        token_sellEntity_id = next.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        form_bankAccount = BankAccountForm(self.request.POST)
        
        if form_bankAccount.is_valid():

          ba_tmp = BankAccount()
          ba_tmp = form_bankAccount.save(commit=False)

          try:

            # 既存口座データがある場合の処理
            ba = BankAccount.objects.get(entity=sellEntity)
            ba.bankCode = ba_tmp.bankCode
            ba.bankName = ba_tmp.bankName
            ba.branchCode = ba_tmp.branchCode
            ba.branchName = ba_tmp.branchName
            ba.holderName = ba_tmp.holderName
            ba.accountNumber = ba_tmp.accountNumber
            ba.entity = sellEntity

            ba.save()

            sellEntity.bankAccount_flag = 1 
            sellEntity.bankAccount = ba
            sellEntity.save()

            print(f'ba.bankCode={ba.bankCode} BankAccountCreateV, post, next==register')

          except:

            # 既存口座データがない場合の処理
            # ＝（ba = self.model.objects.get(entity_id=ba_tmp.entity_id)がデータ取得できない場合）
            ba_tmp.entity = sellEntity
            ba_tmp.save()
            sellEntity.bankAccount_flag = 1
            sellEntity.bankAccount = ba_tmp
            sellEntity.save()

            messages.add_message(request, messages.INFO, "受け取り口座は設定されました。") 

          context = {
            'flag_step': 4,  
          }
          return render(self.request, 'accounts/seller/bankAccountCreate2.html', context)
          #return TemplateResponse(request, 'accounts/seller/mypage.html')

        else: #「if form_bankAccount.is_valid() == False」のとき
          
          print(f'form_bankAccount.errors={form_bankAccount.errors}')
          messages.add_message(request, messages.WARNING, "口座情報の入力にエラーがあります。")
          context = {
            'flag_step': 2,
            'form_bankAccount': form_bankAccount,
          } 
          return render(self.request, 'accounts/seller/bankAccountCreate2.html', context)

      """ 口座名義・番号の入力に戻る（flag_step：3 ⇒ 2） """
      if next.find('BackToInput') >= 0:

        token_sellUser_id = next.split('|')[1]
        sellUser_id = signing.loads(
          token_sellUser_id, salt=USER_SELECT_SALT, max_age=self.timeout_seconds)
        sellUser = UserModel.objects.get(pk=sellUser_id)

        token_sellEntity_id = next.split('|')[2]
        sellEntity_id = signing.loads(
          token_sellEntity_id, salt=ENTITY_SELECT_SALT, max_age=self.timeout_seconds)
        sellEntity = LegalEntity.objects.get(pk=sellEntity_id)

        bankCode = self.request.POST.get('bankCode')
        bankName = self.request.POST.get('bankName')
        branchCode = self.request.POST.get('branchCode')
        branchName = self.request.POST.get('branchName')

        init_dict = {
          'bankCode': bankCode,
          'bankName': bankName,
          'branchCode': branchCode,
          'branchName': branchName,
        }
        form_bankAccount = BankAccountForm(initial=init_dict)

        print(f'ここまで来てる（def post if next==back after form.is_valid in class BankAccountCreateView）')
        context = {
          'flag_step': 2,  
          'sellUser': sellUser,
          'sellEntity': sellEntity,
          'form_bankAccount': form_bankAccount,

          'json_banks': json.dumps(self.dict_banks),
          'json_bankCode_branches': json.dumps(self.dict_bankCode_branches),
        }
        return render(self.request, 'accounts/seller/bankAccountCreate2.html', context)
  
    return HttpResponseBadRequest()



"""メインメニューから呼ばれる登録情報変更ビュー"""
class SettingsView_buyer(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_buyer/'

  def get(self, request, *args, **kwargs):

    try:    # 通常ケース（管理画面がログアウトされていないとワークせずエラーケースに）
      buyUser = UserModel.objects.get(email=self.request.user)

      # ユーザー追加の承認依頼の件数を抽出する
      cnt_toBeApproved_add = 0
      if buyUser.canApproveAll == True or buyUser.canApproveChg == True:
        cnt_toBeApproved_add = UserModel.objects.filter(
          Q(entity=buyUser.entity)
          & (Q(status=1) | Q(status=-3))).count()
      else: cnt_toBeApproved_add = 0

      # 会社情報の申請に「差戻」があった場合にフラグを立てる
      flag_sendback = 0
      if buyUser.canApproveAll == True or buyUser.canApproveChg == True:
        if CorpInfo.objects.filter(
          applyEntity=buyUser.entity, status=2).exists():
          flag_sendback = 1
      
      # 確認用
      if CorpInfo.objects.filter(applyEntity=buyUser.entity, status=2).exists():
        corpInfo_tmp = CorpInfo.objects.get(applyEntity=buyUser.entity, status=2)
        print(f'corpInfo_tmp={corpInfo_tmp} status={corpInfo_tmp.status}')

    except UserModel.DoesNotExist:

      # データが存在しない場合の処理
      messages.add_message(request, messages.ERROR, "ユーザーが認識されていません") 
      return HttpResponseRedirect(reverse('accounts:login_buyer'))
    

    context = {
      "cnt_toBeApproved_add": cnt_toBeApproved_add,
      "flag_sendback": flag_sendback,
    }
    return TemplateResponse(request, "accounts/buyer/settings.html", context) 


"""メインメニューから呼ばれる登録情報変更ビュー"""
class SettingsView_seller(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_seller/'

  def get(self, request, *args, **kwargs):

    try:  # 通常ケース（管理画面がログアウトされていないとワークせずエラーケースに）
      loginUser = UserModel.objects.get(email=self.request.user)

      if loginUser.canApproveAll == True or loginUser.canApproveChg == True:

        #TwoWeeksAgo = datetime.datetime.now() - datetime.timedelta(days=14)
        cnt_toBeApproved_add = UserModel.objects.filter(
        Q(entity=loginUser.entity)
        & (Q(status=1) | Q(status=-3))).count()

      else: cnt_toBeApproved_add = 0
      
    except UserModel.DoesNotExist:

      # データが存在しない場合の処理
      messages.add_message(request, messages.ERROR, "ユーザーが認識されていません") 

    context = {
      'loginUser': loginUser,
      'cnt_toBeApproved_add': cnt_toBeApproved_add,
    }
    return TemplateResponse(request, "accounts/seller/settings.html", context) 


"""メインメニューから呼ばれる設定ビュー"""
class SettingsView_admin(LoginRequiredMixin, generic.DetailView):

  login_url = '/accounts/login_admin/'

  def get(self, request, *args, **kwargs):

    try:  # 通常ケース（管理画面がログアウトされていないとワークせずエラーケースに）
      adminUser = UserModel.objects.get(email=self.request.user)
      print(f'request.user={request.user} def get in SettingsView_admin')

      # パートナーからのユーザー追加の承認依頼の件数を抽出する 
      if adminUser.canApproveAll == True or adminUser.canApproveChg == True:
        cnt_toBeApproved_add = UserModel.objects.filter(
          Q(type1=1) & (Q(status=1) | Q(status=-3))).count()
      else: cnt_toBeApproved_add = 0

      # 会社情報の更新申請中（CorpInfo.status=1）の件数を抽出
      if adminUser.canApproveAll == True or adminUser.canApproveChg == True:
        cnt_toBeApproved_info = CorpInfo.objects.filter(status=1).count()
      else: cnt_toBeApproved_info = 0

    except UserModel.DoesNotExist:

      # データが存在しない場合の処理
      messages.add_message(request, messages.ERROR, "ユーザーが認識されていません") 


    context = {
      'adminUser': adminUser,
      'cnt_toBeApproved_add': cnt_toBeApproved_add,
      'cnt_toBeApproved_info': cnt_toBeApproved_info,
    }
    return TemplateResponse(request, "accounts/admin/settings.html", context)




# ★★ 2026/04/29編集開始 ユーザー・エンティティの内容を変更する場合のビュー

class ProfileEditView_buyer(LoginRequiredMixin, generic.UpdateView):

  login_url = '/accounts/login_buyer/'

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    user = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=user.entity_id)

    """ 申請中（status=1）及び申請差戻（status=2）のデータがない場合 """
    if CorpInfo.objects.filter(
      Q(applyEntity=entity) & (Q(status=1) | Q(status=2))).exists() == False:

      init_dict = {
        'entityname' : entity.entityname,
        'representative' : entity.representative,
        'tel_entity' : entity.tel_entity,
            
        'zip_entity' : entity.zip_entity,
        'address1' : entity.address1,
        'address2' : entity.address2,
        'address3' : entity.address3,

        'firstname' : user.firstname,
        'lastname' : user.lastname,
        'firstname_kana' : user.firstname_kana,
        'lastname_kana' : user.lastname_kana,

        'tel_user' : user.tel_user,
        'department' : user.department,
        'title' : user.title,
      }
      context = {
        'flag_status': 0,
        'step_edit': 1,
        #'frWhere': '',
        'form': ProfileEditForm_buyer(initial=init_dict),
      }
      return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)

    print(f'pass0 status=1のデータ有無の判定前')
    """ 既に申請中（status=1）の場合 """
    if CorpInfo.objects.filter(applyEntity=entity, status=1).exists():
      print(f'pass0 status=1のデータ有無の判定後')

      corpInfo = CorpInfo.objects.select_related(
        'applyUser','applyEntity').get(applyEntity=entity, status=1)
      
      init_dict = {
        'entityname' : entity.entityname,
        'representative' : entity.representative,
        'tel_entity' : entity.tel_entity,
            
        'zip_entity' : entity.zip_entity,
        'address1' : entity.address1,
        'address2' : entity.address2,
        'address3' : entity.address3,

        'firstname' : user.firstname,
        'lastname' : user.lastname,
        'firstname_kana' : user.firstname_kana,
        'lastname_kana' : user.lastname_kana,

        'tel_user' : user.tel_user,
        'department' : user.department,
        'title' : user.title,
      }

      context = {
        'flag_status': 1,
        'step_edit': 1,
        #'frWhere': '',
        'corpInfo': corpInfo,
        'user': user,
        'form': ProfileEditForm_buyer(initial=init_dict), 
        }
      return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)


    """ 申請差戻データがある場合 """
    if CorpInfo.objects.filter(applyEntity=entity, status=2).exists():

      corpInfo = CorpInfo.objects.select_related(
        'applyUser','applyEntity').get(applyEntity=entity, status=2)

      init_dict = {
        'entityname' : corpInfo.entityname,
        'representative' : corpInfo.representative,
        'tel_entity' : corpInfo.tel_entity,
            
        'zip_entity' : corpInfo.zip_entity,
        'address1' : corpInfo.address1,
        'address2' : corpInfo.address2,
        'address3' : corpInfo.address3,

        'firstname' : user.firstname,
        'lastname' : user.lastname,
        'firstname_kana' : user.firstname_kana,
        'lastname_kana' : user.lastname_kana,

        'tel_user' : user.tel_user,
        'department' : user.department,
        'title' : user.title,
      }
      context = {
        'flag_status': 2,
        'step_edit': 1,
        #'frWhere': '',
        'corpInfo': corpInfo,
        'form': ProfileEditForm_buyer(initial=init_dict),
      }
      return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)


  # 申請ステータス
  # HISTORY = -1
  # DEFAULT = 0
  # UNDER_APPLICATION = 1 # 申請中
  # PENDING = 2           # 申請差戻
  # APPROVED = 3          # 承認
  # DISAPPROVED = 4      # 否認

  def post(self, request, *args, **kwargs):

    user = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=user.entity_id)

    form = ProfileEditForm_buyer(request.POST)
    # 260103 nextCaseを追加（①パートナー追加と②ユーザー追加に分ける）
    # 260301 ユーザー追加の場合はEntitySetform_buyerを利用（nextCaseをなくした）

    actionBtn = self.request.POST.get('actionBtn', None)
    if actionBtn != None:

      print(f'entity={entity} after if actionBtn != None')

      """  申請中の場合は申請不可（申請差戻のデータは申請可） """
      if CorpInfo.objects.filter(
        Q(applyEntity=entity) & Q(status=1)).exists():


        """ 会社情報の申請を取り下げる処理 """
        """ ①申請中の場合、②申請差戻の場合の2パターンに対応する """

        if actionBtn.find('ToDropUpdate') >= 0:

          token_corpInfo_id = actionBtn.split('|')[1]
          corpInfo_id = signing.loads(
            token_corpInfo_id, salt=CORPINFO_SELECT_SALT, max_age=self.timeout_seconds)
          print(f'pass3 corpInfo_id={corpInfo_id} after ToDoropUpdate')

          corpInfo = CorpInfo.objects.get(pk=corpInfo_id)
          corpInfo.delete()
          #corpInfo.status = 0 # 未処理（DEFAULT）のステータスに変更
          #corpInfo.save()
          messages.add_message(request, messages.SUCCESS, "申請データを取り下げました。") 

          return HttpResponseRedirect(
            reverse_lazy('accounts:profileEdit_buyer'))

        corpInfo = CorpInfo.objects.get(applyEntity=entity)
        messages.add_message(request, messages.WARNING, "申請中のデータがあります。")

        context ={
          'flag_status': corpInfo.status,
          'step_edit': 1,
          #'whatUpdate': '',
          'user':user,
          'form':form, }
        return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)


      """ 会社情報の更新内容を確認する画面 """
      if actionBtn.find('ToConfirm_corp') >= 0:
      #or actionBtn.find('ToCorrectUpdate') >= 0:

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          cleaned_data = form.cleaned_data

          """ エビデンスが必要な場合の処理 """
          """ 入力データをCorpInfoに保存、corpInfo_idをセッションに保存 """
          " corpInfo_idはビュー内の後続処理でのエビデンス保存時に取り出す "

          flag_needEvidence = 0

          """ Qnee承認されるまで変更後内容をCorpInfoに保存 """
          """ 差戻データ（status=2）がある場合、既存のCorpInfoデータをセット """
          if CorpInfo.objects.filter(applyEntity=entity,status=2).exists():
            corpInfo = CorpInfo.objects.get(applyEntity=entity,status=2)
          else:

            # status=0（処理過程のデータ）は削除する
            CorpInfo.objects.filter(applyEntity=entity, status=0).delete()
            corpInfo = CorpInfo.objects.create(applyEntity=entity, status=0)

            self.request.session['corpInfo_id'] = corpInfo.id
            # エビデンスをアップロードする際にセッション通じでidを渡す
  
          if entity.entityname != cleaned_data['entityname'] or \
            entity.representative != cleaned_data['representative'] or \
            entity.zip_entity != cleaned_data['zip_entity'] or \
            entity.address1 != cleaned_data['address1'] or \
            entity.address2 != cleaned_data['address2'] or \
            entity.address3 != cleaned_data['address3']:

            print(f'pass1 会社情報変更（エビデンス要） in ProfileEditView_buyer')
            flag_needEvidence = 1

            corpInfo.entityname = cleaned_data['entityname']
            corpInfo.representative =cleaned_data['representative']
            corpInfo.tel_entity = cleaned_data['tel_entity']
            corpInfo.zip_entity = cleaned_data['zip_entity']
            corpInfo.address1 = cleaned_data['address1']
            corpInfo.address2 = cleaned_data['address2']
            corpInfo.address3 = cleaned_data['address3']

            corpInfo.applyUser = user
            corpInfo.applyEntity = entity

            # 後続でエビデンスをアップロードした後、申請中（corpInfo.status=3）に変更

            corpInfo.save()

  
          " 下記はエビデンス要否に拘わらず行う処理 "
          context = {
            'flag_status': corpInfo.status,
            # テンプレート側で通常申請、差戻後の再申請に分けて処理
            'step_edit': 2,
            'flag_needEvidence': flag_needEvidence,
            'user': user,
            'form' : form,
          }
          return TemplateResponse(
            self.request, 'accounts/buyer/profileEdit.html', context)

        else:
        #「if form.is_valid()==False」の場合の処理
        # 入力値は既に「form」に保存済みのため、formをテンプレートに渡す

          print(f'ここ来てる3（def post after if form.is_valid==False in class ProfileEditView_buyer）')

          """ Qnee承認されるまで変更後内容をCorpInfoに保存 """
          """ 差戻データ（status=2）がある場合、既存のCorpInfoデータをセット """

          if CorpInfo.objects.filter(applyEntity=entity,status=2).exists():
            corpInfo = CorpInfo.objects.get(applyEntity=entity,status=2)
          else:
            # status=0（処理過程のデータ）は削除する
            CorpInfo.objects.filter(applyEntity=entity, status=0).delete()
            corpInfo = CorpInfo.objects.create(applyEntity=entity, status=0)
  
          context = {
            'flag_status': corpInfo.status,
            'step_edit': 1,
            #'frWhere': '',
            'user': user,
            'form': form,
          }
          return TemplateResponse(self.request,
            'accounts/buyer/profileEdit.html', context)


      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if actionBtn.find('BackToInput') >= 0:

        corpInfo = CorpInfo.objects.get(applyEntity=entity)
        context = {
          'flag_status': corpInfo.status,
          'step_edit': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)


      # 代表者、住所を変更した場合にはエビデンスをアップロード
      if actionBtn.find('ToSelectEvidence_corp') >= 0:

        context = {
          'step_upEvidence': 1,
          'form': InfoEvidenceForm,
        }
        return TemplateResponse(request, "accounts/buyer/profileEdit_evidence.html", context)


      if actionBtn.find('ToEvidenceConfirm_corp') >= 0:

        corpInfo_id = self.request.session.get('corpInfo_id', None)
        corpInfo = CorpInfo.objects.get(pk=corpInfo_id)

        form = InfoEvidenceForm(request.POST, request.FILES)
        if form.is_valid():

          print(f'pass4 actionBtn={actionBtn} after form.is_valid()')

          corpInfo.evidence = form.cleaned_data.get('evidence')
          " 【メモ】フォームからデータを取り出す場合の取り方 "

          corpInfo.save()

          context = {
            'step_upEvidence': 2,
            'corpInfo': corpInfo,
          }
          return TemplateResponse(request, "accounts/buyer/profileEdit_evidence.html", context)
      
        else:
  
          context = {
            'step_upEvidence': 1,
            'form': form,}
          return TemplateResponse(request, "accounts/buyer/profileEdit_evidence.html", context)
    

      # エビデンスをアップロードし、Qneeへ申請
      if actionBtn.find('ToApplyToQnee_corp') >= 0:

        corpInfo_id = self.request.session.get('corpInfo_id', None)
        if corpInfo_id != None:

          corpInfo = CorpInfo.objects.select_related('applyUser','applyEntity').get(pk=corpInfo_id)
          corpInfo.status = 1 # 申請中のステータスに変更

          corpInfo.save()

          # メール送付の処理
          qneeUsers = UserModel.objects.filter(
            Q(type1=3) & (Q(canApproveAll=True) | Q(canApproveChg=True)))

          for eachUser in qneeUsers:

            context1 = {
              'token': signing.dumps(corpInfo.id, salt=CORPINFO_SELECT_SALT), 
              'qneeUser': eachUser,
              'applyEntityname': corpInfo.applyEntity.entityname,
              'afterLogin': 'corpInfoApply',}
            utils.sendEmail_common('accounts/buyer/mail/corpInfoApply', '', [eachUser.email], context1)
  
          messages.add_message(request, messages.SUCCESS,
            'キユーニーに会社情報更新の申請しました。')

          return TemplateResponse(request, "accounts/buyer/mypage.html", {},)

        else:

          messages.add_message(request, messages.DANGER, "エラー。該当データが見つかりません。") 

          context = {
            'step_edit': 1,
            #'whatUpdate': '',
            'user':user, 'form':form,            
          }
          return TemplateResponse(self.request,
            'accounts/buyer/profileEdit.html', context )


      """ ユーザー情報の変更内容を確認する画面 """
      if actionBtn.find('ToConfirm_user') >= 0:

        if form.is_valid():

          # 下記①、②、③の順で実行
          # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          context = {
            'step_edit': 2,
            #'whatUpdate': 'userInfo', # 使っていない 20260618
            'flag_needEvidence': 0,
            'user': user,
            'form' : form,
          }         
          return TemplateResponse(
            self.request, 'accounts/buyer/profileEdit.html', context)

        else: #バリデーションエラーの時に通る

          print(f'ここ来てる3（def post after if not form.is_valid in class ProfileEditView_buyer）')
          context = {
            'step_edit': 1,
            #'whatUpdate': 'userInfo',
            'user':user, 'form':form,             
          }
          return TemplateResponse(self.request,
            'accounts/buyer/profileEdit.html', context )
        

      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if actionBtn.find('BackToInput') >= 0:

        context = {
          'step_edit': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/buyer/profileEdit.html', context)


      " 会社情報もユーザー情報も同時に扱う "
      if actionBtn.find('ToSave') >= 0: 

        entity.entityname = self.request.POST['entityname']
        entity.representative = self.request.POST['representative']
        entity.tel_entity = self.request.POST['tel_entity']
        entity.zip_entity = self.request.POST['zip_entity']
        entity.address1 = self.request.POST['address1']
        entity.address2 = self.request.POST['address2']
        entity.address3 = self.request.POST['address3']

        entity.save()

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user', None)
        user.department = self.request.POST.get('department', None)
        user.title = self.request.POST.get('title', None)
      
        user.save()

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in ProfileEditView_buyer）')

        return TemplateResponse(self.request, 'accounts/buyer/mypage.html', {})


class ProfileEditView_seller(LoginRequiredMixin, generic.UpdateView):

  login_url = '/accounts/login_seller/'

  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体
  
    user = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=user.entity_id)

    if user.type2 == 1:

      init_dict = {
        'personname': '',
        'email': user.email,
        'lastname' : user.lastname,
        'firstname' : user.firstname,
        'lastname_kana' : user.lastname_kana,
        'firstname_kana' : user.firstname_kana,
        'tel_user': user.tel_user,           

        'zip_entity' : user.zip_user,
        'address1' : entity.address1,
        'address2' : entity.address2,
        'address3' : entity.address3,
      }
      context = {
        'step_edit': 1,
        #'frWhere': '',
        'user': user,
        'form': ProfileEditForm1_seller(initial=init_dict),
      }
      return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context)
    

    if user.type2 == 2:

      init_dict = {
        'personname': '',
        'email': user.email,
        'tel_user': "",

        'entityname' : entity.entityname,
        'representative' : entity.representative,
        'tel_entity' : entity.tel_entity,
            
        'zip_entity' : entity.zip_entity,
        'address1' : entity.address1,
        'address2' : entity.address2,
        'address3' : entity.address3,

        'lastname' : user.lastname,
        'firstname' : user.firstname,
        'lastname_kana' : user.lastname_kana,
        'firstname_kana' : user.firstname_kana,

        'tel_user' : user.tel_user,
        'department' : user.department,
        'title' : user.title,

      }
      context = {
        'step_edit': 1,
        #'frWhere': '',
        'user': user,
        'form': ProfileEditForm2_seller(initial=init_dict),
      }
      return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context)


  def post(self, request, *args, **kwargs):

    user = UserModel.objects.get(email=self.request.user)
    entity = LegalEntity.objects.get(pk=user.entity_id) 

    if user.type2 == 1: form = ProfileEditForm1_seller(request.POST)
    if user.type2 == 2: form = ProfileEditForm2_seller(request.POST)

    # 260103 nextCaseを追加（①パートナー追加と②ユーザー追加に分ける）
    # 260301 ユーザー追加の場合はEntitySetform_sellerを利用（nextCaseをなくした）

    actionBtn = self.request.POST.get('actionBtn', None)

    print(f'actionBtn={actionBtn}')
    if actionBtn != None:

      """ 個人の場合の処理 """
      """ 入力内容を確認する画面 """

      if actionBtn.find('ToConfirm_indiv') >= 0:

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          """
          cleaned_data = form.cleaned_data

          user.personname = \
            cleaned_data['lastname'] + ' ' + cleaned_data['firstname']
          user.personname_kana = \
            cleaned_data['lastname_kana'] + ' ' + cleaned_data['firstname_kana']

          user.lastname = cleaned_data['lastname'],
          user.firstname = cleaned_data['firstname'],
          user.lastname_kana = cleaned_data['lastname_kana'],
          user.firstname_kana = cleaned_data['firstname_kana'],
          user.tel_user = cleaned_data['tel_user'],
          user.zip_user = cleaned_data['zip_entity']
          user.save()

          entity.tel_entity = cleaned_data['tel_user'],
          entity.zip_entity = cleaned_data['zip_entity']
          entity.address1 = cleaned_data['address1']
          entity.address2 = cleaned_data['address2']
          entity.address3 = cleaned_data['address3']
          entity.save()
          """
          context = {
            'step_edit': 2,
            'user': user,
            'form' : form,
          }
          return TemplateResponse(
            self.request, 'accounts/seller/profileEdit.html', context)


        else: #バリデーションエラーの時に通る

          print(f'ここ来てる3（def post after if not form.is_valid in class ProfileEditView_seller）')
          context = {
            'step_edit': 1,
            #'frWhere': '',
            'user':user,
            'form':form, 
          }
          return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context )

      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if actionBtn.find('BackToInput_indiv') >= 0:

        user = UserModel.objects.get(email=self.request.user) 

        context = {
          'step_edit': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context)
      

      if actionBtn.find('ToSave_indiv') >= 0: # 確認した内容をデータベースに登録

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')
        user.tel_user = self.request.POST.get('tel_user', None)
        user.zip_user = self.request.POST['zip_entity']
        user.save()

        # ★★ 260618 Qneeがパートナーに変わって承認するか
        # ★★ Qneeが承認する場合はゲストに承認を求める
        

        entity.tel_entity = self.request.POST['tel_user']
        entity.zip_entity = self.request.POST['zip_entity']
        entity.address1 = self.request.POST['address1']
        entity.address2 = self.request.POST['address2']
        entity.address3 = self.request.POST['address3']
        entity.save()

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in EntityCreateView_seller）')

        return HttpResponseRedirect(reverse_lazy('accounts:profileEdit_seller'))


      """ 法人の場合の対応 """

      """ 入力内容をCorpInfoに保存し、内容確認に遷移 """
      if actionBtn.find('ToConfirm_corp') >= 0:

        if form.is_valid():
        # 下記①、②、③の順で実行
        # ①.is_valid()、②フォームでのclean、clean_<field>、③form.cleaned_data[]に格納

          cleaned_data = form.cleaned_data

          init_dict = {
            'entityname' : cleaned_data['entityname'],
            'representative' : cleaned_data['representative'],
            'tel_entity' : cleaned_data['tel_entity'],
            
            'zip_entity' : cleaned_data['zip_entity'],
            'address1' : cleaned_data['address1'],
            'address2' : cleaned_data['address2'],
            'address3' : cleaned_data['address3'],

            'lastname' : cleaned_data['lastname'],
            'firstname' : cleaned_data['firstname'],
            'lastname_kana' : cleaned_data['lastname_kana'],
            'firstname_kana' : cleaned_data['firstname_kana'],

            'tel_user' : cleaned_data['tel_user'],
            'department' : cleaned_data['department'],
            'title' : cleaned_data['title'],
          }
          context = {
            'step_edit': 2,
            #'frWhere': 'userInfoUpdate',
            'user': user,
            'form' : ProfileEditForm2_seller(initial=init_dict),
          }         
          return TemplateResponse(
            self.request, 'accounts/seller/profileEdit.html', context)

        else: #バリデーションエラーの時に通る

          context =  {
            'step_edit': 1,
            #'frWhere': '',
            'user':user,
            'form':form, }
          print(f'ここ来てる3（def post after if not form.is_valid in class ProfileEditView_seller）')
          return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context )



      # データ確認画面から入力画面に戻る時の処理 2025/02/14
      if actionBtn.find('BackToInput_corp') >= 0:

        user = UserModel.objects.get(email=self.request.user) 

        context = {
          'step_edit': 1,
          'user': user,
          'form': form,
        }
        return TemplateResponse(self.request, 'accounts/seller/profileEdit.html', context)


      if actionBtn.find('ToSave_corp') >= 0: # 確認した内容をデータベースに登録

        # 250802 フォームをモデルフォームから通常フォームに変更したことに伴い変更
        user = UserModel.objects.get(email=self.request.user) 

        entity = LegalEntity.objects.get(pk=user.entity_id)
        entity.entityname = self.request.POST['entityname']
        #entity.entityname = form.entityname 
        # この式はエラー（'EntityCreateForm_seller' object has no attribute 'entityname'）

        entity.representative = self.request.POST['representative']
        entity.tel_entity = self.request.POST['tel_entity']
        entity.zip_entity = self.request.POST['zip_entity']
        entity.address1 = self.request.POST['address1']
        entity.address2 = self.request.POST['address2']
        entity.address3 = self.request.POST['address3']

        entity.save()

        user.personname = \
          self.request.POST.get('lastname') + ' ' + self.request.POST.get('firstname')
        user.personname_kana = \
          self.request.POST.get('lastname_kana') + ' ' + self.request.POST.get('firstname_kana')

        # アプリで使うのはuseNameだが、名前を変更する場合があるので保存しておく
        user.lastname = self.request.POST.get('lastname')
        user.firstname = self.request.POST.get('firstname')
        user.lastname_kana = self.request.POST.get('lastname_kana')
        user.firstname_kana = self.request.POST.get('firstname_kana')

        user.tel_user = self.request.POST.get('tel_user', None)
        user.department = self.request.POST.get('department', None)
        user.title = self.request.POST.get('title', None)

        # ★★ 260618 Qneeがパートナーに変わって承認するか
        # ★★ Qneeが承認する場合はゲストに承認を求める
        
        user.save()

        print(f'request.user.get_username={request.user.get_username} type2={user.type2}（def post ==confirm after form.is_valid in EntityCreateView_seller）')

        return HttpResponseRedirect(reverse_lazy('accounts:profileEdit_seller'))
      

#class CorpInfoUpdatePreView_admin(LoginRequiredMixin, generic.TemplateView):
#
#  " 案内されたメールからアプリに入ってユーザー追加の承認をする場合の入口 "
#  " tokenをapplyUser_idに変換して、CorpInfoUpdateView_adminを呼ぶ "
#
#  login_url = '/accounts/login_admin/'
#  timeout_seconds = getattr(settings,  'ACTIVATION_TIMEOUT_SECONDS', 60*60*72)
#
#  def get(self, request, *args, **kwargs):
#  
#    try:
#      token_corpInfoID = self.kwargs.get('token')    # URLから<token>（暗号化されたuser_id）を取り出す（kwargsはdict型）   
#      corpInfo_id = signing.loads(
#        token_corpInfoID, salt=CORP_SELECT_SALT, max_age=self.timeout_seconds)
#      corpInfo = CorpInfo.objects.get(pk=corpInfo_id)
#
#    except SignatureExpired:
#      return HttpResponseBadRequest()
#
#    #tokenが間違っている
#    except BadSignature:
#      return HttpResponseBadRequest()
#
#    return HttpResponseRedirect(
#      reverse_lazy('accounts:corpInfoUpdate_admin', kwargs={'corpInfo_id': corpInfo.id}))
  

class CorpInfoUpdateView_admin(LoginRequiredMixin, generic.TemplateView):

  """ パートナーの会社情報の更新を、Qneeが承認するためのビュー。"""
  """ ビューの呼ばれる方は２種類 """
  """ ①Qnee承認者が受領したメール内のリンクから②Qnee承認者のマイページから """
  """ ①申請者におけるAgreementConfirmView⇒②承認者へのメール⇒③メール内リンクから呼ばれる """
  """ Qnee承認者（self.request.user）と申請者の二者のユーザーidを維持が必要 """
  """ 最終編集 260516 """

  login_url = '/accounts/login_admin/'
  model = CustomUser

  """ Qneeの承認者が受領するメール内のリンクから呼ばれる """
  def get(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    #loginUser = UserModel.objects.get(email=self.request.user)

    try: # CorpInfoUpdatePreView_admin経由（corpInfo_idの指定がある場合）

      token_corpInfo_id = self.kwargs.get('token_corpInfo_id')
      corpInfo_id = signing.loads(
        token_corpInfo_id, salt=CORPINFO_SELECT_SALT, max_age=self.timeout_seconds)
      corpInfo = CorpInfo.objects.select_related(
        'applyUser', 'applyEntity').get(pk=corpInfo_id)

      # 「flag_frWhere」を不要にするように変更
      #self.request.session['flag_frWhere'] = 1
      # テンプレート側で「corpInfo_id指定あり」と認識するためセッションに保存
      # この場合は、該当データのみ表示する

      object_list = CorpInfo.objects.select_related(
        'applyUser', 'applyEntity').filter(status=1).order_by('-created_at')

      paginator = Paginator(object_list, 1)

      i = 1
      page_obj = paginator.page(i)
      for item in page_obj:
        if item.id != corpInfo.id:
          if page_obj.has_next:
            i = i + 1
            page_obj = paginator.page(i)
          print(f'合致するidがありました。id={corpInfo.id}')

          break

    
    except: # mypage経由で来る場合（corpInfo_idの指定がない場合） 

      #self.request.session['flag_frWhere'] = 2
      # テンプレート側で「corpInfo_id指定なし」と認識するためセッションに保存
      # この場合は、該当データのみ表示する

      object_list = CorpInfo.objects.select_related(
        'applyUser', 'applyEntity').filter(status=1).order_by('-created_at')
      #self.request.session['corpInfo_id'] = None

      paginator = Paginator(object_list, 1)

      # URLからページネーション経由でページ番号を取得する場合
      page_number = self.request.GET.get('page_number', None)
      if page_number is None:
        # viewを呼ぶときにページ番号が指定されている場合  
        page_number = self.kwargs.get('page_number', 1)
        page_obj = paginator.page(page_number)

    context = {
      'step_process': 1,
      'corpInfo': object_list,
      'page_obj': page_obj,
      'last_page': paginator.num_pages
    }
    return TemplateResponse(request, 'accounts/admin/corpInfoUpdate.html', context)
      
 
  def post(self, request, **kwargs):

    #flag_frWhere = self.request.session.get('flag_frWhere', None)

    actionBtn = self.request.POST.get('actionBtn', None)
    if actionBtn.find('ToApproveUpdate') >= 0:

      token_corpInfo_id = actionBtn.split('|')[1]
      corpInfo_id = signing.loads(
        token_corpInfo_id, salt=CORPINFO_SELECT_SALT, max_age=self.timeout_seconds)
      print(f'corpInfo_id={corpInfo_id}')
      corpInfo = CorpInfo.objects.select_related('applyUser', 'applyEntity').get(pk=corpInfo_id)
      
      if corpInfo.status == 1: # 申請中の場合

        applyEntity = LegalEntity.objects.get(pk=corpInfo.applyEntity_id)

        applyEntity.entityname = corpInfo.entityname
        applyEntity.representative = corpInfo.representative

        applyEntity.zip_entity = corpInfo.zip_entity
        applyEntity.address1 = corpInfo.address1
        applyEntity.address2 = corpInfo.address2
        applyEntity.address3 = corpInfo.address3

        applyEntity.save()

        corpInfo.status = -1 # 過去履歴（status=-1）に変更
        corpInfo.approved_at = timezone.now()

        corpInfo.save()

        context = {
          'applyUser': corpInfo.applyUser,
          'applyEntity': corpInfo.applyEntity,
        }
        # 会社情報が更新されたことを申請者（パートナー）に伝える
        utils.sendEmail_common('accounts/admin/mail/corpInfoUpdateYes', '', [corpInfo.applyUser.email], context)

        messages.add_message(self.request,
          messages.SUCCESS, "申請がキユーニーに承認され、会社情報が更新されました。")

        return HttpResponseRedirect(
          reverse_lazy('accounts:corpInfoUpdate_admin', kwargs={'corpInfo_id': corpInfo.id}))


      else: # corpInfo.status != 1の場合（ここは通らないはず）

        messages.add_message(self.request,
          messages.DANGER, "申請中のステータスのデータが見つかりません。") 

        return HttpResponseRedirect(
          reverse_lazy('accounts:corpInfoUpdate_admin', kwargs={}))


    ## ★★ 262528 以下工事中
    ## ToSendBack1で差戻理由を入力、ToSendBack2で差戻実行

    if actionBtn.find('ToSendback1') >= 0:
      
      print(f'actionBtn={actionBtn}')
      token_corpInfo_id = actionBtn.split('|')[1]
      corpInfo_id = signing.loads(
        token_corpInfo_id, salt=CORPINFO_SELECT_SALT, max_age=self.timeout_seconds)

      #corpInfo = CorpInfo.objects.select_related('applyUser', 'applyEntity').get(pk=corpInfo_id)
      
      context = {
        'step_process': 2,
        'corpInfo_id': corpInfo_id,
        'SendbackInfoForm': SendbackInfoForm_corpInfo(), }
      return TemplateResponse(request, 'accounts/admin/corpInfoUpdate.html', context)


    if actionBtn.find('ToSendback2') >= 0:

      token_corpInfo_id = actionBtn.split('|')[1]
      corpInfo_id = signing.loads(
        token_corpInfo_id, salt=CORPINFO_SELECT_SALT, max_age=self.timeout_seconds)

      print(f'corpInfo_id={corpInfo_id}')
      corpInfo = CorpInfo.objects.select_related('applyUser', 'applyEntity').get(pk=corpInfo_id)

      form = SendbackInfoForm_corpInfo(request.POST)

      reason_radio = self.request.POST.get('reason_radio')
      print(f'reason_radio={reason_radio}')
      
      form = SendbackInfoForm_corpInfo(self.request.POST)
      if form.is_valid(): 

        print(f'pass1 after if form.is_valid==True in CorpInfoUpdateView_admin')

        reason_radio = form.cleaned_data['reason_radio']
        message = form.cleaned_data['message']

        if reason_radio == 'その他':
          print(f'pass2 after if form.is_valid==True in CorpInfoUpdateView_admin')
          reason_radio = form.cleaned_data['reason_text']
        else:
          print(f'pass3 after if form.is_valid==True in CorpInfoUpdateView_admin')

        corpInfo.status = 2 # 差戻のステータスに変更
        corpInfo.status_char = "差戻"
        corpInfo.sendbackReason = reason_radio
        corpInfo.sendbackMessage = message

        corpInfo.save()
        print(f'corpInfo.status={corpInfo.status}')
        # 差戻されたことを通知する
        context = {
          'applyUser': corpInfo.applyUser,
          'applyEntity': corpInfo.applyEntity,
          'sendbackReason': reason_radio,
          'sendbackMessage': message,
        }
        utils.sendEmail_common(
          'accounts/admin/mail/corpInfoSendback', '', [corpInfo.applyUser.email], context)

        messages.add_message(self.request,
          messages.SUCCESS, "差戻の処理が完了しました。") 

        return HttpResponseRedirect(
          reverse_lazy('accounts:corpInfoUpdate_admin', kwargs={}))

      else:

        context = {
          'step_process': 2,
          'corpInfo_id': corpInfo_id,
          'form': form, }
        return TemplateResponse(request, 'accounts/admin/corpInfoUpdate.html', context)

   
    print(f'pass2 本当はここは通らないんだけど！ in CorpInfoUpdateView_admin')
    return HttpResponseRedirect(
      reverse_lazy('accounts:corpInfoUpdate_admin', kwargs={}))


