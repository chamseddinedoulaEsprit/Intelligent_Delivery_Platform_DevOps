from django.urls import path
from . import views
app_name='prototype_lab'
urlpatterns=[path('',views.dashboard,name='dashboard'),path('idea/<str:idea>/',views.idea,name='idea'),
 path('idea/<str:idea>/run/',views.execute,name='execute'),path('trace/<uuid:pk>/',views.trace,name='trace'),
 path('trace/<uuid:pk>/explain/',views.explain_view,name='explain'),
 path('memory/',views.memory,name='memory'),path('real/',views.real,name='real'),path('models/',views.models,name='models'),
 path('models/probe/',views.model_probe,name='probe'),path('architecture/',views.architecture,name='architecture')]
