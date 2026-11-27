from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import RegexValidator

from .models import Item


class SignInForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nome de usuário"
        self.fields["username"].widget.attrs.update(
            {"autofocus": True, "autocomplete": "username"}
        )
        self.fields["password"].widget.attrs["autocomplete"] = "current-password"


class RegistrationForm(UserCreationForm):
    username = forms.CharField(
        label="Nome de usuário",
        min_length=3,
        max_length=30,
        help_text="De 3 a 30 caracteres: letras, números, ponto, hífen ou sublinhado.",
        validators=[
            RegexValidator(
                r"^[a-zA-Z0-9_.-]+$",
                "Use letras, números, ponto, hífen ou sublinhado.",
            )
        ],
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password2"].widget.attrs["autocomplete"] = "new-password"


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        # The owner is never accepted from a request.
        fields = ["title", "description", "kind", "status", "priority", "due_date"]
        widgets = {
            "title": forms.TextInput(
                attrs={"autofocus": True, "placeholder": "O que precisa ser feito?"}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 7,
                    "placeholder": "Contexto, próximos passos e observações.",
                    "data-character-counter": "description-counter",
                }
            ),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Escreva um título com pelo menos 3 caracteres.")
        return title


class FilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=120,
        label="Buscar",
        widget=forms.TextInput(
            attrs={"placeholder": "Título ou descrição", "type": "search"}
        ),
    )
    kind = forms.ChoiceField(
        required=False, choices=[("", "Todos os tipos"), *Item.Kind.choices], label="Tipo"
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "Todos os status"), *Item.Status.choices],
        label="Status",
    )
    priority = forms.ChoiceField(
        required=False,
        choices=[("", "Todas as prioridades"), *Item.Priority.choices],
        label="Prioridade",
    )
