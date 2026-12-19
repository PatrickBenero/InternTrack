from django import forms

from accounts.forms import BootstrapFormMixin
from accounts.roles import is_administrator
from projects.models import Project


class ProjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = ("title", "description", "status", "hold_reason", "start_date", "due_date")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "hold_reason": forms.TextInput(attrs={"show_when": "status:on_hold"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        due = cleaned.get("due_date")
        if start and due and due < start:
            self.add_error("due_date", "Due date cannot be before the start date.")
        if cleaned.get("status") == Project.Status.ON_HOLD and not cleaned.get("hold_reason"):
            self.add_error("hold_reason", "Provide a reason when the project is on hold.")
        return cleaned


def project_choices_for(user):
    qs = Project.objects.all()
    if not is_administrator(user):
        qs = qs.filter(owner=user)
    return qs.order_by("title")
