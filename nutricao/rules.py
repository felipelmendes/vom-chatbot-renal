from .models import ExameLaboratorial


TOPICOS_DISPONIVEIS = [
    {
        'id': 'POTASSIO',
        'titulo': 'Potássio nos alimentos',
        'descricao': 'Orientações sobre frutas, verduras, técnicas de cocção e controle de potássio.'
    },
    {
        'id': 'FOSFORO',
        'titulo': 'Fósforo e saúde óssea',
        'descricao': 'Cuidados com alimentos ultraprocessados, aditivos químicos e fontes proteicas.'
    },
    {
        'id': 'GLICEMIA',
        'titulo': 'Glicemia e açúcares',
        'descricao': 'Controle de carboidratos simples e equilíbrio glicêmico na hemodiálise.'
    },
    {
        'id': 'LIPIDIOS',
        'titulo': 'Colesterol e gorduras',
        'descricao': 'Qualidade das gorduras, triglicerídeos e proteção cardiovascular.'
    },
    {
        'id': 'PROTEINA_NUTRICAO',
        'titulo': 'Proteínas e estado nutricional',
        'descricao': 'Importância da ingestão proteica adequada e prevenção da desnutrição.'
    },
    {
        'id': 'GERAL_SODIO',
        'titulo': 'Orientações gerais e controle de sal',
        'descricao': 'Redução de sódio, temperos naturais e cuidados gerais no dia a dia.'
    },
]


def _buscar_ultimo_exame(paciente, tipo_exame):
    return paciente.exames.filter(tipo_exame=tipo_exame).first()


def _resumir_exame(exame, nome_exibicao):
    if not exame:
        return f"{nome_exibicao}: não cadastrado"
    status = "válido" if exame.esta_valido else f"expirado ({exame.dias_desde_realizacao} dias)"
    extra = f" [{exame.get_momento_coleta_display()}]" if exame.tipo_exame == 'POTASSIO' else ""
    return f"{nome_exibicao}: {exame.valor} {exame.unidade}{extra} ({status})"


