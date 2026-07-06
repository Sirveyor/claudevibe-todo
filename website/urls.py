from django.contrib.auth import views as auth_views
from django.urls import path
from . import views


urlpatterns = [
	path('', views.home, name='home'),
	path('login/', views.CustomLoginView.as_view(), name='login'),
	path('logout/', auth_views.LogoutView.as_view(), name='logout'),
	path('register/', views.register, name='register'),
	path('day/<int:year>/<int:month>/<int:day>/', views.day_view, name='day_detail'),
	path('profile/', views.profile_view, name='profile'),
]
