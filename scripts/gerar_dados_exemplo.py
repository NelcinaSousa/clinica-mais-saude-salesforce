#!/usr/bin/env python3
"""Dados 100% FICTÍCIOS para demonstração (JSON para `sf data import tree` + CSV para o Data Import Wizard).
Datas pensadas para uma importação a 01/12/2026 (hora de Lisboa = UTC em dezembro)."""
import csv, json, os
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
os.makedirs(os.path.join(BASE, "tree"), exist_ok=True)

# ref, nome, processo, sns, nasc, sexo, telemóvel, whatsapp, diabetes, tipo, hta, alergias, alergias_desc, anticoag, outras
utentes = [
 ("U1", "Maria do Carmo Ferreira", "CMS-2026-001", "900000101", "1959-03-14", "Feminino", "+351 910 100 001", True, True, "Tipo_2", True, False, "", False, "Metformina 1000 mg 2x/dia; Lisinopril 10 mg"),
 ("U2", "Joaquim Alves Rodrigues", "CMS-2026-002", "900000102", "1954-07-02", "Masculino", "+351 910 100 002", True, False, "", True, False, "", True, "Fibrilhação auricular; Apixabano 5 mg"),
 ("U3", "Ana Sofia Martins", "CMS-2026-003", "900000103", "1992-10-21", "Feminino", "+351 910 100 003", True, False, "", False, True, "Penicilina", False, ""),
 ("U4", "Rui Manuel Costa", "CMS-2026-004", "900000104", "1971-01-30", "Masculino", "+351 910 100 004", False, False, "", False, False, "", False, ""),
 ("U5", "Beatriz Lopes Santos", "CMS-2026-005", "900000105", "2018-05-09", "Feminino", "+351 910 100 005", True, False, "", False, False, "", False, "Contacto: mãe (Joana Santos)"),
 ("U6", "Fernando José Pereira", "CMS-2026-006", "900000106", "1965-12-11", "Masculino", "+351 910 100 006", True, False, "", False, False, "", False, "Excesso de peso"),
 ("U7", "Luísa Helena Sousa", "CMS-2026-007", "900000107", "1981-08-25", "Feminino", "+351 910 100 007", True, False, "", False, False, "", False, "Asma ligeira"),
 ("U8", "Manuel Teixeira Gomes", "CMS-2026-008", "900000108", "1946-04-17", "Masculino", "+351 910 100 008", False, True, "Tipo_2", True, False, "", True, "Insulina glargina; Varfarina"),
 ("U9", "Carla Cristina Neves", "CMS-2026-009", "900000109", "1997-02-03", "Feminino", "+351 910 100 009", False, False, "", False, False, "", False, ""),
 ("U10", "António Pires Moura", "CMS-2026-010", "900000110", "1976-06-28", "Masculino", "+351 910 100 010", True, False, "", True, True, "AINE (ibuprofeno)", False, "Amlodipina 5 mg"),
]
# ref, utente, data_hora (UTC), especialidade, tipo, estado, motivo, motivo_canc, check_in
marcacoes = [
 ("M1", "U1", "2026-11-17T09:00:00.000Z", "Medicina_Geral", "Seguimento", "Concluida", "Controlo da diabetes e TA", "", ""),
 ("M2", "U2", "2026-11-20T10:30:00.000Z", "Cardiologia", "Seguimento", "Concluida", "Palpitações", "", ""),
 ("M3", "U3", "2026-11-24T15:00:00.000Z", "Medicina_Geral", "Primeira", "Concluida", "Dor de garganta e febre", "", ""),
 ("M4", "U4", "2026-11-26T11:00:00.000Z", "Medicina_Geral", "Primeira", "Faltou", "Check-up anual", "", ""),
 ("M5", "U6", "2026-11-27T09:30:00.000Z", "Medicina_Geral", "Primeira", "Concluida", "Cansaço e muita sede", "", ""),
 ("M6", "U9", "2026-11-30T16:00:00.000Z", "Medicina_Geral", "Primeira", "Cancelada", "Cefaleias", "Utente pediu para desmarcar por telefone", ""),
 ("M7", "U5", "2026-12-01T16:30:00.000Z", "Pediatria", "Sem_Marcacao", "Check_in", "Febre desde ontem", "", "2026-12-01T16:20:00.000Z"),
 ("M8", "U10", "2026-12-01T17:00:00.000Z", "Medicina_Interna", "Seguimento", "Check_in", "Controlo da hipertensão", "", "2026-12-01T16:50:00.000Z"),
 ("M9", "U1", "2026-12-02T10:00:00.000Z", "Endocrinologia", "Seguimento", "Agendada", "Consulta de diabetes", "", ""),
 ("M10", "U4", "2026-12-02T11:30:00.000Z", "Medicina_Geral", "Primeira", "Agendada", "Check-up anual (remarcação)", "", ""),
 ("M11", "U7", "2026-12-03T09:30:00.000Z", "Medicina_Geral", "Primeira", "Agendada", "Renovação de receituário (asma)", "", ""),
 ("M12", "U9", "2026-12-03T14:00:00.000Z", "Medicina_Geral", "Primeira", "Agendada", "Cefaleias (remarcação)", "", ""),
 ("M13", "U2", "2026-12-10T10:00:00.000Z", "Cardiologia", "Seguimento", "Agendada", "Reavaliação após ajuste terapêutico", "", ""),
 ("M14", "U8", "2026-12-04T09:00:00.000Z", "Medicina_Geral", "Seguimento", "Agendada", "Controlo INR e glicemia", "", ""),
]
# ref, marcação, data_hora, função, queixa, TAs, TAd, FC, glic, jejum, peso, altura, temp, sat, dor, diab, hta, alerg, alerg_desc, anticoag, prioridade, obs
triagens = [
 ("T1", "M1", "2026-11-17T08:45:00.000Z", "Enfermeiro", "Controlo", 146, 88, 78, 182, False, 78.0, 160, 36.6, 97, 0, True, True, False, "", False, "Normal", ""),
 ("T2", "M2", "2026-11-20T10:15:00.000Z", "Enfermeiro", "Palpitações", 152, 92, 104, None, False, 84.5, 172, 36.4, 96, 2, False, True, False, "", True, "Prioritaria", "Pulso irregular."),
 ("T3", "M3", "2026-11-24T14:50:00.000Z", "Auxiliar", "Dor de garganta", 118, 74, 92, None, False, 61.0, 165, 38.2, 98, 5, False, False, True, "Penicilina", False, "Normal", ""),
 ("T4", "M5", "2026-11-27T09:10:00.000Z", "Enfermeiro", "Cansaço, polidipsia", 134, 84, 80, 138, True, 96.0, 175, 36.7, 98, 0, False, False, False, "", False, "Normal", "Refere muita sede e urinar com frequência."),
 ("T5", "M7", "2026-12-01T16:25:00.000Z", "Enfermeiro", "Febre", None, None, 118, None, False, 24.0, 124, 38.6, 97, 3, False, False, False, "", False, "Prioritaria", "Mãe refere febre há 24h."),
]
# ref, marcação, triagem, queixa, anamnese, exame, diagnóstico, plano, prescrição, reavaliar
consultas = [
 ("C1", "M1", "T1", "Controlo", "Diabetes tipo 2 há 8 anos. Refere esquecer a toma da noite.", "Pés sem lesões.", "Diabetes tipo 2 com controlo insuficiente",
  "Reforço da adesão; pedir HbA1c; consulta de enfermagem de diabetes.", "Metformina 1000 mg 2x/dia (manter).", 90),
 ("C2", "M2", "T2", "Palpitações", "FA conhecida, anticoagulada.", "Ritmo irregular, FC 104.", "Fibrilhação auricular com resposta ventricular rápida",
  "Ajuste do controlo de frequência; ECG; reavaliar em 3 semanas.", "Bisoprolol 2,5 mg/dia.", 21),
 ("C3", "M3", "T3", "Dor de garganta", "Odinofagia e febre há 2 dias.", "Amígdalas hiperemiadas, sem exsudado.", "Faringite aguda viral",
  "Sintomáticos; hidratação; voltar se piorar. ALERGIA à penicilina registada.", "Paracetamol 1 g até 3x/dia.", None),
 ("C4", "M5", "T4", "Cansaço, polidipsia", "Polidipsia e poliúria há 1 mês.", "IMC 31,3.", "Suspeita de diabetes mellitus (hiperglicemia em jejum)",
  "Pedir HbA1c e glicemia em jejum laboratorial; ensino alimentar.", "", 14),
]
# ref, utente, consulta, tipo, prevista, realizada, estado, canal, evolucao, adesao, satisfacao, notas, nova
seguimentos = [
 ("S1", "U1", "C1", "Contacto_48h", "2026-11-19", "2026-11-19", "Realizado", "Telefone", "Igual", "Parcial", 5, "Esquece a toma da noite: combinado alarme no telemóvel.", False),
 ("S2", "U1", "C1", "Reavaliacao_Diabetes", "2027-02-15", "", "Pendente", "Presencial", "", "", None, "HbA1c, pé diabético, TA e peso.", False),
 ("S3", "U2", "C2", "Contacto_48h", "2026-11-22", "2026-11-22", "Realizado", "Telefone", "Melhorou", "Boa", 4, "Palpitações menos frequentes.", False),
 ("S4", "U3", "C3", "Contacto_48h", "2026-11-26", "", "Sem_Resposta", "Telefone", "", "", None, "Não atendeu.", False),
 ("S5", "U6", "C4", "Contacto_48h", "2026-11-29", "", "Pendente", "Telefone", "", "", None, "", False),
 ("S6", "U6", "C4", "Resultados", "2026-12-04", "", "Pendente", "Presencial", "", "", None, "Rever HbA1c.", False),
]


