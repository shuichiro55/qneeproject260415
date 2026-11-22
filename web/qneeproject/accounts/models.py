from django.contrib.auth import get_user_model
from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.contrib.auth.models import PermissionsMixin, UserManager
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
from phonenumber_field.modelfields import PhoneNumberField
from django.core.mail import send_mail

#from django.contrib.auth.models import AbstractUser
#from django.contrib.auth.validators import ASCIIUsernameValidator

class CustomUnicodeUsernameValidator(UnicodeUsernameValidator):
  # 元の正規表現の末尾に 全角スペース（　）を追加
  regex = r"^[\w.@+ 　（）()-]+$"
  message = _(
    "有効なユーザー名をご入力ください。"
    "文字と数字、@/ ./ +/ -/ _/ 　/ （/ ）/ が入力可能です。"
  )

name_validator = CustomUnicodeUsernameValidator() #\ー\―\－\‐\₋\-\⁻

tel_validator = RegexValidator(
    regex=r'^[0-9０-９]{10,11}$',
    message='数字のみ・ハイフン無しで入力してください。 例：09012345678')
#tel_validator = RegexValidator(regex=r'^[0-9０-９ー―－‐₋⁻-]{1,20}$', message = ("数字のみご入力下さい（最大15桁）　例：09012345678."))

zip_validator = RegexValidator(regex=r'^[0-9０-９]{1,7}$', message = ("7桁の数字のみご入力ください　例: '1234567'"))
  #「 \d → 任意の数字	[0-9]」 「 ^ → 文字列の先頭」、「 $ → 文字列の末尾」
  #取引主体が個人の場合に住所を入れるか検討（選択肢は①入力しない、②郵便番号まで、③全部入力）


