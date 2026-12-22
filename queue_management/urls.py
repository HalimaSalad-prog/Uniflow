from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('join/<int:dept_id>/', views.join, name='join'),
    path('staff/', views.staff, name='staff'),
    path('staff/call/<int:dept_id>/', views.call_next, name='call_next'),
    path('staff/ticket/<int:ticket_id>/<str:action>/', views.finish, name='finish'),
        path('qr/<int:ticket_id>/', views.qr, name='qr'),
            path('staff/analytics/', views.analytics, name='analytics'),
]