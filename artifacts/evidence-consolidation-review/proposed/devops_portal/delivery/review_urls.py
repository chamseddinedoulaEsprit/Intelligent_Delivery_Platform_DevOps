from portal.urls import urlpatterns as existing
from django.urls import path, include
urlpatterns = list(existing)
if not any(str(p.pattern) == 'workspace/' for p in urlpatterns):
    urlpatterns.append(path('workspace/', include('delivery.urls')))