class LegalEntity(models.Model):

  choices1 = ((1, 'パートナー'), (2, 'ゲスト'), (3, 'Qnee'))
  type1 = models.IntegerField(default=1, null=False, blank=True, choices=choices1) #ユーザーが入力しない想定

  choices2 = ((1, '個人（非法人）'), (2, '法人'))
  type2 = models.IntegerField(default=1, null=False, blank=True, choices=choices2)

  entityname = models.CharField(
    '取引主体名', max_length=40,
    unique=False, null=False, blank=False, default="",
    error_messages={
      # %(limit_value)d や %(show_value)d を使うと動的に文字数を表示できます
      'max_length': '%(limit_value)d文字以内で入力してください（現在%(show_value)d文字）',
    },
    validators=[name_validator],
  )

  representative = models.CharField(
    '代表者名', max_length=30,
    unique=False, null=True, blank=True,
    validators=[name_validator],
    # error_messages={'unique': _("ご記載の名前は既に使われています")},
  )

  #######################################
  ##  以下は、個人も企業も入力必要な項目  ##
  #######################################

  tel_entity = PhoneNumberField(_('電話番号'), max_length=30,
    null=False, blank=False, default="", region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'})

  zip_entity = models.CharField(_('郵便番号'), max_length=15,
    null=False, blank=False, default="",validators=[zip_validator])
  #企業の場合、住所は全部入力する

  address1 = models.CharField(_('都道府県・区市町村'),
    max_length=30,
    null=True)

  address2 = models.CharField(_('〇丁目〇番〇号'),
    max_length=20,
    null=True)

  address3 = models.CharField(_('建物・マンション名・部屋番号'),
    max_length=30,
    null=True)

  
  # 手数料は加盟企業（発注者）ごとに設定可能とする
  advance_fee_rate = models.DecimalField(max_digits=11, decimal_places=10, default=0.06) # 立替手数料（Seller⇒Qnee）
  referral_fee_rate = models.DecimalField(max_digits=11, decimal_places=10, default=0.015) # 紹介手数料（Qnee⇒Buyer）

  # 前払い申請者の受領口座
  bankAccount = models.OneToOneField('BankAccount',
    null=True, verbose_name='振込口座', on_delete=models.SET_NULL)
  bankAccount_flag = models.IntegerField(_('口座設定フラグ'), null=True, blank=True, default=0)
  # 0：設定なし、1：設定済み

  # 業務委託契約の同意状況、同意日時
  sourcingConsent = models.BooleanField(_('委託契約の合意'),default=False)  
  sourcingConsent_at = models.DateTimeField(
    _('委託契約の合意日時'), null=True, blank=True,)

  termsConsent = models.BooleanField(_('規約同意'),default=False)  
  termsConsent_at = models.DateTimeField(
    _('規約同意の日時'), null=True, blank=True,)

  " 参加が承認された日を記録 "
  joined_at = models.DateTimeField(_('登録日'), null=True, blank=True)


  class Meta: # 管理画面トップでの表示
    verbose_name = 'エンティティ'
    verbose_name_plural = 'エンティティ' #[-s]として複数形で表示されるとき    verbose_name_plural = '銀行口座'
    ordering = ['-joined_at']

  def __str__(self):
    # データを1件だけ扱う場所（「〇〇を追加」「〇〇を変更」など）で
    # 表示される単数形の名前を「エンティティ」に設定しています。
    return f'{self.entityname}'


# email＋パスワードでログインするためにカスタマイズ
class CustomUserManager(UserManager):
  use_in_migrations = True

  def _create_user(self, email, password, **extra_fields):
  
    if not email:
      raise ValueError('The given email must be set')

    email = self.normalize_email(email)
    user = self.model(email=email, **extra_fields)
    user.set_password(password)
    user.save(using=self._db)
    return user

  def create_user(self, email, password=None, **extra_fields):
    extra_fields.setdefault('is_staff', False)
    extra_fields.setdefault('is_superuser', False)
    return self._create_user(email, password, **extra_fields)

  def create_superuser(self, email, password, **extra_fields):
    extra_fields.setdefault('is_staff', True)
    extra_fields.setdefault('is_active', True)
    extra_fields.setdefault('is_superuser', True)

    if extra_fields.get('is_staff') is not True:
      raise ValueError('Superuser must have is_staff=True.')

    if extra_fields.get('is_superuser') is not True:
      raise ValueError('Superuser must have is_superuser=True.')

    return self._create_user(email, password, **extra_fields)


class BankAccount(models.Model):

  holderName =  models.CharField(
    '口座名義', max_length=100,
    unique=False, null=False, blank=False, default="",
  )

  # ★★ 20260628 entiy_idを持つ形からこちらに切り替える
  entity = models.OneToOneField(LegalEntity,
    verbose_name='取引主体',
    null=True, blank=True, default=None,
    on_delete=models.CASCADE,)

  #entity_id = models.IntegerField('エンティティID', null=False, blank=True, default=0)

  bankCode =  models.CharField('金融機関コード', max_length=4, null=False, blank=False)
  bankName =  models.CharField('金融機関名', max_length=25, null=False, blank=False, default="")

  branchCode = models.CharField('支店コード', max_length=3, null=False, blank=False, default="")
  branchName = models.CharField('支店名', max_length=25, null=False, blank=False, default="")

  accountNumber_validator = RegexValidator(regex=r'^[0-9]+$', message = _("口座番号は数字でご入力ください。ex '1234567'"))
  accountNumber = models.CharField('口座番号', max_length=10, null=False, blank=False, default="", validators=[accountNumber_validator])

  class Meta: # 管理画面での表示
    verbose_name = '銀行口座'
    verbose_name_plural = '銀行口座' #[-s]として複数形で表示されるとき    verbose_name_plural = '銀行口座'


class status(models.IntegerChoices):

  """ ユーザーが参加する場合の承認ステータス """
  """ パートナーの一人目の承認はQneeが行い、二人目以降はパートナーの権限者が行う """
  """ ゲスト一人目の承認はパートナーが行い、二人目はゲスト内で行う """
  
  """ 承認された参加者かを判定するフラグ """
  UNPROCCESSED = 0    # 初期値
  ADD_APPLIED = 1     # 申請済み（承認前）
  ADD_APPROVED = 3    # 承認済み
  DISAPPROVED = -3    # 否認済み
  DLT_APPLIED = 5     # 退会申請
  DLT_APPROVED = 7    # 退会承認


class CustomUser(AbstractBaseUser, PermissionsMixin):

  email = models.EmailField('メールアドレス',
    unique=True, blank=False, null=False)

  username = models.CharField(
    _('お名前'),max_length=100,
    unique=False, null=True, blank=True, default="",
  )

  personname = models.CharField(
    _('名前'),max_length=100,
    unique=False, null=True, blank=True, default="",
  )

  personname_kana = models.CharField(
    _('名前（カナ）'), max_length=50,
    unique=False, null=True, blank=True, default="",
  )

  # 260430 firstnameとlastnameはユーザーに分けて入力してもらうために利用
  # ユーザー情報を変更する場合にも利用するためデータを維持
  firstname = models.CharField('名（First Name）',                                                       
    max_length=50,
    unique=False,
    null=True,
    blank=True,
    default="",
  )
  lastname = models.CharField('姓（Last Name）',
    max_length=50,
    unique=False,
    null=True,
    blank=True,
    default="",
  )
  firstname_kana = models.CharField('名のカナ（First Name）',                                                       
    max_length=50,
    unique=False,
    null=True,
    blank=True,
    default="",
  )
  lastname_kana = models.CharField('姓のカナ（Last Name）',
    max_length=50,
    unique=False,
    null=True,
    blank=True,
    default="",
  )

  choice1 = ((0, ''), (1, 'パートナー'), (2, 'ゲスト'), (3, 'Qnee')) #内部管理用

  type1 = models.IntegerField('属性1',
    null=True, blank=True, choices=choice1)

  choice2 = ((0, ''),(1, '個人で利用'), (2, '会社でご利用'))
  type2 = models.IntegerField('属性2',
    null=False, blank=True, default=0, choices=choice2)

  tel_user = PhoneNumberField(_('電話番号'),
    max_length=30, null=False, blank=False, default="", region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},)  # 英語のエラーを日本語に上書き
  
  zip_user = models.CharField(_('郵便番号'),
    max_length=15, null=True, blank=True, default="", validators=[zip_validator])

  entity = models.ForeignKey(LegalEntity,
    verbose_name='取引主体',
    # through="UserEntityRelation",
    null=True, blank=True, default=None,
    on_delete=models.CASCADE,
    related_name='entity_users')


  department = models.CharField(
    _('部署名'), max_length=100,
    null=False, blank=True,  default="")   # Entityが法人の場合

  title = models.CharField(
    _('役職名'), max_length=100,
    null=False, blank=True, default="")  

  is_active = models.BooleanField(_('アクティブ'), default=False)   # 利用規約に同意した時点

  status = models.IntegerField(choices=status.choices,
    default=0, verbose_name='参加承認')
  status_char = models.CharField(max_length=20, null=False, blank=False, default="承認待ち", verbose_name='承認状況')

  # 登録の経過を確認するためのフラグ
  #is_active1 = models.BooleanField(_('アクティブ1'), default=False)  # ユーザー仮登録完了後、メールからのアクセスで本登録開始
  #is_active2 = models.BooleanField(_('アクティブ2'), default=False)  # エンティティ参加（ユーザー追加の場合と新規エンティティ登録の場合がある）

  is_staff = models.BooleanField(_('staff status'), default=False)
  is_admin = models.BooleanField(default=False)

  canApproveAll = models.BooleanField(_('承認権限（全部）'), null=True, default=False)
  canApproveChg = models.BooleanField(_('承認権限（変更）'), null=True, default=False)
  # 各パートナー内、各ゲスト内においてユーザーを追加する際の権限

  canApproveQpay = models.BooleanField(_('承認権限（Qpay）'), null=True, default=False)
  # ゲストであればQpayを申請内容を最終確認する権限
  # パートナーであればゲストからのQpayの申請を承認する権限 

  canReceive = models.BooleanField(_('メール受信'), null=True, default=True)
  # Qneeからのサービスの案内を受信可能か

  created_at = models.DateTimeField(_('作成日時'), default=timezone.now,)

  " パートナー規約、ゲスト規約の同意状況、同意日時 "
  " パートナーとゲストにユーザーが複数存在するケースがあるため、"
  " エンティティとユーザーと双方で同意を確認する建付けとする "
  termsConsent = models.BooleanField(_('規約同意'),default=False)  
  termsConsent_at = models.DateTimeField(
    _('規約同意の日時'), null=True, blank=True,)

  " 参加が承認された日を記録 "
  joined_at = models.DateTimeField(_('登録日'), null=True, blank=True)

  objects = CustomUserManager()

  EMAIL_FIELD = 'email'
  USERNAME_FIELD = 'email'  # ログイン認証やメール送信などで利用
  REQUIRED_FIELDS = [ ]     # ユーザー作成時の必須項目を入れる　既に必須項目を入れるとエラーに

  def clean(self):
    super().clean()
    self.email = self.__class__.objects.normalize_email(self.email)

  def email_user(self, subject, message, from_email=None, **kwargs):
      send_mail(subject, message, from_email, [self.email], **kwargs)

  # ★★　20260621 何をしていたのか要確認
  @property
  def username(self):
    """username属性のゲッター
    他アプリケーションが、username属性にアクセスした場合に備えて定義
    メールアドレスを返す
    """
    return self.email

  class Meta: # 管理画面トップでの表示
    verbose_name = 'ユーザー'
    verbose_name_plural = 'ユーザー' #[-s]として複数形で表示されるとき
    ordering = ['-created_at']

  def __str__(self):
    return f'{self.email}'

