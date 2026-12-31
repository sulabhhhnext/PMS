from django.urls import path

from . import views

app_name = 'medical'

urlpatterns = [
    path('', views.medical_list, name='list'),
    path('add/', views.medical_add, name='add'),
    path('<int:pk>/edit/', views.medical_edit, name='edit'),
    path('<int:pk>/status/<str:status>/', views.medical_set_status, name='set_status'),
    path('<int:pk>/delete/', views.medical_delete, name='delete'),
]
