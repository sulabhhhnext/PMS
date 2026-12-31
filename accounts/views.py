from django.contrib.auth.views import LoginView

from .forms import AdminAuthenticationForm


class AdminLoginView(LoginView):
    template_name = 'login.html'
    authentication_form = AdminAuthenticationForm
    redirect_authenticated_user = True      # already signed in? skip the login page
