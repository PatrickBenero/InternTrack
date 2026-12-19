from django import forms

from accounts.forms import BootstrapFormMixin
from projects.forms import project_choices_for
from tasks.models import Submission, Task


class TaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = (
            "project",
            "title",
            "description",
            "status",
            "priority",
            "priority_justification",
            "due_date",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "priority_justification": forms.TextInput(attrs={"show_when": "priority:high"}),
        }

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["project"].queryset = project_choices_for(user)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("priority") == Task.Priority.HIGH and not cleaned.get("priority_justification"):
            self.add_error("priority_justification", "High priority tasks need a short justification.")
        project = cleaned.get("project")
        due = cleaned.get("due_date")
        if project and due and project.due_date and due > project.due_date:
            self.add_error("due_date", "Task due date cannot be after the project due date.")
        return cleaned


class SubmissionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Submission
        fields = ("notes", "link", "attachment")
        widgets = {"notes": forms.Textarea(attrs={"rows": 5})}

    def clean_notes(self):
        notes = self.cleaned_data["notes"].strip()
        if len(notes) < 10:
            raise forms.ValidationError("Describe your work in at least 10 characters.")
        return notes

    def clean_attachment(self):
        upload = self.cleaned_data.get("attachment")
        if not upload:
            return upload
        if upload.size > 5 * 1024 * 1024:
            raise forms.ValidationError("File must be 5 MB or smaller.")
        allowed = (".pdf", ".png", ".jpg", ".jpeg", ".txt", ".docx", ".zip")
        name = upload.name.lower()
        if not name.endswith(allowed):
            raise forms.ValidationError("Allowed files: PDF, PNG, JPG, TXT, DOCX, ZIP.")
        return upload
