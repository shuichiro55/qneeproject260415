from django import forms
from accounts.models import CustomUnicodeUsernameValidator
import unicodedata

name_validator = CustomUnicodeUsernameValidator()

# 261012工事開始
class ContactForm_corp(forms.Form):

  """ お問合せ情報 """
  name = forms.CharField(label='名前', max_length=50, required=True, validators=[name_validator])
  email = forms.EmailField(label='アドレス', max_length=100, required=True)
  subject = forms.CharField(label='件名', max_length=100, required=True)  
  message = forms.CharField(label='お問合わせ内容', max_length=100, required=True)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'


  def clean_name(self):
    name = self.cleaned_data['name']
    if name is None or name == '':
      raise forms.ValidationError('名前が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', name)

  def clean_mail(self):
    mail = self.cleaned_data['mail']
    if mail is None or mail == '':
      raise forms.ValidationError('有効なメールアドレスを入力してください。')
    else:
      return unicodedata.normalize('NFKC', mail)
    
  def clean_subject(self):
    subject = self.cleaned_data['subject']
    if subject is None or subject == '':
      raise forms.ValidationError('件名が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', subject)

  def clean_message(self):
    message = self.cleaned_data['message']
    if message is None or message == '':
      raise forms.ValidationError('お問合わせ内容が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', message)

    
# 24/06/30作成
class ContactForm_buyer(forms.Form):


  """ お問合せ情報 """
  name = forms.CharField(label='名前', max_length=50, required=True, validators=[name_validator])
  email = forms.EmailField(label='アドレス', max_length=100, required=True)
  subject = forms.CharField(label='件名', max_length=100, required=True)  
  message = forms.CharField(label='お問合わせ内容', max_length=100, required=True)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'


  def clean_name(self):
    name = self.cleaned_data['name']
    if name is None or name == '':
      raise forms.ValidationError('名前が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', name)

  def clean_mail(self):
    mail = self.cleaned_data['mail']
    if mail is None or mail == '':
      raise forms.ValidationError('有効なメールアドレスを入力してください。')
    else:
      return unicodedata.normalize('NFKC', mail)
    
  def clean_subject(self):
    subject = self.cleaned_data['subject']
    if subject is None or subject == '':
      raise forms.ValidationError('件名が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', subject)

  def clean_message(self):
    message = self.cleaned_data['message']
    if message is None or message == '':
      raise forms.ValidationError('お問合わせ内容が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', message)


class ContactForm_seller(forms.Form):


  """ お問合せ情報 """
  name = forms.CharField(label='名前', max_length=50, required=True, validators=[name_validator])
  email = forms.EmailField(label='アドレス', max_length=100, required=True)
  subject = forms.CharField(label='件名', max_length=100, required=True)  
  message = forms.CharField(label='お問合わせ内容', max_length=100, required=True)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'


  def clean_name(self):
    name = self.cleaned_data['name']
    if name is None or name == '':
      raise forms.ValidationError('名前が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', name)

  def clean_mail(self):
    mail = self.cleaned_data['mail']
    if mail is None or mail == '':
      raise forms.ValidationError('有効なメールアドレスを入力してください。')
    else:
      return unicodedata.normalize('NFKC', mail)
    
  def clean_subject(self):
    subject = self.cleaned_data['subject']
    if subject is None or subject == '':
      raise forms.ValidationError('件名が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', subject)

  def clean_message(self):
    message = self.cleaned_data['message']
    if message is None or message == '':
      raise forms.ValidationError('お問合わせ内容が入力されていません。')
    else:
      return unicodedata.normalize('NFKC', message)