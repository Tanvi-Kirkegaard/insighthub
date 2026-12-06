from django.urls import path
from .views import UserRegistrationView
from django.contrib.auth.views import LoginView, LogoutView


app_name = "accounts"

urlpatterns = [
    path("register/", UserRegistrationView.as_view(), name="register"),
    path('login/', LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path('logout/', LogoutView.as_view(next_page="core:home"), name="logout"),
]