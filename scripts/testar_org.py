#!/usr/bin/env python3
"""Testes de ponta a ponta na org (via Salesforce CLI / REST API). Cria registos de teste com o prefixo "TESTE",
verifica o que os fluxos fizeram e grava docs/resultados_testes.md.  Uso: python3 scripts/testar_org.py [alias]"""
import json, os, subprocess, sys, tempfile, datetime, urllib.parse
ALIAS = sys.argv[1] if len(sys.argv) > 1 else "clinica"
V = "/services/data/v62.0"
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RES = []  # (teste, registo, esperado, obtido, ok)


def api(method, path, body=None):
    cmd = ["sf", "api", "request", "rest", V + path, "-o", ALIAS, "--method", method]
    if body is not None:
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(body, f); f.close()
        cmd += ["--body", "@" + f.name]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    try:
        return json.loads(out) if out else {}
    except Exception:
        return {"raw": out}


def create(obj, body):
    r = api("POST", f"/sobjects/{obj}", body)
    if isinstance(r, dict) and r.get("id"):
        return r["id"], None
    return None, (r[0]["message"] if isinstance(r, list) and r else str(r))


def patch(obj, id_, body):
    r = api("PATCH", f"/sobjects/{obj}/{id_}", body)
    if r in ({}, None) or (isinstance(r, dict) and "raw" in r and not r["raw"]):
        return None
    return r[0]["message"] if isinstance(r, list) and r else None


def q(soql):
    r = api("GET", "/query?q=" + urllib.parse.quote(soql))
    return r.get("records", []) if isinstance(r, dict) else []


def one(soql):
    r = q(soql)
    return r[0] if r else {}


def check(teste, registo, esperado, obtido, ok):
    RES.append((teste, registo, esperado, str(obtido), bool(ok)))
    print(("✅" if ok else "❌"), teste, "|", registo, "|", obtido)


def tasks(what_id):
    return [t["Subject"] + f" ({t['Priority']}, prazo {t['ActivityDate']})" for t in q(f"SELECT Subject, Priority, ActivityDate FROM Task WHERE WhatId = '{what_id}' ORDER BY CreatedDate")]


now = datetime.datetime.utcnow()
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S.000Z")
hoje = datetime.date.today()

# ------------------------------------------------------------------ utentes de teste
uH, _ = create("Utente_Clinica__c", {"Name": "TESTE Diabetes - Helena Fictícia", "Numero_Processo__c": "CMS-TESTE-001", "Numero_SNS__c": "900000901",
                                     "Data_Nascimento__c": "1962-02-14", "Sexo__c": "Feminino", "Telemovel__c": "+351 910 999 001",
                                     "Consentimento_RGPD__c": True, "Consentimento_WhatsApp__c": True})
uJ, _ = create("Utente_Clinica__c", {"Name": "TESTE Crítico - Jorge Fictício", "Numero_Processo__c": "CMS-TESTE-002", "Data_Nascimento__c": "1950-09-09",
                                     "Sexo__c": "Masculino", "Consentimento_RGPD__c": True})
uP, _ = create("Utente_Clinica__c", {"Name": "TESTE Normal - Paula Fictícia", "Numero_Processo__c": "CMS-TESTE-003", "Data_Nascimento__c": "1990-04-04",
                                     "Sexo__c": "Feminino", "Telemovel__c": "+351 910 999 003", "Consentimento_RGPD__c": True, "Consentimento_WhatsApp__c": True})
print("utentes:", uH, uJ, uP)

# ------------------------------------------------------------------ 1. Marcação + WhatsApp de confirmação
mH, err = create("Marcacao__c", {"Utente_Clinica__c": uH, "Data_Hora__c": iso(now + datetime.timedelta(hours=2)), "Especialidade__c": "Medicina_Geral",
                                 "Tipo__c": "Primeira", "Motivo__c": "Cansaço e sede"})
