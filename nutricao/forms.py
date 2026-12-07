from datetime import date
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import PerfilPaciente, ExameLaboratorial


class CadastroUsuarioForm(UserCreationForm):
    nome_completo = forms.CharField(
        label='Nome completo',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex.: João da Silva'})
    )
    email = forms.EmailField(
        label='E-mail',
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seuemail@exemplo.com'})
    )

    class Meta:
        model = User
        fields = ['username', 'nome_completo', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nome de usuário (para login)'
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            PerfilPaciente.objects.create(
                usuario=user,
                nome_completo=self.cleaned_data['nome_completo']
            )
        return user


class PerfilPacienteForm(forms.ModelForm):
    class Meta:
        model = PerfilPaciente
        fields = [
            'nome_completo',
            'data_nascimento',
            'peso_kg',
            'altura_m',
            'tem_diabetes',
            'tem_hipertensao',
            'tem_dislipidemia',
            'tem_obesidade',
        ]
        widgets = {
            'nome_completo': forms.TextInput(attrs={'class': 'form-control'}),
            'data_nascimento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'peso_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'placeholder': 'Ex.: 72.5'}),
            'altura_m': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Ex.: 1.70'}),
            'tem_diabetes': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'tem_hipertensao': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'tem_dislipidemia': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'tem_obesidade': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_data_nascimento(self):
        nascimento = self.cleaned_data.get('data_nascimento')
        if nascimento:
            hoje = date.today()
            idade = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
            if idade < 18:
                raise forms.ValidationError('O sistema VOM é destinado exclusivamente a pacientes adultos (18 anos ou mais).')
        return nascimento


class ExameLaboratorialForm(forms.ModelForm):
    class Meta:
        model = ExameLaboratorial
        fields = ['tipo_exame', 'valor', 'data_realizacao', 'momento_coleta']
        widgets = {
            'tipo_exame': forms.Select(attrs={'class': 'form-select', 'id': 'id_tipo_exame'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Ex.: 5.4'}),
            'data_realizacao': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'momento_coleta': forms.Select(attrs={'class': 'form-select', 'id': 'id_momento_coleta'}),
        }

    def clean_data_realizacao(self):
        data_exame = self.cleaned_data.get('data_realizacao')
        if data_exame and data_exame > date.today():
            raise forms.ValidationError('A data de realização do exame não pode ser futura.')
        return data_exame

    def clean_valor(self):
        valor = self.cleaned_data.get('valor')
        if valor is not None and valor <= 0:
            raise forms.ValidationError('O resultado numérico deve ser maior que zero.')
        return valor