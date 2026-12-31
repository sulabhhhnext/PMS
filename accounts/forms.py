from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from core.forms import BootstrapFormMixin


class AdminAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """Django's login form, but only administrators (is_staff) may sign in."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)          # keeps the built-in "inactive account" check
        if not user.is_staff:
            raise ValidationError('This account does not have administrator access.', code='not_admin')
