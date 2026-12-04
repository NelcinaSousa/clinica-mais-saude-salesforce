#!/usr/bin/env python3
"""Interface: page layouts, Quick Actions (Check-in, Triagem Rápida, Iniciar Consulta), Paths e páginas Lightning
com avisos (banners) de alerta clínico — vermelho = alerta da triagem; amarelo = condição crónica/alergia."""
import os, sys
import xml.dom.minidom as md
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_sf import w, e, NS

R, RO = "Required", "Readonly"


def item(f):
    name, beh = (f, "Edit") if isinstance(f, str) else f
    return f"\n                <layoutItems>\n                    <behavior>{beh}</behavior>\n                    <field>{name}</field>\n                </layoutItems>"


def section(label, left, right=()):
    cols = "".join(f"\n            <layoutColumns>{''.join(item(f) for f in col)}\n            </layoutColumns>" if col else "\n            <layoutColumns/>"
                   for col in (left, right))
    return f"""
    <layoutSections>
        <customLabel>true</customLabel>
        <detailHeading>true</detailHeading>
        <editHeading>true</editHeading>
        <label>{e(label)}</label>{cols}
        <style>TwoColumnsTopToBottom</style>
    </layoutSections>"""


SYS = section("Informação do sistema", [("CreatedById", RO)], [("LastModifiedById", RO)])


def related(name, fields):
    return "\n    <relatedLists>" + "".join(f"\n        <fields>{f}</fields>" for f in fields) + f"\n        <relatedList>{name}</relatedList>\n    </relatedLists>"


ACTIVITY = related("RelatedActivityList", ["TASK.SUBJECT", "TASK.DUE_DATE", "TASK.STATUS", "TASK.PRIORITY", "CORE.USERS.FULL_NAME"]) + \
    related("RelatedHistoryList", ["TASK.SUBJECT", "TASK.DUE_DATE", "CORE.USERS.FULL_NAME", "TASK.LAST_UPDATE"])


def actions(extra=()):
    items = list(extra) + [("Edit", "StandardButton"), ("Delete", "StandardButton"), ("Clone", "StandardButton")]
    body = "".join(f"""
        <platformActionListItems>
            <actionName>{a}</actionName>
            <actionType>{t}</actionType>
            <sortOrder>{i}</sortOrder>
        </platformActionListItems>""" for i, (a, t) in enumerate(items))
    return f"\n    <platformActionList>\n        <actionListContext>Record</actionListContext>{body}\n    </platformActionList>"


def layout(obj, name, sections, mini, rel="", acts=""):
    w(f"layouts/{obj}-{name}.layout-meta.xml", f"""
<Layout {NS}>{''.join(sections)}{SYS}
    <miniLayout>{''.join(f'<fields>{m}</fields>' for m in mini)}</miniLayout>{acts}{rel}
    <showEmailCheckbox>false</showEmailCheckbox>
    <showHighlightsPanel>false</showHighlightsPanel>
    <showInteractionLogPanel>false</showInteractionLogPanel>
    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>
    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>
</Layout>""")


# ---------------- Utente (processo clínico)
layout("Utente_Clinica__c", "Utente Layout", [
    section("Identificação", [("Name", R), "Numero_Processo__c", "Numero_SNS__c", "Data_Nascimento__c", ("Idade__c", RO), "Sexo__c"],
            ["Telemovel__c", "Email__c", "OwnerId"]),
    section("Alerta clínico (última triagem)", ["Alerta_Clinico__c", "Motivo_Alerta__c", ("Data_Ultima_Triagem__c", RO)],
            ["Ultima_TA__c", "Ultima_Glicemia__c", "Ultimo_IMC__c"]),
    section("Condições crónicas e alergias", ["Diabetes__c", "Tipo_Diabetes__c", "Hipertensao__c", "Anticoagulado__c"],
            ["Alergias__c", "Alergias_Descricao__c", ("Condicoes_Cronicas__c", RO), "Outras_Condicoes__c"]),
    section("Atividade na clínica", [("Total_Marcacoes__c", RO), ("Total_Faltas__c", RO)], [("Seguimentos_Pendentes__c", RO)]),
    section("Proteção de dados (RGPD)", ["Consentimento_RGPD__c"], ["Consentimento_WhatsApp__c"]),
], ["Numero_Processo__c", "Condicoes_Cronicas__c", "Motivo_Alerta__c"],
    related("Marcacao__c.Utente_Clinica__c", ["NAME", "Data_Hora__c", "Especialidade__c", "Estado__c", "Prioridade__c"]) +
    related("Triagem__c.Utente_Clinica__c", ["NAME", "Data_Hora__c", "Resumo_Triagem__c", "Alertas_Triagem__c"]) +
    related("Consulta__c.Utente_Clinica__c", ["NAME", "Data_Hora_Inicio__c", "Diagnostico__c", "Estado__c"]) +
    related("Seguimento__c.Utente_Clinica__c", ["NAME", "Tipo__c", "Data_Prevista__c", "Estado__c", "Satisfacao__c"]) +
    related("Mensagem_WhatsApp__c.Utente_Clinica__c", ["NAME", "Tipo__c", "Estado__c", "Data_Envio__c", "Resposta__c"]) + ACTIVITY,
    actions())

