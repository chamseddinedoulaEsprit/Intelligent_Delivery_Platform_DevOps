from django.urls import path
from . import views

app_name = 'workflow'
urlpatterns = [
    path('', views.project_list, name='project_list'),
    path('new/', views.project_create, name='project_create'),
    path('<uuid:project_id>/', views.project_detail, name='project_detail'),
    path('<uuid:project_id>/repositories/new/', views.repository_create, name='repository_create'),
    path('<uuid:project_id>/repositories/<uuid:repository_id>/', views.repository_detail, name='repository_detail'),
    path('<uuid:project_id>/repositories/<uuid:repository_id>/validate/', views.repository_validate, name='repository_validate'),
    path('<uuid:project_id>/repositories/<uuid:repository_id>/import/', views.repository_import, name='repository_import'),
]