def rec(t, ref, d):
    return {"attributes": {"type": t, "referenceId": ref}, **{k: v for k, v in d.items() if v not in ("", None)}}


U = [rec("Utente_Clinica__c", r, {"Name": n, "Numero_Processo__c": p, "Numero_SNS__c": s, "Data_Nascimento__c": dn, "Sexo__c": sx,
                                    "Telemovel__c": tel, "Consentimento_RGPD__c": True, "Consentimento_WhatsApp__c": wa, "Diabetes__c": di,
                                    "Tipo_Diabetes__c": td, "Hipertensao__c": h, "Alergias__c": a, "Alergias_Descricao__c": ad, "Anticoagulado__c": ac,
                                    "Outras_Condicoes__c": o})
     for r, n, p, s, dn, sx, tel, wa, di, td, h, a, ad, ac, o in utentes]
M = [rec("Marcacao__c", r, {"Utente_Clinica__c": "@" + u, "Data_Hora__c": dh, "Especialidade__c": es, "Tipo__c": tp, "Estado__c": st,
                              "Motivo__c": mo, "Motivo_Cancelamento__c": mc, "Hora_Check_in__c": ci})
     for r, u, dh, es, tp, st, mo, mc, ci in marcacoes]
T = [rec("Triagem__c", r, {"Marcacao__c": "@" + m, "Data_Hora__c": dh, "Funcao__c": f, "Queixa__c": q, "TA_Sistolica__c": s, "TA_Diastolica__c": d,
                             "Frequencia_Cardiaca__c": fc, "Glicemia_Capilar__c": g, "Em_Jejum__c": j, "Peso__c": pe, "Altura__c": al,
                             "Temperatura__c": te, "Saturacao_O2__c": sa, "Dor__c": do, "Refere_Diabetes__c": di, "Refere_Hipertensao__c": h,
                             "Refere_Alergias__c": a, "Alergias_Descricao__c": ad, "Refere_Anticoagulante__c": ac, "Prioridade__c": pr, "Observacoes__c": ob})
     for r, m, dh, f, q, s, d, fc, g, j, pe, al, te, sa, do, di, h, a, ad, ac, pr, ob in triagens]
