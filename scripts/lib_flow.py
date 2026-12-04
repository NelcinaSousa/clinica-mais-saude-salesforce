#!/usr/bin/env python3
"""Funções para escrever Flows em XML (formato source). Base: gerador do CuidaMais UCC (testado em org real),
mais before-save (atribuições), Get Records, atualizações com filtros e fluxos agendados com vários filtros."""
import os
from xml.sax.saxutils import escape as e
from xml.dom import minidom

API = "62.0"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default", "flows"))
os.makedirs(ROOT, exist_ok=True)
EMAIL_ALERTAS = "alertas@example.com"


def val(v):
    if isinstance(v, bool):
        return f"<booleanValue>{str(v).lower()}</booleanValue>"
    if isinstance(v, (int, float)):
        return f"<numberValue>{v}</numberValue>"
    if isinstance(v, str) and v.startswith("@"):
        return f"<elementReference>{v[1:]}</elementReference>"
    return f"<stringValue>{e(v)}</stringValue>"


def conn(target, tag="connector"):
    return f"<{tag}><targetReference>{target}</targetReference></{tag}>" if target else ""


def head(name, label):
    return f"<name>{name}</name><label>{e(label)}</label><locationX>0</locationX><locationY>0</locationY>"


def assigns(d):
    return "".join(f"<inputAssignments><field>{k}</field><value>{val(v)}</value></inputAssignments>" for k, v in d.items())


def filters(conds):
    return "".join(f"<filters><field>{f_}</field><operator>{op}</operator><value>{val(v)}</value></filters>" for f_, op, v in conds)


def create(name, label, obj, fields, nxt=None, fault=None):
    return (f"<recordCreates>{head(name, label)}{conn(nxt)}{conn(fault, 'faultConnector')}"
            f"{assigns(fields)}<object>{obj}</object><storeOutputAutomatically>true</storeOutputAutomatically></recordCreates>")


def update(name, label, obj, id_ref, fields, nxt=None, fault=None, extra=None, logic="and"):
    """extra: condições adicionais (ex.: só atualiza se o Estado atual for X ou Y). logic usa índices: 1 = Id."""
    conds = [("Id", "EqualTo", id_ref)] + (extra or [])
    return (f"<recordUpdates>{head(name, label)}{conn(nxt)}{conn(fault, 'faultConnector')}<filterLogic>{logic}</filterLogic>"
            f"{filters(conds)}{assigns(fields)}<object>{obj}</object></recordUpdates>")


def update_record(name, label, fields, nxt=None):
    """Atualiza o próprio registo que disparou um fluxo agendado ($Record)."""
    return (f"<recordUpdates>{head(name, label)}{conn(nxt)}{assigns(fields)}"
            f"<inputReference>$Record</inputReference></recordUpdates>")


def lookup1(name, label, obj, conds, sort_field=None, desc=True, nxt=None):
    s = f"<sortField>{sort_field}</sortField><sortOrder>{'Desc' if desc else 'Asc'}</sortOrder>" if sort_field else ""
    return (f"<recordLookups>{head(name, label)}<assignNullValuesIfNoRecordsFound>false</assignNullValuesIfNoRecordsFound>{conn(nxt)}"
            f"<filterLogic>and</filterLogic>{filters(conds)}<getFirstRecordOnly>true</getFirstRecordOnly><object>{obj}</object>"
            f"{s}<storeOutputAutomatically>true</storeOutputAutomatically></recordLookups>")


def assignment(name, label, items, nxt=None):
    it = "".join(f"<assignmentItems><assignToReference>{k}</assignToReference><operator>Assign</operator><value>{val(v)}</value></assignmentItems>"
                 for k, v in items.items())
    return f"<assignments>{head(name, label)}{it}{conn(nxt)}</assignments>"


def decision(name, label, rules, default=None, default_label="Não"):
    """rules: (nome, rótulo, condições [(esq, operador, valor)], destino[, lógica])"""
    r = ""
    for rule in rules:
        rname, rlabel, conds, target = rule[:4]
        logic = rule[4] if len(rule) > 4 else "and"
        c = "".join(f"<conditions><leftValueReference>{l}</leftValueReference><operator>{op}</operator>"
                    f"<rightValue>{val(v)}</rightValue></conditions>" for l, op, v in conds)
        r += f"<rules><name>{rname}</name><conditionLogic>{logic}</conditionLogic>{c}{conn(target)}<label>{e(rlabel)}</label></rules>"
    return f"<decisions>{head(name, label)}{conn(default, 'defaultConnector')}<defaultConnectorLabel>{e(default_label)}</defaultConnectorLabel>{r}</decisions>"


def formula(name, dtype, expr, scale=None):
    sc = f"<scale>{scale}</scale>" if scale is not None else ""
    return f"<formulas><name>{name}</name><dataType>{dtype}</dataType><expression>{e(expr)}</expression>{sc}</formulas>"


def template(name, txt):
    return f"<textTemplates><name>{name}</name><isViewedAsPlainText>true</isViewedAsPlainText><text>{e(txt)}</text></textTemplates>"


def var(name, dtype="String", is_input=False, default=None):
    d = f"<value>{val(default)}</value>" if default is not None else ""
    return (f"<variables><name>{name}</name><dataType>{dtype}</dataType><isCollection>false</isCollection>"
            f"<isInput>{str(is_input).lower()}</isInput><isOutput>false</isOutput>{d}</variables>")