# ---------------- Marcação
layout("Marcacao__c", "Marcação Layout", [
    section("Marcação", [("Name", RO), ("Utente_Clinica__c", R), ("Data_Hora__c", R), ("Especialidade__c", R), "Tipo__c", "Profissional__c"],
            [("Estado__c", R), "Prioridade__c", "Motivo__c", "Motivo_Cancelamento__c", "Lembrete_Enviado__c"]),
    section("Alertas do utente (vindos da triagem / processo)", [("Alerta_Utente__c", RO), ("Motivo_Alerta_Utente__c", RO)],
            [("Condicoes_Utente__c", RO), ("Ultimos_Valores__c", RO)]),
    section("Circuito e tempos", [("Hora_Check_in__c", RO), ("Hora_Inicio_Consulta__c", RO), ("Hora_Fim__c", RO)],
            [("Tempo_Espera_Min__c", RO), ("Total_Triagens__c", RO), ("Data_Hora_Texto__c", RO)]),
], ["Utente_Clinica__c", "Data_Hora__c", "Estado__c"],
    related("Triagem__c.Marcacao__c", ["NAME", "Data_Hora__c", "Prioridade__c", "Resumo_Triagem__c", "Alertas_Triagem__c"]) +
    related("Consulta__c.Marcacao__c", ["NAME", "Medico__c", "Data_Hora_Inicio__c", "Diagnostico__c", "Estado__c"]) +
    related("Mensagem_WhatsApp__c.Marcacao__c", ["NAME", "Tipo__c", "Estado__c", "Resposta__c", "Acao_Automatica__c"]) + ACTIVITY,
    actions([("Marcacao__c.Fazer_Check_in", "QuickAction"), ("Marcacao__c.Triagem_Rapida", "QuickAction"),
             ("Marcacao__c.Iniciar_Consulta", "QuickAction")]))

# ---------------- Triagem
layout("Triagem__c", "Triagem Layout", [
    section("Triagem", [("Name", RO), ("Marcacao__c", R), ("Utente_Clinica__c", RO), "Data_Hora__c", "Realizada_Por__c", "Funcao__c"],
            ["Prioridade__c", "Queixa__c", ("Requer_Atencao_Medica__c", RO), ("Alertas_Triagem__c", RO)]),
    section("Sinais vitais", ["TA_Sistolica__c", "TA_Diastolica__c", "Frequencia_Cardiaca__c", "Temperatura__c", "Saturacao_O2__c", "Dor__c"],
            ["Glicemia_Capilar__c", "Em_Jejum__c", "Peso__c", "Altura__c", ("IMC__c", RO)]),
    section("Condições referidas pelo utente", ["Refere_Diabetes__c", "Refere_Hipertensao__c", "Refere_Anticoagulante__c"],
            ["Refere_Alergias__c", "Alergias_Descricao__c"]),
    section("Indicadores automáticos", [("TA_Elevada__c", RO), ("TA_Critica__c", RO), ("Glicemia_Alterada__c", RO), ("Glicemia_Critica__c", RO)],
            [("Saturacao_Baixa__c", RO), ("Febre__c", RO), ("Valores_Alterados__c", RO), ("Valores_Criticos__c", RO), ("Resumo_Triagem__c", RO)]),
    section("Observações", ["Observacoes__c"], []),
], ["Utente_Clinica__c", "Prioridade__c", "Alertas_Triagem__c"], ACTIVITY, actions())