m = one(f"SELECT Name, Estado__c, Data_Hora_Texto__c FROM Marcacao__c WHERE Id = '{mH}'")
w = one(f"SELECT Id, Name, Tipo__c, Estado__c, Telefone__c, Texto__c FROM Mensagem_WhatsApp__c WHERE Marcacao__c = '{mH}' AND Tipo__c = 'Confirmacao'")
check("1. Nova marcação -> WhatsApp de confirmação (CMS 02 + 00d)", f"{m.get('Name')} / {w.get('Name')}", "mensagem Confirmação, estado Enviada",
      f"{w.get('Tipo__c')}, {w.get('Estado__c')}, para {w.get('Telefone__c')}: \"{(w.get('Texto__c') or '')[:150]}…\"", w.get("Estado__c") == "Enviada")

# ------------------------------------------------------------------ 2. Resposta CONFIRMO
patch("Mensagem_WhatsApp__c", w.get("Id"), {"Resposta__c": "Confirmo, obrigada"})
w2 = one(f"SELECT Estado__c, Acao_Automatica__c FROM Mensagem_WhatsApp__c WHERE Id = '{w.get('Id')}'")
m2 = one(f"SELECT Estado__c FROM Marcacao__c WHERE Id = '{mH}'")
check("2. Resposta 'Confirmo' -> marcação Confirmada (CMS 07)", w.get("Name"), "Mensagem Respondida; Marcação Confirmada",
      f"Mensagem {w2.get('Estado__c')} ({w2.get('Acao_Automatica__c')}); Marcação {m2.get('Estado__c')}",
      w2.get("Estado__c") == "Respondida" and m2.get("Estado__c") == "Confirmada")

# ------------------------------------------------------------------ 3. Check-in (auxiliar)
patch("Marcacao__c", mH, {"Estado__c": "Check_in"})
m3 = one(f"SELECT Estado__c, Hora_Check_in__c FROM Marcacao__c WHERE Id = '{mH}'")
t3 = tasks(mH)
check("3. Check-in -> hora registada + tarefa de triagem p/ enfermagem (CMS 00a + 01)", m.get("Name"), "Hora_Check_in preenchida; tarefa [Enfermagem]",
      f"{m3.get('Estado__c')}, check-in {m3.get('Hora_Check_in__c')}; tarefas: {t3}", m3.get("Hora_Check_in__c") and any("[Enfermagem] Fazer triagem" in t for t in t3))

# ------------------------------------------------------------------ 4. Triagem de utente diabético com valores alterados
tH, err = create("Triagem__c", {"Marcacao__c": mH, "Funcao__c": "Enfermeiro", "Queixa__c": "Cansaço e muita sede", "TA_Sistolica__c": 150, "TA_Diastolica__c": 95,
                                "Frequencia_Cardiaca__c": 82, "Glicemia_Capilar__c": 245, "Em_Jejum__c": False, "Peso__c": 82, "Altura__c": 165,
                                "Temperatura__c": 36.8, "Saturacao_O2__c": 97, "Dor__c": 2, "Refere_Diabetes__c": True, "Prioridade__c": "Normal"})
t = one(f"SELECT Name, IMC__c, Valores_Alterados__c, Requer_Atencao_Medica__c, Alertas_Triagem__c, Resumo_Triagem__c, Utente_Clinica__c FROM Triagem__c WHERE Id = '{tH}'")
check("4a. Triagem: fórmulas (IMC, valores alterados) + utente ligado (CMS 00b)", t.get("Name"), "IMC 30,1; Valores alterados; utente preenchido",
      f"IMC {t.get('IMC__c')}; alterados={t.get('Valores_Alterados__c')}; alertas \"{t.get('Alertas_Triagem__c')}\"; resumo \"{t.get('Resumo_Triagem__c')}\"",
      t.get("Valores_Alterados__c") and t.get("Utente_Clinica__c") == uH and abs((t.get("IMC__c") or 0) - 30.1) < 0.05)
u = one(f"SELECT Diabetes__c, Alerta_Clinico__c, Tem_Condicao_Cronica__c, Motivo_Alerta__c, Ultima_TA__c, Ultima_Glicemia__c, Ultimo_IMC__c, Condicoes_Cronicas__c FROM Utente_Clinica__c WHERE Id = '{uH}'")
check("4b. Triagem -> processo do utente sinalizado (CMS 03) = aviso vermelho no prontuário", "TESTE Diabetes - Helena Fictícia",
      "Diabetes=true; Alerta Clínico=true; motivo; últimos valores",
      f"Diabetes={u.get('Diabetes__c')}; Alerta={u.get('Alerta_Clinico__c')}; motivo \"{u.get('Motivo_Alerta__c')}\"; TA {u.get('Ultima_TA__c')}; glicemia {u.get('Ultima_Glicemia__c')}; IMC {u.get('Ultimo_IMC__c')}; condições \"{u.get('Condicoes_Cronicas__c')}\"",
      u.get("Diabetes__c") and u.get("Alerta_Clinico__c") and u.get("Ultima_TA__c") == "150/95")