from django.core.validators import FileExtensionValidator
import os
import datetime

def user_directory_path(instance, filename):
  dateTime = datetime.datetime.now()  # 現在の時刻を取得
  date_dir = datetime.datetime.now().strftime('%Y%m%d_%H-%M-%S')  # 年/月/日のフォーマットの作成
  time_stamp = datetime.datetime.now().strftime('%H-%M-%S')  # 時-分-秒のフォーマットを作成
  new_filename = time_stamp + filename  # 実際のファイル名と結合
  user_directory = os.path.join(date_dir, new_filename)  # 階層構造にする
  #le = LegalEntity.objects.get(pk=instance.sellerEntity_id)
  print(f'instance.entity_id={instance.applyEntity_id} in accounts, models.py, user_directory_path')
  return "upload/entity{0}/{1}".format(instance.applyEntity_id, user_directory)



""" 会社情報を更新するときの承認ステータス """
class InfoUpdateStatus(models.IntegerChoices):
  HISTORY = -1          # 過去データ（更新完了時後の旧データの保存）
  DEFAULT = 0           # データ生成時（入力データ後、エビデンス登録前）
  UNDER_APPLICATION = 1 # 申請中
  PENDING = 2           # 申請差戻
  APPROVED = 3          # 承認

  DISAPPROVED = -3      # 否認
  