def task(name, label, subject, what, owner, due, desc_ref=None, nxt=None, priority="High"):
    f = {"Subject": subject, "WhatId": what, "OwnerId": owner, "ActivityDate": due, "Priority": priority, "Status": "Not Started"}
    if desc_ref:
        f["Description"] = desc_ref
    return create(name, label, "Task", f, nxt)


def email_action(name, label, subject_ref, body_ref, to_ref="varEmailAlertas", nxt=None):
    return ("<actionCalls>" + head(name, label) + "<actionName>emailSimple</actionName><actionType>emailSimple</actionType>" + conn(nxt) +
            "<flowTransactionModel>CurrentTransaction</flowTransactionModel>"
            f"<inputParameters><name>emailAddresses</name><value><elementReference>{to_ref}</elementReference></value></inputParameters>"
            f"<inputParameters><name>emailSubject</name><value><elementReference>{subject_ref}</elementReference></value></inputParameters>"
            f"<inputParameters><name>emailBody</name><value><elementReference>{body_ref}</elementReference></value></inputParameters>"
            "</actionCalls>")


PMV = ("<processMetadataValues><name>BuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>"
       "<processMetadataValues><name>CanvasMode</name><value><stringValue>AUTO_LAYOUT_CANVAS</stringValue></value></processMetadataValues>"
       "<processMetadataValues><name>OriginBuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>")

ORDER = ["actionCalls", "apiVersion", "assignments", "decisions", "description", "dynamicChoiceSets", "environments", "formulas",
         "interviewLabel", "label", "processMetadataValues", "processType", "recordCreates", "recordLookups", "recordUpdates",
         "screens", "start", "status", "textTemplates", "variables"]
CREATED = []


def flow(api_name, label, desc, process_type, start, parts):
    fixed = {
        "apiVersion": [f"<apiVersion>{API}</apiVersion>"],
        "description": [f"<description>{e(desc)}</description>"],
        "environments": ["<environments>Default</environments>"],
        "interviewLabel": [f"<interviewLabel>{e(label)} {{!$Flow.CurrentDateTime}}</interviewLabel>"],
        "label": [f"<label>{e(label)}</label>"],
        "processMetadataValues": [PMV],
        "processType": [f"<processType>{process_type}</processType>"],
        "start": [start],
        "status": ["<status>Active</status>"],
    }
    unknown = set(parts) - set(ORDER)
    assert not unknown, unknown
    body = "".join(chunk for tag in ORDER for chunk in fixed.get(tag, []) + parts.get(tag, []))
    doc = (f'<?xml version="1.0" encoding="UTF-8"?>\n<Flow xmlns="http://soap.sforce.com/2006/04/metadata" '
           f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">{body}</Flow>')
    pretty = minidom.parseString(doc.encode("utf-8")).toprettyxml(indent="    ", encoding="UTF-8").decode("utf-8")
    pretty = "\n".join(l for l in pretty.splitlines() if l.strip())
    with open(os.path.join(ROOT, f"{api_name}.flow-meta.xml"), "w", encoding="utf-8") as fh:
        fh.write(pretty + "\n")
    CREATED.append((api_name, label))


def rt_start(obj, first, trigger="Create", conds=None, logic="and", before=False):
    filt = ""
    if conds:
        filt = f"<filterLogic>{logic}</filterLogic>" + filters(conds)
    tt = "RecordBeforeSave" if before else "RecordAfterSave"
    return (f"<start><locationX>0</locationX><locationY>0</locationY>{conn(first)}{filt}<object>{obj}</object>"
            f"<recordTriggerType>{trigger}</recordTriggerType><triggerType>{tt}</triggerType></start>")


def sched_start(obj, first, conds, time, logic="and", start_date="2026-12-02"):
    return (f"<start><locationX>0</locationX><locationY>0</locationY>{conn(first)}<filterLogic>{logic}</filterLogic>"
            f"{filters(conds)}<object>{obj}</object><schedule><frequency>Daily</frequency><startDate>{start_date}</startDate>"
            f"<startTime>{time}</startTime></schedule><triggerType>Scheduled</triggerType></start>")


# ---- ecrãs
# Nota: campos Boolean de ecrã têm de ter isRequired=true (a Metadata API recusa false).
def sfield(name, label, ftype, dtype=None, required=False, choices=None, default=None, scale=None):
    s = f"<fields><name>{name}</name>"
    if choices:
        s += f"<choiceReferences>{choices}</choiceReferences>"
    if dtype:
        s += f"<dataType>{dtype}</dataType>"
    if default is not None:
        s += f"<defaultValue>{val(default)}</defaultValue>"
    s += f"<fieldText>{e(label)}</fieldText><fieldType>{ftype}</fieldType>"
    if ftype != "DisplayText":
        s += f"<isRequired>{str(required).lower()}</isRequired>"
    if scale is not None:
        s += f"<scale>{scale}</scale>"
    return s + "</fields>"


def screen(name, label, fields, nxt=None, allow_back=False):
    return (f"<screens>{head(name, label)}<allowBack>{str(allow_back).lower()}</allowBack><allowFinish>true</allowFinish>"
            f"<allowPause>false</allowPause>{conn(nxt)}{''.join(fields)}<showFooter>true</showFooter><showHeader>true</showHeader></screens>")


def pcs(name, obj, field_):
    return (f"<dynamicChoiceSets><name>{name}</name><dataType>Picklist</dataType><displayField xsi:nil=\"true\"/>"
            f"<object xsi:nil=\"true\"/><picklistField>{field_}</picklistField><picklistObject>{obj}</picklistObject></dynamicChoiceSets>")
