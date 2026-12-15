# VOM — Voz de Orientação e Moderação

> **Sistema web educativo com chatbot guiado baseado em regras determinísticas para apoio à educação nutricional de pacientes adultos em hemodiálise.**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)](https://getbootstrap.com/)

---

## 1. Visão Geral e Motivação

Pacientes adultos com Doença Renal Crônica (DRC) em terapia renal substitutiva (hemodiálise) enfrentam restrições dietéticas complexas que variam dinamicamente conforme exames laboratoriais recentes e comorbidades associadas (como Diabetes Mellitus e Hipertensão Arterial).

O **VOM (Voz de Orientação e Moderação)** foi projetado como Trabalho de Conclusão de Curso (TCC) em **Engenharia de Software** para oferecer um canal digital acessível, previsível e auditável de educação nutricional, fundamentado nas diretrizes internacionais **KDIGO** (*Kidney Disease: Improving Global Outcomes*) e **KDOQI** (*Kidney Disease Outcomes Quality Initiative*).

### Escopo Ético e Segurança Clínica
- **Caráter estritamente educativo:** O sistema não calcula planos alimentares, não prescreve dietas e não substitui a consulta com médico nefrologista ou nutricionista.
- **Determinismo vs. IA Generativa:** Optou-se deliberadamente por um **motor de regras determinístico** em vez de Modelos de Linguagem (LLMs) para a tomada de decisão clínica, eliminando riscos de alucinação e garantindo que toda resposta seja 100% rastreável às diretrizes clínicas.

---

## 2. Arquitetura do Software

O projeto adota o padrão arquitetural **MTV (Model-Template-View)** do Django, estendido com uma **Camada de Domínio Isolada (`rules.py`)** para desacoplar as regras nutricionais da lógica de apresentação e controle HTTP:

```text
┌─────────────────────────────────────────────────────────────────┐
│                     Camada de Apresentação                      │
│   Templates HTML5 + Bootstrap 5 + CSS Customizado (vom.css)     │
│        Comunicação assíncrona via Fetch API (JSON/CSRF)         │
└───────────────────────────────┬─────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────┐
│                      Camada de Controle                         │
│        nutricao/views.py  &  nutricao/forms.py (Validação)      │
└───────────────────────────────┬─────────────────────────────────┘
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
┌───────────────────────────────┐       ┌─────────────────────────┐
│   Camada de Regras Clínicas   │       │  Camada de Persistência │
│       nutricao/rules.py       │◄──────┤    nutricao/models.py   │
│  (Motor Determinístico KDIGO) │       │     PostgreSQL (ORM)    │
└───────────────────────────────┘       └─────────────────────────┘
```

### Estrutura de Diretórios

```text
vom-chatbot-renal/
├── config/                     # Configurações globais, segurança (.env) e rotas raiz
│   ├── settings.py
│   └── urls.py
├── nutricao/                   # Aplicação principal do domínio clínico
│   ├── migrations/             # Controle de versão do esquema relacional
│   ├── templates/nutricao/     # Interfaces responsivas (base, auth, dashboard, chat)
│   ├── admin.py                # Painel administrativo Django
│   ├── apps.py
│   ├── forms.py                # Formulários e validações de integridade de entrada
│   ├── models.py               # Entidades relacionais e regras de validade temporal
│   ├── rules.py                # Árvore de decisão guiada, cruzamentos e travas clínicas
│   ├── tests.py                # Suíte de testes unitários e de integração
│   ├── urls.py                 # Roteamento da aplicação
│   └── views.py                # Controladores web e endpoint JSON do chatbot
├── static/
│   └── css/
│       └── vom.css             # Identidade visual ("Cuidado & Equilíbrio") e balões de chat
├── .env.example                # Modelo de variáveis de ambiente
├── manage.py
├── requirements.txt
└── README.md
```

---

## 3. Modelagem de Dados e Regras Clínicas

### Entidades Principais (`nutricao/models.py`)
1. **`PerfilPaciente`:** Estende `django.contrib.auth.models.User` (`OneToOneField`), armazenando dados antropométricos (`peso_kg`, `altura_m`, cálculo automático de `imc`) e comorbidades (`tem_diabetes`, `tem_hipertensao`, `tem_dislipidemia`, `tem_obesidade`).
2. **`ExameLaboratorial`:** Armazena resultados bioquímicos com atribuição automática de unidade de medida, momento de coleta (`PRE_DIALISE` ou `POS_DIALISE` para Potássio) e controle de **validade temporal clínica**:
   - **45 dias:** Potássio sérico e Fósforo sérico (maior variabilidade interdialítica).
   - **90 dias:** Glicemia em jejum, Hemoglobina Glicada (HbA1c), LDL, HDL, Triglicerídeos e Albumina sérica.
3. **`HistoricoInteracao`:** Log auditável de cada orientação fornecida, registrando o tópico escolhido, um *snapshot* textual do contexto clínico avaliado no momento e os códigos das regras disparadas (`regras_acionadas`).

### Matriz de Decisão e Travas de Segurança (`nutricao/rules.py`)

| Parâmetro / Condição | Critério Clínico | Ação do Motor de Regras | Código da Regra |
| :--- | :--- | :--- | :--- |
| **Potássio Sérico** | `> 6,0 mEq/L` (pré-diálise) | Dispara **Alerta Prioritário (Crítico)** orientando contato imediato com a clínica | `R_POT_CRITICO` |
| **Potássio Sérico** | `5,6 a 6,0 mEq/L` (pré-diálise) | Dispara **Alerta Moderado**, sugere frutas de baixo teor e cocção em água | `R_POT_MODERADO` |
| **Coleta Pós-Diálise** | `momento_coleta == POS_DIALISE` | Bloqueia interpretação de normalidade e alerta sobre redução transitória | `R_POT_POS_DIALISE` |
| **Fósforo Sérico** | `> 5,5 mg/dL` | Orienta eliminação de aditivos fosfatados (fósforo inorgânico) | `R_FOS_ALTO` |
| **Albumina Sérica** | `< 3,8 g/dL` | **Trava de Segurança Nutricional:** bloqueia restrições severas por risco de desnutrição | `R_TRAVA_HIPOALBUMINEMIA` |
| **Obesidade / IMC** | `IMC >= 30` ou diagnóstico ativo | **Trava Transversal:** contraindica dietas restritivas rápidas na hemodiálise | `R_CROSS_TRAVA_OBESIDADE` |
| **Exame Ausente/Vencido** | Prazo > 45d ou > 90d | Impede personalização insegura e fornece apenas orientação preventiva geral | `R_*_AUSENTE_OU_EXPIRADO` |

---

## 4. Funcionalidades do Sistema

- **Autenticação e Controle de Acesso:** Cadastro com validação de maioridade (`>= 18 anos`), login seguro e isolamento de dados por sessão autenticada.
- **Painel Clínico (Dashboard):** Visão consolidada do IMC, comorbidades ativas, status de validade dos 8 marcadores laboratoriais e últimas orientações.
- **Gestão Inteligente de Exames:** Formulário dinâmico que exibe o campo *Momento da Coleta* exclusivamente ao selecionar Potássio e impede datas futuras ou valores inválidos.
- **Assistente Conversacional Guiado (Estilo Mensageiro):**
  - Fluxo interativo em **2 níveis** (6 tópicos centrais + sub-tópicos práticos de aprofundamento).
  - Comunicação assíncrona via `Fetch API` sem recarregamento de página.
  - Painel expansível **"Critérios clínicos (KDIGO / KDOQI)"** em cada resposta do assistente, exibindo os dados considerados e as regras disparadas.
- **Histórico Completo:** Consulta cronológica de todas as orientações recebidas pelo paciente.

---

## 5. Como Executar o Projeto Localmente

### Pré-requisitos
- **Python 3.12+**
- **PostgreSQL 15+**
- **Git**

### Passo a Passo de Instalação

1. **Clonar o repositório:**
   ```bash
   git clone https://github.com/seu-usuario/vom-chatbot-renal.git
   cd vom-chatbot-renal
   ```

2. **Criar e ativar o ambiente virtual (`venv`):**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Instalar as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar o banco de dados PostgreSQL e variáveis de ambiente:**
   - Crie um banco de dados no PostgreSQL chamado `vom_db`.
   - Crie um arquivo `.env` na raiz do projeto com base nas variáveis abaixo:
     ```env
     SECRET_KEY=sua-chave-secreta-django
     DEBUG=True
     DB_NAME=vom_db
     DB_USER=postgres
     DB_PASSWORD=sua-senha-postgres
     DB_HOST=localhost
     DB_PORT=5432
     ```

5. **Executar as migrações e iniciar o servidor:**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
   Acesse **`http://127.0.0.1:8000/`** no navegador.

---

## 6. Testes Automatizados

O projeto possui uma suíte de testes unitários e de integração (`nutricao/tests.py`) cobrindo cálculo de IMC, expiração temporal de exames (45/90 dias), regras críticas de potássio, travas de segurança nutricional, validações de formulário e persistência via endpoint JSON do chatbot.

Para executar todos os testes:
```bash
python manage.py test
```

---

## 7. Autor e Contexto Acadêmico

- **Autor:** Luís Felipe
- **Curso:** Bacharelado em Engenharia de Software — Trabalho de Conclusão de Curso (TCC)
- **Ano:** 2026