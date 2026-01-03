from django import forms

from .models import CompetitionQuestion


class CompetitionQuestionForm(forms.ModelForm):
    class Meta:
        model = CompetitionQuestion
        fields = [
            "competition_name", "subject", "topic", "subtopic",
            "question_type", "difficulty", "text", "image",
            "option_a", "option_b", "option_c", "option_d",
            "correct_option", "explanation"
        ]
        widgets = {
            "text": forms.Textarea(attrs={"rows": 4}),
            "explanation": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Figure out question type (works for both bound form and editing an instance)
        qt = (self.data.get("question_type")
              or getattr(self.instance, "question_type", None))

        # 1) Never render MCQ options as "required" at HTML/browser level.
        for f in ("option_a", "option_b", "option_c", "option_d"):
            self.fields[f].required = False
            # also strip any leftover required attr on the widget (safety)
            self.fields[f].widget.attrs.pop("required", None)

        # 2) Improve UX text for numeric
        if qt == "NUMERICAL TYPE":
            self.fields["correct_option"].help_text = "Enter the correct numeric answer (e.g., 12 or 12.5)."
        else:
            # Optional: MCQ-focused hint
            self.fields["correct_option"].help_text = "Enter the correct option key (A/B/C/D)."

    def clean(self):
        cleaned = super().clean()
        qt = cleaned.get("question_type")

        if qt == "NUMERICAL TYPE":
            # clear MCQ options so they don't linger
            for f in ("option_a", "option_b", "option_c", "option_d"):
                cleaned[f] = ""
            # validate numeric
            ans = (cleaned.get("correct_option") or "").strip()
            try:
                float(ans)
            except Exception:
                raise forms.ValidationError("For numeric questions, the correct answer must be a valid number.")
        else:
            # MCQ / MULTIPLE CORRECT MCQ
            options = {
                "A": (cleaned.get("option_a") or "").strip(),
                "B": (cleaned.get("option_b") or "").strip(),
                "C": (cleaned.get("option_c") or "").strip(),
                "D": (cleaned.get("option_d") or "").strip(),
            }
            # server-side requirement: at least A and B
            if not options["A"] or not options["B"]:
                raise forms.ValidationError("Provide at least options A and B for MCQ.")
            correct = (cleaned.get("correct_option") or "").strip().upper()
            if not correct:
                raise forms.ValidationError("Select a correct option (A/B/C/D) for MCQ.")
            # support single or comma-separated multiple keys
            for ch in set(correct.replace(",", "").replace(" ", "")):
                if ch not in options or not options[ch]:
                    raise forms.ValidationError(f"Correct option '{ch}' has no text.")
        return cleaned


class CompetitionAssessmentSelectionForm(forms.Form):
    COMPETITION_CHOICES = [
        ("JEE MAINS", "JEE Mains"),
        ("JEE ADVANCE", "JEE Advance"),
        ("NDA", "NDA"),
        ("NEET", "NEET"),
        ("CLAT", "CLAT"),
        ("NTSE", "NTSE"),
        ("CUET", "CUET"),
    ]

    competition_name = forms.ChoiceField(choices=COMPETITION_CHOICES, required=True, widget=forms.Select(attrs={"class": "tdb-input"}))
    subject = forms.CharField(max_length=100, required=True)
    topic = forms.CharField(max_length=150, required=True)
    subtopic = forms.CharField(max_length=150, required=False)
