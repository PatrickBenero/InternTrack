import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class ComplexityValidator:
    def validate(self, password, user=None):
        if not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password) or not re.search(r"\d", password):
            raise ValidationError(
                _("Password must include an uppercase letter, a lowercase letter, and a number."),
                code="password_complexity",
            )

    def get_help_text(self):
        return _("Use at least 8 characters with uppercase, lowercase, and a number.")


def validate_phone(value):
    if value in (None, ""):
        return
    if not re.fullmatch(r"\+?[0-9][0-9\-\s]{7,18}", value.strip()):
        raise ValidationError("Enter a valid phone number, for example +91 9876543210.")
