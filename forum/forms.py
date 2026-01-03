from django import forms
from .models import Question, Answer

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['title', 'subject', 'details', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'What do you need help with?',
                'class': 'form-control',
            }),
            'subject': forms.TextInput(attrs={
                'placeholder': 'e.g. Maths, Physics, English Grammar',
                'class': 'form-control',
            }),
            'details': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Share context, attempted solutions, and where you are stuck.',
                'class': 'form-control',
            }),
            'image': forms.ClearableFileInput(attrs={
                'accept': 'image/*',
                'class': 'form-control-file',
            }),
        }


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Provide a clear, actionable answer to guide the student.',
            }),
        }
