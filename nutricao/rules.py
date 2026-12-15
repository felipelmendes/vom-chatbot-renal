TOPICOS_PRINCIPAIS = [
    {'id': 'POTASSIO', 'titulo': 'Potássio nos alimentos'},
    {'id': 'FOSFORO', 'titulo': 'Fósforo e saúde óssea'},
    {'id': 'GLICEMIA', 'titulo': 'Glicemia e açúcares'},
    {'id': 'LIPIDIOS', 'titulo': 'Colesterol e gorduras'},
    {'id': 'PROTEINA_NUTRICAO', 'titulo': 'Proteínas e nutrição'},
    {'id': 'GERAL_SODIO', 'titulo': 'Controle de sal e líquidos'},
]

SUBTOPICOS_MAP = {
    'POTASSIO': [
        {'id': 'POTASSIO_FRUTAS', 'titulo': 'Quais frutas escolher ou evitar?'},
        {'id': 'POTASSIO_COCCAO', 'titulo': 'Como preparar legumes para reduzir potássio?'},
    ],
    'FOSFORO': [
        {'id': 'FOSFORO_ROTULOS', 'titulo': 'O que evitar nos rótulos?'},
        {'id': 'FOSFORO_QUELANTES', 'titulo': 'Como funciona o quelante de fósforo?'},
    ],
    'GLICEMIA': [
        {'id': 'GLICEMIA_LANCHES', 'titulo': 'Dicas de lanches seguros na diálise'},
    ],
    'LIPIDIOS': [
        {'id': 'LIPIDIOS_PREPARO', 'titulo': 'Melhores formas de preparar carnes'},
    ],
    'PROTEINA_NUTRICAO': [
        {'id': 'PROTEINA_FONTES', 'titulo': 'Quais proteínas priorizar no dia a dia?'},
    ],
    'GERAL_SODIO': [
        {'id': 'SODIO_TEMPEROS', 'titulo': 'Substitutos naturais para o sal'},
    ],
}

TODOS_TOPICOS_TITULOS = {t['id']: t['titulo'] for t in TOPICOS_PRINCIPAIS}
for _lista in SUBTOPICOS_MAP.values():
    for _sub in _lista:
        TODOS_TOPICOS_TITULOS[_sub['id']] = _sub['titulo']


def _buscar_ultimo_exame(paciente, tipo_exame):
    return paciente.exames.filter(tipo_exame=tipo_exame).first()


def _resumir_exame(exame, nome_exibicao):
    if not exame:
        return f"{nome_exibicao}: não cadastrado"
    status = "válido" if exame.esta_valido else f"expirado ({exame.dias_desde_realizacao} dias)"
    extra = f" [{exame.get_momento_coleta_display()}]" if exame.tipo_exame == 'POTASSIO' else ""
    return f"{nome_exibicao}: {exame.valor} {exame.unidade}{extra} ({status})"


def _obter_proximas_opcoes(topico_id):
    tema_raiz = topico_id.split('_')[0]
    if tema_raiz == 'PROTEINA':
        tema_raiz = 'PROTEINA_NUTRICAO'
    elif tema_raiz == 'GERAL' or tema_raiz == 'SODIO':
        tema_raiz = 'GERAL_SODIO'

    opcoes = []
    # Se o usuário clicou no tema principal, oferece as sub-opções dele
    if topico_id in SUBTOPICOS_MAP:
        opcoes.extend(SUBTOPICOS_MAP[topico_id])
    # Se clicou em uma sub-opção, oferece a outra sub-opção irmã (se houver)
    elif tema_raiz in SUBTOPICOS_MAP:
        opcoes.extend([s for s in SUBTOPICOS_MAP[tema_raiz] if s['id'] != topico_id])

    opcoes.append({'id': 'MENU_PRINCIPAL', 'titulo': 'Ver todos os temas'})
    return opcoes


