from django.db import models
from accounts.models import CustomUnicodeUsernameValidator

name_validator = CustomUnicodeUsernameValidator() #\ー\―\－\‐\₋\-\⁻

class Contact(models.Model):

    """ ステータスの定義 """
    STATUS_CHOICES = [
        ('unread', '未読/未対応'),
        ('processing', '対応中'),
        ('completed', '対応完了'),
    ]

    """ お問合せ情報 """
    name = models.CharField(max_length=50, verbose_name='名前', validators=[name_validator])
    email = models.EmailField(max_length=100, verbose_name='アドレス')
    subject = models.CharField(max_length=100, verbose_name='件名')  
    message = models.CharField(max_length=100, verbose_name='お問合わせ内容')

    # 管理用のフィールド
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unread', verbose_name="対応ステータス")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="お問合せ日時")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新日時")

    def __str__(self):
        return self.name
