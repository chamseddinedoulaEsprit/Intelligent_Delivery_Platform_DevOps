from django.urls import include, path
from console import views

urlpatterns = [path('', views.home, name='home'), path('login/', views.login, name='login'), path('logout/', views.logout, name='logout'), path('plan/', views.plan, name='plan'), path('runs/<uuid:pk>/', views.run, name='run'), path('runs/<uuid:pk>/start/', views.start, name='start'), path('health/', views.health)]

urlpatterns += [path('projects/', include('workflow.urls'))]

urlpatterns += [path('workspace/', include('delivery.urls'))]
urlpatterns += [path('investigations/', include('supervisor.urls'))]
urlpatterns += [path('ci/', include('ci_integration.urls'))]
