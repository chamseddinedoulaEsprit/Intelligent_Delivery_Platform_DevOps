from django.urls import path
from . import views
app_name='ci'
urlpatterns=[
    path('',views.index,name='index'),path('connect/',views.connect,name='connect'),
    path('import/',views.collect,name='import'),
    path('<uuid:pk>/catalog/',views.catalog,name='catalog')]
