from django.urls import path
from . import views
app_name='supervisor'
urlpatterns=[
    path('pipeline/<uuid:pipeline_id>/agent/',views.agent,name='agent'),
    path('pipeline/<uuid:pipeline_id>/agent/run/',views.agent_run,name='agent_run'),
    path('pipeline/<uuid:pipeline_id>/',views.prepare,name='prepare'),
    path('pipeline/<uuid:pipeline_id>/start/',views.create,name='start'),
    path('<uuid:pk>/',views.detail,name='detail'),
    path('<uuid:pk>/refresh/',views.refresh,name='refresh'),
    path('<uuid:pk>/cancel/',views.stop,name='cancel'),
    path('<uuid:pk>/advice/',views.advice,name='advice'),
    path('<uuid:pk>/agent/',views.agent_status,name='agent_status'),
    path('<uuid:pk>/agent/status.json',views.agent_status_json,name='agent_status_json'),
    path('<uuid:pk>/agent/refresh/',views.agent_refresh,name='agent_refresh'),
    path('<uuid:pk>/agent/authorize/',views.agent_authorize,name='agent_authorize'),
    path('<uuid:pk>/steps/<uuid:step_id>/request/',views.submit,name='request'),
]