def gerar_orientacao_nutricional(paciente, topico_id):
    """
    Motor determinístico baseado nas diretrizes KDIGO e KDOQI.
    Retorna um dicionário rastreável com:
      - topico_titulo
      - contexto_clinico
      - regras_acionadas (lista de códigos)
      - blocos_resposta (lista de parágrafos/alertas)
      - nivel_alerta ('normal', 'atencao', 'critico')
    """
    regras_acionadas = []
    blocos = []
    nivel_alerta = 'normal'

    # Coleta últimos exames relevantes
    ex_potassio = _buscar_ultimo_exame(paciente, 'POTASSIO')
    ex_fosforo = _buscar_ultimo_exame(paciente, 'FOSFORO')
    ex_glicemia = _buscar_ultimo_exame(paciente, 'GLICEMIA')
    ex_hba1c = _buscar_ultimo_exame(paciente, 'HBA1C')
    ex_ldl = _buscar_ultimo_exame(paciente, 'LDL')
    ex_tg = _buscar_ultimo_exame(paciente, 'TRIGLICERIDEOS')
    ex_hdl = _buscar_ultimo_exame(paciente, 'HDL')
    ex_albumina = _buscar_ultimo_exame(paciente, 'ALBUMINA')

    # Monta snapshot do contexto clínico usado na decisão (rastreabilidade)
    comorbidades = paciente.comorbidades_ativas
    comorb_str = ", ".join(comorbidades) if comorbidades else "Nenhuma informada"
    imc_str = f"{paciente.imc} kg/m²" if paciente.imc else "Não calculado"

    contexto_lista = [
        f"Comorbidades: {comorb_str}",
        f"IMC: {imc_str}",
        _resumir_exame(ex_potassio, "Potássio"),
        _resumir_exame(ex_fosforo, "Fósforo"),
        _resumir_exame(ex_glicemia, "Glicemia"),
        _resumir_exame(ex_hba1c, "HbA1c"),
        _resumir_exame(ex_albumina, "Albumina"),
    ]

    # =========================================================================
    # 1. REGRAS ESPECÍFICAS POR TÓPICO SELECIONADO
    # =========================================================================
    if topico_id == 'POTASSIO':
        topico_titulo = 'Potássio nos alimentos'
        if not ex_potassio or not ex_potassio.esta_valido:
            regras_acionadas.append('R_POT_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Seu exame de potássio sérico não está cadastrado ou ultrapassou o prazo de validade clínica "
                "de 45 dias. Por segurança, não é possível personalizar a restrição pelo seu nível atual."
            )
            blocos.append(
                "Orientação geral (KDOQI): mantenha moderação com frutas, verduras e leguminosas muito ricas "
                "em potássio (como banana-nanica, laranja, água de coco e caldos de feijão concentrados), "
                "prefira vegetais cozidos em água (descartando a água do cozimento) e atualize seu exame."
            )
        elif ex_potassio.momento_coleta == 'POS_DIALISE':
            regras_acionadas.append('R_POT_POS_DIALISE')
            nivel_alerta = 'atencao'
            blocos.append(
                f"O exame registrado ({ex_potassio.valor} mEq/L) foi coletado PÓS-DIÁLISE. "
                "Logo após a sessão, o potássio costuma estar temporariamente reduzido pela filtração, "
                "não refletindo seu nível habitual antes da diálise."
            )
            blocos.append(
                "Mantenha os cuidados habituais de moderação de potássio recomendados pela sua equipe e "
                "registre seu próximo exame coletado antes da sessão (pré-diálise)."
            )
        else:
            val = float(ex_potassio.valor)
            if val < 3.5:
                regras_acionadas.append('R_POT_BAIXO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Atenção: seu potássio registrado ({val} mEq/L) está abaixo da faixa de referência (< 3,5 mEq/L). "
                    "Não faça restrições rigorosas de frutas e vegetais por conta própria e comunique sua "
                    "equipe de nefrologia ou nutrição para avaliação."
                )
            elif val <= 5.5:
                regras_acionadas.append('R_POT_ALVO')
                blocos.append(
                    f"Seu último potássio pré-diálise ({val} mEq/L) está dentro da faixa-alvo recomendada (3,5 a 5,5 mEq/L). "
                    "Continue distribuindo frutas e hortaliças ao longo do dia sem exageros em uma única refeição."
                )
            elif val <= 6.0:
                regras_acionadas.append('R_POT_MODERADO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Alerta moderado: seu potássio sérico ({val} mEq/L) está acima do ideal (5,6 a 6,0 mEq/L). "
                    "Priorize frutas com menor teor de potássio (como maçã, pera, melancia e morango em porções moderadas) "
                    "e utilize a técnica de cocção em água abundante para legumes e verduras, descartando a água ao final."
                )
                blocos.append(
                    "Evite carambola (proibida na DRC por neurotoxicidade), sucos concentrados, água de coco e caldos de feijão."
                )
            else:
                regras_acionadas.append('R_POT_CRITICO')
                nivel_alerta = 'critico'
                blocos.append(
                    f"ALERTA PRIORITÁRIO DE RISCO: seu potássio registrado ({val} mEq/L) está muito elevado (> 6,0 mEq/L), "
                    "o que oferece risco de alterações cardíacas. Entre em contato imediatamente com sua clínica de "
                    "hemodiálise ou médico nefrologista."
                )
                blocos.append(
                    "Enquanto aguarda avaliação profissional, suspenda o consumo de frutas cruas ricas em potássio, "
                    "sucos naturais, oleaginosas (castanhas/amendoim), chocolates e alimentos ultraprocessados."
                )

    elif topico_id == 'FOSFORO':
        topico_titulo = 'Fósforo e saúde óssea'
        if not ex_fosforo or not ex_fosforo.esta_valido:
            regras_acionadas.append('R_FOS_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Seu exame de fósforo sérico não está cadastrado ou venceu o prazo clínico de 45 dias. "
                "Atualize o exame para orientações ajustadas ao seu resultado."
            )
            blocos.append(
                "Orientação geral (KDIGO): a medida mais eficaz e segura é evitar o fósforo inorgânico presente "
                "em aditivos de alimentos ultraprocessados (embutidos, refrigerantes à base de cola, queijos processados "
                "e temperos prontos), que é quase 100% absorvido pelo intestino."
            )
        else:
            val = float(ex_fosforo.valor)
            if val < 3.5:
                regras_acionadas.append('R_FOS_BAIXO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Seu fósforo sérico ({val} mg/dL) está abaixo de 3,5 mg/dL, o que pode indicar baixa ingestão "
                    "alimentar ou proteica. Não restrinja alimentos naturais fontes de proteína e converse com seu nutricionista."
                )
            elif val <= 5.5:
                regras_acionadas.append('R_FOS_ALVO')
                blocos.append(
                    f"Seu fósforo sérico ({val} mg/dL) está na faixa recomendada (3,5 a 5,5 mg/dL). "
                    "Mantenha o consumo adequado de proteínas naturais (carnes frescas, ovos) e continue evitando "
                    "ultraprocessados com aditivos fosfatados."
                )
            else:
                regras_acionadas.append('R_FOS_ALTO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Alerta de hiperfosfatemia: seu fósforo sérico ({val} mg/dL) está elevado (> 5,5 mg/dL). "
                    "Foque primeiro em eliminar fontes de fósforo inorgânico: refrigerantes escuros, embutidos "
                    "(salsicha, presunto, linguiça), biscoitos recheados e produtos com 'fosfato' no rótulo."
                )
                blocos.append(
                    "Se você utiliza quelantes de fósforo prescritos pelo médico, lembre-se de tomá-los junto às refeições "
                    "conforme orientação da sua equipe."
                )

    elif topico_id == 'GLICEMIA':
        topico_titulo = 'Glicemia e açúcares'
        glic_valida = ex_glicemia and ex_glicemia.esta_valido
        hba1c_valida = ex_hba1c and ex_hba1c.esta_valido

        if not glic_valida and not hba1c_valida:
            regras_acionadas.append('R_GLI_AUSENTE_OU_EXPIRADA')
            nivel_alerta = 'atencao'
            blocos.append(
                "Não há exames recentes de glicemia em jejum ou HbA1c válidos (prazo de 90 dias). "
                "Cadastre seus exames atualizados para análise personalizada."
            )
        else:
            if glic_valida:
                val_g = float(ex_glicemia.valor)
                if val_g < 70:
                    regras_acionadas.append('R_GLI_HIPO')
                    nivel_alerta = 'critico'
                    blocos.append(
                        f"ALERTA DE HIPOGLICEMIA: sua glicemia registrada ({val_g} mg/dL) está abaixo de 70 mg/dL. "
                        "Pacientes em hemodiálise têm maior risco de queda glicêmica. Não faça restrições alimentares "
                        "severas e comunique imediatamente seu médico para ajuste terapêutico."
                    )
                elif (paciente.tem_diabetes and val_g <= 130) or (not paciente.tem_diabetes and val_g <= 125):
                    regras_acionadas.append('R_GLI_ALVO')
                    blocos.append(
                        f"Sua glicemia em jejum ({val_g} mg/dL) está dentro da faixa-alvo esperada. "
                        "Mantenha refeições regulares e evite períodos prolongados de jejum antes das sessões de diálise."
                    )
                else:
                    regras_acionadas.append('R_GLI_ALTA')
                    nivel_alerta = 'atencao'
                    blocos.append(
                        f"Sua glicemia em jejum ({val_g} mg/dL) está elevada. Reduza açúcares simples (doces, açúcar refinado, "
                        "sucos adoçados, refrigerantes e farinhas brancas em excesso) e combine carboidratos com proteínas."
                    )

            if hba1c_valida:
                val_h = float(ex_hba1c.valor)
                if val_h > 8.0:
                    regras_acionadas.append('R_HBA1C_ALTA')
                    nivel_alerta = 'atencao' if nivel_alerta == 'normal' else nivel_alerta
                    blocos.append(
                        f"Sua hemoglobina glicada (HbA1c: {val_h}%) está acima da meta recomendada para hemodiálise (7,0% a 8,0%). "
                        "Reforce o fracionamento das refeições e leve esse resultado à sua equipe multiprofissional."
                    )
                elif 7.0 <= val_h <= 8.0:
                    regras_acionadas.append('R_HBA1C_META')
                    blocos.append(
                        f"Sua HbA1c ({val_h}%) encontra-se dentro da faixa individualizada recomendada pela KDOQI (7,0% a 8,0%) "
                        "para segurança glicêmica em hemodiálise."
                    )

    elif topico_id == 'LIPIDIOS':
        topico_titulo = 'Colesterol e gorduras'
        ldl_ok = ex_ldl and ex_ldl.esta_valido
        tg_ok = ex_tg and ex_tg.esta_valido
        hdl_ok = ex_hdl and ex_hdl.esta_valido

        if not (ldl_ok or tg_ok or hdl_ok):
            regras_acionadas.append('R_LIP_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Não encontramos exames válidos do perfil lipídico (LDL, HDL ou Triglicerídeos nos últimos 90 dias). "
                "De forma preventiva, priorize preparações cozidas, assadas ou grelhadas e evite frituras e gorduras saturadas."
            )
        else:
            alterado = False
            if ldl_ok and float(ex_ldl.valor) >= 100:
                regras_acionadas.append('R_LIP_LDL_ALTO')
                alterado = True
                blocos.append(
                    f"Seu LDL-colesterol ({ex_ldl.valor} mg/dL) está elevado (≥ 100 mg/dL). Reduza gorduras saturadas "
                    "(carnes gordas, pele de frango, manteiga em excesso, embutidos) e prefira azeite de oliva em pequenas quantidades."
                )
            if tg_ok and float(ex_tg.valor) >= 150:
                regras_acionadas.append('R_LIP_TG_ALTO')
                alterado = True
                blocos.append(
                    f"Seus triglicerídeos ({ex_tg.valor} mg/dL) estão elevados (≥ 150 mg/dL). Além de moderar gorduras, "
                    "reduza açúcares simples, massas refinadas e bebidas açucaradas, que elevam diretamente os triglicerídeos."
                )
            if hdl_ok and float(ex_hdl.valor) < 40:
                regras_acionadas.append('R_LIP_HDL_BAIXO')
                alterado = True
                blocos.append(
                    f"Seu HDL-colesterol ({ex_hdl.valor} mg/dL) está abaixo de 40 mg/dL. Sempre que liberado pelo seu médico, "
                    "mantenha atividade física leve regular e priorize gorduras boas na alimentação."
                )
            if not alterado:
                regras_acionadas.append('R_LIP_NORMAL')
                blocos.append(
                    "Seus marcadores lipídicos válidos estão dentro dos parâmetros esperados. Mantenha o padrão alimentar "
                    "com baixa ingestão de frituras e ultraprocessados."
                )

    elif topico_id == 'PROTEINA_NUTRICAO':
        topico_titulo = 'Proteínas e estado nutricional'
        regras_acionadas.append('R_PROT_BASE_HD')
        blocos.append(
            "Na hemodiálise, há perda de aminoácidos durante as sessões, tornando essencial garantir um bom aporte "
            "proteico diário para preservar massa muscular e imunidade (KDOQI 2020)."
        )
        if ex_albumina and ex_albumina.esta_valido and float(ex_albumina.valor) < 3.8:
            regras_acionadas.append('R_TRAVA_HIPOALBUMINEMIA')
            nivel_alerta = 'atencao'
            blocos.append(
                f"TRAVA DE SEGURANÇA NUTRICIONAL: sua albumina sérica ({ex_albumina.valor} g/dL) está abaixo de 3,8 g/dL, "
                "sinalizando risco de desnutrição energético-proteica. Não faça restrições alimentares por conta própria "
                "e priorize fontes de proteína de alto valor biológico (clara de ovo, carnes magras, frango, peixe) "
                "com acompanhamento direto do seu nutricionista."
            )
        else:
            blocos.append(
                "Priorize proteínas frescas e naturais (ovos, frango, peixes e carnes magras), evitando proteínas "
                "ultraprocessadas (embutidos) pelo excesso de sódio e aditivos de fósforo."
            )

    else:  # GERAL_SODIO
        topico_titulo = 'Orientações gerais e controle de sal'
        regras_acionadas.append('R_GERAL_SODIO')
        blocos.append(
            "O controle do sódio é fundamental para evitar sede excessiva, ganho de peso interdialítico elevado "
            "e sobrecarga cardiovascular entre as sessões de hemodiálise."
        )
        blocos.append(
            "Substitua o sal de cozinha e temperos industrializados por ervas naturais (alho, cebola, cheiro-verde, "
            "orégano, alecrim, limão). Nunca utilize 'sal light' ou substitutos do sal, pois contêm cloreto de potássio."
        )

    # =========================================================================
    # 2. CRUZAMENTO TRANSVERSAL DE COMORBIDADES E TRAVAS GLOBAIS DE SEGURANÇA
    # =========================================================================

    # Trava global de Hipoalbuminemia mesmo quando o usuário pergunta sobre outro tema
    if (
        topico_id != 'PROTEINA_NUTRICAO'
        and ex_albumina
        and ex_albumina.esta_valido
        and float(ex_albumina.valor) < 3.8
    ):
        regras_acionadas.append('R_CROSS_TRAVA_ALBUMINA')
        if nivel_alerta == 'normal':
            nivel_alerta = 'atencao'
        blocos.append(
            f"[Cruzamento Clínico - Albumina {ex_albumina.valor} g/dL]: Como sua albumina está abaixo de 3,8 g/dL, "
            "evite restrições alimentares severas ao aplicar as orientações acima e mantenha boa ingestão de proteínas naturais."
        )

    # Cruzamento com Diabetes Mellitus
    if paciente.tem_diabetes and topico_id != 'GLICEMIA':
        regras_acionadas.append('R_CROSS_DIABETES')
        blocos.append(
            "[Cruzamento Clínico - Diabetes Mellitus]: Ao escolher opções dentro deste tópico (por exemplo, frutas "
            "com menor teor de potássio ou lanches), evite versões açucaradas, sucos ou doces para não descompensar sua glicemia."
        )

    # Cruzamento com Hipertensão Arterial
    if paciente.tem_hipertensao and topico_id != 'GERAL_SODIO':
        regras_acionadas.append('R_CROSS_HIPERTENSAO')
        blocos.append(
            "[Cruzamento Clínico - Hipertensão Arterial]: Redobre a atenção com o sódio oculto em produtos industrializados "
            "e jamais utilize substitutos de sal à base de potássio."
        )

    # Cruzamento com Dislipidemia
    if paciente.tem_dislipidemia and topico_id != 'LIPIDIOS':
        regras_acionadas.append('R_CROSS_DISLIPIDEMIA')
        blocos.append(
            "[Cruzamento Clínico - Dislipidemia]: Dê preferência a preparações cozidas, assadas ou grelhadas, evitando "
            "frituras e gorduras saturadas no preparo dos alimentos."
        )

    # Trava de segurança para Obesidade / IMC >= 30 na hemodiálise
    if paciente.tem_obesidade or (paciente.imc is not None and paciente.imc >= 30.0):
        regras_acionadas.append('R_CROSS_TRAVA_OBESIDADE')
        blocos.append(
            "[Cruzamento Clínico - Obesidade na Hemodiálise]: As orientações focam na qualidade nutricional e no "
            "equilíbrio metabólico. Dietas restritivas severas para perda rápida de peso não são recomendadas na "
            "hemodiálise sem supervisão especializada devido ao risco de perda de massa muscular."
        )

    # Rodapé ético obrigatório
    blocos.append(
        "Nota educativa: Esta orientação foi gerada automaticamente com base nas diretrizes KDIGO e KDOQI e nos "
        "dados cadastrados no seu perfil. Ela não constitui prescrição dietética e não substitui seu médico ou nutricionista."
    )

    return {
        'topico_titulo': topico_titulo,
        'contexto_clinico': " | ".join(contexto_lista),
        'regras_acionadas': ", ".join(regras_acionadas),
        'blocos_resposta': blocos,
        'nivel_alerta': nivel_alerta,
    }