def gerar_orientacao_nutricional(paciente, topico_id):
    """Avalia o perfil e os exames válidos do paciente segundo diretrizes KDIGO e KDOQI."""
    if topico_id == 'MENU_PRINCIPAL':
        return {
            'topico_titulo': 'Ver todos os temas',
            'contexto_clinico': 'Navegação de menu principal',
            'regras_acionadas': 'R_NAV_MENU',
            'blocos_resposta': [
                'Claro! Sobre qual tema nutricional você gostaria de conversar agora?'
            ],
            'nivel_alerta': 'normal',
            'proximas_opcoes': TOPICOS_PRINCIPAIS,
            'salvar_historico': False,
        }

    regras_acionadas = []
    blocos = []
    nivel_alerta = 'normal'
    topico_titulo = TODOS_TOPICOS_TITULOS.get(topico_id, topico_id)

    ex_potassio = _buscar_ultimo_exame(paciente, 'POTASSIO')
    ex_fosforo = _buscar_ultimo_exame(paciente, 'FOSFORO')
    ex_glicemia = _buscar_ultimo_exame(paciente, 'GLICEMIA')
    ex_hba1c = _buscar_ultimo_exame(paciente, 'HBA1C')
    ex_ldl = _buscar_ultimo_exame(paciente, 'LDL')
    ex_tg = _buscar_ultimo_exame(paciente, 'TRIGLICERIDEOS')
    ex_hdl = _buscar_ultimo_exame(paciente, 'HDL')
    ex_albumina = _buscar_ultimo_exame(paciente, 'ALBUMINA')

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

    # Tópicos principais e sub-opções
    if topico_id == 'POTASSIO':
        if not ex_potassio or not ex_potassio.esta_valido:
            regras_acionadas.append('R_POT_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Seu exame de potássio sérico não está cadastrado ou ultrapassou o prazo de validade clínica "
                "de 45 dias. Por segurança, não é possível personalizar a restrição pelo seu nível atual."
            )
            blocos.append(
                "Orientação geral (KDOQI): mantenha moderação com frutas, verduras e leguminosas muito ricas "
                "em potássio (como banana-nanica, laranja, água de coco e caldos de feijão concentrados) e atualize seu exame."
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
                "Mantenha os cuidados habituais de moderação recomendados pela sua equipe e registre seu próximo exame pré-diálise."
            )
        else:
            val = float(ex_potassio.valor)
            if val < 3.5:
                regras_acionadas.append('R_POT_BAIXO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Atenção: seu potássio registrado ({val} mEq/L) está abaixo da faixa de referência (< 3,5 mEq/L). "
                    "Não faça restrições rigorosas de frutas e vegetais por conta própria e comunique sua equipe."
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
                    "Priorize frutas com menor teor de potássio e utilize o cozimento em água para legumes e verduras."
                )
            else:
                regras_acionadas.append('R_POT_CRITICO')
                nivel_alerta = 'critico'
                blocos.append(
                    f"ALERTA PRIORITÁRIO DE RISCO: seu potássio registrado ({val} mEq/L) está muito elevado (> 6,0 mEq/L), "
                    "oferecendo risco de alterações cardíacas. Entre em contato imediatamente com sua clínica de hemodiálise."
                )

    elif topico_id == 'POTASSIO_FRUTAS':
        regras_acionadas.append('R_POT_SUB_FRUTAS')
        blocos.append(
            "Frutas com menor teor de potássio (mais seguras em porções moderadas, ex.: 1 unidade pequena ou 1 fatia): "
            "maçã, pera, melancia, morango, manga-espada, abacaxi e pêssego."
        )
        blocos.append(
            "Evite ou limite bastante (especialmente se seu potássio estiver > 5,5 mEq/L): banana-nanica/prata, laranja, "
            "mamão, melão, abacate, água de coco e sucos concentrados. Carambola é totalmente proibida na DRC."
        )

    elif topico_id == 'POTASSIO_COCCAO':
        regras_acionadas.append('R_POT_SUB_COCCAO')
        blocos.append(
            "Para reduzir o potássio de batata, mandioca, cenoura, abóbora e folhas: descasque, pique em pedaços pequenos "
            "e cozinhe em bastante água. Ao final, escorra e descarte toda a água do cozimento (não use para sopas ou caldos)."
        )
        blocos.append(
            "Esse processo reduz cerca de 30% a 50% do potássio presente no alimento."
        )

    elif topico_id == 'FOSFORO':
        if not ex_fosforo or not ex_fosforo.esta_valido:
            regras_acionadas.append('R_FOS_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Seu exame de fósforo sérico não está cadastrado ou venceu o prazo clínico de 45 dias. "
                "Atualize o exame para orientações ajustadas ao seu resultado."
            )
            blocos.append(
                "Orientação geral (KDIGO): evite o fósforo inorgânico presente em aditivos de alimentos ultraprocessados "
                "(embutidos, refrigerantes à base de cola, queijos processados e temperos prontos)."
            )
        else:
            val = float(ex_fosforo.valor)
            if val < 3.5:
                regras_acionadas.append('R_FOS_BAIXO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Seu fósforo sérico ({val} mg/dL) está abaixo de 3,5 mg/dL. Não restrinja fontes naturais de proteína "
                    "e converse com seu nutricionista."
                )
            elif val <= 5.5:
                regras_acionadas.append('R_FOS_ALVO')
                blocos.append(
                    f"Seu fósforo sérico ({val} mg/dL) está na faixa recomendada (3,5 a 5,5 mg/dL). "
                    "Mantenha proteínas naturais (carnes frescas, ovos) e evite ultraprocessados."
                )
            else:
                regras_acionadas.append('R_FOS_ALTO')
                nivel_alerta = 'atencao'
                blocos.append(
                    f"Alerta de hiperfosfatemia: seu fósforo sérico ({val} mg/dL) está elevado (> 5,5 mg/dL). "
                    "Elimine fontes de fósforo inorgânico: refrigerantes escuros, embutidos, biscoitos recheados e fast-food."
                )

    elif topico_id == 'FOSFORO_ROTULOS':
        regras_acionadas.append('R_FOS_SUB_ROTULOS')
        blocos.append(
            "O fósforo adicionado pela indústria é absorvido em quase 100% pelo organismo. Na lista de ingredientes dos rótulos, "
            "evite produtos que contenham palavras com 'FOSF' (ex.: ácido fosfórico, fosfato tricálcico, pirofosfato, polifosfato)."
        )

    elif topico_id == 'FOSFORO_QUELANTES':
        regras_acionadas.append('R_FOS_SUB_QUELANTES')
        blocos.append(
            "Quelantes de fósforo (como carbonato de cálcio ou sevelâmer) agem como uma 'esponja' no estômago, impedindo que o "
            "fósforo da comida vá para o sangue. Por isso, devem ser tomados JUNTO às refeições e lanches, nunca em jejum."
        )

    elif topico_id == 'GLICEMIA':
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
                        "Não faça restrições alimentares severas e comunique imediatamente seu médico."
                    )
                elif (paciente.tem_diabetes and val_g <= 130) or (not paciente.tem_diabetes and val_g <= 125):
                    regras_acionadas.append('R_GLI_ALVO')
                    blocos.append(
                        f"Sua glicemia em jejum ({val_g} mg/dL) está dentro da faixa-alvo esperada. "
                        "Mantenha refeições regulares e evite jejum prolongado antes das sessões."
                    )
                else:
                    regras_acionadas.append('R_GLI_ALTA')
                    nivel_alerta = 'atencao'
                    blocos.append(
                        f"Sua glicemia em jejum ({val_g} mg/dL) está elevada. Reduza açúcares simples (doces, açúcar refinado, "
                        "sucos adoçados e refrigerantes) e combine carboidratos com proteínas."
                    )

            if hba1c_valida:
                val_h = float(ex_hba1c.valor)
                if val_h > 8.0:
                    regras_acionadas.append('R_HBA1C_ALTA')
                    nivel_alerta = 'atencao' if nivel_alerta == 'normal' else nivel_alerta
                    blocos.append(
                        f"Sua hemoglobina glicada (HbA1c: {val_h}%) está acima da meta recomendada para hemodiálise (7,0% a 8,0%)."
                    )
                elif 7.0 <= val_h <= 8.0:
                    regras_acionadas.append('R_HBA1C_META')
                    blocos.append(
                        f"Sua HbA1c ({val_h}%) encontra-se dentro da faixa individualizada recomendada pela KDOQI (7,0% a 8,0%)."
                    )

    elif topico_id == 'GLICEMIA_LANCHES':
        regras_acionadas.append('R_GLI_SUB_LANCHES')
        blocos.append(
            "Para evitar quedas de glicose durante a sessão de hemodiálise sem elevar o potássio ou fósforo: "
            "prefira pão francês ou de forma tradicional com ovo mexido, frango desfiado ou queijo branco fresco sem sal, "
            "acompanhado de chá natural ou café sem açúcar."
        )

    elif topico_id == 'LIPIDIOS':
        ldl_ok = ex_ldl and ex_ldl.esta_valido
        tg_ok = ex_tg and ex_tg.esta_valido
        hdl_ok = ex_hdl and ex_hdl.esta_valido

        if not (ldl_ok or tg_ok or hdl_ok):
            regras_acionadas.append('R_LIP_AUSENTE_OU_EXPIRADO')
            nivel_alerta = 'atencao'
            blocos.append(
                "Não encontramos exames válidos do perfil lipídico (últimos 90 dias). "
                "De forma preventiva, priorize preparações cozidas, assadas ou grelhadas e evite frituras."
            )
        else:
            alterado = False
            if ldl_ok and float(ex_ldl.valor) >= 100:
                regras_acionadas.append('R_LIP_LDL_ALTO')
                alterado = True
                blocos.append(
                    f"Seu LDL-colesterol ({ex_ldl.valor} mg/dL) está elevado (≥ 100 mg/dL). Reduza gorduras saturadas "
                    "(carnes gordas, pele de frango, manteiga em excesso e embutidos)."
                )
            if tg_ok and float(ex_tg.valor) >= 150:
                regras_acionadas.append('R_LIP_TG_ALTO')
                alterado = True
                blocos.append(
                    f"Seus triglicerídeos ({ex_tg.valor} mg/dL) estão elevados (≥ 150 mg/dL). Reduza açúcares simples, "
                    "massas refinadas e bebidas açucaradas."
                )
            if hdl_ok and float(ex_hdl.valor) < 40:
                regras_acionadas.append('R_LIP_HDL_BAIXO')
                alterado = True
                blocos.append(
                    f"Seu HDL-colesterol ({ex_hdl.valor} mg/dL) está abaixo de 40 mg/dL."
                )
            if not alterado:
                regras_acionadas.append('R_LIP_NORMAL')
                blocos.append(
                    "Seus marcadores lipídicos válidos estão dentro dos parâmetros esperados."
                )

    elif topico_id == 'LIPIDIOS_PREPARO':
        regras_acionadas.append('R_LIP_SUB_PREPARO')
        blocos.append(
            "Prefira cortes magros (patinho, músculo, peito de frango sem pele, filé de peixe). Prepare assados, cozidos "
            "ou grelhados usando o mínimo de óleo vegetal ou azeite de oliva, evitando frituras por imersão e banha."
        )

    elif topico_id == 'PROTEINA_NUTRICAO':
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
                "e priorize fontes de proteína de alto valor biológico com acompanhamento do seu nutricionista."
            )
        else:
            blocos.append(
                "Priorize proteínas frescas e naturais, evitando embutidos pelo excesso de sódio e aditivos de fósforo."
            )

    elif topico_id == 'PROTEINA_FONTES':
        regras_acionadas.append('R_PROT_SUB_FONTES')
        blocos.append(
            "As melhores fontes de proteína de alto valor biológico para o dia a dia são: clara de ovo (excelente proteína "
            "praticamente sem fósforo), ovo inteiro, peito de frango, carnes bovinas magras e peixes frescos."
        )

    elif topico_id == 'SODIO_TEMPEROS':
        regras_acionadas.append('R_SOD_SUB_TEMPEROS')
        blocos.append(
            "Use alho, cebola, cheiro-verde, coentro, orégano, manjericão, alecrim, cúrcuma e limão para dar sabor sem precisar "
            "de sal. Nunca utilize 'sal light' ou sal dietético, pois substituem o sódio por cloreto de potássio."
        )

    else:  # GERAL_SODIO
        regras_acionadas.append('R_GERAL_SODIO')
        blocos.append(
            "O controle do sódio evita sede excessiva, ganho de peso interdialítico elevado e sobrecarga cardiovascular "
            "entre as sessões de hemodiálise."
        )
        blocos.append(
            "Reduza o sal de adição e evite temperos prontos em cubos/pó, enlatados e embutidos."
        )

    # Cruzamento transversal de comorbidades e travas globais de segurança
    tema_raiz = topico_id.split('_')[0]
    if (
        tema_raiz != 'PROTEINA'
        and ex_albumina
        and ex_albumina.esta_valido
        and float(ex_albumina.valor) < 3.8
    ):
        regras_acionadas.append('R_CROSS_TRAVA_ALBUMINA')
        if nivel_alerta == 'normal':
            nivel_alerta = 'atencao'
        blocos.append(
            f"[Cruzamento Clínico - Albumina {ex_albumina.valor} g/dL]: Como sua albumina está abaixo de 3,8 g/dL, "
            "evite restrições alimentares severas ao aplicar as orientações acima."
        )

    if paciente.tem_diabetes and tema_raiz != 'GLICEMIA':
        regras_acionadas.append('R_CROSS_DIABETES')
        blocos.append(
            "[Cruzamento Clínico - Diabetes Mellitus]: Evite versões açucaradas, sucos ou doces para não descompensar sua glicemia."
        )

    if paciente.tem_hipertensao and tema_raiz not in ('GERAL', 'SODIO'):
        regras_acionadas.append('R_CROSS_HIPERTENSAO')
        blocos.append(
            "[Cruzamento Clínico - Hipertensão Arterial]: Redobre a atenção com o sódio oculto em industrializados e não use sal light."
        )

    if paciente.tem_dislipidemia and tema_raiz != 'LIPIDIOS':
        regras_acionadas.append('R_CROSS_DISLIPIDEMIA')
        blocos.append(
            "[Cruzamento Clínico - Dislipidemia]: Dê preferência a preparações cozidas, assadas ou grelhadas."
        )

    if paciente.tem_obesidade or (paciente.imc is not None and paciente.imc >= 30.0):
        regras_acionadas.append('R_CROSS_TRAVA_OBESIDADE')
        blocos.append(
            "[Cruzamento Clínico - Obesidade na Hemodiálise]: Dietas restritivas severas para perda rápida de peso não são "
            "recomendadas na hemodiálise sem supervisão especializada devido ao risco de perda de massa muscular."
        )

    blocos.append(
        "Nota educativa: Orientação baseada nas diretrizes KDIGO e KDOQI. Não substitui seu médico ou nutricionista."
    )

    return {
        'topico_titulo': topico_titulo,
        'contexto_clinico': " | ".join(contexto_lista),
        'regras_acionadas': ", ".join(regras_acionadas),
        'blocos_resposta': blocos,
        'nivel_alerta': nivel_alerta,
        'proximas_opcoes': _obter_proximas_opcoes(topico_id),
        'salvar_historico': True,
    }