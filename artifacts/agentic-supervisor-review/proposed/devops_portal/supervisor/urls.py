from django.urls import path
from . import views
app_name='supervisor'
urlpatterns=[
    path('pipeline/<uuid:pipeline_id>/',views.prepare,name='prepare'),
    path('pipeline/<uuid:pipeline_id>/start/',views.create,name='start'),
    path('<uuid:pk>/',views.detail,name='detail'),
    path('<uuid:pk>/refresh/',views.refresh,name='refresh'),
    path('<uuid:pk>/cancel/',views.stop,name='cancel'),
    path('<uuid:pk>/advice/',views.advice,name='advice'),
    path('<uuid:pk>/steps/<uuid:step_id>/request/',views.submit,name='request'),
]
