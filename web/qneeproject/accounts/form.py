from django import forms
#from django.db import models

from django.contrib.auth.forms import \
  AuthenticationForm, UserCreationForm, PasswordChangeForm, SetPasswordForm
from .models import CustomUser, LegalEntity, BankAccount, CorpInfo
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from .models import CustomUnicodeUsernameValidator
from phonenumber_field.formfields import PhoneNumberField
#from .models import LegalEntity, UserEntityRelation

import unicodedata, re
from django.core.validators import RegexValidator

UserModel = get_user_model()
  
name_validator = CustomUnicodeUsernameValidator()

tel_validator = RegexValidator(
    regex=r'^[0-9０-９]{10,11}$',
    message='数字のみ・ハイフン無しで入力してください。 例：09012345678')
# tel_validator = RegexValidator(regex=r'^[0-9０-９ー―－‐₋⁻-]+$', message = ("ハイフン「-」なしで数字のみご入力下さい（最大15桁）　例：09012345678."))
zip_validator = RegexValidator(regex=r'^[0-9０-９]{7}+$', message = ("7桁の数字のみご入力ください　例: '1234567'"))

tran_zen_han = str.maketrans('―－‐ー₋—⁻０１２３４５６７８９', '-------0123456789')

#ログインフォーム
class MyLoginForm(AuthenticationForm):

  class Meta:
    model = UserModel
    fields = ('email', 'password')

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'
      field.widget.attrs['placeholder'] = field.label

class UserCreateForm_buyer(UserCreationForm):

  class Meta:
    model = UserModel
    #fields = ('email', 'personname')
    fields = ('email',)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'
      field.widget.attrs['placeholder'] = field.label
    
  def clean_email(self):
    email = self.cleaned_data['email']
    UserModel.objects.filter(email=email, is_active=False).delete()
    # ★★★ 25/01/01、25/04/11
    # おそらく仮登録だけされて、ゴースト化したインスタンスを消すためのもの
    # 問題なさそうだが、本当に問題ないか確認する
    return email


class UserCreateForm_seller(UserCreationForm):

  class Meta:
    model = UserModel
    fields = ('email', 'type2',)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'
      field.widget.attrs['placeholder'] = field.label
    
  def clean_email(self):
    email = self.cleaned_data['email']
    UserModel.objects.filter(email=email, is_active=False).delete()
    # ★★★ 25/01/01、25/04/11
    # おそらく仮登録だけされて、ゴースト化したインスタンスを消すためのもの
    # 問題なさそうだが、本当に問題ないか確認する
    return email

  def clean_type2(self):
    type2 = self.cleaned_data['type2']
    if type2 == 1 or type2 == 2:
      return type2
    else:
      raise forms.ValidationError('取引形態を選択してください')

class UserCreateForm_admin(UserCreationForm):

  class Meta:
    model = UserModel
    #fields = ('email', 'personname')
    fields = ('email',)

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'
      field.widget.attrs['placeholder'] = field.label


class MyPageForm_admin(forms.ModelForm):
  class Meta:
    model = CustomUser
    #fields = ('personname', )
    fields = ('email', )    

class MyPageForm_buyer(forms.ModelForm):
  class Meta:
    model = CustomUser
    #fields = ('personname', )
    fields = ('email', )

class MyPageForm_seller(forms.ModelForm):
  class Meta:
    model = CustomUser
    #fields = ('personname', )
    fields = ('email', )

#ログインフォーム
#class MyLoginForm(AuthenticationForm):
#
#  class Meta:
#    model = UserModel
#    fields = ('email', 'password')
#
#  def __init__(self, *args, **kwargs):
#    super().__init__(*args, **kwargs)
#    for field in self.fields.values():
#      field.widget.attrs['class'] = 'form-control'
#      field.widget.attrs['placeholder'] = field.label


"""パスワード変更フォーム"""
class MyPasswordChangeForm(PasswordChangeForm):

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'