C = [rec("Consulta__c", r, {"Marcacao__c": "@" + m, "Triagem__c": "@" + t, "Queixa_Principal__c": q, "Anamnese__c": an, "Exame_Objetivo__c": ex,
                              "Diagnostico__c": dg, "Plano_Terapeutico__c": pl, "Prescricao__c": pc, "Reavaliar_Em_Dias__c": rv, "Estado__c": "Concluida"})
     for r, m, t, q, an, ex, dg, pl, pc, rv in consultas]
S = [rec("Seguimento__c", r, {"Utente_Clinica__c": "@" + u, "Consulta__c": "@" + c, "Tipo__c": tp, "Data_Prevista__c": dp, "Data_Realizada__c": dr,
                                "Estado__c": st, "Canal__c": ca, "Evolucao__c": ev, "Adesao_Terapeutica__c": ad, "Satisfacao__c": sa, "Notas__c": no,
                                "Requer_Nova_Marcacao__c": nv})
     for r, u, c, tp, dp, dr, st, ca, ev, ad, sa, no, nv in seguimentos]

plan = []
for name, recs in [("Utente_Clinica__c", U), ("Marcacao__c", M), ("Triagem__c", T), ("Consulta__c", C), ("Seguimento__c", S)]:
    json.dump({"records": recs}, open(f"{BASE}/tree/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    plan.append({"sobject": name, "files": [f"{name}.json"]})
    keys = sorted({k for r in recs for k in r if k != "attributes"})
    with open(f"{BASE}/{name.replace('__c', '').lower()}.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, ["ReferenceId"] + keys)
        wr.writeheader()
        for r in recs:
            wr.writerow({"ReferenceId": r["attributes"]["referenceId"], **{k: r.get(k, "") for k in keys}})
json.dump(plan, open(f"{BASE}/tree/plano-importacao.json", "w"), indent=2)
print(f"{len(U)} utentes, {len(M)} marcações, {len(T)} triagens, {len(C)} consultas, {len(S)} seguimentos (fictícios)")