m4 = one(f"SELECT Estado__c, Prioridade__c, Alerta_Utente__c, Ultimos_Valores__c FROM Marcacao__c WHERE Id = '{mH}'")
t4 = tasks(mH)
check("4c. Triagem -> marcação passa ao médico com prioridade + tarefa (CMS 03 + 01)", m.get("Name"), "Aguarda médico; Prioritária; tarefa [Médico] … ALERTA CLÍNICO (High)",
      f"{m4.get('Estado__c')}, {m4.get('Prioridade__c')}, alerta na marcação={m4.get('Alerta_Utente__c')}, \"{m4.get('Ultimos_Valores__c')}\"; tarefas: {t4[-1:] }",
      m4.get("Estado__c") == "Aguarda_Medico" and m4.get("Prioridade__c") == "Prioritaria" and any("ALERTA CLÍNICO" in x and "High" in x for x in t4))

# ------------------------------------------------------------------ 5. Médico inicia consulta
cH, err = create("Consulta__c", {"Marcacao__c": mH})
c = one(f"SELECT Name, Triagem__r.Name, Utente_Clinica__r.Name, Medico__c, Queixa_Principal__c, Alerta_Utente__c, Tem_Condicao_Utente__c, Alertas_Triagem__c, Resumo_Triagem__c, Condicoes_Utente__c, Prioridade_Triagem__c FROM Consulta__c WHERE Id = '{cH}'")
check("5a. Nova consulta -> ligada à triagem; médico vê alertas e valores (CMS 00c)", c.get("Name"),
      "Triagem ligada; Alerta_Utente=true (aviso vermelho); valores da triagem no topo",
      f"triagem {(c.get('Triagem__r') or {}).get('Name')}; alerta={c.get('Alerta_Utente__c')}; condição={c.get('Tem_Condicao_Utente__c')}; \"{c.get('Alertas_Triagem__c')}\"; \"{c.get('Resumo_Triagem__c')}\"; queixa \"{c.get('Queixa_Principal__c')}\"",
      c.get("Triagem__r") and c.get("Alerta_Utente__c") and c.get("Resumo_Triagem__c"))
m5 = one(f"SELECT Estado__c, Hora_Inicio_Consulta__c, Tempo_Espera_Min__c FROM Marcacao__c WHERE Id = '{mH}'")
check("5b. Marcação Em consulta + hora de início (CMS 04 + 00a)", m.get("Name"), "Em consulta; hora de início; tempo de espera",
      f"{m5.get('Estado__c')}, início {m5.get('Hora_Inicio_Consulta__c')}, espera {m5.get('Tempo_Espera_Min__c')} min", m5.get("Estado__c") == "Em_Consulta")

# ------------------------------------------------------------------ 6. Concluir consulta (validação + pós-atendimento)
err = patch("Consulta__c", cH, {"Estado__c": "Concluida"})
check("6a. Regra: concluir sem diagnóstico/plano é bloqueado", c.get("Name"), "bloqueado com mensagem", err, err and "Diagnóstico" in err)
err = patch("Consulta__c", cH, {"Estado__c": "Concluida", "Diagnostico__c": "Diabetes mellitus tipo 2 inaugural", "Plano_Terapeutico__c": "Iniciar metformina; ensino; HbA1c em 3 meses.",
                                "Prescricao__c": "Metformina 500 mg 2x/dia"})