""" 会社情報を更新する場合に、Qneeに承認されるまで更新後データを維持 """
""" このデータを維持することで更新履歴が見れるようにする """
class CorpInfo(models.Model):

  applyUser = models.ForeignKey(CustomUser, verbose_name='ユーザー',
    null=True, blank=True, on_delete=models.CASCADE)
  
  applyEntity = models.ForeignKey(LegalEntity, verbose_name='エンティティ',
    null=True, blank=True, on_delete=models.CASCADE)
  # 「on_delete=models.PROTECT」 
  # このデータがある場合、参照先（親）の削除を防ぐ（ProtectedError）

  status = models.IntegerField(choices=InfoUpdateStatus.choices,
    default=0, verbose_name='更新状況')
  status_char = models.CharField(max_length=20, 
    null=False, blank=False, default="承認待ち", verbose_name='更新状況')

  #is_primary = models.BooleanField(default=False) # 「正」フラグ

  entityname = models.CharField(
    'エンティティ名', max_length=100,
    unique=False, null=True, blank=True, default="",
    validators=[name_validator],)
    #error_messages={'unique':_("ご入力の名前は既に存在します。次のリストからお選び下さい。")},)
  
  representative = models.CharField(
    '代表者名', max_length=100,
    unique=False, null=True, blank=True,
    validators=[name_validator],
    # error_messages={'unique': _("ご記載の名前は既に使われています")},
  )

  #######################################
  ##  以下は、個人も企業も入力必要な項目  ##
  #######################################

  tel_entity = PhoneNumberField(_('電話番号'), max_length=30,
    null=True, blank=True, default="", region="JP",
    error_messages={'invalid': '有効な電話番号を入力してください。'},)  # 英語のエラーを日本語に上書き)

  #企業の場合、住所は全部入力する
  zip_entity = models.CharField(_('郵便番号'), max_length=15,
    null=True, blank=True, default="",validators=[zip_validator])

  address1 = models.CharField(_('都道府県・区市町村'),
    max_length=30,
    null=True)

  address2 = models.CharField(_('〇丁目〇番〇号'),
    max_length=20,
    null=True)

  address3 = models.CharField(_('建物・マンション名・部屋番号'),
    max_length=30,
    null=True)

  evidence = models.FileField(
    _('会社情報の証明（登記情報など）'),
    upload_to = user_directory_path , 
    validators=[FileExtensionValidator(['jpg', 'png', 'jpeg', 'pdf', ])], null=True, default=None) 

  created_at = models.DateTimeField(_('データ作成時点'), default=timezone.now)
  approved_at = models.DateTimeField(_('データ更新時点'), default=timezone.now)
  
  evidence = models.FileField(
    _('更新情報の証明（登記簿謄本など）'),
    upload_to = user_directory_path , 
    validators=[FileExtensionValidator(['jpg', 'png', 'jpeg', 'pdf', ])], null=True, default=None) 

  sendbackReason = models.CharField(
    '差戻理由', max_length=100, unique=False, null=True, blank=True,)
  
  sendbackMessage = models.TextField(
    '差戻理由', max_length=200, unique=False, null=True, blank=True,)


  def save(self, *args, **kwargs):

    # !! コードが分かりずらいの出実際には使わない
    # ファイルパスにID（self.id）を含めるとき、
    # 初回モデル保存時にはIDが存在しないため、
    # モデルを一度保存した後に、データにファイルを格納して再度保存

    if self.id is None:
      uploaded_file = self.evidence # アップロードされたファイルを変数に代入しておく
      self.evidence = None          # 初回データ保存時はfileフィールドがnull（フォルダに保存せず）
      super().save(*args, **kwargs)

      self.evidence = uploaded_file # fileフィールドに値をセット

      if "force_insert" in kwargs:
        kwargs.pop("force_insert")

      print(f'pass1 self.evidence={self.evidence} in accounts.models.py, class CorpInfo_TBU, save()')

    super().save(*args, **kwargs)
    # この段階ではインスタンスIDが存在するので、user_directory_path関数でinstance.idが使える

  class Meta: # 管理画面トップでの表示
    verbose_name = '企業情報'
    verbose_name_plural = '企業情報' #[-s]として複数形で表示されるとき
    ordering = ['-created_at']

  def __str__(self):
    return f'{self.entityname}'

