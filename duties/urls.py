from django.urls import path

from . import views

app_name = 'duties'

urlpatterns = [
    path('', views.duty_list, name='list'),
    path('add/', views.duty_add, name='add'),
    path('<int:pk>/edit/', views.duty_edit, name='edit'),
    path('<int:pk>/delete/', views.duty_delete, name='delete'),
]