m6 = one(f"SELECT Estado__c, Hora_Fim__c FROM Marcacao__c WHERE Id = '{mH}'")
segs = q(f"SELECT Id, Name, Tipo__c, Data_Prevista__c, Estado__c FROM Seguimento__c WHERE Consulta__c = '{cH}' ORDER BY Data_Prevista__c")
wpos = one(f"SELECT Name, Estado__c, Texto__c FROM Mensagem_WhatsApp__c WHERE Marcacao__c = '{mH}' AND Tipo__c = 'Pos_Atendimento'")
check("6b. Consulta concluída -> marcação Concluída (CMS 05 + 00a)", m.get("Name"), "Concluída + hora de fim", f"{m6.get('Estado__c')}, fim {m6.get('Hora_Fim__c')} (erro: {err})",
      m6.get("Estado__c") == "Concluida")
check("6c. Pós-atendimento: seguimento 48h + reavaliação da diabetes (CMS 05)", ", ".join(s["Name"] for s in segs),
      f"Contacto_48h a {hoje + datetime.timedelta(days=2)}; Reavaliacao_Diabetes a {hoje + datetime.timedelta(days=90)}",
      "; ".join(f"{s['Tipo__c']} {s['Data_Prevista__c']} {s['Estado__c']}" for s in segs),
      any(s["Tipo__c"] == "Contacto_48h" for s in segs) and any(s["Tipo__c"] == "Reavaliacao_Diabetes" for s in segs))
s48 = next((s for s in segs if s["Tipo__c"] == "Contacto_48h"), {})
check("6d. Tarefa de contacto 48h para a enfermagem", s48.get("Name"), "tarefa [Enfermagem] Contacto pós-consulta (48h)", tasks(s48.get("Id", "x")),
      any("Contacto pós-consulta" in x for x in tasks(s48.get("Id", "x"))))
check("6e. WhatsApp pós-atendimento (simulado)", wpos.get("Name"), "mensagem Pós-atendimento Enviada",
      f"{wpos.get('Estado__c')}: \"{(wpos.get('Texto__c') or '')[:120]}…\"", wpos.get("Estado__c") == "Enviada")

# ------------------------------------------------------------------ 7. Resultado do contacto 48h
patch("Seguimento__c", s48.get("Id"), {"Estado__c": "Realizado", "Data_Realizada__c": str(hoje), "Canal__c": "Telefone", "Evolucao__c": "Piorou",
                                       "Adesao_Terapeutica__c": "Parcial", "Satisfacao__c": 2, "Requer_Nova_Marcacao__c": True,
                                       "Notas__c": "Refere náuseas com a metformina."})
t7 = tasks(s48.get("Id"))
check("7. Seguimento realizado (piorou, satisfação 2, nova marcação) -> 3 tarefas (CMS 06)", s48.get("Name"),
      "[Secretariado] nova consulta; [Coordenação] insatisfeito; [Enfermagem] piorou", t7,
      sum(any(k in x for x in t7) for k in ("[Secretariado]", "[Coordenação]", "[Enfermagem] Utente piorou")) == 3)

# ------------------------------------------------------------------ 8. Valores críticos (urgente + email)
mJ, _ = create("Marcacao__c", {"Utente_Clinica__c": uJ, "Data_Hora__c": iso(now + datetime.timedelta(hours=1)), "Especialidade__c": "Medicina_Interna", "Motivo__c": "Cefaleia intensa"})
patch("Marcacao__c", mJ, {"Estado__c": "Check_in"})
tJ, err = create("Triagem__c", {"Marcacao__c": mJ, "Funcao__c": "Enfermeiro", "Queixa__c": "Cefaleia intensa", "TA_Sistolica__c": 190, "TA_Diastolica__c": 115,
                                "Glicemia_Capilar__c": 320, "Saturacao_O2__c": 95, "Temperatura__c": 36.5, "Dor__c": 8, "Prioridade__c": "Normal"})
tj = one(f"SELECT Name, Valores_Criticos__c, Alertas_Triagem__c FROM Triagem__c WHERE Id = '{tJ}'")
mj = one(f"SELECT Name, Estado__c, Prioridade__c FROM Marcacao__c WHERE Id = '{mJ}'")
check("8. Valores críticos (TA 190/115, glicemia 320) -> Urgente + tarefa URGENTE + email (CMS 03)", f"{tj.get('Name')} / {mj.get('Name')}",
      "Prioridade Urgente; tarefa URGENTE; email para alertas@example.com sem erro",
      f"críticos={tj.get('Valores_Criticos__c')}; \"{tj.get('Alertas_Triagem__c')}\"; marcação {mj.get('Estado__c')} {mj.get('Prioridade__c')}; tarefas {tasks(mJ)}; erro ao gravar: {err}",
      mj.get("Prioridade__c") == "Urgente" and any("URGENTE" in x for x in tasks(mJ)))

