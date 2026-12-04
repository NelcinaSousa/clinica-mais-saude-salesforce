#!/usr/bin/env python3
"""Pasta de relatórios, 8 relatórios e o dashboard 'Clínica Mais Saúde — Painel da Clínica'.
Uso: CMS_RUNNING_USER=<username da org> python3 scripts/gerar_relatorios.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_sf import w, e, NS

RUN_USER = os.environ.get("CMS_RUNNING_USER", "user@example.com")
F = "Clinica_Mais_Saude"
w(f"reports/{F}.reportFolder-meta.xml", f"<ReportFolder {NS}>\n    <name>Clínica Mais Saúde</name>\n</ReportFolder>")
w(f"dashboards/{F}_Dashboards.dashboardFolder-meta.xml", f"<DashboardFolder {NS}>\n    <name>Clínica Mais Saúde Dashboards</name>\n</DashboardFolder>")

UT = "CustomEntity$Utente_Clinica__c"
UT_MC = "CustomEntityCustomEntity$Utente_Clinica__c$Marcacao__c"
MC_TR = "CustomEntityCustomEntity$Marcacao__c$Triagem__c"
UT_SG = "CustomEntityCustomEntity$Utente_Clinica__c$Seguimento__c"
UT_WA = "CustomEntityCustomEntity$Utente_Clinica__c$Mensagem_WhatsApp__c"


# Nota: em tipos de relatório personalizados os campos escrevem-se Objeto$Campo (não Objeto.Campo).
# Triagem é "neta" (Utente > Marcação > Triagem): a Salesforce não cria tipo de relatório standard -> tipo de relatório personalizado
TR_COLS = ["Name", "Data_Hora__c", "Prioridade__c", "TA_Sistolica__c", "TA_Diastolica__c", "Glicemia_Capilar__c", "IMC__c",
           "Valores_Alterados__c", "Valores_Criticos__c", "Alertas_Triagem__c", "Resumo_Triagem__c", "Funcao__c", "Refere_Diabetes__c"]
w("reportTypes/Triagens_Clinica.reportType-meta.xml", f"""
<ReportType {NS}>
    <baseObject>Triagem__c</baseObject>
    <category>other</category>
    <deployed>true</deployed>
    <description>Triagens com sinais vitais e alertas (Clínica Mais Saúde).</description>
    <label>Triagens (Clínica Mais Saúde)</label>
    <sections>""" + "".join(f"""
        <columns>
            <checkedByDefault>true</checkedByDefault>
            <field>{c}</field>
            <table>Triagem__c</table>
        </columns>""" for c in TR_COLS) + """
        <masterLabel>Triagens</masterLabel>
    </sections>
</ReportType>""")
TRT = "Triagens_Clinica__c"


def report(api, name, rtype, columns, groups, filters=(), chart=None, desc=""):
    cols = "".join(f"\n    <columns>\n        <field>{c}</field>\n    </columns>" for c in columns)
    flt = ""
    if filters:
        flt = "\n    <filter>" + "".join(f"""
        <criteriaItems>
            <column>{c}</column>
            <isUnlocked>true</isUnlocked>
            <operator>{op}</operator>
            <value>{e(v)}</value>
        </criteriaItems>""" for c, op, v in filters) + "\n    </filter>"
    grp = "".join(f"""
    <groupingsDown>
        <dateGranularity>{gran}</dateGranularity>
        <field>{g}</field>
        <sortOrder>Asc</sortOrder>
    </groupingsDown>""" for g, gran in groups)
    ch = ""
    if chart:
        ch = f"""
    <chart>
        <backgroundColor1>#FFFFFF</backgroundColor1>
        <backgroundColor2>#FFFFFF</backgroundColor2>
        <backgroundFadeDir>Diagonal</backgroundFadeDir>
        <chartSummaries>
            <axisBinding>y</axisBinding>
            <column>RowCount</column>
        </chartSummaries>
        <chartType>{chart}</chartType>
        <enableHoverLabels>true</enableHoverLabels>
        <expandOthers>true</expandOthers>
        <groupingColumn>{groups[0][0]}</groupingColumn>
{'        <legendPosition>Right</legendPosition>' + chr(10) if chart == 'Donut' else ''}        <location>CHART_TOP</location>
        <showAxisLabels>true</showAxisLabels>
        <showPercentage>false</showPercentage>
        <showTotal>false</showTotal>
        <showValues>true</showValues>
        <size>Medium</size>
        <summaryAxisRange>Auto</summaryAxisRange>
        <textColor>#000000</textColor>
        <textSize>12</textSize>
        <titleColor>#000000</titleColor>
        <titleSize>18</titleSize>
    </chart>"""
    w(f"reports/{F}/{api}.report-meta.xml", f"""