# ---------------- Consulta
layout("Consulta__c", "Consulta Layout", [
    section("Antes de começar: alertas e triagem", [("Alertas_Triagem__c", RO), ("Resumo_Triagem__c", RO), ("Prioridade_Triagem__c", RO)],
            [("Motivo_Alerta_Utente__c", RO), ("Condicoes_Utente__c", RO), ("Triagem__c", RO)]),
    section("Consulta", [("Name", RO), ("Marcacao__c", R), ("Utente_Clinica__c", RO), "Medico__c", "Data_Hora_Inicio__c"],
            [("Estado__c", R), "Queixa_Principal__c", "Diagnostico__c", "Reavaliar_Em_Dias__c"]),
    section("Registo clínico", ["Anamnese__c", "Exame_Objetivo__c", "Plano_Terapeutico__c", "Prescricao__c"], []),
    section("Notas confidenciais (só médico)", ["Notas_Clinicas__c"], []),
], ["Utente_Clinica__c", "Estado__c", "Diagnostico__c"],
    related("Seguimento__c.Consulta__c", ["NAME", "Tipo__c", "Data_Prevista__c", "Estado__c"]) + ACTIVITY, actions())

# ---------------- Seguimento
layout("Seguimento__c", "Seguimento Layout", [
    section("Seguimento", [("Name", RO), ("Utente_Clinica__c", R), "Consulta__c", ("Tipo__c", R), "Canal__c"],
            [("Estado__c", R), ("Data_Prevista__c", R), "Data_Realizada__c", ("Em_Atraso__c", RO)]),
    section("Resultado do contacto", ["Evolucao__c", "Adesao_Terapeutica__c", "Satisfacao__c"], ["Requer_Nova_Marcacao__c"]),
    section("Notas", ["Notas__c"], []),
], ["Tipo__c", "Data_Prevista__c", "Estado__c"], ACTIVITY, actions())

# ---------------- Mensagem WhatsApp
layout("Mensagem_WhatsApp__c", "Mensagem WhatsApp Layout", [
    section("Mensagem (SIMULAÇÃO - nada é enviado de verdade)", [("Name", RO), ("Utente_Clinica__c", R), "Marcacao__c", ("Tipo__c", R), "Telefone__c"],
            [("Estado__c", R), "Data_Envio__c", "Data_Resposta__c"]),
    section("Texto", ["Texto__c"], []),
    section("Resposta do utente (escreva CONFIRMO ou CANCELAR para simular)", ["Resposta__c"], [("Acao_Automatica__c", RO)]),
], ["Tipo__c", "Estado__c", "Resposta__c"], "", actions())


# ---------------- Quick Actions na Marcação
def qa_layout(fields):
    its = "".join(f"<quickActionLayoutItems><emptySpace>false</emptySpace><field>{f}</field><uiBehavior>Edit</uiBehavior></quickActionLayoutItems>" for f in fields)
    return (f"<quickActionLayout><layoutSectionStyle>TwoColumnsLeftToRight</layoutSectionStyle>"
            f"<quickActionLayoutColumns>{its}</quickActionLayoutColumns><quickActionLayoutColumns/></quickActionLayout>")


def pretty(s):
    return "\n".join(l for l in md.parseString(s.encode()).toprettyxml(indent="    ").split("\n", 1)[1].splitlines() if l.strip())


w("quickActions/Marcacao__c.Fazer_Check_in.quickAction-meta.xml", pretty(
    f"<QuickAction {NS}><description>Auxiliar: regista a chegada do utente (estado Check-in). O fluxo CMS 01 avisa a enfermagem.</description>"
    "<fieldOverrides><field>Estado__c</field><literalValue>Check_in</literalValue></fieldOverrides>"
    "<label>Fazer Check-in</label><optionsCreateFeedItem>false</optionsCreateFeedItem>"
    f"{qa_layout(['Motivo__c', 'Profissional__c'])}<type>Update</type></QuickAction>"))
w("quickActions/Marcacao__c.Triagem_Rapida.quickAction-meta.xml", pretty(
    f"<QuickAction {NS}><description>Enfermeiro/auxiliar: abre o fluxo de ecrã CMS 10 para registar a triagem.</description>"
    "<flowDefinition>CMS_10_Triagem_Rapida</flowDefinition><label>Triagem Rápida</label><optionsCreateFeedItem>false</optionsCreateFeedItem>"
    "<type>Flow</type></QuickAction>"))
