from django.urls import path
from . import views
app_name = 'delivery'
urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('repositories/<uuid:repository_id>/new/', views.create, name='create'),
    path('pipelines/<uuid:pk>/', views.pipeline, name='pipeline'),
    path('pipelines/<uuid:pk>/status.json', views.pipeline_status, name='pipeline_status'),
    path('pipelines/<uuid:pk>/start/', views.start, name='start'),
    path('pipelines/<uuid:pk>/cancel/', views.cancel, name='cancel'),
    path('pipelines/<uuid:pk>/refresh/', views.refresh, name='refresh'),
    path('pipelines/<uuid:pk>/evidence/', views.upload, name='upload'),
    path('pipelines/<uuid:pk>/interventions/', views.intervention, name='intervention'),
    path('evidence/<uuid:pk>/', views.evidence, name='evidence'),
    path('analyses/<uuid:pk>/submit/', views.submit, name='submit'),
    path('objectives/<str:key>/', views.objective, name='objective'),
    path('analytics/', views.trends, name='analytics'),
]
