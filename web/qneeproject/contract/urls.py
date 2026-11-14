from django.urls import path
from . import views
from django.views.generic import TemplateView

app_name = 'contract'

urlpatterns = [
  path('contrCreate/', TemplateView.as_view(template_name="contract/buyer/contrCreate.html"), name='contrCreate'),  # 26/10/20追加

]