class EntitySetForm_buyer(forms.Form):

  entityname = forms.CharField(
    label='取引主体名', max_length=100, required=True,)

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP", # 👈 これを追加
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100)
  title = forms.CharField(label='役職名', max_length=100)
  

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください'

  def clean_entityname(self):
    entityname = self.cleaned_data['entityname']
    if entityname is None or entityname == '':
      raise forms.ValidationError('パートナーが正しく選択されていません。')
    else:
      return unicodedata.normalize('NFKC', entityname)


  def clean_lastname(self):
    lastname = self.cleaned_data['lastname'] 
    if lastname != None and lastname != "":
      lastname = re.sub("[\u3000 \t]", "", lastname)
      return unicodedata.normalize('NFKC', lastname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
  
  def clean_firstname(self):
    firstname = self.cleaned_data['firstname']
    if firstname != None and firstname != "":
      firstname = re.sub("[\u3000 \t]", "", firstname)
      return unicodedata.normalize('NFKC', firstname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname_kana(self):
    lastname_kana = self.cleaned_data['lastname_kana']
    if lastname_kana != None and lastname_kana != "":
      lastname_kana = re.sub("[\u3000 \t]", "", lastname_kana) # スペースとタブを削除
      lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
      print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in EntitySetForm_seller')
      if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == True:
        return lastname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_firstname_kana(self):
    firstname_kana = self.cleaned_data['firstname_kana']
    if firstname_kana != None and firstname_kana != "":
      firstname_kana = re.sub("[\u3000 \t]", "", firstname_kana)
      firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
      if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == True:
        return firstname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class EntitySetForm_seller）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_title(self):
    title = self.cleaned_data['title']
    print(f'self.cleaned_data[title]={title} (clean_title in EntityCreateForm_seller)')
    return unicodedata.normalize('NFKC', title)

  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in EntitySetForm_seller)')
    return unicodedata.normalize('NFKC', department)



class EntityCreateForm_buyer(forms.Form):

  """ パートナー情報 """
  entityname = forms.CharField(label='取引主体名', max_length=40,
    validators=[name_validator],
    error_messages={
      'max_length': '%(limit_value)d文字以内で入力してください（現在%(show_value)d文字）',
    }
  )
  representative = forms.CharField(label='代表者名', max_length=30,
    validators=[name_validator],
    error_messages={
      'max_length': '%(limit_value)d文字以内で入力してください（現在%(show_value)d文字）',
    }
  )
  tel_entity = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))

  zip_entity = forms.CharField(label='郵便番号', max_length=15, required=True, validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=30)
  address2 = forms.CharField(label='住所２', max_length=20)
  address3 = forms.CharField(label='住所３', max_length=30)

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP", # 👈 これを追加
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100)
  title = forms.CharField(label='役職名', max_length=100)

  def __init__(self, *args, **kwargs, ):
    #self.nextCase = kwargs.pop('nextCase', None)
    # 260103 ①パートナー追加と②ユーザー追加の場合に分ける
 
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    # 注釈が必要な項目だけ
    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'

    self.fields['tel_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['zip_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください。'
  
  def clean_entityname(self):
    input = self.cleaned_data['entityname']
    # ★★ 260103 【未対応】ユーザー追加の時は「!=""」であり既存登録も存在する
    if input != None or input !="":

      sameNameCnt = LegalEntity.objects.filter(entityname=input).count()
      #if self.nextCase == 1:
      if sameNameCnt >= 1:
        raise forms.ValidationError('同じパートナー名での登録があります。他の名前でご登録をください。')
      return unicodedata.normalize('NFKC', input)

      #elif self.nextCase == 2:
      #  if sameNameCnt == 1:
      #    return unicodedata.normalize('NFKC', input)
      #  elif sameNameCnt == 0:
      #    raise forms.ValidationError('パートナー名が正しく選ばれていません。')
      #  else:
      #    raise forms.ValidationError('システムエラー、同じパートナー名が複数あります。')

    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_representative(self):
    input = self.cleaned_data['representative']
    if input != None and input != "":
      return unicodedata.normalize('NFKC', input)   
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')


  def clean_tel_entity(self):
    input = str(self.cleaned_data['tel_entity'])
    if input != None and input != "":
      input = input.translate(tran_zen_han)
      input = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', input)))
      print(f'tel_entity:{input}（clean_tel_entity. in class EntityCreateform_buyer）')
      return input
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_zip_entity(self):
    if self.cleaned_data['zip_entity'] is not None:
      zip_entity = self.cleaned_data['zip_entity'].translate(tran_zen_han)
      zip_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', zip_entity)))
      return zip_entity
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address1(self):
    address1 = self.cleaned_data.get('address1')
    print(f'self.cleaned_data[address1]={address1} (in EntityCreateForm_buyer)')
    if address1 is None :
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
    return address1
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname(self):
    if self.cleaned_data['lastname'] is not None:
      lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
      return unicodedata.normalize('NFKC', lastname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
        
  def clean_firstname(self):
    if self.cleaned_data['firstname'] is not None:
      firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
      return unicodedata.normalize('NFKC', firstname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname_kana(self):
    if self.cleaned_data['lastname_kana'] is not None:
      lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
      lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
      print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in EntityCreateForm_buyer')
      if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == True:
        return lastname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_firstname_kana(self):
    if self.cleaned_data['firstname_kana'] is not None:
      firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
      firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
      if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == True:
        return firstname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class EntityCreateform_buyer）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in EntityCreateForm_buyer)')
    return unicodedata.normalize('NFKC', department)

  def clean_title(self):
    title = self.cleaned_data['title']
    return unicodedata.normalize('NFKC', title)


## Metaを使う時には、forms.ModelFormを継承するべき 25/06/02
class AgreementConfirmForm_buyer(forms.Form):

  class Meta:
    model = LegalEntity
    fields = ('membershipConsent_boolean')


# 25/08/24 設定したモデルは6/17
# 260325 利用しなくて済む形に変更
#class UserAddForm_buyer(forms.Form):
#
#  canApproveAll = forms.BooleanField(label='承認権限（全部）')
#  canApproveAdd = forms.BooleanField(label='承認権限（参加）')
#  canApproveQpay = forms.BooleanField(label='承認権限（Qpay）')
#
#  def __init__(self, *args, **kwargs):
#    super().__init__(*args, **kwargs)
#    #for field in self.fields.values():
#    #  field.widget.attrs['class'] = 'form-check form-switch'

# 25/08/30追加 
class PermissionUpdateForm_buyer(forms.Form):
 
  canApproveAll = forms.BooleanField(label='承認権限（全部）')
  canApproveChg = forms.BooleanField(label='承認権限（変更）')
  canApproveQpay = forms.BooleanField(label='承認権限（Qpay）')

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    #for field in self.fields.values():
    #  field.widget.attrs['class'] = 'form-check form-switch'

# 260501追加 
class PermissionUpdateForm_admin(forms.Form):
 
  canApproveAll = forms.BooleanField(label='承認権限（全部）')
  canApproveChg = forms.BooleanField(label='承認権限（変更）')
  canApproveQpay = forms.BooleanField(label='承認権限（Qpay）')

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    #for field in self.fields.values():
    #  field.widget.attrs['class'] = 'form-check form-switch'


# ★★ 250929 エンティティを選択するケースがカバーされていない
class EntitySetForm_seller(forms.Form):

  entityname = forms.CharField(label='取引主体名', max_length=100, required=True,)

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP", # 👈 これを追加
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100)
  title = forms.CharField(label='役職名', max_length=100)
  

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください'

  def clean_entityname(self):
    entityname = self.cleaned_data['entityname']
    sameDataCnt = LegalEntity.objects.filter(entityname=entityname).count()

    if sameDataCnt == 1:
      return unicodedata.normalize('NFKC', entityname)
    elif sameDataCnt == 0:
      forms.ValidationError('ゲストが正しく選択されていません。')
    elif sameDataCnt >= 2:
      forms.ValidationError('同じ名前での登録が複数あり正しく処理されません。')

  def clean_lastname(self):
    lastname = self.cleaned_data['lastname'] 
    if lastname != None and lastname != "":
      lastname = re.sub("[\u3000 \t]", "", lastname)
      return unicodedata.normalize('NFKC', lastname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
  
  def clean_firstname(self):
    firstname = self.cleaned_data['firstname']
    if firstname != None and firstname != "":
      firstname = re.sub("[\u3000 \t]", "", firstname)
      return unicodedata.normalize('NFKC', firstname)
      # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
      # カタカナは半角を全角に、数字は全角を半角にする
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname_kana(self):
    lastname_kana = self.cleaned_data['lastname_kana']
    if lastname_kana != None and lastname_kana != "":
      lastname_kana = re.sub("[\u3000 \t]", "", lastname_kana) # スペースとタブを削除
      lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
      print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in EntityCreateForm_seller')
      if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == True:
        return lastname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_firstname_kana(self):
    firstname_kana = self.cleaned_data['firstname_kana']
    if firstname_kana != None and firstname_kana != "":
      firstname_kana = re.sub("[\u3000 \t]", "", firstname_kana)
      firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
      if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == True:
        return firstname_kana
      else:
        raise forms.ValidationError('カナ以外の文字が入力されています')
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class EntityCreateform_seller）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_title(self):
    title = self.cleaned_data['title']
    print(f'self.cleaned_data[title]={title} (clean_title in EntityCreateForm_seller)')
    return unicodedata.normalize('NFKC', title)
  
  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in EntityCreateForm_seller)')
    return unicodedata.normalize('NFKC', department)


class EntityCreateForm1_seller(forms.Form):

  """ 個人で登録する場合のフォーム """

  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))

  zip_user = forms.CharField(label='郵便番号', max_length=15, required=False,  validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=30)
  address2 = forms.CharField(label='住所２', max_length=20)
  address3 = forms.CharField(label='住所３', max_length=30)

  def __init__(self, *args, **kwargs):
    # self.userType2 = kwargs.pop('userType2', None)
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'
    self.fields['zip_user'].widget.attrs['placeholder'] = '数字のみ、ご記載ください'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみ、ご記載ください'

  def clean_lastname(self):
    lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
    return unicodedata.normalize('NFKC', lastname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_lastname_kana(self):
    lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
    lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
    print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in EntityCreateForm2_seller')
    if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return lastname_kana
  
  def clean_firstname(self):
    firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
    return unicodedata.normalize('NFKC', firstname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_firstname_kana(self):
    firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
    firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
    if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return firstname_kana

  def clean_tel_user(self):
    tel_user = str(self.cleaned_data['tel_user'])
    tel_user = tel_user.translate(tran_zen_han)
    tel_user = unicodedata.normalize('NFKC', ''.join(re.findall(r'\d+', tel_user)))
    print(f'tel_user:{tel_user}（clean_tel_user. in class EntityCreateform2_seller）')
    return tel_user

  def clean_zip_user(self):
    zip_user = self.cleaned_data['zip_user'].translate(tran_zen_han)
    zip_user = unicodedata.normalize('NFKC', ''.join(re.findall(r'\d+', zip_user)))
    print(f'self.cleaned_data[zip_user]={zip_user} (clean_zip_user in EntityCreateForm2_seller)')
    return zip_user

  def clean_address1(self):
    if self.cleaned_data['address1'] is not None :
      address1 = self.cleaned_data['address1'].translate(tran_zen_han)
      print(f'self.cleaned_data[address1]={address1} (in EntityCreateForm2_seller)')
      return address1

    else: raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')


class EntityCreateForm2_seller(forms.Form):

  """ 法人で登録する場合のフォーム """

  entityname = forms.CharField(
    label='取引主体名', max_length=100, required=True, validators=[name_validator])  # 個人の場合はpersonnameと同じ情報となる
  representative = forms.CharField(
    label='代表者名', max_length=100, required=True, validators=[name_validator])
  tel_entity = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  zip_entity = forms.CharField(label='郵便番号', max_length=15, required=True,  validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=40, required=True)
  address2 = forms.CharField(label='住所２', max_length=40, required=True)
  address3 = forms.CharField(label='住所３', max_length=40, required=True)

  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100, required=False)
  title = forms.CharField(label='役職名', max_length=100, required=False)

  def __init__(self, *args, **kwargs):
    #self.userType2 = kwargs.pop('userType2', None)
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'
    self.fields['tel_entity'].widget.attrs['placeholder'] = '数字のみ、ご記載ください'
    self.fields['zip_entity'].widget.attrs['placeholder'] = '数字のみ、ご記載ください'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみ、ご記載ください'

  def clean_entityname(self):
    input = self.cleaned_data['entityname']
    if input != None or input !="":
      if LegalEntity.objects.filter(entityname=input).count() >= 1:
        raise forms.ValidationError('同じ名前での登録があります。他の名前でご登録ください。')
      return unicodedata.normalize('NFKC', input)
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_representative(self):
    representative = self.cleaned_data.get('representative')
    print(f'self.cleaned_data[entityname]={representative} (in EntityCreateForm2_seller)')
    if representative is None :
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
    return representative

  def clean_tel_entity(self):
    tel_entity = str(self.cleaned_data['tel_entity'])
    tel_entity = tel_entity.translate(tran_zen_han)
    tel_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_entity)))
    print(f'tel2:{tel_entity}（clean_tel_entity. in class EntityCreateForm2_seller）')
    return tel_entity
    
  def clean_zip_entity(self):
    zip1 = self.cleaned_data['zip_entity'].translate(tran_zen_han)
    zip2 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', zip1)))
    return zip2
  
  def clean_address1(self):
    if self.cleaned_data['address1'] is not None :
      address1 = self.cleaned_data['address1'].translate(tran_zen_han)
      print(f'self.cleaned_data[address1]={address1} (in EntityCreateForm2_seller)')
      return address1

    else: raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname(self):
    lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
    return unicodedata.normalize('NFKC', lastname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_lastname_kana(self):
    lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
    lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
    print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in EntityCreateForm2_seller')
    if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return lastname_kana
  
    
  def clean_firstname(self):
    firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
    return unicodedata.normalize('NFKC', firstname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_firstname_kana(self):
    firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
    firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
    if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return firstname_kana

  def clean_tel_user(self):
    tel_user = str(self.cleaned_data['tel_user'])
    tel_user = tel_user.translate(tran_zen_han)
    tel_user = unicodedata.normalize('NFKC', ''.join(re.findall(r'\d+', tel_user)))
    print(f'tel_user:{tel_user}（clean_tel_user. in class EntityCreateform_seller）')
    return tel_user

  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in EntityCreateForm2_seller)')
    if department is not None:
      return unicodedata.normalize('NFKC', department)
    return department

  def clean_title(self):
    title = self.cleaned_data['title']
    if title is not None:
      return unicodedata.normalize('NFKC', title)
    return title


class AgreementConfirmForm_seller(forms.Form):

  class Meta:
    model = LegalEntity
    fields = ('membershipConsent_boolean')


# 260325 利用しなくて済む形に変更
#class UserAddForm_seller(forms.Form):

#  #applyUser_id = forms.IntegerField(label='申請者ユーザーID')
#  canApproveAll = forms.BooleanField(label='承認権限（全部）')
#  canApproveAdd = forms.BooleanField(label='承認権限（参加）')
#  canApproveQpay = forms.BooleanField(label='承認権限（Qpay）')
#
#  def __init__(self, *args, **kwargs):
#    super().__init__(*args, **kwargs)
#    #for field in self.fields.values():
#    #  field.widget.attrs['class'] = 'form-check form-switch'


# 25/08/30追加 
class PermissionUpdateForm_seller(forms.Form):

  canApproveAll = forms.BooleanField(label='承認権限（全部）')
  canApproveChg = forms.BooleanField(label='承認権限（変更）')
  canApproveQpay = forms.BooleanField(label='承認権限（Qpay）')

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    #for field in self.fields.values():
    #  field.widget.attrs['class'] = 'form-check form-switch'


class BankSelectForm(forms.Form):

  bankSelect = forms.ChoiceField(
    choices=[],  # ビュー側で動的に割り当てる場合は空で初期化
    error_messages={
      'required': '金融機関を選択してください。'})

  branchSelect = forms.ChoiceField(
    choices=[],  # ビュー側で動的に割り当てる場合は空で初期化
    error_messages={
      'required': '金融機関と支店を選択してください。'})

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)


  def clean_bankSelect(self):
    bankCode = self.cleaned_data.get('bankSelect')
    print(f'self.cleaned_data[bankCode]={bankCode} (in BankSelectForm)')
  
    # 未選択（初期値の空白）の場合のエラーチェック
    if not bankCode:
      raise forms.ValidationError('金融機関を選択してください')
    return bankCode


  def clean_branchSelect(self):
    branchCode = self.cleaned_data.get('branchSelect')
    print(f'self.cleaned_data[branchCode]={branchCode} (in BankSelectForm)')

    # 未選択（初期値の空白）の場合のエラーチェック
    if not branchCode:
      raise forms.ValidationError('金融機関と支店を選択してください')
    return branchCode


