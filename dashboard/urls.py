from django.urls import path,include
from . import views
from rest_framework import routers
router = routers.DefaultRouter()

router.register('reports',views.ReportView,basename='reports')


urlpatterns = [
    path('',include(router.urls)),
]