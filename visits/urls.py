from django.urls import path

from . import views

app_name = 'visits'

urlpatterns = [
    path('', views.visit_list, name='list'),
    path('add/', views.visit_add, name='add'),
    path('<int:pk>/edit/', views.visit_edit, name='edit'),
    path('<int:pk>/status/<str:status>/', views.visit_set_status, name='set_status'),
    path('<int:pk>/delete/', views.visit_delete, name='delete'),
]
