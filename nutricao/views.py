from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import PerfilPaciente, ExameLaboratorial, HistoricoInteracao
from .forms import CadastroUsuarioForm, PerfilPacienteForm, ExameLaboratorialForm
from .rules import TOPICOS_DISPONIVEIS, gerar_orientacao_nutricional


def _obter_ou_criar_perfil(user):
    perfil, _ = PerfilPaciente.objects.get_or_create(
        usuario=user,
        defaults={'nome_completo': user.get_full_name() or user.username}
    )
    return perfil


def cadastro_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CadastroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Cadastro realizado! Preencha seu perfil clínico e seus exames.')
            return redirect('perfil')
    else:
        form = CadastroUsuarioForm()

    return render(request, 'nutricao/cadastro.html', {'form': form})


@login_required
def dashboard_view(request):
    perfil = _obter_ou_criar_perfil(request.user)

    # Busca o último exame cadastrado de cada tipo
    ultimos_exames = []
    for codigo, nome in ExameLaboratorial.TIPO_EXAME_CHOICES:
        exame = perfil.exames.filter(tipo_exame=codigo).first()
        ultimos_exames.append({
            'codigo': codigo,
            'nome': nome,
            'exame': exame,
        })

    ultimas_interacoes = perfil.interacoes.all()[:3]

    return render(request, 'nutricao/dashboard.html', {
        'perfil': perfil,
        'ultimos_exames': ultimos_exames,
        'ultimas_interacoes': ultimas_interacoes,
    })


@login_required
def perfil_view(request):
    perfil = _obter_ou_criar_perfil(request.user)

    if request.method == 'POST':
        form = PerfilPacienteForm(request.POST, instance=perfil)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil clínico atualizado com sucesso.')
            return redirect('dashboard')
    else:
        form = PerfilPacienteForm(instance=perfil)

    return render(request, 'nutricao/perfil.html', {'form': form, 'perfil': perfil})


@login_required
def exames_view(request):
    perfil = _obter_ou_criar_perfil(request.user)

    if request.method == 'POST':
        form = ExameLaboratorialForm(request.POST)
        if form.is_valid():
            exame = form.save(commit=False)
            exame.paciente = perfil
            exame.save()
            messages.success(request, f'Exame ({exame.get_tipo_exame_display()}) registrado com sucesso.')
            return redirect('exames')
    else:
        form = ExameLaboratorialForm()

    historico_exames = perfil.exames.all()

    return render(request, 'nutricao/exames.html', {
        'form': form,
        'historico_exames': historico_exames,
    })


@login_required
def chatbot_view(request):
    perfil = _obter_ou_criar_perfil(request.user)
    resultado_atual = None

    if request.method == 'POST':
        topico_id = request.POST.get('topico_id')
        ids_validos = [t['id'] for t in TOPICOS_DISPONIVEIS]

        if topico_id in ids_validos:
            resultado_atual = gerar_orientacao_nutricional(perfil, topico_id)

            HistoricoInteracao.objects.create(
                paciente=perfil,
                topico_selecionado=resultado_atual['topico_titulo'],
                contexto_clinico_usado=resultado_atual['contexto_clinico'],
                regras_acionadas=resultado_atual['regras_acionadas'],
                resposta_gerada="\n\n".join(resultado_atual['blocos_resposta'])
            )

    return render(request, 'nutricao/chatbot.html', {
        'perfil': perfil,
        'topicos': TOPICOS_DISPONIVEIS,
        'resultado': resultado_atual,
    })


@login_required
def historico_view(request):
    perfil = _obter_ou_criar_perfil(request.user)
    interacoes = perfil.interacoes.all()
    return render(request, 'nutricao/historico.html', {'interacoes': interacoes})