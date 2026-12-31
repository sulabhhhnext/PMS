from django.urls import path

from . import views

app_name = 'prisoners'

urlpatterns = [
    path('', views.prisoner_list, name='list'),
    path('add/', views.prisoner_add, name='add'),
    path('<int:pk>/', views.prisoner_detail, name='detail'),
    path('<int:pk>/edit/', views.prisoner_edit, name='edit'),
    path('<int:pk>/delete/', views.prisoner_delete, name='delete'),
]
