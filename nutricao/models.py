from datetime import date
from django.db import models
from django.contrib.auth.models import User


class PerfilPaciente(models.Model):
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='perfil_paciente',
        verbose_name='Usuário'
    )
    nome_completo = models.CharField('Nome completo', max_length=150)
    data_nascimento = models.DateField('Data de nascimento', null=True, blank=True)
    peso_kg = models.DecimalField('Peso atual (kg)', max_digits=5, decimal_places=2, null=True, blank=True)
    altura_m = models.DecimalField('Altura (m)', max_digits=3, decimal_places=2, null=True, blank=True)

    # Comorbidades associadas
    tem_diabetes = models.BooleanField('Diabetes Mellitus', default=False)
    tem_hipertensao = models.BooleanField('Hipertensão Arterial Sistêmica', default=False)
    tem_dislipidemia = models.BooleanField('Dislipidemia', default=False)
    tem_obesidade = models.BooleanField('Obesidade', default=False)

    atualizado_em = models.DateTimeField('Última atualização', auto_now=True)

    class Meta:
        verbose_name = 'Perfil do Paciente'
        verbose_name_plural = 'Perfis dos Pacientes'

    def __str__(self):
        return f"{self.nome_completo} ({self.usuario.username})"

    @property
    def imc(self):
        if self.peso_kg and self.altura_m and self.altura_m > 0:
            valor_imc = float(self.peso_kg) / (float(self.altura_m) ** 2)
            return round(valor_imc, 1)
        return None

    @property
    def comorbidades_ativas(self):
        lista = []
        if self.tem_diabetes:
            lista.append('Diabetes Mellitus')
        if self.tem_hipertensao:
            lista.append('Hipertensão Arterial')
        if self.tem_dislipidemia:
            lista.append('Dislipidemia')
        if self.tem_obesidade or (self.imc is not None and self.imc >= 30.0):
            lista.append('Obesidade')
        return lista


class ExameLaboratorial(models.Model):
    TIPO_EXAME_CHOICES = [
        ('POTASSIO', 'Potássio sérico (mEq/L)'),
        ('FOSFORO', 'Fósforo sérico (mg/dL)'),
        ('GLICEMIA', 'Glicemia em jejum (mg/dL)'),
        ('HBA1C', 'Hemoglobina glicada - HbA1c (%)'),
        ('COLESTEROL_TOTAL', 'Colesterol Total (mg/dL)'),
        ('LDL', 'LDL-Colesterol (mg/dL)'),
        ('HDL', 'HDL-Colesterol (mg/dL)'),
        ('TRIGLICERIDEOS', 'Triglicerídeos (mg/dL)'),
        ('ALBUMINA', 'Albumina sérica (g/dL)'),
    ]

    MOMENTO_COLETA_CHOICES = [
        ('NAO_APLICAVEL', 'Não aplicável'),
        ('PRE_DIALISE', 'Pré-diálise'),
        ('POS_DIALISE', 'Pós-diálise'),
        ('NAO_INFORMADO', 'Não informado'),
    ]

    UNIDADES_PADRAO = {
        'POTASSIO': 'mEq/L',
        'FOSFORO': 'mg/dL',
        'GLICEMIA': 'mg/dL',
        'HBA1C': '%',
        'COLESTEROL_TOTAL': 'mg/dL',
        'LDL': 'mg/dL',
        'HDL': 'mg/dL',
        'TRIGLICERIDEOS': 'mg/dL',
        'ALBUMINA': 'g/dL',
    }

    PRAZO_VALIDADE_DIAS = {
        'POTASSIO': 45,
        'FOSFORO': 45,
        'GLICEMIA': 90,
        'HBA1C': 90,
        'COLESTEROL_TOTAL': 90,
        'LDL': 90,
        'HDL': 90,
        'TRIGLICERIDEOS': 90,
        'ALBUMINA': 90,
    }

    paciente = models.ForeignKey(
        PerfilPaciente,
        on_delete=models.CASCADE,
        related_name='exames',
        verbose_name='Paciente'
    )
    tipo_exame = models.CharField('Exame', max_length=20, choices=TIPO_EXAME_CHOICES)
    valor = models.DecimalField('Resultado numérico', max_digits=6, decimal_places=2)
    unidade = models.CharField('Unidade', max_length=15, blank=True)
    data_realizacao = models.DateField('Data de realização')
    momento_coleta = models.CharField(
        'Momento da coleta (Potássio)',
        max_length=15,
        choices=MOMENTO_COLETA_CHOICES,
        default='NAO_APLICAVEL'
    )
    criado_em = models.DateTimeField('Registrado em', auto_now_add=True)

    class Meta:
        verbose_name = 'Exame Laboratorial'
        verbose_name_plural = 'Exames Laboratoriais'
        ordering = ['-data_realizacao', '-criado_em']

    def save(self, *args, **kwargs):
        if not self.unidade:
            self.unidade = self.UNIDADES_PADRAO.get(self.tipo_exame, '')
        if self.tipo_exame != 'POTASSIO':
            self.momento_coleta = 'NAO_APLICAVEL'
        elif self.momento_coleta == 'NAO_APLICAVEL':
            self.momento_coleta = 'NAO_INFORMADO'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_tipo_exame_display()}: {self.valor} {self.unidade} ({self.data_realizacao})"

    @property
    def dias_desde_realizacao(self):
        return (date.today() - self.data_realizacao).days

    @property
    def esta_valido(self):
        prazo = self.PRAZO_VALIDADE_DIAS.get(self.tipo_exame, 90)
        return 0 <= self.dias_desde_realizacao <= prazo


class HistoricoInteracao(models.Model):
    paciente = models.ForeignKey(
        PerfilPaciente,
        on_delete=models.CASCADE,
        related_name='interacoes',
        verbose_name='Paciente'
    )
    topico_selecionado = models.CharField('Tópico consultado', max_length=100)
    contexto_clinico_usado = models.TextField('Resumo dos dados considerados')
    regras_acionadas = models.CharField('Regras disparadas', max_length=255)
    resposta_gerada = models.TextField('Orientação gerada pelo VOM')
    criado_em = models.DateTimeField('Data e hora', auto_now_add=True)

    class Meta:
        verbose_name = 'Histórico de Interação'
        verbose_name_plural = 'Histórico de Interações'
        ordering = ['-criado_em']

    def __str__(self):
        return f"{self.paciente.nome_completo} - {self.topico_selecionado} ({self.criado_em:%d/%m/%Y %H:%M})"