# ------------------------------------------------------------------ 9. Triagem normal (sem alerta)
mP, _ = create("Marcacao__c", {"Utente_Clinica__c": uP, "Data_Hora__c": iso(now + datetime.timedelta(hours=3)), "Especialidade__c": "Medicina_Geral", "Motivo__c": "Atestado"})
patch("Marcacao__c", mP, {"Estado__c": "Check_in"})
tP, _ = create("Triagem__c", {"Marcacao__c": mP, "Funcao__c": "Auxiliar", "TA_Sistolica__c": 118, "TA_Diastolica__c": 76, "Glicemia_Capilar__c": 92, "Em_Jejum__c": True,
                              "Peso__c": 60, "Altura__c": 168, "Temperatura__c": 36.4, "Saturacao_O2__c": 99, "Dor__c": 0, "Prioridade__c": "Normal"})
up = one(f"SELECT Alerta_Clinico__c, Motivo_Alerta__c FROM Utente_Clinica__c WHERE Id = '{uP}'")
mp = one(f"SELECT Name, Estado__c, Prioridade__c FROM Marcacao__c WHERE Id = '{mP}'")
check("9. Triagem normal -> sem alerta, prioridade Normal", mp.get("Name"), "Alerta=false; Aguarda médico; Normal",
      f"Alerta={up.get('Alerta_Clinico__c')}; {mp.get('Estado__c')} {mp.get('Prioridade__c')}", not up.get("Alerta_Clinico__c") and mp.get("Prioridade__c") == "Normal")

# ------------------------------------------------------------------ 10. Cancelar por WhatsApp
mC, _ = create("Marcacao__c", {"Utente_Clinica__c": uH, "Data_Hora__c": iso(now + datetime.timedelta(days=7)), "Especialidade__c": "Endocrinologia", "Motivo__c": "Diabetes"})
wc = one(f"SELECT Id, Name FROM Mensagem_WhatsApp__c WHERE Marcacao__c = '{mC}'")
patch("Mensagem_WhatsApp__c", wc.get("Id"), {"Resposta__c": "cancelar por favor"})
mc = one(f"SELECT Name, Estado__c, Motivo_Cancelamento__c FROM Marcacao__c WHERE Id = '{mC}'")
check("10. Resposta 'cancelar' -> marcação Cancelada com motivo (CMS 07)", f"{wc.get('Name')} / {mc.get('Name')}", "Cancelada; motivo WhatsApp",
      f"{mc.get('Estado__c')}: {mc.get('Motivo_Cancelamento__c')}", mc.get("Estado__c") == "Cancelada")

# ------------------------------------------------------------------ 11. Falta -> tarefa de remarcação
mF, _ = create("Marcacao__c", {"Utente_Clinica__c": uP, "Data_Hora__c": iso(now + datetime.timedelta(hours=4)), "Especialidade__c": "Medicina_Geral"})
patch("Marcacao__c", mF, {"Estado__c": "Faltou"})
check("11. Estado Faltou -> tarefa ao secretariado (CMS 01; é o que o CMS 09 faz às 21h)", one(f"SELECT Name FROM Marcacao__c WHERE Id = '{mF}'").get("Name"),
      "tarefa [Secretariado] Utente faltou", tasks(mF), any("faltou" in x for x in tasks(mF)))

# ------------------------------------------------------------------ 12. Regras de validação
def blocked(label, obj, body, expect):
    id_, err = create(obj, body)
    check(f"12. Regra: {label}", obj, "bloqueado", err if err else f"NÃO bloqueado ({id_})", id_ is None and err and expect in err)

