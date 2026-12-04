#!/usr/bin/env python3
"""Gera os 14 fluxos da Clínica Mais Saúde (todos com status Active).
Circuito: auxiliar (check-in) -> enfermeiro (triagem) -> médico (consulta) -> pós-atendimento (seguimento + WhatsApp simulado)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_flow import *  # noqa

R = "$Record"
NOME = "{!$Record.Utente_Clinica__r.Name}"
DONO_UTENTE = "@$Record.Utente_Clinica__r.OwnerId"
fx_hoje = formula("fxHoje", "Date", "{!$Flow.CurrentDate}")
fx_amanha = formula("fxAmanha", "Date", "{!$Flow.CurrentDate} + 1")

# ===================================================================== 00a. Marcação (before-save): carimbar horas
flow("CMS_00a_Marcacao_Registar_Horas", "CMS 00a - Marcação: registar horas do circuito (antes de gravar)",
     "Fluxo 'antes de gravar' (rápido, sem DML): quando o estado muda para Check-in, Em consulta ou Concluída, regista a hora correspondente.",
     "AutoLaunchedFlow", rt_start("Marcacao__c", "D_Check_in", "Update", before=True), {
         "decisions": [
             decision("D_Check_in", "Check-in sem hora?", [("Sim_Check_in", "Sim", [
                 ("$Record.Estado__c", "EqualTo", "Check_in"), ("$Record.Hora_Check_in__c", "IsNull", True)], "A_Hora_Check_in")],
                 "D_Em_Consulta", "Não"),
             decision("D_Em_Consulta", "Início da consulta sem hora?", [("Sim_Em_Consulta", "Sim", [
                 ("$Record.Estado__c", "EqualTo", "Em_Consulta"), ("$Record.Hora_Inicio_Consulta__c", "IsNull", True)], "A_Hora_Inicio")],
                 "D_Concluida", "Não"),
             decision("D_Concluida", "Concluída sem hora?", [("Sim_Concluida", "Sim", [
                 ("$Record.Estado__c", "EqualTo", "Concluida"), ("$Record.Hora_Fim__c", "IsNull", True)], "A_Hora_Fim")],
                 None, "Não"),
         ],
         "assignments": [
             assignment("A_Hora_Check_in", "Hora do check-in = agora", {"$Record.Hora_Check_in__c": "@$Flow.CurrentDateTime"}, "D_Em_Consulta"),
             assignment("A_Hora_Inicio", "Hora de início = agora", {"$Record.Hora_Inicio_Consulta__c": "@$Flow.CurrentDateTime"}, "D_Concluida"),
             assignment("A_Hora_Fim", "Hora de conclusão = agora", {"$Record.Hora_Fim__c": "@$Flow.CurrentDateTime"}),
         ]})

# ===================================================================== 00b. Triagem (before-save): ligar ao utente
flow("CMS_00b_Triagem_Ligar_Utente", "CMS 00b - Triagem: ligar ao utente (antes de gravar)",
     "Preenche automaticamente o Utente da triagem a partir da marcação e quem a realizou (utilizador atual), se vazio.",
     "AutoLaunchedFlow", rt_start("Triagem__c", "A_Utente", "Create", before=True), {
         "formulas": [formula("fxRealizadaPor", "String",
                              "IF(ISBLANK({!$Record.Realizada_Por__c}), {!$User.Id}, {!$Record.Realizada_Por__c})")],
         "assignments": [assignment("A_Utente", "Utente e profissional da triagem", {
             "$Record.Utente_Clinica__c": "@$Record.Marcacao__r.Utente_Clinica__c", "$Record.Realizada_Por__c": "@fxRealizadaPor"})],
     })

# ===================================================================== 00c. Consulta (before-save): ligar triagem
flow("CMS_00c_Consulta_Ligar_Triagem", "CMS 00c - Consulta: ligar à triagem mais recente (antes de gravar)",
     "Ao criar a consulta: liga o utente, o médico e a triagem mais recente da marcação, para o médico ver logo os valores e alertas.",
     "AutoLaunchedFlow", rt_start("Consulta__c", "A_Utente_Medico", "Create", before=True), {
         "formulas": [
             formula("fxMedico", "String", "IF(NOT(ISBLANK({!$Record.Medico__c})), {!$Record.Medico__c}, "
                                           "IF(ISBLANK({!$Record.Marcacao__r.Profissional__c}), {!$User.Id}, {!$Record.Marcacao__r.Profissional__c}))"),
             formula("fxQueixa", "String", "IF(ISBLANK({!$Record.Queixa_Principal__c}), {!Get_Triagem.Queixa__c}, {!$Record.Queixa_Principal__c})"),
         ],
         "assignments": [
             assignment("A_Utente_Medico", "Utente e médico", {
                 "$Record.Utente_Clinica__c": "@$Record.Marcacao__r.Utente_Clinica__c", "$Record.Medico__c": "@fxMedico"}, "D_Tem_Triagem_Ligada"),
             assignment("A_Triagem", "Ligar triagem e queixa", {"$Record.Triagem__c": "@Get_Triagem.Id", "$Record.Queixa_Principal__c": "@fxQueixa"}),
         ],
         "decisions": [
             decision("D_Tem_Triagem_Ligada", "A triagem já vem preenchida?", [("Sem_Triagem", "Não, procurar",
                      [("$Record.Triagem__c", "IsNull", True)], "Get_Triagem")], None, "Sim"),
             decision("D_Encontrou", "Encontrou triagem?", [("Encontrou", "Sim", [("Get_Triagem", "IsNull", False)], "A_Triagem")],
                      None, "Não (a regra de validação avisa)"),
         ],
         "recordLookups": [lookup1("Get_Triagem", "Triagem mais recente da marcação", "Triagem__c",
                                   [("Marcacao__c", "EqualTo", "@$Record.Marcacao__c")], "Data_Hora__c", True, "D_Encontrou")],
     })

# ===================================================================== 00d. WhatsApp (before-save): simular envio e resposta
flow("CMS_00d_WhatsApp_Simular_Envio", "CMS 00d - WhatsApp (simulado): enviar e registar resposta (antes de gravar)",
     "SIMULAÇÃO do gateway WhatsApp: uma mensagem Pendente passa a Enviada (ou Erro, se não houver telemóvel); quando se escreve a Resposta do utente, "
     "passa a Respondida e regista a ação automática. Numa clínica real, este passo seria feito pelo Digital Engagement / WhatsApp Business API.",
     "AutoLaunchedFlow", rt_start("Mensagem_WhatsApp__c", "D_Enviar", "CreateAndUpdate", before=True), {
         "formulas": [formula("fxAcao", "String",
                              'IF(OR(ISPICKVAL({!$Record.Tipo__c}, "Confirmacao"), ISPICKVAL({!$Record.Tipo__c}, "Lembrete")), '
                              'IF(CONTAINS(UPPER({!$Record.Resposta__c}), "CONFIRM"), "Marcação confirmada automaticamente", '
                              'IF(CONTAINS(UPPER({!$Record.Resposta__c}), "CANCEL"), "Marcação cancelada automaticamente", '
                              '"Sem ação automática: ler a resposta e contactar o utente")), "Resposta registada (pós-atendimento): ver seguimento")')],
         "decisions": [
             decision("D_Enviar", "Mensagem por enviar?", [
                 ("Sem_Telefone", "Pendente sem telemóvel", [("$Record.Estado__c", "EqualTo", "Pendente"), ("$Record.Telefone__c", "IsNull", True)], "A_Erro"),
                 ("Enviar", "Pendente com telemóvel", [("$Record.Estado__c", "EqualTo", "Pendente")], "A_Enviada"),
             ], "D_Resposta", "Já enviada"),
             decision("D_Resposta", "O utente respondeu?", [("Respondeu", "Sim", [
                 ("$Record.Resposta__c", "IsChanged", True), ("$Record.Resposta__c", "IsNull", False)], "A_Respondida")], None, "Não"),
         ],
         "assignments": [
             assignment("A_Erro", "Estado = Erro", {"$Record.Estado__c": "Erro", "$Record.Acao_Automatica__c": "Não enviada: utente sem telemóvel"}),
             assignment("A_Enviada", "Estado = Enviada (simulado)", {"$Record.Estado__c": "Enviada", "$Record.Data_Envio__c": "@$Flow.CurrentDateTime"}),
             assignment("A_Respondida", "Estado = Respondida", {"$Record.Estado__c": "Respondida", "$Record.Data_Resposta__c": "@$Flow.CurrentDateTime",
                                                                "$Record.Acao_Automatica__c": "@fxAcao"}),
         ]})

# ===================================================================== 01. Marcação: passagem de testemunho (handoff)
flow("CMS_01_Marcacao_Passagem_Entre_Equipas", "CMS 01 - Marcação: tarefas de passagem entre auxiliar, enfermeiro e médico",
     "Quando o estado da marcação muda: Check-in -> tarefa de triagem para a enfermagem; Aguarda médico -> tarefa para o médico (alta prioridade se houver alerta); "
     "Faltou -> tarefa para o secretariado contactar e remarcar.",
     "AutoLaunchedFlow", rt_start("Marcacao__c", "D_Novo_Estado", "Update"), {
         "formulas": [
             formula("fxResponsavel", "String", "IF(ISBLANK({!$Record.Profissional__c}), {!$Record.Utente_Clinica__r.OwnerId}, {!$Record.Profissional__c})"),
             formula("fxPrioridadeTarefa", "String", 'IF(OR({!$Record.Utente_Clinica__r.Alerta_Clinico__c}, NOT(ISPICKVAL({!$Record.Prioridade__c}, "Normal"))), "High", "Normal")'),
             formula("fxAssuntoMedico", "String", '"[Médico] Utente pronto para consulta - " & {!$Record.Utente_Clinica__r.Name} & '
                                                  'IF({!$Record.Utente_Clinica__r.Alerta_Clinico__c}, " - ALERTA CLÍNICO", "")'),
             fx_hoje, fx_amanha,
         ],
         "textTemplates": [
             template("ttTriagem", "Utente: " + NOME + "\nMarcação: {!$Record.Name} - {!$Record.Especialidade_Nome__c} ({!$Record.Data_Hora_Texto__c})\n"
                      "Motivo: {!$Record.Motivo__c}\nCondições conhecidas: {!$Record.Condicoes_Utente__c}\n\n"
                      "Abra a marcação e use o botão 'Triagem Rápida'."),
             template("ttMedico", "Triagem concluída.\nAlerta: {!$Record.Motivo_Alerta_Utente__c}\nCondições: {!$Record.Condicoes_Utente__c}\n"
                      "Últimos valores: {!$Record.Ultimos_Valores__c}\nPrioridade: {!$Record.Prioridade__c}\n\nAbra a marcação e clique em 'Iniciar Consulta'."),
             template("ttFalta", "O utente " + NOME + " faltou à marcação {!$Record.Name} ({!$Record.Especialidade_Nome__c}, {!$Record.Data_Hora_Texto__c}). "
                      "Contactar ({!$Record.Utente_Clinica__r.Telemovel__c}) para perceber o motivo e remarcar."),
         ],
         "decisions": [decision("D_Novo_Estado", "Para que estado mudou?", [
             ("Check_in", "Check-in feito", [("$Record.Estado__c", "IsChanged", True), ("$Record.Estado__c", "EqualTo", "Check_in")], "T_Triagem"),
             ("Aguarda_Medico", "Aguarda médico", [("$Record.Estado__c", "IsChanged", True), ("$Record.Estado__c", "EqualTo", "Aguarda_Medico")], "T_Medico"),
             ("Faltou", "Faltou", [("$Record.Estado__c", "IsChanged", True), ("$Record.Estado__c", "EqualTo", "Faltou")], "T_Falta"),
         ], None, "Outro estado")],
         "recordCreates": [
             task("T_Triagem", "Tarefa: triagem (enfermagem)", "[Enfermagem] Fazer triagem - " + NOME, "@$Record.Id", DONO_UTENTE,
                  "@fxHoje", "@ttTriagem", None, "@fxPrioridadeTarefa"),
             task("T_Medico", "Tarefa: consulta (médico)", "@fxAssuntoMedico", "@$Record.Id", "@fxResponsavel", "@fxHoje", "@ttMedico", None,
                  "@fxPrioridadeTarefa"),
             task("T_Falta", "Tarefa: contactar falta", "[Secretariado] Utente faltou - contactar e remarcar - " + NOME, "@$Record.Id", DONO_UTENTE,
                  "@fxAmanha", "@ttFalta", None, "Normal"),
         ],
     })

# ===================================================================== 02. Marcação: WhatsApp de confirmação
WA_OK = [("$Record.Utente_Clinica__r.Consentimento_WhatsApp__c", "EqualTo", True), ("$Record.Utente_Clinica__r.Telemovel__c", "IsNull", False)]
flow("CMS_02_Marcacao_WhatsApp_Confirmacao", "CMS 02 - Marcação: WhatsApp de confirmação (simulado)",
     "Quando é criada uma marcação Agendada para um utente que aceita WhatsApp, cria a mensagem de confirmação (SIMULADA) com pedido de resposta CONFIRMO/CANCELAR.",
     "AutoLaunchedFlow", rt_start("Marcacao__c", "D_Aceita_WhatsApp", "Create", [("Estado__c", "EqualTo", "Agendada")]), {
         "textTemplates": [template("ttConfirmacao",
             "Olá " + NOME + "! A sua consulta de {!$Record.Especialidade_Nome__c} na Clínica Mais Saúde ficou marcada para {!$Record.Data_Hora_Texto__c}. "
             "Responda CONFIRMO para confirmar ou CANCELAR se não puder vir. Traga o cartão de cidadão e a lista de medicação. Obrigado!")],
         "decisions": [decision("D_Aceita_WhatsApp", "O utente aceita WhatsApp?", [("Aceita", "Sim", WA_OK, "C_Mensagem")], None, "Não")],
         "recordCreates": [create("C_Mensagem", "Criar mensagem de confirmação", "Mensagem_WhatsApp__c", {
             "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Marcacao__c": "@$Record.Id", "Telefone__c": "@$Record.Utente_Clinica__r.Telemovel__c",
             "Tipo__c": "Confirmacao", "Estado__c": "Pendente", "Texto__c": "@ttConfirmacao"})],
     })

# ===================================================================== 03. Triagem: sinalizar e passar ao médico
flow("CMS_03_Triagem_Sinalizar_Alertas", "CMS 03 - Triagem: sinalizar alertas no processo e passar ao médico",
     "Depois de gravar a triagem: copia os últimos valores e as condições (diabetes, HTA, alergias, anticoagulantes) para o processo do utente; "
     "ativa o Alerta Clínico (aviso vermelho para enfermeiro e médico) se há valores alterados ou condição de risco; muda a marcação para Aguarda médico "
     "com a prioridade; em valores críticos cria tarefa urgente e envia email.",
     "AutoLaunchedFlow", rt_start("Triagem__c", "U_Utente", "Create"), {
         "formulas": [
             formula("fxDiabetes", "Boolean", "OR({!$Record.Refere_Diabetes__c}, {!$Record.Utente_Clinica__r.Diabetes__c})"),
             formula("fxHTA", "Boolean", "OR({!$Record.Refere_Hipertensao__c}, {!$Record.Utente_Clinica__r.Hipertensao__c})"),
             formula("fxAlergias", "Boolean", "OR({!$Record.Refere_Alergias__c}, {!$Record.Utente_Clinica__r.Alergias__c})"),
             formula("fxAlergiasDesc", "String", "IF(ISBLANK({!$Record.Alergias_Descricao__c}), {!$Record.Utente_Clinica__r.Alergias_Descricao__c}, {!$Record.Alergias_Descricao__c})"),
             formula("fxAnticoag", "Boolean", "OR({!$Record.Refere_Anticoagulante__c}, {!$Record.Utente_Clinica__r.Anticoagulado__c})"),
             formula("fxDataTriagem", "Date", "IF(ISBLANK({!$Record.Data_Hora__c}), {!$Flow.CurrentDate}, DATEVALUE({!$Record.Data_Hora__c}))"),
             formula("fxTA", "String", 'IF(ISBLANK({!$Record.TA_Sistolica__c}), {!$Record.Utente_Clinica__r.Ultima_TA__c}, '
                                       'TEXT({!$Record.TA_Sistolica__c}) & "/" & TEXT({!$Record.TA_Diastolica__c}))'),
             formula("fxGlicemia", "Number", "BLANKVALUE({!$Record.Glicemia_Capilar__c}, {!$Record.Utente_Clinica__r.Ultima_Glicemia__c})", 0),
             formula("fxIMC", "Number", "BLANKVALUE({!$Record.IMC__c}, {!$Record.Utente_Clinica__r.Ultimo_IMC__c})", 1),
             formula("fxMotivo", "String",
                     'IF({!$Record.Requer_Atencao_Medica__c}, LEFT("Triagem " & TEXT(DAY({!fxDataTriagem})) & "/" & TEXT(MONTH({!fxDataTriagem})) & "/" & '
                     'TEXT(YEAR({!fxDataTriagem})) & ": " & {!$Record.Alertas_Triagem__c} & '
                     'IF(AND({!$Record.Utente_Clinica__r.Diabetes__c}, NOT({!$Record.Refere_Diabetes__c})), "Diabético; ", "") & '
                     'IF(AND({!$Record.Utente_Clinica__r.Alergias__c}, NOT({!$Record.Refere_Alergias__c})), "ALERGIA: " & {!$Record.Utente_Clinica__r.Alergias_Descricao__c} & "; ", "") & '
                     'IF(AND({!$Record.Utente_Clinica__r.Anticoagulado__c}, NOT({!$Record.Refere_Anticoagulante__c})), "Anticoagulado; ", ""), 255), "")'),
             formula("fxPrioridade", "String",
                     'IF({!$Record.Valores_Criticos__c}, "Urgente", IF(AND({!$Record.Valores_Alterados__c}, OR(ISPICKVAL({!$Record.Prioridade__c}, "Normal"), '
                     'ISPICKVAL({!$Record.Prioridade__c}, ""))), "Prioritaria", IF(ISPICKVAL({!$Record.Prioridade__c}, ""), "Normal", TEXT({!$Record.Prioridade__c}))))'),
             fx_hoje,
         ],
         "variables": [var("varEmailAlertas", "String", default=EMAIL_ALERTAS)],
         "textTemplates": [
             template("ttAssunto", "[Clínica Mais Saúde] URGENTE - valores críticos na triagem de " + NOME),
             template("ttCorpo", "Atenção médico de serviço,\n\nA triagem {!$Record.Name} tem valores críticos:\n"
                      "Utente: " + NOME + " (Processo {!$Record.Utente_Clinica__r.Numero_Processo__c})\n"
                      "Alertas: {!$Record.Alertas_Triagem__c}\nValores: {!$Record.Resumo_Triagem__c}\nQueixa: {!$Record.Queixa__c}\n\n"
                      "O utente ficou com prioridade Urgente na lista 'Aguardam médico'.\n\nMensagem automática - Clínica Mais Saúde (dados fictícios de demonstração)."),
         ],
         "recordUpdates": [
             update("U_Utente", "Atualizar processo do utente (valores, condições, alerta)", "Utente_Clinica__c", "@$Record.Utente_Clinica__c", {
                 "Diabetes__c": "@fxDiabetes", "Hipertensao__c": "@fxHTA", "Alergias__c": "@fxAlergias", "Alergias_Descricao__c": "@fxAlergiasDesc",
                 "Anticoagulado__c": "@fxAnticoag", "Alerta_Clinico__c": "@$Record.Requer_Atencao_Medica__c", "Motivo_Alerta__c": "@fxMotivo",
                 "Ultima_TA__c": "@fxTA", "Ultima_Glicemia__c": "@fxGlicemia", "Ultimo_IMC__c": "@fxIMC", "Data_Ultima_Triagem__c": "@fxDataTriagem"},
                 "U_Marcacao"),
             update("U_Marcacao", "Marcação: Aguarda médico + prioridade", "Marcacao__c", "@$Record.Marcacao__c",
                    {"Estado__c": "Aguarda_Medico", "Prioridade__c": "@fxPrioridade"}, "D_Critico",
                    extra=[("Estado__c", "EqualTo", "Agendada"), ("Estado__c", "EqualTo", "Confirmada"), ("Estado__c", "EqualTo", "Check_in"),
                           ("Estado__c", "EqualTo", "Em_Triagem")], logic="1 AND (2 OR 3 OR 4 OR 5)"),
         ],
         "decisions": [decision("D_Critico", "Valores críticos?", [("Critico", "Sim", [("$Record.Valores_Criticos__c", "EqualTo", True)], "T_Urgente")],
                                None, "Não")],
         "recordCreates": [task("T_Urgente", "Tarefa urgente para o médico", "[Médico] URGENTE - valores críticos na triagem - " + NOME,
                                "@$Record.Marcacao__c", "@$Record.Utente_Clinica__r.OwnerId", "@fxHoje", "@ttCorpo", "E_Email")],
         "actionCalls": [email_action("E_Email", "Email de alerta (valores críticos)", "ttAssunto", "ttCorpo")],
     })

# ===================================================================== 04. Consulta criada: Em consulta
flow("CMS_04_Consulta_Inicio", "CMS 04 - Consulta: marcar a marcação como Em consulta",
     "Quando o médico cria a consulta (botão Iniciar Consulta), a marcação passa de Aguarda médico para Em consulta (a hora de início é registada pelo CMS 00a).",
     "AutoLaunchedFlow", rt_start("Consulta__c", "U_Marcacao", "Create"), {
         "recordUpdates": [update("U_Marcacao", "Marcação = Em consulta", "Marcacao__c", "@$Record.Marcacao__c", {"Estado__c": "Em_Consulta"},
                                  extra=[("Estado__c", "EqualTo", "Aguarda_Medico")])],
     })

# ===================================================================== 05. Consulta concluída: pós-atendimento
flow("CMS_05_Consulta_Concluida_Pos_Atendimento", "CMS 05 - Consulta concluída: criar seguimentos pós-atendimento",
     "Quando a consulta passa a Concluída: conclui a marcação; cria o seguimento 'Contacto pós-consulta (48h)' e a tarefa para a enfermagem; "
     "se o utente é diabético cria a 'Reavaliação da diabetes' (90 dias ou o prazo indicado); se o médico indicou 'Reavaliar em (dias)' cria a reavaliação; "
     "se o utente aceita WhatsApp, cria a mensagem pós-atendimento (simulada).",
     "AutoLaunchedFlow", rt_start("Consulta__c", "D_Concluiu", "Update", [("Estado__c", "EqualTo", "Concluida")]), {
         "formulas": [
             formula("fx48h", "Date", "{!$Flow.CurrentDate} + 2"),
             formula("fxReavDiabetes", "Date", "{!$Flow.CurrentDate} + BLANKVALUE({!$Record.Reavaliar_Em_Dias__c}, 90)"),
             formula("fxReav", "Date", "{!$Flow.CurrentDate} + BLANKVALUE({!$Record.Reavaliar_Em_Dias__c}, 30)"),
         ],
         "textTemplates": [
             template("tt48h", "Ligar ao utente " + NOME + " ({!$Record.Utente_Clinica__r.Telemovel__c}) 48h após a consulta {!$Record.Name}.\n"
                      "Diagnóstico: {!$Record.Diagnostico__c}\nPlano: {!$Record.Plano_Terapeutico__c}\n\n"
                      "Perguntar: como se sente, se está a tomar a medicação como indicado e a satisfação (1-5). Registar no seguimento."),
             template("ttDiabetes", "Reavaliação da diabetes: glicemia/HbA1c, pé diabético, TA, peso/IMC e adesão à terapêutica. Origem: consulta {!$Record.Name}."),
             template("ttWhatsApp", "Olá " + NOME + ", obrigado por ter vindo hoje à Clínica Mais Saúde. Como se sente? Se tiver dúvidas sobre a medicação "
                      "ou piorar, responda a esta mensagem ou ligue-nos. Nos próximos 2 dias a nossa equipa de enfermagem vai contactá-lo(a). "
                      "Como avalia o atendimento de 1 a 5?"),
         ],
         "decisions": [
             decision("D_Concluiu", "Acabou de ser concluída?", [("Sim", "Sim", [("$Record.Estado__c", "IsChanged", True)], "U_Marcacao")], None, "Não"),
             decision("D_Diabetico", "Utente diabético?", [
                 ("Diabetico", "Sim, diabético", [("$Record.Utente_Clinica__r.Diabetes__c", "EqualTo", True)], "C_Reav_Diabetes"),
                 ("Reavaliar", "Médico pediu reavaliação", [("$Record.Reavaliar_Em_Dias__c", "IsNull", False)], "C_Reavaliacao"),
             ], "D_WhatsApp", "Não"),
             decision("D_WhatsApp", "Aceita WhatsApp?", [("Aceita", "Sim", WA_OK, "C_WhatsApp")], None, "Não"),
         ],
         "recordUpdates": [update("U_Marcacao", "Concluir a marcação", "Marcacao__c", "@$Record.Marcacao__c", {"Estado__c": "Concluida"}, "C_Seg_48h",
                                  extra=[("Estado__c", "NotEqualTo", "Concluida")])],
         "recordCreates": [
             create("C_Seg_48h", "Seguimento: contacto 48h", "Seguimento__c", {
                 "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Consulta__c": "@$Record.Id", "Tipo__c": "Contacto_48h",
                 "Data_Prevista__c": "@fx48h", "Estado__c": "Pendente", "Canal__c": "Telefone", "Notas__c": "@tt48h"}, "T_48h"),
             task("T_48h", "Tarefa: contacto 48h (enfermagem)", "[Enfermagem] Contacto pós-consulta (48h) - " + NOME, "@C_Seg_48h",
                  "@$Record.Utente_Clinica__r.OwnerId", "@fx48h", "@tt48h", "D_Diabetico", "Normal"),
             create("C_Reav_Diabetes", "Seguimento: reavaliação da diabetes", "Seguimento__c", {
                 "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Consulta__c": "@$Record.Id", "Tipo__c": "Reavaliacao_Diabetes",
                 "Data_Prevista__c": "@fxReavDiabetes", "Estado__c": "Pendente", "Canal__c": "Presencial", "Notas__c": "@ttDiabetes"}, "D_WhatsApp"),
             create("C_Reavaliacao", "Seguimento: reavaliação clínica", "Seguimento__c", {
                 "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Consulta__c": "@$Record.Id", "Tipo__c": "Reavaliacao",
                 "Data_Prevista__c": "@fxReav", "Estado__c": "Pendente", "Canal__c": "Presencial"}, "D_WhatsApp"),
             create("C_WhatsApp", "Mensagem WhatsApp pós-atendimento", "Mensagem_WhatsApp__c", {
                 "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Marcacao__c": "@$Record.Marcacao__c",
                 "Telefone__c": "@$Record.Utente_Clinica__r.Telemovel__c", "Tipo__c": "Pos_Atendimento", "Estado__c": "Pendente", "Texto__c": "@ttWhatsApp"}),
         ],
     })

# ===================================================================== 06. Seguimento: resultado do contacto
flow("CMS_06_Seguimento_Resultado", "CMS 06 - Seguimento: agir conforme o resultado do contacto",
     "Quando o estado do seguimento muda: se precisa de nova marcação -> tarefa ao secretariado; sem resposta -> tarefa para novo contacto; "
     "satisfação <= 2 -> tarefa à coordenação; piorou ou adesão fraca -> tarefa à enfermagem.",
     "AutoLaunchedFlow", rt_start("Seguimento__c", "D_Resultado", "Update"), {
         "formulas": [fx_amanha, fx_hoje],
         "textTemplates": [template("ttSeg", "Seguimento {!$Record.Name} ({!$Record.Tipo__c}) de " + NOME + " - telemóvel {!$Record.Utente_Clinica__r.Telemovel__c}.\n"
                                    "Notas: {!$Record.Notas__c}\nComo se sente: {!$Record.Evolucao__c} | Adesão: {!$Record.Adesao_Terapeutica__c} | Satisfação: {!$Record.Satisfacao__c}")],
         "decisions": [
             decision("D_Resultado", "Resultado do contacto", [
                 ("Nova_Marcacao", "Realizado e precisa de nova marcação", [("$Record.Estado__c", "IsChanged", True), ("$Record.Estado__c", "EqualTo", "Realizado"),
                                                                           ("$Record.Requer_Nova_Marcacao__c", "EqualTo", True)], "T_Nova_Marcacao"),
                 ("Sem_Resposta", "Sem resposta", [("$Record.Estado__c", "IsChanged", True), ("$Record.Estado__c", "EqualTo", "Sem_Resposta")], "T_Novo_Contacto"),
             ], "D_Satisfacao", "Outro"),
             decision("D_Satisfacao", "Utente insatisfeito?", [("Insatisfeito", "Satisfação 1-2", [
                 ("$Record.Estado__c", "IsChanged", True), ("$Record.Satisfacao__c", "IsNull", False), ("$Record.Satisfacao__c", "LessThanOrEqualTo", 2)],
                 "T_Insatisfeito")], "D_Piorou", "Não"),
             decision("D_Piorou", "Piorou ou adesão fraca?", [
                 ("Piorou", "Piorou", [("$Record.Estado__c", "IsChanged", True), ("$Record.Evolucao__c", "EqualTo", "Piorou")], "T_Enfermagem"),
                 ("Adesao_Fraca", "Adesão fraca", [("$Record.Estado__c", "IsChanged", True), ("$Record.Adesao_Terapeutica__c", "EqualTo", "Fraca")], "T_Enfermagem"),
             ], None, "Não"),
         ],
         "recordCreates": [
             task("T_Nova_Marcacao", "Tarefa: marcar nova consulta", "[Secretariado] Marcar nova consulta - " + NOME, "@$Record.Id", DONO_UTENTE,
                  "@fxAmanha", "@ttSeg", "D_Satisfacao", "Normal"),
             task("T_Novo_Contacto", "Tarefa: novo contacto", "[Enfermagem] Utente não atendeu - tentar novo contacto - " + NOME, "@$Record.Id", DONO_UTENTE,
                  "@fxAmanha", "@ttSeg", None, "Normal"),
             task("T_Insatisfeito", "Tarefa: utente insatisfeito", "[Coordenação] Utente insatisfeito com o atendimento - contactar - " + NOME, "@$Record.Id",
                  DONO_UTENTE, "@fxAmanha", "@ttSeg", "D_Piorou", "High"),
             task("T_Enfermagem", "Tarefa: avaliar utente", "[Enfermagem] Utente piorou ou com fraca adesão - avaliar e falar com o médico - " + NOME,
                  "@$Record.Id", DONO_UTENTE, "@fxHoje", "@ttSeg", None, "High"),
         ],
     })

# ===================================================================== 07. WhatsApp: resposta do utente
flow("CMS_07_WhatsApp_Resposta_Utente", "CMS 07 - WhatsApp (simulado): CONFIRMO / CANCELAR atualiza a marcação",
     "Quando o utente responde a uma mensagem de confirmação ou lembrete: CONFIRMO -> marcação Confirmada; CANCELAR -> marcação Cancelada (com motivo).",
     "AutoLaunchedFlow", rt_start("Mensagem_WhatsApp__c", "D_Resposta", "Update",
                                  [("Tipo__c", "EqualTo", "Confirmacao"), ("Tipo__c", "EqualTo", "Lembrete"), ("Marcacao__c", "IsNull", False)],
                                  "(1 OR 2) AND 3"), {
         "formulas": [formula("fxResposta", "String", "UPPER(TRIM({!$Record.Resposta__c}))")],
         "decisions": [decision("D_Resposta", "O que respondeu?", [
             ("Confirmo", "CONFIRMO", [("$Record.Resposta__c", "IsChanged", True), ("fxResposta", "Contains", "CONFIRM")], "U_Confirmar"),
             ("Cancelar", "CANCELAR", [("$Record.Resposta__c", "IsChanged", True), ("fxResposta", "Contains", "CANCEL")], "U_Cancelar"),
         ], None, "Outra resposta")],
         "recordUpdates": [
             update("U_Confirmar", "Marcação = Confirmada", "Marcacao__c", "@$Record.Marcacao__c", {"Estado__c": "Confirmada"},
                    extra=[("Estado__c", "EqualTo", "Agendada")]),
             update("U_Cancelar", "Marcação = Cancelada", "Marcacao__c", "@$Record.Marcacao__c",
                    {"Estado__c": "Cancelada", "Motivo_Cancelamento__c": "Cancelada pelo utente por WhatsApp (simulação)"},
                    extra=[("Estado__c", "EqualTo", "Agendada"), ("Estado__c", "EqualTo", "Confirmada")], logic="1 AND (2 OR 3)"),
         ],
     })

# ===================================================================== 08. Agendado: lembrete da véspera
flow("CMS_08_Agendado_Lembrete_Vespera", "CMS 08 - Agendado (18h): lembrete da consulta de amanhã",
     "Todos os dias às 18:00 percorre as marcações Agendadas/Confirmadas: para as de amanhã ainda sem lembrete cria a mensagem WhatsApp de lembrete "
     "(simulada) ou, se o utente não aceita WhatsApp, uma tarefa para o secretariado telefonar; depois marca 'Lembrete Enviado'.",
     "AutoLaunchedFlow", sched_start("Marcacao__c", "D_E_Amanha", [("Estado__c", "EqualTo", "Agendada"), ("Estado__c", "EqualTo", "Confirmada")],
                                     "18:00:00.000Z", "or"), {
         "formulas": [fx_amanha, fx_hoje],
         "textTemplates": [template("ttLembrete", "Olá " + NOME + "! Lembramos a sua consulta de {!$Record.Especialidade_Nome__c} amanhã, {!$Record.Data_Hora_Texto__c}, "
                                    "na Clínica Mais Saúde. Chegue 15 minutos antes para o check-in e a triagem. Responda CONFIRMO ou CANCELAR.")],
         "decisions": [
             decision("D_E_Amanha", "Consulta amanhã e sem lembrete?", [("Amanha", "Sim", [("$Record.Data__c", "EqualTo", "@fxAmanha"),
                                                                                         ("$Record.Lembrete_Enviado__c", "EqualTo", False)], "D_WhatsApp")],
                      None, "Não"),
             decision("D_WhatsApp", "Aceita WhatsApp?", [("Aceita", "Sim", WA_OK, "C_Lembrete")], "T_Ligar", "Não - telefonar"),
         ],
         "recordCreates": [
             create("C_Lembrete", "Mensagem WhatsApp de lembrete", "Mensagem_WhatsApp__c", {
                 "Utente_Clinica__c": "@$Record.Utente_Clinica__c", "Marcacao__c": "@$Record.Id", "Telefone__c": "@$Record.Utente_Clinica__r.Telemovel__c",
                 "Tipo__c": "Lembrete", "Estado__c": "Pendente", "Texto__c": "@ttLembrete"}, "U_Lembrete"),
             task("T_Ligar", "Tarefa: telefonar a lembrar", "[Secretariado] Telefonar a lembrar a consulta de amanhã - " + NOME, "@$Record.Id",
                  DONO_UTENTE, "@fxHoje", "@ttLembrete", "U_Lembrete", "Normal"),
         ],
         "recordUpdates": [update_record("U_Lembrete", "Marcar Lembrete Enviado", {"Lembrete_Enviado__c": True})],
     })

# ===================================================================== 09. Agendado: marcar faltas
flow("CMS_09_Agendado_Registar_Faltas", "CMS 09 - Agendado (21h): registar faltas do dia",
     "Todos os dias às 21:00: marcações de hoje (ou anteriores) que continuam Agendadas/Confirmadas passam a Faltou. O CMS 01 cria então a tarefa de contactar e remarcar.",
     "AutoLaunchedFlow", sched_start("Marcacao__c", "D_Passou", [("Estado__c", "EqualTo", "Agendada"), ("Estado__c", "EqualTo", "Confirmada")],
                                     "21:00:00.000Z", "or"), {
         "formulas": [fx_hoje],
         "decisions": [decision("D_Passou", "A data já passou (hoje ou antes)?", [("Passou", "Sim", [("$Record.Data__c", "LessThanOrEqualTo", "@fxHoje")], "U_Faltou")],
                                None, "Não")],
         "recordUpdates": [update_record("U_Faltou", "Estado = Faltou", {"Estado__c": "Faltou"})],
     })

# ===================================================================== 10. Ecrã: Triagem rápida
TR = "Triagem__c"
flow("CMS_10_Triagem_Rapida", "CMS 10 - Triagem Rápida (ecrã)",
     "Fluxo de ecrã lançado a partir da marcação (botão Triagem Rápida): o auxiliar/enfermeiro regista os sinais vitais e as condições num só ecrã. "
     "Ao gravar, o CMS 03 sinaliza o utente e passa a marcação ao médico.",
     "Flow", "<start><locationX>0</locationX><locationY>0</locationY><connector><targetReference>Get_Marcacao</targetReference></connector></start>", {
         "variables": [var("recordId", "String", is_input=True)],
         "recordLookups": [lookup1("Get_Marcacao", "Ler a marcação", "Marcacao__c", [("Id", "EqualTo", "@recordId")], None, True, "Ecra_Triagem")],
         "dynamicChoiceSets": [pcs("pcsPrioridade", TR, "Prioridade__c"), pcs("pcsFuncao", TR, "Funcao__c")],
         "screens": [
             screen("Ecra_Triagem", "Triagem rápida", [
                 sfield("dtUtente", "<p><b>Marcação {!Get_Marcacao.Name}</b> · {!Get_Marcacao.Especialidade_Nome__c} · {!Get_Marcacao.Data_Hora_Texto__c}</p>"
                        "<p>Condições já conhecidas: <b style=\"color: rgb(194, 57, 52);\">{!Get_Marcacao.Condicoes_Utente__c}</b></p>", "DisplayText"),
                 sfield("inQueixa", "Queixa principal", "InputField", "String", False),
                 sfield("inTAS", "TA sistólica (mmHg)", "InputField", "Number", False, scale=0),
                 sfield("inTAD", "TA diastólica (mmHg)", "InputField", "Number", False, scale=0),
                 sfield("inFC", "Frequência cardíaca (bpm)", "InputField", "Number", False, scale=0),
                 sfield("inGlicemia", "Glicemia capilar (mg/dL)", "InputField", "Number", False, scale=0),
                 sfield("inJejum", "Em jejum", "InputField", "Boolean", True, default=False),
                 sfield("inPeso", "Peso (kg)", "InputField", "Number", False, scale=1),
                 sfield("inAltura", "Altura (cm)", "InputField", "Number", False, scale=0),
                 sfield("inTemp", "Temperatura (ºC)", "InputField", "Number", False, scale=1),
                 sfield("inSat", "Saturação O2 (%)", "InputField", "Number", False, scale=0),
                 sfield("inDor", "Dor (0-10)", "InputField", "Number", False, scale=0),
                 sfield("inDiabetes", "Diabetes (referida/confirmada)", "InputField", "Boolean", True, default=False),
                 sfield("inHTA", "Hipertensão (referida/confirmada)", "InputField", "Boolean", True, default=False),
                 sfield("inAnticoag", "Toma anticoagulantes", "InputField", "Boolean", True, default=False),
                 sfield("inAlergias", "Tem alergias", "InputField", "Boolean", True, default=False),
                 sfield("inAlergiasDesc", "Alergias (quais)", "InputField", "String", False),
                 sfield("inPrioridade", "Prioridade", "DropdownBox", "String", True, "pcsPrioridade"),
                 sfield("inFuncao", "A minha função", "DropdownBox", "String", True, "pcsFuncao"),
                 sfield("inObs", "Observações", "LargeTextArea", None, False),
             ], "Criar_Triagem"),
             screen("Ecra_Confirmacao", "Triagem registada", [
                 sfield("dtOk", "<p><b>Triagem registada com sucesso.</b></p><p>A marcação passou para <b>Aguarda médico</b>. "
                        "Se houver valores alterados ou diabetes/alergias/anticoagulantes, o processo do utente fica com o <b style=\"color: rgb(194, 57, 52);\">"
                        "aviso vermelho de Alerta Clínico</b> e o médico vê os valores no topo da consulta.</p>", "DisplayText")]),
             screen("Ecra_Erro", "Não foi possível gravar a triagem", [
                 sfield("dtErro", "<p><b>Não foi possível gravar a triagem.</b></p><p>{!$Flow.FaultMessage}</p><p>Volte atrás e corrija o valor indicado.</p>",
                        "DisplayText")], None, True),
         ],
         "recordCreates": [create("Criar_Triagem", "Criar triagem", TR, {
             "Marcacao__c": "@recordId", "Queixa__c": "@inQueixa", "TA_Sistolica__c": "@inTAS", "TA_Diastolica__c": "@inTAD",
             "Frequencia_Cardiaca__c": "@inFC", "Glicemia_Capilar__c": "@inGlicemia", "Em_Jejum__c": "@inJejum", "Peso__c": "@inPeso",
             "Altura__c": "@inAltura", "Temperatura__c": "@inTemp", "Saturacao_O2__c": "@inSat", "Dor__c": "@inDor",
             "Refere_Diabetes__c": "@inDiabetes", "Refere_Hipertensao__c": "@inHTA", "Refere_Anticoagulante__c": "@inAnticoag",
             "Refere_Alergias__c": "@inAlergias", "Alergias_Descricao__c": "@inAlergiasDesc", "Prioridade__c": "@inPrioridade",
             "Funcao__c": "@inFuncao", "Observacoes__c": "@inObs", "Realizada_Por__c": "@$User.Id"}, "Ecra_Confirmacao", "Ecra_Erro")],
     })

for n, l in CREATED:
    print(f"  {n}  ->  {l}")
print(len(CREATED), "fluxos gerados em", ROOT)
