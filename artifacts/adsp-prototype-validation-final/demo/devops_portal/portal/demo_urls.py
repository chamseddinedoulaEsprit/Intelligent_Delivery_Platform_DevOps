from django.urls import path,include
from .urls import urlpatterns
urlpatterns=[path('validation/',include('prototype_lab.urls')),*urlpatterns]
