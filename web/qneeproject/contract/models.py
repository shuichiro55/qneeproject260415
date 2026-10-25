from django.db import models
from accounts.models import CustomUser, LegalEntity

class ContractTemplate(models.Model):
    
    """契約書の規定（テンプレート）を保持するモデル"""
    title = models.CharField("条項タイトル", max_length=200)
    content = models.TextField("規定本文")
    order = models.IntegerField("表示順", default=0)

    def __str__(self):
        return self.title

class Contract(models.Model):
    
    """作成された請負契約書"""
    STATUS_CHOICES = [
        ('draft', '下書き'),
        ('sent', '確認待ち'),
        ('signed', '締結完了'),
    ]

    title = models.CharField("契約名", max_length=200)
    buyEntity = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='buyEntity_contracts', verbose_name="発注者")
    sellEntity = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='sellEntity_contracts', verbose_name="受注者")
    amount = models.IntegerField("請負金額")
    content = models.TextField("契約書全文")
    status = models.CharField("ステータス", max_length=10, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"