# 24/07/14作成
class BankAccountForm(forms.ModelForm):

  class Meta:
    model = BankAccount
    fields = (
      'bankCode',
      'bankName',
      'branchCode',
      'branchName',
      'holderName',
      'accountNumber',
    ) 

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

#  def clean_holdername(self):
#    holdername = self.cleaned_data.get('holdername')
#    print(f'pass1 self.cleaned_data[accountNumber]={holdername} (blank in BankAccountForm)')
#    if holdername is None or "None" or "" :
#      print(f'pass2 self.cleaned_data[accountNumber]={holdername} (hodername is None or blank in BankAccountForm)')
#      raise forms.ValidationError('口座名義を入力してください')
#
#    return unicodedata.normalize('NFKC', holdername)

#  def clean_accountNumber(self):
#    accountNumber = self.cleaned_data.get('accountNumber')
#    print(f'pass3 self.cleaned_data[accountNumber]={accountNumber} (in BankAccountForm)')
#    if accountNumber is None or "None" or "" :
#      print(f'pass4 self.cleaned_data[accountNumber]={accountNumber} (in BankAccountForm)')
#      raise forms.ValidationError('口座番号を入力してください')
#
#    return accountNumber



# 25/05/17 パスワード変更用
class MyPasswordChangeForm(PasswordChangeForm):
    """パスワード変更フォーム"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            print(f'field.label={field.label}')

            field.widget.attrs['class'] = 'form-control'

""" 25/11/147 パスワードリセット用 """
# SetPasswordFormnのソース
# https://github.com/django/django/blob/stable/5.2.x/django/contrib/auth/forms.py#L508
# new_password1, new_password2 = SetPasswordMixin.create_password_fields(
#    label1=_("New password"), label2=_("New password confirmation")
#    )

class MyPasswordResetForm(SetPasswordForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class ProfileEditForm_buyer(forms.Form):

  """ パートナー情報 """
  entityname = forms.CharField(label='取引主体名', max_length=100)
  representative = forms.CharField(label='代表者名', max_length=100)
  tel_entity = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))

  zip_entity = forms.CharField(label='郵便番号', max_length=15, required=True, validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=30)
  address2 = forms.CharField(label='住所２', max_length=20)
  address3 = forms.CharField(label='住所３', max_length=30)

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100)
  title = forms.CharField(label='役職名', max_length=100)

  def __init__(self, *args, **kwargs, ):
    #self.nextCase = kwargs.pop('nextCase', None)
    # 260103 ①パートナー追加と②ユーザー追加の場合に分ける
 
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    # 注釈が必要な項目だけ
    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'

    self.fields['tel_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['zip_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください。'
  
  def clean_entityname(self):
    input = self.cleaned_data['entityname']

    if input != None or input !="":
      return unicodedata.normalize('NFKC', input)

    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_representative(self):
    input = self.cleaned_data['representative']
    if input != None and input != "":
      return unicodedata.normalize('NFKC', input)   
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')


  def clean_tel_entity(self):
    tel_entity = str(self.cleaned_data['tel_entity'])
    if tel_entity != None and tel_entity != "":
      tel_entity = tel_entity.translate(tran_zen_han)
      tel_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_entity)))
      print(f'tel_entity:{tel_entity}（clean_tel_entity. in class ProfileEditForm_buyer）')
      return tel_entity
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_zip_entity(self):
    if self.cleaned_data['zip_entity'] is not None:
      zip_entity = self.cleaned_data['zip_entity'].translate(tran_zen_han)
      zip_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', zip_entity)))
      return zip_entity
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address1(self):
    address1 = self.cleaned_data.get('address1')
    print(f'self.cleaned_data[address1]={address1} (in ProfileEditForm_buyer)')
    if address1 is None :
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
    return address1
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname(self):
    lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
    return unicodedata.normalize('NFKC', lastname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_lastname_kana(self):
    lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
    lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
    print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in ProfileEditForm_buyer')
    if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return lastname_kana
  
    
  def clean_firstname(self):
    firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
    return unicodedata.normalize('NFKC', firstname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_firstname_kana(self):
    firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
    firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
    if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return firstname_kana


  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class ProfileEditForm_buyer）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in ProfileEditForm_buyer)')
    return unicodedata.normalize('NFKC', department)

  def clean_title(self):
    title = self.cleaned_data['title']
    return unicodedata.normalize('NFKC', title)

class InfoEvidenceForm(forms.ModelForm):

  class Meta:
    model = CorpInfo
    fields = (
      'evidence',
    )
    #widgets= {'sellUser_personname':forms.HiddenInput(), 'sellEntityname':forms.HiddenInput()}

  # ★全部のフィールドに'form-control'をセットするべきか？ 2025/02/14
  def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
            # field.widget.attrs['placeholder'] = field.label


class ProfileEditForm1_seller(forms.Form):

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  """ エンティティとしての情報 """
  zip_entity = forms.CharField(label='郵便番号', max_length=15, required=True, validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=30)
  address2 = forms.CharField(label='住所２', max_length=20)
  address3 = forms.CharField(label='住所３', max_length=30)


  def __init__(self, *args, **kwargs, ):
    #self.nextCase = kwargs.pop('nextCase', None)
    # 260103 ①パートナー追加と②ユーザー追加の場合に分ける
 
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    # 注釈が必要な項目だけ
    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください。'

    self.fields['zip_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
  

  def clean_lastname(self):
    lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
    return unicodedata.normalize('NFKC', lastname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_lastname_kana(self):
    lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
    lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
    print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in ProfileEditForm_seller')
    if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return lastname_kana
  
    
  def clean_firstname(self):
    firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
    return unicodedata.normalize('NFKC', firstname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_firstname_kana(self):
    firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
    firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
    if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return firstname_kana

  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class ProfileEditForm_seller）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_zip_entity(self):
    if self.cleaned_data['zip_entity'] is not None:
      zip_entity = self.cleaned_data['zip_entity'].translate(tran_zen_han)
      zip_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', zip_entity)))
      return zip_entity
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address1(self):
    address1 = self.cleaned_data.get('address1')
    print(f'self.cleaned_data[address1]={address1} (in ProfileEditForm_seller)')
    if address1 is None :
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
    return address1
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')


class ProfileEditForm2_seller(forms.Form):

  """ パートナー情報 """
  entityname = forms.CharField(label='取引主体名', max_length=100)
  representative = forms.CharField(label='代表者名', max_length=100)
  tel_entity = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))

  zip_entity = forms.CharField(label='郵便番号', max_length=15, required=True, validators=[zip_validator])
  address1 = forms.CharField(label='住所１', max_length=30)
  address2 = forms.CharField(label='住所２', max_length=20)
  address3 = forms.CharField(label='住所３', max_length=30)

  """ ユーザー情報 """
  lastname = forms.CharField(label='姓（last name）', max_length=50, required=True, validators=[name_validator])
  firstname = forms.CharField(label='名（first name）', max_length=50, required=True, validators=[name_validator])
  lastname_kana = forms.CharField(label='姓（フリガナ）', max_length=50, required=True, validators=[name_validator])
  firstname_kana = forms.CharField(label='名（フリガナ）', max_length=50, required=True, validators=[name_validator])

  tel_user = PhoneNumberField(
    label='電話番号', required=True, region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},
    widget=forms.TextInput(attrs={'placeholder': '例：09012345678'}))
  department = forms.CharField(label='部署名', max_length=100)
  title = forms.CharField(label='役職名', max_length=100)

  def __init__(self, *args, **kwargs, ):
    #self.nextCase = kwargs.pop('nextCase', None)
    # 260103 ①パートナー追加と②ユーザー追加の場合に分ける
 
    super().__init__(*args, **kwargs)
      
    for field in self.fields.values():
      field.widget.attrs['class'] = 'form-control'

    # 注釈が必要な項目だけ
    self.fields['lastname'].widget.attrs['placeholder'] = '例：山田'
    self.fields['firstname'].widget.attrs['placeholder'] = '例：太郎'
    self.fields['lastname_kana'].widget.attrs['placeholder'] = '例：ヤマダ'
    self.fields['firstname_kana'].widget.attrs['placeholder'] = '例：タロウ'

    self.fields['tel_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['zip_entity'].widget.attrs['placeholder'] = '数字のみご記載ください。'
    self.fields['tel_user'].widget.attrs['placeholder'] = '数字のみご記載ください。'
  
  def clean_entityname(self):
    input = self.cleaned_data['entityname']

    if input != None or input !="":
      return unicodedata.normalize('NFKC', input)
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_representative(self):
    input = self.cleaned_data['representative']
    if input != None and input != "":
      return unicodedata.normalize('NFKC', input)   
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')


  def clean_tel_entity(self):
    input = str(self.cleaned_data['tel_entity'])
    if input != None and input != "":
      input = input.translate(tran_zen_han)
      input = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', input)))
      print(f'tel_entity:{input}（clean_tel_entity. in class ProfileEditForm_seller）')
      return input
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_zip_entity(self):
    if self.cleaned_data['zip_entity'] is not None:
      zip_entity = self.cleaned_data['zip_entity'].translate(tran_zen_han)
      zip_entity = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', zip_entity)))
      return zip_entity
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address1(self):
    address1 = self.cleaned_data.get('address1')
    print(f'self.cleaned_data[address1]={address1} (in ProfileEditForm_seller)')
    if address1 is None :
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')
    return address1
  
  def clean_address2(self):
    if self.cleaned_data['address2'] is not None:
      address2 = self.cleaned_data['address2'].translate(tran_zen_han)
      return address2
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_address3(self):
    if self.cleaned_data['address3'] is not None:
      address3 = self.cleaned_data['address3'].translate(tran_zen_han)
      address3 = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', address3)))
      return address3
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_lastname(self):
    lastname = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname'])
    return unicodedata.normalize('NFKC', lastname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_lastname_kana(self):
    lastname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['lastname_kana']) # スペースとタブを削除
    lastname_kana = unicodedata.normalize('NFKC', lastname_kana)
    print(f'lastname_kana={lastname_kana} in def clean_lastname_kana in ProfileEditForm_seller')
    if bool(re.search(r'[ァ-ヶ]', lastname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return lastname_kana
  
    
  def clean_firstname(self):
    firstname = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname'])
    return unicodedata.normalize('NFKC', firstname)
    # unicodedaata.normalize('NFKC',)で「unicodeの正規化」
    # カタカナは半角を全角に、数字は全角を半角にする

  def clean_firstname_kana(self):
    firstname_kana = re.sub("[\u3000 \t]", "", self.cleaned_data['firstname_kana'])
    firstname_kana = unicodedata.normalize('NFKC', firstname_kana)
    if bool(re.search(r'[ァ-ヶ]', firstname_kana)) == False:
      raise forms.ValidationError('カナ以外の文字が入力されています')
    return firstname_kana


  def clean_tel_user(self):
    if self.cleaned_data['tel_user'] is not None:
      tel_user = str(self.cleaned_data['tel_user'])
      tel_user = tel_user.translate(tran_zen_han)
      tel_user = unicodedata.normalize('NFKC', ''.join(re.findall('[0-9０-９]+', tel_user)))
      print(f'tel_user:{tel_user}（clean_tel_user. in class ProfileEditForm_seller）')
      return tel_user
    else:
      raise forms.ValidationError('この項目は必須となります。ご入力お願いたします。')

  def clean_department(self):
    department = self.cleaned_data['department']
    print(f'self.cleaned_data[department]={department} (clean_department in ProfileEditForm_seller)')
    return unicodedata.normalize('NFKC', department)

  def clean_title(self):
    title = self.cleaned_data['title']
    return unicodedata.normalize('NFKC', title)


class SendbackInfoForm_corpInfo(forms.Form):

  CHOICES = [
    ('入力に誤りがある', '入力に誤りがある'),
    ('証明書類が適切でない', '証明書類が適切でない'),
    ('画像の写りが不十分', '画像の写りが不十分'),
    ('その他', 'その他'),
  ]

  reason_radio = forms.ChoiceField(
    label="差戻理由",
    choices=CHOICES,
    widget=forms.RadioSelect(attrs={'class': 'form-check-input'}), # 基本のBootstrapクラス
    required=True,
  )

  # その他理由の場合の記載
  reason_text = forms.CharField(
    max_length=100, required=False, label="その他理由")
    
  # ゲストへのメッセージ
  message = forms.CharField(
    max_length=200, widget=forms.Textarea(), required=False, label="メッセージ")


  def clean_reason_radio(self):
    reason_radio = self.cleaned_data['reason_radio']
    print(f'self.cleaned_data[reason_radio]={reason_radio} (clean_reason_radio in SendbackInfo_corpInfo)')

    if reason_radio is None or reason_radio != '':
      raise forms.ValidationError('必ず差戻の理由を選択してください。')
    return unicodedata.normalize('NFKC', reason_radio)

  def clean_reason_text(self):
    reason_text = self.cleaned_data['reason_text']
    print(f'self.cleaned_data[reason_text]={reason_text} (clean_reason_text in SendbackInfoForm_corpInfo)')
    if self.cleaned_data['reason_radio'] == 'その他':
      if reason_text is None or reason_text != '':
        raise forms.ValidationError('その他をご選択された場合は、理由をご記載ください。')
    else:
      return unicodedata.normalize('NFKC', reason_text)

  def clean_message(self):
    message = self.cleaned_data['message']
    print(f'self.cleaned_data[message]={message} (clean_message in SendbackInfoForm_corpInfo)')
    return unicodedata.normalize('NFKC', message)


import unicodedata
from django import forms

class ReasonCommentForm(forms.Form):  # クラス名は一般的に大文字開始が推奨されます

  reason_check = forms.BooleanField( # BooleanField に変更
    label="理由伝達フラグ",
    widget=forms.CheckboxInput,     # CheckboxInput に変更（デフォルトなので省略も可）
    required=False,
  )

  reason_comment = forms.CharField(
    max_length=200,
    widget=forms.Textarea(attrs={'class':'form-control', 'rows':2}), # スタイル調整
    required=False,
    label="メッセージ"
  )

  #def clean_reason_check(self):  # ブール型なのでチェック不要
  #  reason_check = self.cleaned_data.get('reason_check')
  #  print(f'self.cleaned_data[reason_check]={reason_check} (clean_reason_check)')           
  #  return unicodedata.normalize('NFKC', reason_check)

  def clean_reason_comment(self):
    reason_comment = self.cleaned_data.get('reason_comment', '')
    print(f'self.cleaned_data[reason_comment]={reason_comment} (clean_reason_comment)')
    return unicodedata.normalize('NFKC', reason_comment)

class AccountDeleteForm_user(forms.Form):
    REASON_CHOICES = [
        ("1", "経済的余裕ができた"),
        ("2", "他の資金調達が使える"),
        ("3", "会社又は仕事を辞める"),
        ("other", "その他"),
    ]

    # 必須にする場合は required=True (デフォルト) に設定します
    userReason_radio = forms.ChoiceField(
        label="退会理由",
        choices=REASON_CHOICES,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
        required=True,
    )

    reason_comment = forms.CharField(
        label="その他理由",
        max_length=100,
        required=False,
    )

    message = forms.CharField(
        label="メッセージ",
        max_length=200,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        # viewから渡される radioValue を取得
        self.radioValue = kwargs.pop("radioValue", None)
        super().__init__(*args, **kwargs)

    def clean_userReason_radio(self):
      # .get() で安全に取得
      userReason_radio = self.cleaned_data.get("userReason_radio")
      # f-string内のクォーテーションの重複を修正
      print(f"self.cleaned_data['userReason_radio']={userReason_radio} (clean_userReason_radio in DeleteReasonForm_user)")

      if not userReason_radio:
        raise forms.ValidationError("必ず退会理由を選択してください。")

      return unicodedata.normalize("NFKC", userReason_radio)

    def clean_reason_comment(self):
      reason_comment = self.cleaned_data.get("reason_comment", "")
      print(f"self.cleaned_data['reason_comment']={reason_comment} (clean_reason_comment in DeleteReasonForm_user)")

      chosen_radio = self.radioValue or self.cleaned_data.get("reason_radio")
      if chosen_radio == "other":
        if not reason_comment or reason_comment.strip() == "":
          raise forms.ValidationError("その他を選択した場合は理由をご記載ください。")

      return unicodedata.normalize("NFKC", reason_comment)

    def clean_message(self):
      message = self.cleaned_data.get("message", "")
      print(f"self.cleaned_data['message']={message} (clean_message in DeleteReasonForm_user)")
      return unicodedata.normalize("NFKC", message)


class AccountDeleteForm_entity(forms.Form):

  # choices = [(保存される値, 表示されるラベル), ...]
  #TARGET_CHOICES = [
  #  ("user", "ユーザーの退会"),
  #  ("entity", "パートナーの退会"),
  #]
  #target = forms.ChoiceField(
  #    choices=TARGET_CHOICES,
  #    widget=forms.Select,  # セレクトボックスを指定（デフォルトでもChoiceFieldはSelectになる）
  #    label="対象",
  #)

  REASON_CHOICES = [
    ('1', '資金繰りに余裕ができた'),
    ('2', '他の資金調達が使える'),
    ('3', '会社を辞める'),
    ('other', 'その他'),
  ]
  
  entityReason_radio = forms.ChoiceField(
    label="退会理由",
    choices=REASON_CHOICES,
    widget=forms.RadioSelect(attrs={'class': 'form-check-input'}), # 基本のBootstrapクラス
    required=False,
  )
  # その他理由の場合の記載
  reason_comment = forms.CharField(
    label="その他理由", max_length=100,
    required=False, )
    
  # ゲストへのメッセージ
  message = forms.CharField(
    label="メッセージ", max_length=200, widget=forms.Textarea(attrs={'class':'form-control', 'rows':2}),
    required=False,)

  def __init__(self, *args, **kwargs):
    self.radioValue = kwargs.pop('radioValue', None)
    super().__init__(*args, **kwargs)

  def clean_entityReason_radio(self):
    entityReason_radio = self.cleaned_data['entityReason_radio']
    print(f'self.cleaned_data[reason_radio={entityReason_radio} (clean_entityReason_radio in DeleteReasonForm_entity)')
    if entityReason_radio is None or entityReason_radio == '':
      raise forms.ValidationError('必ず差戻の理由を選択してください。')
    return unicodedata.normalize('NFKC', entityReason_radio)

  def clean_reason_comment(self):
    reason_comment = self.cleaned_data['reason_comment']
    print(f'self.cleaned_data[reason_comment]={reason_comment} (clean_reason_comment in DeleteReasonForm_entity)')
    if self.radioValue == 'other':
      if reason_comment == '' or reason_comment is None:
        raise forms.ValidationError('その他を選択した場合は理由をご記載ください。')
    
    return unicodedata.normalize('NFKC', reason_comment)

  def clean_message(self):
    message = self.cleaned_data['message']
    print(f'self.cleaned_data[message]={message} (clean_message in DeleteReasonForm_entity)')
    return unicodedata.normalize('NFKC', message)