#!/usr/bin/env python3
"""Gera objetos, campos, regras de validação, list views, compact layouts, separadores, app
e os 3 permission sets (Auxiliar, Enfermeiro, Médico) do projeto Clínica Mais Saúde.
Executar a partir da raiz do projeto:  python3 scripts/gerar_metadata.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_sf import *  # noqa

U, M, T, C, S, W = "Utente_Clinica__c", "Marcacao__c", "Triagem__c", "Consulta__c", "Seguimento__c", "Mensagem_WhatsApp__c"

# ===================================================================== Utente (processo clínico / prontuário)
obj(U, "Utente", "Utentes", "Nome do Utente", flexipage="Utente_Clinica_Pagina", compact="Utente_Clinica_Destaques",
    desc="Processo clínico (prontuário) do utente da Clínica Mais Saúde: identificação, condições crónicas e alertas. Dados fictícios.")
text(U, "Numero_Processo__c", "N.º de Processo", 20, unique=True, external=True,
     help_text="Identificador interno do processo clínico (ID externo, usado na importação de dados).")
text(U, "Numero_SNS__c", "N.º de Utente SNS", 9, help_text="9 dígitos. Em demonstração usar apenas números fictícios (900000001…).")
date(U, "Data_Nascimento__c", "Data de Nascimento")
formula(U, "Idade__c", "Idade", "IF(ISBLANK(Data_Nascimento__c), NULL, FLOOR((TODAY() - Data_Nascimento__c) / 365.2425))", "Number", 3, 0)
picklist(U, "Sexo__c", "Sexo", [("Feminino", "Feminino"), ("Masculino", "Masculino"), ("Outro", "Outro / Não especificado")])
phone(U, "Telemovel__c", "Telemóvel", help_text="Usado para as mensagens WhatsApp (simuladas) de confirmação, lembrete e pós-consulta.")
email(U, "Email__c", "Email")
checkbox(U, "Consentimento_RGPD__c", "Consentimento RGPD", help_text="Consentimento para tratamento de dados de saúde (art. 9.º RGPD).")
checkbox(U, "Consentimento_WhatsApp__c", "Aceita Mensagens WhatsApp", help_text="Só são geradas mensagens WhatsApp para utentes com este consentimento e telemóvel preenchido.")
# condições crónicas / alertas permanentes
checkbox(U, "Diabetes__c", "Diabetes", track=True)
picklist(U, "Tipo_Diabetes__c", "Tipo de Diabetes", [("Tipo_1", "Tipo 1"), ("Tipo_2", "Tipo 2"), ("Gestacional", "Gestacional"), ("Outro", "Outro / a esclarecer")])
checkbox(U, "Hipertensao__c", "Hipertensão Arterial", track=True)
checkbox(U, "Alergias__c", "Alergias", track=True)
text(U, "Alergias_Descricao__c", "Alergias (quais)", 255, help_text="Ex.: penicilina, látex, AINE.")
checkbox(U, "Anticoagulado__c", "Toma Anticoagulantes", track=True)
textarea(U, "Outras_Condicoes__c", "Outras Condições / Medicação Habitual")
formula(U, "Condicoes_Cronicas__c", "Condições Crónicas e Alergias",
        'IF(Diabetes__c, "Diabetes" & IF(ISPICKVAL(Tipo_Diabetes__c, ""), "", " (" & TEXT(Tipo_Diabetes__c) & ")") & "; ", "") & '
        'IF(Hipertensao__c, "Hipertensão; ", "") & IF(Alergias__c, "ALERGIA: " & Alergias_Descricao__c & "; ", "") & '
        'IF(Anticoagulado__c, "Anticoagulado; ", "")', "Text",
        help_text="Resumo automático das condições assinaladas no processo.")
formula(U, "Tem_Condicao_Cronica__c", "Tem Condição Crónica / Alergia",
        "OR(Diabetes__c, Hipertensao__c, Alergias__c, Anticoagulado__c)", "Checkbox")
checkbox(U, "Alerta_Clinico__c", "Alerta Clínico Ativo", track=True,
         help_text="Assinalado automaticamente pela última triagem (valores alterados ou condição de risco). Mostra o aviso vermelho nas páginas.")
text(U, "Motivo_Alerta__c", "Motivo do Alerta", 255)
text(U, "Ultima_TA__c", "Última TA (mmHg)", 10)
number(U, "Ultima_Glicemia__c", "Última Glicemia (mg/dL)", 3, 0)
number(U, "Ultimo_IMC__c", "Último IMC", 4, 1)
date(U, "Data_Ultima_Triagem__c", "Data da Última Triagem")
rollup(U, "Total_Marcacoes__c", "Total de Marcações", M, "Utente_Clinica__c", "count")
rollup(U, "Total_Faltas__c", "Total de Faltas", M, "Utente_Clinica__c", "count", filters=[("Estado__c", "equals", "Faltou")])
rollup(U, "Seguimentos_Pendentes__c", "Seguimentos Pendentes", S, "Utente_Clinica__c", "count", filters=[("Estado__c", "equals", "Pendente")])

vrule(U, "Numero_SNS_Formato", "O n.º de utente SNS deve ter exatamente 9 dígitos.",
      'AND(NOT(ISBLANK(Numero_SNS__c)), NOT(REGEX(Numero_SNS__c, "[0-9]{9}")))',
      "O N.º de Utente SNS deve ter exatamente 9 dígitos (sem espaços).", "Numero_SNS__c")
vrule(U, "Data_Nascimento_Nao_Futura", "A data de nascimento não pode ser futura.",
      "Data_Nascimento__c > TODAY()", "A data de nascimento não pode ser no futuro.", "Data_Nascimento__c")
vrule(U, "Alergias_Exige_Descricao", "Se o utente tem alergias, indicar quais.",
      "AND(Alergias__c, ISBLANK(Alergias_Descricao__c))", "Indique quais são as alergias do utente.", "Alergias_Descricao__c")
vrule(U, "WhatsApp_Exige_Telemovel", "Consentimento WhatsApp exige telemóvel.",
      "AND(Consentimento_WhatsApp__c, ISBLANK(Telemovel__c))", "Para enviar mensagens WhatsApp é preciso o telemóvel do utente.", "Telemovel__c")

compact_layout(U, "Utente_Clinica_Destaques", "Destaques do Utente",
               ["Name", "Numero_Processo__c", "Idade__c", "Condicoes_Cronicas__c", "Motivo_Alerta__c", "Ultima_TA__c", "Ultima_Glicemia__c"])
UCOLS = ["NAME", "Numero_Processo__c", "Idade__c", "Condicoes_Cronicas__c", "Ultima_TA__c", "Ultima_Glicemia__c", "Data_Ultima_Triagem__c"]
listview(U, "Todos", "Todos os utentes", UCOLS)
listview(U, "Com_Alerta_Clinico", "Com alerta clínico", ["NAME", "Numero_Processo__c", "Motivo_Alerta__c", "Ultima_TA__c", "Ultima_Glicemia__c"],
         [("Alerta_Clinico__c", "equals", "1")])
listview(U, "Diabeticos", "Utentes diabéticos", ["NAME", "Numero_Processo__c", "Tipo_Diabetes__c", "Ultima_Glicemia__c", "Data_Ultima_Triagem__c"],
         [("Diabetes__c", "equals", "1")])

# ===================================================================== Marcação
obj(M, "Marcação", "Marcações", "N.º da Marcação", "AutoNumber", "MC-{0000}", "ControlledByParent",
    "Marcação de consulta (agenda). O Estado mostra em que passo do circuito o utente está: auxiliar → enfermeiro → médico → pós-atendimento.",
    flexipage="Marcacao_Pagina", compact="Marcacao_Destaques")
master_detail(M, "Utente_Clinica__c", "Utente", U, "Marcações", "Marcacoes")
date(M, "Data_Hora__c", "Data e Hora", required=True, typ="DateTime")
formula(M, "Data__c", "Data", "DATEVALUE(Data_Hora__c)", "Date")
formula(M, "Data_Hora_Texto__c", "Data e Hora (texto)",
        'TEXT(DAY(DATEVALUE(Data_Hora__c + IF(AND(MONTH(DATEVALUE(Data_Hora__c)) >= 4, MONTH(DATEVALUE(Data_Hora__c)) <= 10), 1/24, 0)))) & "/" & '
        'LPAD(TEXT(MONTH(DATEVALUE(Data_Hora__c))), 2, "0") & "/" & TEXT(YEAR(DATEVALUE(Data_Hora__c))) & " às " & '
        'MID(TEXT(Data_Hora__c + IF(AND(MONTH(DATEVALUE(Data_Hora__c)) >= 4, MONTH(DATEVALUE(Data_Hora__c)) <= 10), 1/24, 0)), 12, 5)',
        "Text", help_text="Data/hora em texto (hora de Portugal continental, horário de verão aproximado de abril a outubro). Usada nas mensagens WhatsApp.")
picklist(M, "Especialidade__c", "Especialidade", [
    ("Medicina_Geral", "Medicina Geral e Familiar"), ("Medicina_Interna", "Medicina Interna"), ("Cardiologia", "Cardiologia"),
    ("Endocrinologia", "Endocrinologia / Diabetes"), ("Pediatria", "Pediatria"), ("Enfermagem", "Consulta de Enfermagem")],
    required=True, default="Medicina_Geral")
formula(M, "Especialidade_Nome__c", "Especialidade (texto)",
        'CASE(TEXT(Especialidade__c), "Medicina_Geral", "Medicina Geral e Familiar", "Medicina_Interna", "Medicina Interna", '
        '"Cardiologia", "Cardiologia", "Endocrinologia", "Endocrinologia / Diabetes", "Pediatria", "Pediatria", '
        '"Enfermagem", "Consulta de Enfermagem", "")', "Text")
picklist(M, "Tipo__c", "Tipo de Consulta", [("Primeira", "Primeira consulta"), ("Seguimento", "Consulta de seguimento"),
                                            ("Sem_Marcacao", "Sem marcação prévia (aberta)")], default="Primeira")
lookup_user(M, "Profissional__c", "Médico / Profissional", "Marcacoes_Profissional",
            help_text="Profissional que vai ver o utente. Recebe a tarefa quando o utente fica a aguardar consulta.")
picklist(M, "Estado__c", "Estado", [
    ("Agendada", "Agendada"), ("Confirmada", "Confirmada"), ("Check_in", "Check-in (aguarda triagem)"), ("Em_Triagem", "Em triagem"),
    ("Aguarda_Medico", "Aguarda médico"), ("Em_Consulta", "Em consulta"), ("Concluida", "Concluída"), ("Faltou", "Faltou"),
    ("Cancelada", "Cancelada")], required=True, default="Agendada", track=True)
text(M, "Motivo__c", "Motivo da Consulta", 255)
text(M, "Motivo_Cancelamento__c", "Motivo do Cancelamento", 255)
picklist(M, "Prioridade__c", "Prioridade (triagem)", [("Normal", "Normal"), ("Prioritaria", "Prioritária"), ("Urgente", "Urgente")],
         help_text="Preenchida automaticamente pela triagem.")
date(M, "Hora_Check_in__c", "Hora do Check-in", typ="DateTime")
date(M, "Hora_Inicio_Consulta__c", "Hora de Início da Consulta", typ="DateTime")
date(M, "Hora_Fim__c", "Hora de Conclusão", typ="DateTime")
formula(M, "Tempo_Espera_Min__c", "Tempo de Espera (min)",
        "IF(OR(ISBLANK(Hora_Check_in__c), ISBLANK(Hora_Inicio_Consulta__c)), NULL, ROUND((Hora_Inicio_Consulta__c - Hora_Check_in__c) * 1440, 0))",
        "Number", 5, 0, help_text="Minutos entre o check-in e o início da consulta médica.")
checkbox(M, "Lembrete_Enviado__c", "Lembrete Enviado")
rollup(M, "Total_Triagens__c", "N.º de Triagens", T, "Marcacao__c", "count")
formula(M, "Alerta_Utente__c", "Utente com Alerta Clínico", "Utente_Clinica__r.Alerta_Clinico__c", "Checkbox")
formula(M, "Tem_Condicao_Utente__c", "Utente com Condição Crónica", "Utente_Clinica__r.Tem_Condicao_Cronica__c", "Checkbox")
formula(M, "Motivo_Alerta_Utente__c", "Alerta do Utente", "Utente_Clinica__r.Motivo_Alerta__c", "Text")
formula(M, "Condicoes_Utente__c", "Condições do Utente", "Utente_Clinica__r.Condicoes_Cronicas__c", "Text")
formula(M, "Ultimos_Valores__c", "Últimos Valores (triagem)",
        'IF(ISBLANK(Utente_Clinica__r.Ultima_TA__c), "", "TA " & Utente_Clinica__r.Ultima_TA__c & " mmHg") & '
        'IF(ISBLANK(Utente_Clinica__r.Ultima_Glicemia__c), "", " | Glicemia " & TEXT(Utente_Clinica__r.Ultima_Glicemia__c) & " mg/dL")', "Text")

vrule(M, "Nova_Marcacao_Nao_No_Passado", "Uma nova marcação agendada não pode ficar no passado.",
      'AND(ISNEW(), ISPICKVAL(Estado__c, "Agendada"), Data_Hora__c < NOW() - (1/24))',
      "A data e hora de uma nova marcação não podem estar no passado.", "Data_Hora__c")
vrule(M, "Cancelamento_Exige_Motivo", "Cancelar uma marcação exige motivo.",
      'AND(ISPICKVAL(Estado__c, "Cancelada"), ISBLANK(Motivo_Cancelamento__c))',
      "Indique o motivo do cancelamento.", "Motivo_Cancelamento__c")
vrule(M, "Nao_Reabrir_Concluida", "Uma marcação concluída não volta a estados anteriores do circuito.",
      'AND(ISCHANGED(Estado__c), ISPICKVAL(PRIORVALUE(Estado__c), "Concluida"))',
      "Esta marcação já está concluída e não pode mudar de estado. Crie uma nova marcação.", "Estado__c")

compact_layout(M, "Marcacao_Destaques", "Destaques da Marcação",
               ["Name", "Utente_Clinica__c", "Data_Hora__c", "Estado__c", "Prioridade__c", "Condicoes_Utente__c", "Ultimos_Valores__c"])
MCOLS = ["NAME", "Utente_Clinica__c", "Data_Hora__c", "Especialidade__c", "Profissional__c", "Estado__c", "Prioridade__c", "Alerta_Utente__c"]
listview(M, "Agenda_De_Hoje", "Agenda de hoje", MCOLS, [("Data__c", "equals", "TODAY")])
listview(M, "Agenda_De_Amanha", "Agenda de amanhã", MCOLS, [("Data__c", "equals", "TOMORROW")])
listview(M, "Aguardam_Triagem", "Aguardam triagem", MCOLS + ["Hora_Check_in__c"], [("Estado__c", "equals", "Check_in")])
listview(M, "Aguardam_Medico", "Aguardam médico", MCOLS, [("Estado__c", "equals", "Aguarda_Medico")])
listview(M, "Faltas", "Faltas", MCOLS, [("Estado__c", "equals", "Faltou")])
listview(M, "Todas", "Todas as marcações", MCOLS)

# ===================================================================== Triagem
obj(T, "Triagem", "Triagens", "N.º da Triagem", "AutoNumber", "TR-{0000}", "ControlledByParent",
    "Sinais vitais e rastreio feitos pelo auxiliar/enfermeiro antes da consulta médica.",
    flexipage="Triagem_Pagina", compact="Triagem_Destaques")
master_detail(T, "Marcacao__c", "Marcação", M, "Triagens", "Triagens")
lookup(T, "Utente_Clinica__c", "Utente", U, "Triagens", "Triagens", help_text="Preenchido automaticamente a partir da marcação.")
field(T, "Data_Hora__c", "Data e Hora da Triagem",
      "    <defaultValue>NOW()</defaultValue>\n    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>DateTime</type>")
lookup_user(T, "Realizada_Por__c", "Realizada por", "Triagens_Realizadas")
picklist(T, "Funcao__c", "Função de Quem Fez a Triagem", [("Auxiliar", "Auxiliar de ação médica"), ("Enfermeiro", "Enfermeiro(a)")], default="Enfermeiro")
text(T, "Queixa__c", "Queixa Principal", 255)
number(T, "TA_Sistolica__c", "TA Sistólica (mmHg)", 3, 0)
number(T, "TA_Diastolica__c", "TA Diastólica (mmHg)", 3, 0)
number(T, "Frequencia_Cardiaca__c", "Frequência Cardíaca (bpm)", 3, 0)
number(T, "Glicemia_Capilar__c", "Glicemia Capilar (mg/dL)", 3, 0)
checkbox(T, "Em_Jejum__c", "Em Jejum", help_text="Glicemia em jejum (alterada se ≥ 126 mg/dL); sem jejum é alterada se ≥ 200 mg/dL.")
number(T, "Peso__c", "Peso (kg)", 4, 1)
number(T, "Altura__c", "Altura (cm)", 3, 0)
formula(T, "IMC__c", "IMC", "IF(OR(ISBLANK(Peso__c), ISBLANK(Altura__c), Altura__c = 0), NULL, Peso__c / ((Altura__c / 100) * (Altura__c / 100)))",
        "Number", 4, 1, help_text="Índice de Massa Corporal = peso / altura² (m).")
number(T, "Temperatura__c", "Temperatura (ºC)", 3, 1)
number(T, "Saturacao_O2__c", "Saturação O2 (%)", 3, 0)
number(T, "Dor__c", "Dor (0-10)", 2, 0, help_text="Escala numérica da dor: 0 = sem dor, 10 = dor máxima.")
checkbox(T, "Refere_Diabetes__c", "Diabetes (referida/confirmada)")
checkbox(T, "Refere_Hipertensao__c", "Hipertensão (referida/confirmada)")
checkbox(T, "Refere_Alergias__c", "Alergias (referidas)")
text(T, "Alergias_Descricao__c", "Alergias (quais)", 255)
checkbox(T, "Refere_Anticoagulante__c", "Toma Anticoagulantes")
picklist(T, "Prioridade__c", "Prioridade", [("Normal", "Normal"), ("Prioritaria", "Prioritária"), ("Urgente", "Urgente")], default="Normal")
longtext(T, "Observacoes__c", "Observações da Triagem", 32768, 3)
# indicadores automáticos (fórmulas)  — o "> 0" protege dos campos vazios
formula(T, "TA_Elevada__c", "TA Elevada", "OR(TA_Sistolica__c >= 140, TA_Diastolica__c >= 90)", "Checkbox",
        help_text="TA ≥ 140/90 mmHg.")
formula(T, "TA_Critica__c", "TA Muito Elevada", "OR(TA_Sistolica__c >= 180, TA_Diastolica__c >= 110)", "Checkbox",
        help_text="TA ≥ 180/110 mmHg: avisar o médico de imediato.")
formula(T, "Glicemia_Alterada__c", "Glicemia Fora do Intervalo",
        "AND(Glicemia_Capilar__c > 0, OR(Glicemia_Capilar__c < 70, IF(Em_Jejum__c, Glicemia_Capilar__c >= 126, Glicemia_Capilar__c >= 200)))",
        "Checkbox", help_text="< 70 mg/dL (hipoglicemia) ou ≥ 126 em jejum / ≥ 200 sem jejum.")
formula(T, "Glicemia_Critica__c", "Glicemia Crítica", "AND(Glicemia_Capilar__c > 0, OR(Glicemia_Capilar__c < 54, Glicemia_Capilar__c >= 300))",
        "Checkbox", help_text="< 54 ou ≥ 300 mg/dL: avisar o médico de imediato.")
formula(T, "Saturacao_Baixa__c", "Saturação Baixa", "AND(Saturacao_O2__c > 0, Saturacao_O2__c < 92)", "Checkbox")
formula(T, "Febre__c", "Febre", "Temperatura__c >= 38", "Checkbox")
formula(T, "Valores_Alterados__c", "Valores Alterados",
        "OR(TA_Elevada__c, Glicemia_Alterada__c, Saturacao_Baixa__c, Febre__c, Dor__c >= 7)", "Checkbox")
formula(T, "Valores_Criticos__c", "Valores Críticos", "OR(TA_Critica__c, Glicemia_Critica__c, AND(Saturacao_O2__c > 0, Saturacao_O2__c < 90))", "Checkbox")
formula(T, "Resumo_Triagem__c", "Resumo da Triagem",
        'IF(ISBLANK(TA_Sistolica__c), "", "TA " & TEXT(TA_Sistolica__c) & "/" & TEXT(TA_Diastolica__c) & " mmHg | ") & '
        'IF(ISBLANK(Glicemia_Capilar__c), "", "Glicemia " & TEXT(Glicemia_Capilar__c) & " mg/dL" & IF(Em_Jejum__c, " (jejum)", "") & " | ") & '
        'IF(ISBLANK(IMC__c), "", "IMC " & TEXT(ROUND(IMC__c, 1)) & " | ") & '
        'IF(ISBLANK(Temperatura__c), "", "Temp " & TEXT(Temperatura__c) & " ºC | ") & '
        'IF(ISBLANK(Saturacao_O2__c), "", "SpO2 " & TEXT(Saturacao_O2__c) & "% | ") & '
        'IF(ISBLANK(Dor__c), "", "Dor " & TEXT(Dor__c) & "/10")', "Text")
formula(T, "Alertas_Triagem__c", "Alertas da Triagem",
        'IF(TA_Critica__c, "TA MUITO ELEVADA; ", IF(TA_Elevada__c, "TA elevada; ", "")) & '
        'IF(Glicemia_Critica__c, "GLICEMIA CRÍTICA; ", IF(Glicemia_Alterada__c, IF(Glicemia_Capilar__c < 70, "Hipoglicemia; ", "Glicemia elevada; "), "")) & '
        'IF(Saturacao_Baixa__c, "SpO2 baixa; ", "") & IF(Febre__c, "Febre; ", "") & IF(BLANKVALUE(Dor__c, 0) >= 7, "Dor intensa; ", "") & '
        'IF(Refere_Diabetes__c, "Diabético; ", "") & IF(Refere_Alergias__c, "ALERGIA: " & Alergias_Descricao__c & "; ", "") & '
        'IF(Refere_Anticoagulante__c, "Anticoagulado; ", "")', "Text")
formula(T, "Requer_Atencao_Medica__c", "Requer Atenção do Médico",
        "OR(Valores_Alterados__c, Refere_Diabetes__c, Refere_Alergias__c, Refere_Anticoagulante__c, "
        "Utente_Clinica__r.Diabetes__c, Utente_Clinica__r.Alergias__c, Utente_Clinica__r.Anticoagulado__c)", "Checkbox",
        help_text="Verdadeiro se a triagem tem valores alterados ou o utente tem diabetes, alergias ou anticoagulantes.")

def rng(fld, lo, hi, msg):
    vrule(T, f"{fld[:-3]}_Intervalo", f"{msg} entre {lo} e {hi}.",
          f"AND(NOT(ISBLANK({fld})), OR({fld} < {lo}, {fld} > {hi}))",
          f"{msg} deve estar entre {lo} e {hi}. Confirme o valor medido.", fld)

rng("TA_Sistolica__c", 50, 260, "A TA sistólica (mmHg)")
rng("TA_Diastolica__c", 30, 160, "A TA diastólica (mmHg)")
rng("Frequencia_Cardiaca__c", 30, 220, "A frequência cardíaca (bpm)")
rng("Glicemia_Capilar__c", 20, 600, "A glicemia capilar (mg/dL)")
rng("Temperatura__c", 34, 43, "A temperatura (ºC)")
rng("Saturacao_O2__c", 50, 100, "A saturação de O2 (%)")
rng("Peso__c", 0.5, 300, "O peso (kg)")
rng("Altura__c", 40, 230, "A altura (cm)")
rng("Dor__c", 0, 10, "A dor")
vrule(T, "TA_Sistolica_Maior_Diastolica", "A sistólica tem de ser maior do que a diastólica.",
      "AND(NOT(ISBLANK(TA_Sistolica__c)), NOT(ISBLANK(TA_Diastolica__c)), TA_Sistolica__c <= TA_Diastolica__c)",
      "A TA sistólica tem de ser maior do que a diastólica (ex.: 130/80).", "TA_Sistolica__c")
vrule(T, "TA_Completa", "Se registar a TA, preencher sistólica e diastólica.",
      "ISBLANK(TA_Sistolica__c) <> ISBLANK(TA_Diastolica__c)",
      "Preencha a TA sistólica e a diastólica (as duas).", "TA_Diastolica__c")
vrule(T, "Alergias_Exige_Descricao", "Se refere alergias, indicar quais.",
      "AND(Refere_Alergias__c, ISBLANK(Alergias_Descricao__c))", "Indique quais são as alergias referidas.", "Alergias_Descricao__c")

compact_layout(T, "Triagem_Destaques", "Destaques da Triagem",
               ["Name", "Utente_Clinica__c", "Prioridade__c", "Alertas_Triagem__c", "Resumo_Triagem__c", "Data_Hora__c"])
listview(T, "Valores_Alterados", "Triagens com valores alterados",
         ["NAME", "Utente_Clinica__c", "Data_Hora__c", "Prioridade__c", "Alertas_Triagem__c", "Resumo_Triagem__c"],
         [("Valores_Alterados__c", "equals", "1")])
listview(T, "Todas", "Todas as triagens", ["NAME", "Utente_Clinica__c", "Marcacao__c", "Data_Hora__c", "Prioridade__c", "Resumo_Triagem__c"])

# ===================================================================== Consulta
obj(C, "Consulta", "Consultas", "N.º da Consulta", "AutoNumber", "CO-{0000}", "ControlledByParent",
    "Atendimento médico (ou de enfermagem). Mostra no topo os alertas e os valores da triagem.",
    flexipage="Consulta_Pagina", compact="Consulta_Destaques")
master_detail(C, "Marcacao__c", "Marcação", M, "Consultas", "Consultas")
lookup(C, "Utente_Clinica__c", "Utente", U, "Consultas", "Consultas", help_text="Preenchido automaticamente a partir da marcação.")
lookup(C, "Triagem__c", "Triagem", T, "Consultas", "Consultas", help_text="Ligada automaticamente à triagem mais recente desta marcação.")
lookup_user(C, "Medico__c", "Médico", "Consultas_Medico")
field(C, "Data_Hora_Inicio__c", "Início da Consulta",
      "    <defaultValue>NOW()</defaultValue>\n    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>DateTime</type>")
picklist(C, "Estado__c", "Estado", [("Em_Curso", "Em curso"), ("Concluida", "Concluída")], required=True, default="Em_Curso", track=True)
text(C, "Queixa_Principal__c", "Queixa Principal", 255)
longtext(C, "Anamnese__c", "Anamnese / História Clínica", 32768, 4)
longtext(C, "Exame_Objetivo__c", "Exame Objetivo", 32768, 3)
text(C, "Diagnostico__c", "Diagnóstico / Problema", 255)
longtext(C, "Plano_Terapeutico__c", "Plano Terapêutico", 32768, 3)
longtext(C, "Prescricao__c", "Prescrição / Medicação", 32768, 3)
longtext(C, "Notas_Clinicas__c", "Notas Clínicas Confidenciais", 32768, 3,
         help_text="Só o médico pode editar. Enfermeiros podem ler; auxiliares não têm acesso às consultas.")
number(C, "Reavaliar_Em_Dias__c", "Reavaliar em (dias)", 3, 0,
       help_text="Se preenchido (ou se o utente é diabético) é criado um seguimento de reavaliação. Diabéticos: 90 dias por defeito.")
formula(C, "Alerta_Utente__c", "Utente com Alerta Clínico", "Utente_Clinica__r.Alerta_Clinico__c", "Checkbox")
formula(C, "Tem_Condicao_Utente__c", "Utente com Condição Crónica", "Utente_Clinica__r.Tem_Condicao_Cronica__c", "Checkbox")
formula(C, "Motivo_Alerta_Utente__c", "Alerta do Utente", "Utente_Clinica__r.Motivo_Alerta__c", "Text")
formula(C, "Condicoes_Utente__c", "Condições Crónicas e Alergias", "Utente_Clinica__r.Condicoes_Cronicas__c", "Text")
formula(C, "Resumo_Triagem__c", "Valores da Triagem", "Triagem__r.Resumo_Triagem__c", "Text")
formula(C, "Alertas_Triagem__c", "Alertas da Triagem", "Triagem__r.Alertas_Triagem__c", "Text")
formula(C, "Prioridade_Triagem__c", "Prioridade da Triagem", "TEXT(Triagem__r.Prioridade__c)", "Text")
vrule(C, "Consulta_Exige_Triagem", "Consultas médicas só depois da triagem (exceto Consulta de Enfermagem).",
      'AND(ISNEW(), ISBLANK(Triagem__c), NOT(ISPICKVAL(Marcacao__r.Especialidade__c, "Enfermagem")))',
      "Ainda não há triagem para esta marcação. O enfermeiro/auxiliar deve registar a triagem antes da consulta.")
vrule(C, "Conclusao_Exige_Diagnostico_Plano", "Para concluir a consulta é preciso diagnóstico e plano.",
      'AND(ISPICKVAL(Estado__c, "Concluida"), OR(ISBLANK(Diagnostico__c), ISBLANK(Plano_Terapeutico__c)))',
      "Para concluir a consulta preencha o Diagnóstico e o Plano Terapêutico.", "Diagnostico__c")
vrule(C, "Reavaliacao_Dias_Validos", "Reavaliação entre 1 e 365 dias.",
      "AND(NOT(ISBLANK(Reavaliar_Em_Dias__c)), OR(Reavaliar_Em_Dias__c < 1, Reavaliar_Em_Dias__c > 365))",
      "O prazo de reavaliação deve estar entre 1 e 365 dias.", "Reavaliar_Em_Dias__c")
compact_layout(C, "Consulta_Destaques", "Destaques da Consulta",
               ["Name", "Utente_Clinica__c", "Alertas_Triagem__c", "Resumo_Triagem__c", "Condicoes_Utente__c", "Prioridade_Triagem__c", "Estado__c"])
listview(C, "Em_Curso", "Consultas em curso", ["NAME", "Utente_Clinica__c", "Medico__c", "Data_Hora_Inicio__c", "Alertas_Triagem__c"],
         [("Estado__c", "equals", "Em_Curso")])
listview(C, "Todas", "Todas as consultas", ["NAME", "Utente_Clinica__c", "Medico__c", "Data_Hora_Inicio__c", "Diagnostico__c", "Estado__c"])

# ===================================================================== Seguimento (pós-atendimento)
obj(S, "Seguimento", "Seguimentos", "N.º do Seguimento", "AutoNumber", "SG-{0000}", "ControlledByParent",
    "Acompanhamento depois da consulta: contacto às 48h, reavaliação de diabéticos, resultados de exames.",
    compact="Seguimento_Destaques")
master_detail(S, "Utente_Clinica__c", "Utente", U, "Seguimentos", "Seguimentos")
lookup(S, "Consulta__c", "Consulta de Origem", C, "Seguimentos", "Seguimentos")
picklist(S, "Tipo__c", "Tipo de Seguimento", [("Contacto_48h", "Contacto pós-consulta (48h)"), ("Reavaliacao_Diabetes", "Reavaliação da diabetes"),
                                              ("Reavaliacao", "Reavaliação clínica"), ("Resultados", "Resultados de exames"), ("Outro", "Outro")],
         required=True, default="Contacto_48h")
date(S, "Data_Prevista__c", "Data Prevista", required=True)
date(S, "Data_Realizada__c", "Data Realizada")
picklist(S, "Estado__c", "Estado", [("Pendente", "Pendente"), ("Realizado", "Realizado"), ("Sem_Resposta", "Sem resposta"),
                                    ("Cancelado", "Cancelado")], required=True, default="Pendente", track=True)
picklist(S, "Canal__c", "Canal", [("Telefone", "Telefone"), ("WhatsApp", "WhatsApp (simulado)"), ("Presencial", "Presencial")], default="Telefone")
picklist(S, "Evolucao__c", "Como se Sente", [("Melhorou", "Melhorou"), ("Igual", "Igual"), ("Piorou", "Piorou")])
picklist(S, "Adesao_Terapeutica__c", "Adesão à Terapêutica", [("Boa", "Boa"), ("Parcial", "Parcial"), ("Fraca", "Fraca"),
                                                             ("Nao_Aplicavel", "Não se aplica")])
number(S, "Satisfacao__c", "Satisfação (1-5)", 1, 0, help_text="1 = muito insatisfeito, 5 = muito satisfeito.")
longtext(S, "Notas__c", "Notas do Contacto", 32768, 3)
checkbox(S, "Requer_Nova_Marcacao__c", "Precisa de Nova Marcação")
formula(S, "Em_Atraso__c", "Em Atraso", 'AND(ISPICKVAL(Estado__c, "Pendente"), Data_Prevista__c < TODAY())', "Checkbox")
vrule(S, "Realizado_Exige_Data", "Seguimento realizado exige data.",
      'AND(ISPICKVAL(Estado__c, "Realizado"), ISBLANK(Data_Realizada__c))', "Indique a data em que o seguimento foi feito.", "Data_Realizada__c")
vrule(S, "Data_Realizada_Nao_Futura", "Data realizada não pode ser futura.",
      "Data_Realizada__c > TODAY()", "A data realizada não pode ser no futuro.", "Data_Realizada__c")
vrule(S, "Satisfacao_1_a_5", "Satisfação entre 1 e 5.",
      "AND(NOT(ISBLANK(Satisfacao__c)), OR(Satisfacao__c < 1, Satisfacao__c > 5))", "A satisfação deve ser um número de 1 a 5.", "Satisfacao__c")
compact_layout(S, "Seguimento_Destaques", "Destaques do Seguimento",
               ["Name", "Utente_Clinica__c", "Tipo__c", "Data_Prevista__c", "Estado__c", "Em_Atraso__c"])
SCOLS = ["NAME", "Utente_Clinica__c", "Tipo__c", "Data_Prevista__c", "Estado__c", "Canal__c", "Em_Atraso__c"]
listview(S, "Seguimentos_Pendentes", "Seguimentos pendentes", SCOLS, [("Estado__c", "equals", "Pendente")])
listview(S, "Seguimentos_Em_Atraso", "Seguimentos em atraso", SCOLS, [("Em_Atraso__c", "equals", "1")])
listview(S, "Todos", "Todos os seguimentos", SCOLS + ["Satisfacao__c"])

# ===================================================================== Mensagem WhatsApp (SIMULADA)
obj(W, "Mensagem WhatsApp", "Mensagens WhatsApp", "N.º da Mensagem", "AutoNumber", "WA-{0000}", "ControlledByParent",
    "SIMULAÇÃO de mensagens WhatsApp (confirmação, lembrete, pós-consulta). Nada é enviado de verdade: numa clínica real seria substituído pelo "
    "Salesforce Digital Engagement / WhatsApp Business API.", compact="Mensagem_WhatsApp_Destaques")
master_detail(W, "Utente_Clinica__c", "Utente", U, "Mensagens WhatsApp", "Mensagens_WhatsApp")
lookup(W, "Marcacao__c", "Marcação", M, "Mensagens_WhatsApp", "Mensagens WhatsApp")
phone(W, "Telefone__c", "Telemóvel de Destino")
picklist(W, "Tipo__c", "Tipo de Mensagem", [("Confirmacao", "Confirmação de marcação"), ("Lembrete", "Lembrete (véspera)"),
                                            ("Pos_Atendimento", "Pós-atendimento"), ("Outro", "Outro")], required=True, default="Outro")
longtext(W, "Texto__c", "Texto da Mensagem", 4000, 5)
picklist(W, "Estado__c", "Estado", [("Pendente", "Pendente"), ("Enviada", "Enviada (simulado)"), ("Respondida", "Respondida"),
                                    ("Erro", "Erro - sem telemóvel")], required=True, default="Pendente", track=True)
date(W, "Data_Envio__c", "Data de Envio", typ="DateTime")
text(W, "Resposta__c", "Resposta do Utente (simulada)", 255,
     help_text="Para simular a resposta do utente escreva aqui CONFIRMO ou CANCELAR e guarde.")
date(W, "Data_Resposta__c", "Data da Resposta", typ="DateTime")
text(W, "Acao_Automatica__c", "Ação Automática", 255, help_text="O que o Salesforce fez com a resposta (preenchido pelo fluxo).")
compact_layout(W, "Mensagem_WhatsApp_Destaques", "Destaques da Mensagem",
               ["Name", "Utente_Clinica__c", "Tipo__c", "Estado__c", "Resposta__c", "Acao_Automatica__c"])
WCOLS = ["NAME", "Utente_Clinica__c", "Tipo__c", "Estado__c", "Data_Envio__c", "Resposta__c", "Acao_Automatica__c"]
listview(W, "Todas", "Todas as mensagens", WCOLS)
listview(W, "Respondidas", "Respondidas pelo utente", WCOLS, [("Estado__c", "equals", "Respondida")])

# ===================================================================== tabs + app
OBJS = [U, M, T, C, S, W]
for o_, motif in [(U, "Custom1: Heart"), (M, "Custom18: Form"), (T, "Custom1: Heart"),
                  (C, "Custom18: Form"), (S, "Custom18: Form"), (W, "Custom18: Form")]:  # estilos de separador já testados no CuidaMais
    w(f"tabs/{o_}.tab-meta.xml", f"""
