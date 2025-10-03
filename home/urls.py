from django.contrib import admin
from django.urls import path, include   # include ni import qildik

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('orders.urls')),  # API endpointlar
]