w("quickActions/Marcacao__c.Iniciar_Consulta.quickAction-meta.xml", pretty(
    f"<QuickAction {NS}><description>Médico: cria a consulta ligada a esta marcação. A triagem é ligada automaticamente (CMS 00c).</description>"
    "<label>Iniciar Consulta</label><optionsCreateFeedItem>false</optionsCreateFeedItem>"
    f"{qa_layout(['Queixa_Principal__c', 'Medico__c'])}<targetObject>Consulta__c</targetObject>"
    "<targetParentField>Marcacao__c</targetParentField><type>Create</type></QuickAction>"))


# ---------------- Paths
def path(api, label, obj, steps):
    st = "".join(f"""
    <pathAssistantSteps>{''.join(f'<fieldNames>{f}</fieldNames>' for f in fs)}
        <info>{e('<p>' + info + '</p>')}</info>
        <picklistValueName>{v}</picklistValueName>
    </pathAssistantSteps>""" for v, fs, info in steps)
    w(f"pathAssistants/{api}.pathAssistant-meta.xml", f"""
<PathAssistant {NS}>
    <active>true</active>
    <entityName>{obj}</entityName>
    <fieldName>Estado__c</fieldName>
    <masterLabel>{e(label)}</masterLabel>{st}
    <recordTypeName>__MASTER__</recordTypeName>
</PathAssistant>""")


path("Circuito_da_Marcacao", "Circuito da Marcação", "Marcacao__c", [
    ("Agendada", ["Data_Hora__c", "Especialidade__c", "Profissional__c"], "SECRETARIADO: confirmar dados. Se o utente aceita WhatsApp, a confirmação foi gerada automaticamente (separador Mensagens WhatsApp)."),
    ("Confirmada", ["Lembrete_Enviado__c"], "O utente confirmou. Na véspera às 18h é gerado o lembrete automático."),
    ("Check_in", ["Hora_Check_in__c", "Motivo__c"], "AUXILIAR: o utente chegou. Clique em 'Fazer Check-in'. A enfermagem recebe a tarefa de triagem."),
    ("Em_Triagem", ["Condicoes_Utente__c"], "ENFERMEIRO/AUXILIAR: clique em 'Triagem Rápida' e registe os sinais vitais e as condições (diabetes, HTA, alergias, anticoagulantes)."),
    ("Aguarda_Medico", ["Prioridade__c", "Ultimos_Valores__c", "Motivo_Alerta_Utente__c"], "MÉDICO: veja o aviso vermelho e os valores da triagem. Clique em 'Iniciar Consulta'."),
    ("Em_Consulta", ["Hora_Inicio_Consulta__c"], "MÉDICO: registe a consulta e, no fim, mude a Consulta para 'Concluída'."),
    ("Concluida", ["Hora_Fim__c", "Tempo_Espera_Min__c"], "PÓS-ATENDIMENTO: foram criados o contacto às 48h, a reavaliação (diabéticos) e a mensagem WhatsApp."),
    ("Faltou", ["Motivo__c"], "O secretariado recebeu a tarefa de contactar o utente e remarcar."),
    ("Cancelada", ["Motivo_Cancelamento__c"], "Indique o motivo do cancelamento."),
])
path("Estado_da_Consulta", "Estado da Consulta", "Consulta__c", [
    ("Em_Curso", ["Queixa_Principal__c", "Diagnostico__c"], "Leia os alertas e os valores da triagem no topo antes de começar."),
    ("Concluida", ["Diagnostico__c", "Plano_Terapeutico__c", "Reavaliar_Em_Dias__c"], "Para concluir é preciso Diagnóstico e Plano. Ao concluir, o CMS 05 cria o pós-atendimento."),
])
path("Estado_do_Seguimento", "Estado do Seguimento", "Seguimento__c", [
    ("Pendente", ["Data_Prevista__c", "Canal__c"], "Contactar o utente até à data prevista."),
    ("Realizado", ["Data_Realizada__c", "Evolucao__c", "Adesao_Terapeutica__c", "Satisfacao__c", "Requer_Nova_Marcacao__c"], "Registe como o utente está. Se piorou, se está insatisfeito ou precisa de nova consulta, o CMS 06 cria a tarefa certa."),
    ("Sem_Resposta", ["Notas__c"], "É criada uma tarefa para tentar novo contacto amanhã."),
    ("Cancelado", ["Notas__c"], "Indique nas notas o motivo."),
])