<CustomTab {NS}>
    <customObject>true</customObject>
    <motif>{motif}</motif>
</CustomTab>""")

w("applications/Clinica_Mais_Saude.app-meta.xml", f"""
<CustomApplication {NS}>
    <brand>
        <headerColor>#1565C0</headerColor>
        <shouldOverrideOrgTheme>false</shouldOverrideOrgTheme>
    </brand>
    <description>Clínica Mais Saúde: marcações, triagem, consulta e pós-atendimento (projeto de portefólio, dados fictícios).</description>
    <formFactors>Small</formFactors>
    <formFactors>Large</formFactors>
    <isNavAutoTempTabsDisabled>false</isNavAutoTempTabsDisabled>
    <isNavPersonalizationDisabled>false</isNavPersonalizationDisabled>
    <isNavTabPersistenceDisabled>false</isNavTabPersistenceDisabled>
    <label>Clínica Mais Saúde</label>
    <navType>Standard</navType>
    <tabs>standard-home</tabs>{''.join(f'''
    <tabs>{o_}</tabs>''' for o_ in [M, U, T, C, S, W])}
    <tabs>standard-Task</tabs>
    <tabs>standard-report</tabs>
    <tabs>standard-Dashboard</tabs>
    <uiType>Lightning</uiType>
</CustomApplication>""")

# ===================================================================== permission sets (por função)
# objeto -> (create, edit, delete) ; None = sem acesso
OBJ_ACCESS = {
    "Auxiliar":   {U: (1, 1, 0), M: (1, 1, 0), T: (1, 1, 0), C: None,      S: (0, 0, 0), W: (0, 1, 0)},
    "Enfermeiro": {U: (1, 1, 0), M: (1, 1, 0), T: (1, 1, 0), C: (0, 0, 0), S: (1, 1, 0), W: (1, 1, 0)},
    "Medico":     {U: (1, 1, 0), M: (1, 1, 0), T: (0, 0, 0), C: (1, 1, 0), S: (1, 1, 0), W: (0, 0, 0)},
}
# campos só de leitura para cada função (além de fórmulas / roll-ups e objetos só de leitura)
CLINICOS_UTENTE = {"Diabetes__c", "Tipo_Diabetes__c", "Hipertensao__c", "Alergias__c", "Alergias_Descricao__c", "Anticoagulado__c",
                   "Outras_Condicoes__c", "Alerta_Clinico__c", "Motivo_Alerta__c", "Ultima_TA__c", "Ultima_Glicemia__c",
                   "Ultimo_IMC__c", "Data_Ultima_Triagem__c"}
READONLY = {
    "Auxiliar": {U: CLINICOS_UTENTE, M: {"Prioridade__c"}, T: {"Prioridade__c", "Observacoes__c"},
                 W: {"Telefone__c", "Texto__c", "Tipo__c", "Estado__c", "Data_Envio__c", "Data_Resposta__c", "Acao_Automatica__c", "Marcacao__c"}},
    "Enfermeiro": {W: {"Acao_Automatica__c", "Data_Envio__c", "Data_Resposta__c"}},
    "Medico": {},
}
DESCR = {"Auxiliar": ("Clínica Mais Saúde - Auxiliar", "Receção/check-in, marcações e registo de sinais vitais. Não vê consultas nem notas clínicas; condições clínicas só de leitura."),
         "Enfermeiro": ("Clínica Mais Saúde - Enfermeiro", "Triagem completa, condições clínicas, seguimentos pós-atendimento e mensagens. Lê as consultas mas não as edita."),
         "Medico": ("Clínica Mais Saúde - Médico", "Consulta médica (diagnóstico, plano, prescrição, notas confidenciais). Lê a triagem; gere seguimentos.")}

for role, acc in OBJ_ACCESS.items():
    op_, fp = "", ""
    for o_ in OBJS:
        a = acc[o_]
        if a is None:
            continue
        op_ += f"""
    <objectPermissions>
        <allowCreate>{'true' if a[0] else 'false'}</allowCreate>
        <allowDelete>{'true' if a[2] else 'false'}</allowDelete>
        <allowEdit>{'true' if a[1] else 'false'}</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>false</modifyAllRecords>
        <object>{o_}</object>
        <viewAllRecords>true</viewAllRecords>
    </objectPermissions>"""
    for o_ in sorted(FIELDS):
        a = acc.get(o_)
        if a is None:
            continue
        for api, kind in sorted(FIELDS[o_]):
            if kind in ("req", "md"):
                continue
            editable = kind == "edit" and a[1] and api not in READONLY[role].get(o_, set())
            fp += f"""
    <fieldPermissions>
        <editable>{'true' if editable else 'false'}</editable>
        <field>{o_}.{api}</field>
        <readable>true</readable>
    </fieldPermissions>"""
    tabs = "".join(f"""
    <tabSettings>
        <tab>{t}</tab>
        <visibility>Visible</visibility>
    </tabSettings>""" for t in sorted(o_ for o_ in OBJS if acc[o_] is not None))
    label, desc = DESCR[role]
    w(f"permissionsets/Clinica_{role}.permissionset-meta.xml", f"""
<PermissionSet {NS}>
    <applicationVisibilities>
        <application>Clinica_Mais_Saude</application>
        <visible>true</visible>
    </applicationVisibilities>
    <description>{e(desc)}</description>{fp}
    <hasActivationRequired>false</hasActivationRequired>
    <label>{e(label)}</label>{op_}{tabs}
</PermissionSet>""")

sort_field_files()
print("Metadados gerados em", ROOT, "| campos:", sum(len(v) for v in FIELDS.values()))