<Report {NS}>{ch}{cols}
    <description>{e(desc)}</description>{flt}
    <format>Summary</format>{grp}
    <name>{e(name)}</name>
    <params>
        <name>co</name>
        <value>1</value>
    </params>
    <reportType>{rtype}</reportType>
    <scope>organization</scope>
    <showDetails>true</showDetails>
    <showGrandTotal>true</showGrandTotal>
    <showSubTotals>true</showSubTotals>
    <timeFrameFilter>
        <dateColumn>{'Triagem__c$Data_Hora__c' if rtype == TRT else 'CUST_CREATED_DATE'}</dateColumn>
        <interval>INTERVAL_CUSTOM</interval>
    </timeFrameFilter>
</Report>""")


report("Marcacoes_Por_Estado", "Marcações por estado", UT_MC, ["CHILD_NAME", "CUST_NAME", "Marcacao__c.Data_Hora__c", "Marcacao__c.Especialidade__c"],
       [("Marcacao__c.Estado__c", "Day")], [], "Donut", "Onde está cada marcação no circuito.")
report("Marcacoes_Por_Especialidade", "Marcações por especialidade", UT_MC, ["CHILD_NAME", "CUST_NAME", "Marcacao__c.Data_Hora__c", "Marcacao__c.Estado__c"],
       [("Marcacao__c.Especialidade__c", "Day")], [], "VerticalColumn")
report("Faltas_Por_Especialidade", "Faltas por especialidade", UT_MC, ["CHILD_NAME", "CUST_NAME", "Marcacao__c.Data_Hora__c"],
       [("Marcacao__c.Especialidade__c", "Day")], [("Marcacao__c.Estado__c", "equals", "Faltou")], "HorizontalBar")
SKIP_TR = os.environ.get("CMS_SKIP_TR") == "1"
if not SKIP_TR:
  report("Triagens_Valores_Alterados", "Triagens com valores alterados", TRT,
       ["Triagem__c$Name", "Triagem__c$Data_Hora__c", "Triagem__c$Alertas_Triagem__c", "Triagem__c$Resumo_Triagem__c"],
       [("Triagem__c$Prioridade__c", "None")], [("Triagem__c$Valores_Alterados__c", "equals", "1")])
report("Utentes_Com_Alerta", "Utentes com alerta clínico", UT, ["CUST_NAME", "Utente_Clinica__c.Numero_Processo__c", "Utente_Clinica__c.Motivo_Alerta__c",
                                                                 "Utente_Clinica__c.Ultima_TA__c", "Utente_Clinica__c.Ultima_Glicemia__c"],
       [("Utente_Clinica__c.Diabetes__c", "Day")], [("Utente_Clinica__c.Alerta_Clinico__c", "equals", "1")])
report("Utentes_Diabeticos", "Utentes diabéticos", UT, ["CUST_NAME", "Utente_Clinica__c.Ultima_Glicemia__c", "Utente_Clinica__c.Data_Ultima_Triagem__c"],
       [("Utente_Clinica__c.Tipo_Diabetes__c", "Day")], [("Utente_Clinica__c.Diabetes__c", "equals", "1")], "Donut")
report("Seguimentos_Pendentes", "Seguimentos pendentes", UT_SG, ["CHILD_NAME", "CUST_NAME", "Seguimento__c.Data_Prevista__c", "Seguimento__c.Em_Atraso__c"],
       [("Seguimento__c.Tipo__c", "Day")], [("Seguimento__c.Estado__c", "equals", "Pendente")], "HorizontalBar")
report("Pos_Atendimento_Adesao", "Pós-atendimento: adesão à terapêutica", UT_SG,
       ["CHILD_NAME", "CUST_NAME", "Seguimento__c.Satisfacao__c", "Seguimento__c.Evolucao__c"],
       [("Seguimento__c.Adesao_Terapeutica__c", "Day")], [("Seguimento__c.Estado__c", "equals", "Realizado")], "Donut")
report("Mensagens_WhatsApp_Por_Estado", "Mensagens WhatsApp por estado", UT_WA,
       ["CHILD_NAME", "CUST_NAME", "Mensagem_WhatsApp__c.Tipo__c", "Mensagem_WhatsApp__c.Resposta__c"],
       [("Mensagem_WhatsApp__c.Estado__c", "Day")], [], "Donut")


def comp(report, title, ctype, header):
    chart = ""
    if ctype in ("Donut", "Column", "Bar"):
        chart = "\n            <autoselectColumnsFromReport>true</autoselectColumnsFromReport>\n            <chartAxisRange>Auto</chartAxisRange>"
    extra = ""
    if ctype in ("Table", "Metric"):
        extra = ("\n            <autoselectColumnsFromReport>true</autoselectColumnsFromReport>" if ctype == "Table" else "") + \
            "\n            <indicatorHighColor>#54C254</indicatorHighColor>\n            <indicatorLowColor>#C25454</indicatorLowColor>\n            <indicatorMiddleColor>#C2C254</indicatorMiddleColor>"
    return f"""
        <components>{chart}{extra}
            <componentType>{ctype}</componentType>
            <displayUnits>Integer</displayUnits>
            <header>{e(header)}</header>
            <report>{F}/{report}</report>
{'            <showValues>true</showValues>' + chr(10) + '            <sortBy>RowLabelAscending</sortBy>' + chr(10) if ctype in ('Donut', 'Column', 'Bar') else ''}            <title>{e(title)}</title>
        </components>"""


left = comp("Marcacoes_Por_Estado", "Marcações por estado", "Donut", "Agenda") + comp("Faltas_Por_Especialidade", "Faltas por especialidade", "Bar", "Faltas")
middle = (comp("Seguimentos_Pendentes", "Seguimentos pendentes", "Metric", "Pós-atendimento") +
          comp("Marcacoes_Por_Especialidade", "Marcações por especialidade", "Column", "Especialidades") +
          comp("Mensagens_WhatsApp_Por_Estado", "WhatsApp (simulado)", "Donut", "Mensagens"))
right = comp("Utentes_Com_Alerta", "Utentes com alerta clínico", "Table", "Alertas") + ("" if SKIP_TR else comp("Triagens_Valores_Alterados", "Triagens com valores alterados", "Table", "Triagem"))
w(f"dashboards/{F}_Dashboards/Painel_Clinica_Mais_Saude.dashboard-meta.xml", f"""
<Dashboard {NS}>
    <backgroundEndColor>#FFFFFF</backgroundEndColor>
    <backgroundFadeDirection>Diagonal</backgroundFadeDirection>
    <backgroundStartColor>#FFFFFF</backgroundStartColor>
    <dashboardType>SpecifiedUser</dashboardType>
    <description>Agenda, faltas, alertas da triagem, pós-atendimento e WhatsApp simulado (dados fictícios).</description>
    <isGridLayout>false</isGridLayout>
    <leftSection>
        <columnSize>Medium</columnSize>{left}
    </leftSection>
    <middleSection>
        <columnSize>Medium</columnSize>{middle}
    </middleSection>
    <rightSection>
        <columnSize>Medium</columnSize>{right}
    </rightSection>
    <runningUser>{RUN_USER}</runningUser>
    <textColor>#000000</textColor>
    <title>Clínica Mais Saúde — Painel da Clínica</title>
    <titleColor>#0D47A1</titleColor>
    <titleSize>12</titleSize>
</Dashboard>""")
print("Relatórios e dashboard gerados (runningUser =", RUN_USER + ")")