class EventChoices(models.TextChoices):
    JOINED = 'joined',  '参加'
    REJECTED = 'rejected', '否認'
    WITHDRAWN = 'withdrawn', '退会'

class AccountHistory(models.Model):
  """ユーザー・エンティティの参加・参加否認・退会を記録するモデル """

  choices1 = ((1, 'パートナー'), (2, 'ゲスト'), (3, 'Qnee'))
  type1 = models.IntegerField(default=1, null=False, blank=True, choices=choices1) #ユーザーが入力しない想定

  choices2 = ((1, '個人（法人組織でない）'), (2, '法人'))
  type2 = models.IntegerField(default=1, null=False, blank=True, choices=choices2)


  # ユーザーとの紐付け（退会・否認後もログを残すため、SET_NULLやPROTECTを推奨）
  # Custom Userモデルを使用している場合は settings.AUTH_USER_MODEL を指定
  #user = models.ForeignKey(
  #  CustomUser,
  #  on_delete=models.SET_NULL, # 親（参照先）削除時、この項目がNULLに
  #  null=True, blank=True,
  #  related_name='user_acchistory',
  #  verbose_name='ユーザー')

  # アクションの種類（否認か、退会か）
  event_type = models.CharField('状態タイプ',
    max_length=20, choices=EventChoices.choices)
  
  # ユーザーが削除された場合でも、当時の情報を残すためのバックアップフィールド
  email_backup = models.CharField('メールアドレス', max_length=150, blank=True)
  personname_backup = models.CharField('ユーザー名', max_length=150, blank=True)
  entityname_backup = models.CharField('エンティティ名', max_length=150, blank=True)

  # 理由（否認理由や、退会アンケートの理由など）
  reason = models.TextField('理由・備考', blank=True, null=True)

  # Qneeに対するメッセージ
  message = models.TextField('Qnee宛メッセージ', blank=True, null=True)

  # 誰が操作したか（退会は本人、否認は管理者など）
  choices3 = ((1, 'パートナー'), (2, 'ゲスト'), (3, 'Qnee'))
  operator_type1 = models.IntegerField(default=1, null=False, blank=True, choices=choices3) #ユーザーが入力しない想定
  operator_backup = models.CharField(
    '処理者名/メールアドレス', max_length=150, blank=True)

  created_at = models.DateTimeField('記録日時', auto_now_add=True)

  class Meta: # 管理画面トップでの表示
    verbose_name = 'アカウント履歴'
    verbose_name_plural = 'アカウント履歴'
    ordering = ['-created_at']

  def __str__(self):
    return f"{self.personname_backup or self.user} - ({self.created_at})"



