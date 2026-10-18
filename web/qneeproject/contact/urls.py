from django.urls import path
from contact import views

app_name = 'contact'

urlpatterns = [

  path('contact_corp/', views.ContactView_corp.as_view(), name='contact_corp'),  # 26/10/12追加
  path('contact_buyer/', views.ContactView_buyer.as_view(), name='contact_buyer'),  # 24/06/30追加
  path('contact_seller/', views.ContactView_seller.as_view(), name='contact_seller'),  # 24/06/30追加
  ]