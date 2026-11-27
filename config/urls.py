from django.contrib.auth import views as auth_views
from django.urls import include, path

from desk.forms import SignInForm
from desk.views import register

urlpatterns = [
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            authentication_form=SignInForm,
        ),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/register/", register, name="register"),
    path("", include("desk.urls")),
]