blocked("TA sistólica 300", "Triagem__c", {"Marcacao__c": mP, "TA_Sistolica__c": 300, "TA_Diastolica__c": 90}, "sistólica")
blocked("glicemia 700", "Triagem__c", {"Marcacao__c": mP, "Glicemia_Capilar__c": 700}, "glicemia")
blocked("TA 80/90 (sistólica ≤ diastólica)", "Triagem__c", {"Marcacao__c": mP, "TA_Sistolica__c": 80, "TA_Diastolica__c": 90}, "maior")
blocked("temperatura 45 ºC", "Triagem__c", {"Marcacao__c": mP, "Temperatura__c": 45}, "temperatura")
blocked("alergia sem descrição", "Triagem__c", {"Marcacao__c": mP, "Refere_Alergias__c": True}, "alergias")
mSemTriagem, _ = create("Marcacao__c", {"Utente_Clinica__c": uP, "Data_Hora__c": iso(now + datetime.timedelta(days=2)), "Especialidade__c": "Cardiologia"})
blocked("consulta médica sem triagem", "Consulta__c", {"Marcacao__c": mSemTriagem}, "triagem")
blocked("nova marcação no passado", "Marcacao__c", {"Utente_Clinica__c": uP, "Data_Hora__c": iso(now - datetime.timedelta(days=1)), "Especialidade__c": "Medicina_Geral"}, "passado")
err = patch("Marcacao__c", mSemTriagem, {"Estado__c": "Cancelada"})
check("12. Regra: cancelar sem motivo", "Marcacao__c", "bloqueado", err, err and "motivo" in err)
blocked("SNS com 3 dígitos", "Utente_Clinica__c", {"Name": "TESTE SNS", "Numero_SNS__c": "123"}, "9 dígitos")
blocked("satisfação 7", "Seguimento__c", {"Utente_Clinica__c": uP, "Tipo__c": "Outro", "Data_Prevista__c": str(hoje), "Satisfacao__c": 7}, "1 a 5")
err = patch("Marcacao__c", mH, {"Estado__c": "Check_in"})
check("12. Regra: reabrir marcação concluída", "Marcacao__c", "bloqueado", err, err and "concluída" in err)

# ------------------------------------------------------------------ 13. List views e relatórios
lvs = q("SELECT Id, DeveloperName, SobjectType FROM ListView WHERE SobjectType IN ('Marcacao__c','Seguimento__c','Utente_Clinica__c','Triagem__c','Mensagem_WhatsApp__c','Consulta__c')")
for lv in lvs:
    r = api("GET", f"/sobjects/{lv['SobjectType']}/listviews/{lv['Id']}/results?limit=200")
    n = r.get("size") if isinstance(r, dict) else None
    check("13. List view", f"{lv['SobjectType']} · {lv['DeveloperName']}", "abre sem erro", f"{n} registos", n is not None)
reps = q("SELECT Id, DeveloperName, Name FROM Report WHERE FolderName = 'Clínica Mais Saúde'")
for rp in reps:
    r = api("GET", f"/analytics/reports/{rp['Id']}?includeDetails=false")
    try:
        total = r["factMap"]["T!T"]["aggregates"][0]["value"]
        grupos = [(g["label"], r["factMap"][g["key"] + "!T"]["aggregates"][0]["value"]) for g in r["groupingsDown"]["groupings"]]
        check("13. Relatório", rp["Name"], "executa", f"total {total}: {grupos}", True)
    except Exception:
        check("13. Relatório", rp["Name"], "executa", str(r)[:200], False)

# ------------------------------------------------------------------ resumo
ok = sum(1 for r in RES if r[4])
lines = [f"# Resultados dos testes na org (gerado por scripts/testar_org.py em {datetime.datetime.now():%d/%m/%Y %H:%M} hora de Lisboa)", "",
         f"**{ok} de {len(RES)} verificações passaram.**", "", "| # | Teste | Registo | Esperado | Obtido | OK |", "|---|---|---|---|---|---|"]
for i, (a, b, c_, d, e_) in enumerate(RES, 1):
    lines.append(f"| {i} | {a} | {b} | {c_} | {d.replace('|', '/')} | {'✅' if e_ else '❌'} |")
os.makedirs(f"{BASE}/docs", exist_ok=True)
open(f"{BASE}/docs/resultados_testes.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
json.dump(RES, open(f"{BASE}/docs/resultados_testes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\n{ok}/{len(RES)} verificações OK")