# ---------------- FlexiPages com avisos
def comp(name, ident, props=(), vis=None):
    p = "".join(f"<componentInstanceProperties><name>{k}</name><value>{e(v)}</value></componentInstanceProperties>" for k, v in props)
    v = ""
    if vis:
        v = (f"<visibilityRule><criteria><leftValue>{vis}</leftValue><operator>EQUAL</operator>"
             f"<rightValue>true</rightValue></criteria></visibilityRule>")
    return f"<itemInstances><componentInstance>{p}<componentName>{name}</componentName><identifier>{ident}</identifier>{v}</componentInstance></itemInstances>"


def region(name, comps):
    return f"<flexiPageRegions>{''.join(comps)}<name>{name}</name><type>Region</type></flexiPageRegions>"


def banner(color, title, text):
    return (f'<p><b style="color: {color}; font-size: 16px;">{title}</b></p><p>{text}</p>')


RED, AMBER = "rgb(194, 57, 52)", "rgb(173, 106, 0)"


def page(api, label, obj, banners, with_path):
    header = [comp("force:highlightsPanel", "destaques", [("collapsed", "false"), ("numVisibleActions", "4")])]
    if with_path:
        header.append(comp("runtime_sales_pathassistant:pathAssistant", "percurso", [("hideUpdateButton", "false")]))
    main = [comp("flexipage:richText", f"aviso{i}", [("decorate", "true"), ("richTextValue", html)], vis) for i, (vis, html) in enumerate(banners)]
    main.append(comp("force:detailPanel", "detalhes"))
    body = (region("header", header) + region("main", main) +
            region("sidebar", [comp("force:relatedListContainer", "relacionados"), comp("runtime_sales_activities:activityPanel", "atividade")]))
    doc = (f'<FlexiPage {NS}>{body}<masterLabel>{e(label)}</masterLabel><sobjectType>{obj}</sobjectType>'
           f'<template><name>flexipage:recordHomeTemplateDesktop</name></template><type>RecordPage</type></FlexiPage>')
    w(f"flexipages/{api}.flexipage-meta.xml", pretty(doc))


VEJA_TOPO = "Os valores e o motivo estão no <b>painel de destaques</b> (topo da página) e na secção de alertas."
page("Utente_Clinica_Pagina", "Utente - Processo Clínico", "Utente_Clinica__c", [
    ("{!Record.Alerta_Clinico__c}", banner(RED, "⚠ ALERTA CLÍNICO — ver antes de atender", "A última triagem deste utente teve valores alterados ou ele tem diabetes, alergias ou toma anticoagulantes. " + VEJA_TOPO)),
    ("{!Record.Tem_Condicao_Cronica__c}", banner(AMBER, "● Condições crónicas / alergias registadas", "Consulte <b>Condições Crónicas e Alergias</b> no topo da página.")),
], False)
page("Marcacao_Pagina", "Marcação - Circuito do Utente", "Marcacao__c", [
    ("{!Record.Alerta_Utente__c}", banner(RED, "⚠ ALERTA CLÍNICO DO UTENTE", "Enfermeiro e médico: este utente está sinalizado. " + VEJA_TOPO)),
    ("{!Record.Tem_Condicao_Utente__c}", banner(AMBER, "● Utente com condição crónica / alergia", "Ver <b>Condições do Utente</b> no topo da página antes da triagem.")),
], True)
page("Triagem_Pagina", "Triagem", "Triagem__c", [
    ("{!Record.Requer_Atencao_Medica__c}", banner(RED, "⚠ Esta triagem requer atenção do médico", "Ver <b>Alertas da Triagem</b> e <b>Resumo da Triagem</b> no topo da página.")),
], False)
page("Consulta_Pagina", "Consulta Médica", "Consulta__c", [
    ("{!Record.Alerta_Utente__c}", banner(RED, "⚠ ALERTA CLÍNICO — leia antes de começar a consulta", "Os <b>Alertas da Triagem</b> e os <b>Valores da Triagem</b> (TA, glicemia, IMC, SpO2, dor) estão no topo da página e na primeira secção.")),
    ("{!Record.Tem_Condicao_Utente__c}", banner(AMBER, "● Utente com condição crónica / alergia", "Ver <b>Condições Crónicas e Alergias</b> no topo da página antes de prescrever.")),
], True)
print("Interface gerada")
