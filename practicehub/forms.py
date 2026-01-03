from django import forms
from .models import Question

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = [
            "standard", "subject", "topic", "subtopic",
            "difficulty", "text", "image",
            "option_a", "option_b", "option_c", "option_d",
            "correct_option", "explanation"
        ]
        widgets = {
            "text": forms.Textarea(attrs={"rows": 4}),
            "explanation": forms.Textarea(attrs={"rows": 3}),
        }

class BulkUploadForm(forms.Form):
    file = forms.FileField(help_text="Upload CSV with headers: standard,subject,topic,subtopic(optional),difficulty,text,option_a,option_b,option_c,option_d,correct_option,explanation(optional)")

class AssessmentSelectionForm(forms.Form):
    STANDARD_CHOICES = [(str(i), f"Standard {i}") for i in range(1, 13)]

    standard = forms.ChoiceField(choices=STANDARD_CHOICES, required=True, widget=forms.Select(attrs={"class": "tdb-input"}))
    subject = forms.CharField(max_length=100, required=True)
    topic = forms.CharField(max_length=150, required=True)
    subtopic = forms.CharField(max_length=150, required=False)
