import json
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import PerfilPaciente, ExameLaboratorial, HistoricoInteracao
from .forms import PerfilPacienteForm, ExameLaboratorialForm
from .rules import gerar_orientacao_nutricional


class VOMClinicalRulesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='paciente_teste', password='SenhaForte123!')
        self.perfil = PerfilPaciente.objects.create(
            usuario=self.user,
            nome_completo='Carlos Eduardo Silva',
            data_nascimento=date(1975, 5, 10),
            peso_kg=Decimal('75.00'),
            altura_m=Decimal('1.75'),
            tem_diabetes=True,
            tem_hipertensao=True,
        )

    def test_calculo_imc_e_comorbidades_ativas(self):
        self.assertEqual(self.perfil.imc, 24.5)
        self.assertIn('Diabetes Mellitus', self.perfil.comorbidades_ativas)
        self.assertIn('Hipertensão Arterial', self.perfil.comorbidades_ativas)

    def test_validade_temporal_exames_45_e_90_dias(self):
        potassio_valido = ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='POTASSIO',
            valor=Decimal('5.20'),
            data_realizacao=date.today() - timedelta(days=30),
            momento_coleta='PRE_DIALISE'
        )
        potassio_expirado = ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='POTASSIO',
            valor=Decimal('5.00'),
            data_realizacao=date.today() - timedelta(days=50),
            momento_coleta='PRE_DIALISE'
        )
        albumina_valida = ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='ALBUMINA',
            valor=Decimal('4.00'),
            data_realizacao=date.today() - timedelta(days=70),
        )

        self.assertTrue(potassio_valido.esta_valido)
        self.assertFalse(potassio_expirado.esta_valido)
        self.assertTrue(albumina_valida.esta_valido)

    def test_regra_potassio_critico_e_cruzamento_comorbidades(self):
        ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='POTASSIO',
            valor=Decimal('6.30'),
            data_realizacao=date.today() - timedelta(days=5),
            momento_coleta='PRE_DIALISE'
        )

        resultado = gerar_orientacao_nutricional(self.perfil, 'POTASSIO')

        self.assertEqual(resultado['nivel_alerta'], 'critico')
        self.assertIn('R_POT_CRITICO', resultado['regras_acionadas'])
        self.assertIn('R_CROSS_DIABETES', resultado['regras_acionadas'])
        self.assertIn('R_CROSS_HIPERTENSAO', resultado['regras_acionadas'])

    def test_regra_potassio_pos_dialise_gera_aviso(self):
        ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='POTASSIO',
            valor=Decimal('4.20'),
            data_realizacao=date.today() - timedelta(days=3),
            momento_coleta='POS_DIALISE'
        )

        resultado = gerar_orientacao_nutricional(self.perfil, 'POTASSIO')

        self.assertEqual(resultado['nivel_alerta'], 'atencao')
        self.assertIn('R_POT_POS_DIALISE', resultado['regras_acionadas'])

    def test_trava_seguranca_hipoalbuminemia_transversal(self):
        ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='ALBUMINA',
            valor=Decimal('3.40'),
            data_realizacao=date.today() - timedelta(days=10),
        )
        ExameLaboratorial.objects.create(
            paciente=self.perfil,
            tipo_exame='FOSFORO',
            valor=Decimal('6.10'),
            data_realizacao=date.today() - timedelta(days=10),
        )

        resultado = gerar_orientacao_nutricional(self.perfil, 'FOSFORO')

        self.assertIn('R_FOS_ALTO', resultado['regras_acionadas'])
        self.assertIn('R_CROSS_TRAVA_ALBUMINA', resultado['regras_acionadas'])
        self.assertEqual(resultado['nivel_alerta'], 'atencao')

    def test_validacao_formularios_idade_e_data_exame(self):
        form_menor = PerfilPacienteForm(data={
            'nome_completo': 'Jovem Teste',
            'data_nascimento': date.today() - timedelta(days=365 * 16),
        })
        self.assertFalse(form_menor.is_valid())
        self.assertIn('data_nascimento', form_menor.errors)

        form_exame_futuro = ExameLaboratorialForm(data={
            'tipo_exame': 'FOSFORO',
            'valor': '4.8',
            'data_realizacao': date.today() + timedelta(days=2),
            'momento_coleta': 'NAO_APLICAVEL',
        })
        self.assertFalse(form_exame_futuro.is_valid())
        self.assertIn('data_realizacao', form_exame_futuro.errors)


class VOMChatbotIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='maria_hd', password='SenhaForte123!')
        self.perfil = PerfilPaciente.objects.create(
            usuario=self.user,
            nome_completo='Maria Aparecida Souza',
            tem_hipertensao=True,
        )
        self.client.login(username='maria_hd', password='SenhaForte123!')

    def test_chatbot_ajax_retorna_json_e_salva_historico(self):
        url = reverse('chatbot')
        response = self.client.post(
            url,
            data=json.dumps({'topico_id': 'GERAL_SODIO'}),
            content_type='application/json',
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, 200)
        dados = response.json()
        self.assertEqual(dados['topico_titulo'], 'Controle de sal e líquidos')
        self.assertIn('R_GERAL_SODIO', dados['regras_acionadas'])
        self.assertEqual(HistoricoInteracao.objects.filter(paciente=self.perfil).count(), 1)