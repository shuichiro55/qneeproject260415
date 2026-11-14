from django.shortcuts import render,redirect
from django.views import generic

from .form import ContactForm_corp, ContactForm_buyer, ContactForm_seller
from .models import Contact

from django.urls import reverse, reverse_lazy
from django.conf import settings


from django.template.loader import render_to_string

from django.contrib import messages
from django.core.mail import EmailMessage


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

  
""" コーポレートサイト（qnee.net）からの問い合わせに対応 261012追加"""

class ContactView_corp(generic.FormView):

  form_class = ContactForm_corp

  def post(self, request, **kwargs):  #selfはメソッドを呼んだインスタンス自体

    form = self.form_class(request.POST)

    if form.is_valid():

      name = form.cleaned_data['name']
      email = form.cleaned_data['email']
      subject = form.cleaned_data['subject']
      message = form.cleaned_data['message']

      context = {
        'name': name,
        'email': email,
        'subject': subject,
        'message': message,
      }
      utils.sendEmail_common('contact/mail/messageReceiveToC', 'contact@qnee.net', [email], context)
      #utils.sendEmail_common('contact/mail/messageReceiveToQ', 'contact@qnee.net', ['contact@qnee.net'], context)

      messages.add_message(request, messages.SUCCESS,
        'お問合せ内容をキユーニーに送信いたしました。')
      
      # 成功時：トップページのアンカーへリダイレクト
      return redirect(reverse('index_corporate'))


    else:
      messages.add_message(request, messages.WARNING,
        '入力値に誤りがあります。再度お確かめください。')

      return render(request, 'index/index_corporate.html', {'form': form})
      #return redirect(reverse('index_corporate'), kwargs={'form': form})


class ContactView_buyer(generic.FormView):

  template_name = 'accounts/buyer/contact.html'
  form_class = ContactForm_buyer
  success_url = reverse_lazy('contact:contact_buyer')

  def form_valid(self, form):

    name = form.cleaned_data['name']
    email = form.cleaned_data['email']
    subject = form.cleaned_data['subject']
    message = form.cleaned_data['message']

    # 1. モデルのインスタンスを作成して保存
    Contact.objects.create(
      name=name,
      email=email,
      subject=subject,
      message=message
    )

    context = {
      'name': name,
      'email': email,
      'subject': subject,
      'message': message,
    }

    # ログインしている場合のみユーザーオブジェクトをコンテキストに追加
    # 💡 クラスベースビュー内では `self.request` でリクエストオブジェクトにアクセスできます
    if self.request.user.is_authenticated:
        context['user'] = self.request.user
    else:
        context['user'] = None  # ゲストユーザーの場合はNone（テンプレート側で判定可能）

    utils.sendEmail_common('contact/mail/customerMessage', 'customerMessage', [email], context)
  
    messages.add_message(self.request, messages.SUCCESS,
        'お問合せ内容をキユーニーに送信いたしました。')

    # 親クラスの form_valid を呼ぶことで、自動的に success_url へリダイレクトされます
    return super().form_valid(form)

  def form_invalid(self, form):

      """フォームのバリデーションが失敗したときの処理"""
      messages.add_message(self.request, messages.WARNING, '入力値に誤りがあります。再度お確かめください。')
        
      # 親クラスの form_invalid を呼ぶことで、自動的にエラー付きのフォームを
      # template_name で指定したHTML（accounts/buyer/contact.html）にレンダリングします
      return super().form_invalid(form)


class ContactView_seller(generic.FormView):

  template_name = 'accounts/seller/contact.html'
  form_class = ContactForm_seller
  success_url = reverse_lazy('contact:contact_seller')

  def form_valid(self, form):

    name = form.cleaned_data['name']
    email = form.cleaned_data['email']
    subject = form.cleaned_data['subject']
    message = form.cleaned_data['message']

    # 1. モデルのインスタンスを作成して保存
    Contact.objects.create(
      name=name,
      email=email,
      subject=subject,
      message=message
    )
    
    context = {
      'name': name,
      'email': email,
      'subject': subject,
      'message': message,
    }

    # ログインしている場合のみユーザーオブジェクトをコンテキストに追加
    # 💡 クラスベースビュー内では `self.request` でリクエストオブジェクトにアクセスできます
    if self.request.user.is_authenticated:
        context['user'] = self.request.user
    else:
        context['user'] = None  # ゲストユーザーの場合はNone（テンプレート側で判定可能）

    utils.sendEmail_common('contact/mail/customerMessage', 'customerMessage', [email], context)
  
    messages.add_message(self.request, messages.SUCCESS,
        'お問合せ内容をキユーニーに送信いたしました。')
      
    # 親クラスの form_valid を呼ぶことで、自動的に success_url へリダイレクトされます
    return super().form_valid(form)

  def form_invalid(self, form):

      """フォームのバリデーションが失敗したときの処理"""
      messages.add_message(self.request, messages.WARNING, '入力値に誤りがあります。再度お確かめください。')
        
      # 親クラスの form_invalid を呼ぶことで、自動的にエラー付きのフォームを
      # template_name で指定したHTML（accounts/seller/contact.html）にレンダリングします
      return super().form_invalid(form)
