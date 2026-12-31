from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def admin_required(view_func):
    """
    Protect a view so that only signed-in administrators can open it.

    * Not signed in  -> redirected to the login page (settings.LOGIN_URL)
    * Signed in but not staff -> 403 "Access denied" page
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return login_required(_wrapped)
