#!/usr/bin/env python3
"""Biblioteca comum: funções que escrevem metadados Salesforce (formato source / SFDX).
Reutiliza as convenções e correções aprendidas no projeto CuidaMais UCC:
 - campos fórmula checkbox SEM <defaultValue> (erro no 1.º deploy do CuidaMais);
 - elementos XML ordenados (sequência do XSD / alfabética após fullName);
 - nomes API sem acentos, rótulos em pt-PT."""
import os, glob
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

API = "62.0"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default"))
NS = 'xmlns="http://soap.sforce.com/2006/04/metadata"'
HDR = '<?xml version="1.0" encoding="UTF-8"?>\n'


def w(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(HDR + content.strip() + "\n")


def e(s):
    return escape(str(s))


# ---------------------------------------------------------------- objetos
def obj(api, label, plural, name_label, name_type="Text", fmt=None, sharing="ReadWrite", desc="",
        flexipage=None, compact=None):
    nf = f"<label>{e(name_label)}</label><trackHistory>false</trackHistory><type>{name_type}</type>"
    if name_type == "AutoNumber":
        nf = f"<displayFormat>{fmt}</displayFormat>" + nf.replace("<trackHistory>", "<startingNumber>1</startingNumber><trackHistory>", 1)
    overrides = ""
    if flexipage:  # página de registo Lightning personalizada como padrão da org (desktop)
        overrides = f"""
    <actionOverrides>
        <actionName>View</actionName>
        <content>{flexipage}</content>
        <formFactor>Large</formFactor>
        <skipRecordTypeSelect>false</skipRecordTypeSelect>
        <type>Flexipage</type>
    </actionOverrides>"""
    cl = f"\n    <compactLayoutAssignment>{compact}</compactLayoutAssignment>" if compact else ""
    ext = "ControlledByParent" if sharing == "ControlledByParent" else "Private"
    w(f"objects/{api}/{api}.object-meta.xml", f"""
<CustomObject {NS}>{overrides}{cl}
    <deploymentStatus>Deployed</deploymentStatus>
    <description>{e(desc)}</description>
    <enableActivities>true</enableActivities>
    <enableBulkApi>true</enableBulkApi>
    <enableFeeds>false</enableFeeds>
    <enableHistory>true</enableHistory>
    <enableReports>true</enableReports>
    <enableSearch>true</enableSearch>
    <enableSharing>true</enableSharing>
    <enableStreamingApi>true</enableStreamingApi>
    <externalSharingModel>{ext}</externalSharingModel>
    <label>{e(label)}</label>
    <nameField>
        {nf}
    </nameField>
    <pluralLabel>{e(plural)}</pluralLabel>
    <sharingModel>{sharing}</sharingModel>
    <visibility>Public</visibility>
</CustomObject>""")


FIELDS = {}  # objeto -> lista de (api, tipo) para os permission sets
# tipo: edit | req (obrigatório: não entra em fieldPermissions) | md (master-detail) | ro (fórmula/roll-up)


def field(o, api, label, body, kind="edit", help_text=None, desc=None):
    FIELDS.setdefault(o, []).append((api, kind))
    extra = ""
    if desc:
        extra += f"\n    <description>{e(desc)}</description>"
    if help_text:
        extra += f"\n    <inlineHelpText>{e(help_text)}</inlineHelpText>"
    w(f"objects/{o}/fields/{api}.field-meta.xml", f"""
<CustomField {NS}>
    <fullName>{api}</fullName>{extra}
    <label>{e(label)}</label>
{body}
</CustomField>""")


def text(o, api, label, length=80, required=False, unique=False, external=False, **kw):
    body = ""
    if external:
        body += "    <externalId>true</externalId>\n"
    body += f"    <length>{length}</length>\n    <required>{str(required).lower()}</required>\n    <trackHistory>false</trackHistory>\n    <type>Text</type>\n    <unique>{str(unique).lower()}</unique>"
    field(o, api, label, body, "req" if required else "edit", **kw)


def longtext(o, api, label, length=32768, lines=5, **kw):
    field(o, api, label, f"    <length>{length}</length>\n    <trackHistory>false</trackHistory>\n    <type>LongTextArea</type>\n    <visibleLines>{lines}</visibleLines>", **kw)


def textarea(o, api, label, **kw):
    field(o, api, label, "    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>TextArea</type>", **kw)


def date(o, api, label, required=False, typ="Date", track=False, **kw):
    field(o, api, label, f"    <required>{str(required).lower()}</required>\n    <trackHistory>{str(track).lower()}</trackHistory>\n    <type>{typ}</type>", "req" if required else "edit", **kw)


def number(o, api, label, precision=3, scale=0, **kw):
    field(o, api, label, f"    <precision>{precision}</precision>\n    <required>false</required>\n    <scale>{scale}</scale>\n    <trackHistory>false</trackHistory>\n    <type>Number</type>\n    <unique>false</unique>", **kw)


def checkbox(o, api, label, track=False, **kw):
    field(o, api, label, f"    <defaultValue>false</defaultValue>\n    <trackHistory>{str(track).lower()}</trackHistory>\n    <type>Checkbox</type>", **kw)


def phone(o, api, label, **kw):
    field(o, api, label, "    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>Phone</type>", **kw)


def email(o, api, label, **kw):
    field(o, api, label, "    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>Email</type>\n    <unique>false</unique>", **kw)


def picklist(o, api, label, values, required=False, default=None, track=False, **kw):
    vals = ""
    for v, l in values:
        vals += f"""
            <value>
                <fullName>{e(v)}</fullName>
                <default>{'true' if v == default else 'false'}</default>
                <label>{e(l)}</label>
            </value>"""
    body = f"""    <required>{str(required).lower()}</required>
    <trackHistory>{str(track).lower()}</trackHistory>
    <type>Picklist</type>
    <valueSet>
        <restricted>true</restricted>
        <valueSetDefinition>
            <sorted>false</sorted>{vals}
        </valueSetDefinition>
    </valueSet>"""
    field(o, api, label, body, "req" if required else "edit", **kw)


def lookup(o, api, label, target, rel, rel_label=None, required=False, **kw):
    rl = f"\n    <relationshipLabel>{e(rel_label)}</relationshipLabel>" if rel_label else ""
    dc = "Restrict" if required else "SetNull"
    field(o, api, label, f"""    <deleteConstraint>{dc}</deleteConstraint>
    <referenceTo>{target}</referenceTo>{rl}
    <relationshipName>{rel}</relationshipName>
    <required>{str(required).lower()}</required>
    <trackHistory>false</trackHistory>
    <type>Lookup</type>""", "req" if required else "edit", **kw)


def lookup_user(o, api, label, rel, **kw):
    lookup(o, api, label, "User", rel, **kw)


def master_detail(o, api, label, parent, rel_label, rel_name, **kw):
    field(o, api, label, f"""    <referenceTo>{parent}</referenceTo>
    <relationshipLabel>{e(rel_label)}</relationshipLabel>
    <relationshipName>{rel_name}</relationshipName>
    <relationshipOrder>0</relationshipOrder>
    <reparentableMasterDetail>false</reparentableMasterDetail>
    <trackTrending>false</trackTrending>
    <type>MasterDetail</type>
    <writeRequiresMasterRead>false</writeRequiresMasterRead>""", "md", **kw)


def formula(o, api, label, expr, rtype="Number", precision=18, scale=0, **kw):
    if rtype in ("Number", "Percent"):
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsBlank</formulaTreatBlanksAs>\n    <precision>{precision}</precision>\n    <scale>{scale}</scale>\n"
    elif rtype in ("Text", "Date"):
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsBlank</formulaTreatBlanksAs>\n"
    else:  # Checkbox: NUNCA usar <defaultValue> num campo fórmula
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsZero</formulaTreatBlanksAs>\n"
    body += f"    <trackTrending>false</trackTrending>\n    <type>{rtype}</type>"
    if rtype == "Text":
        body += "\n    <unique>false</unique>"
    field(o, api, label, body, "ro", **kw)


def rollup(o, api, label, child, fk, op, summarized=None, filters=None, **kw):
    body = ""
    if summarized:
        body += f"    <summarizedField>{child}.{summarized}</summarizedField>\n"
    for f_, op_, v in (filters or []):
        body += f"    <summaryFilterItems>\n        <field>{child}.{f_}</field>\n        <operation>{op_}</operation>\n        <value>{e(v)}</value>\n    </summaryFilterItems>\n"
    body += f"    <summaryForeignKey>{child}.{fk}</summaryForeignKey>\n    <summaryOperation>{op}</summaryOperation>\n    <trackTrending>false</trackTrending>\n    <type>Summary</type>"
    field(o, api, label, body, "ro", **kw)


def vrule(o, name, desc, formula_, msg, field_=None):
    ef = f"\n    <errorDisplayField>{field_}</errorDisplayField>" if field_ else ""
    w(f"objects/{o}/validationRules/{name}.validationRule-meta.xml", f"""
<ValidationRule {NS}>
    <fullName>{name}</fullName>
    <active>true</active>
    <description>{e(desc)}</description>
    <errorConditionFormula>{e(formula_)}</errorConditionFormula>{ef}
    <errorMessage>{e(msg)}</errorMessage>
</ValidationRule>""")


def listview(o, name, label, columns, filters=(), scope="Everything", logic=None):
    cols = "".join(f"\n    <columns>{c}</columns>" for c in columns)
    fl = f"\n    <booleanFilter>{logic}</booleanFilter>" if logic else ""
    fil = "".join(f"\n    <filters>\n        <field>{f_}</field>\n        <operation>{op}</operation>\n        <value>{e(v)}</value>\n    </filters>" for f_, op, v in filters)
    w(f"objects/{o}/listViews/{name}.listView-meta.xml", f"""
<ListView {NS}>
    <fullName>{name}</fullName>{fl}{cols}
    <filterScope>{scope}</filterScope>{fil}
    <label>{e(label)}</label>
</ListView>""")


def compact_layout(o, name, label, fields):
    fs = "".join(f"\n    <fields>{f}</fields>" for f in fields)
    w(f"objects/{o}/compactLayouts/{name}.compactLayout-meta.xml", f"""
<CompactLayout {NS}>
    <fullName>{name}</fullName>{fs}
    <label>{e(label)}</label>
</CompactLayout>""")


def sort_field_files():
    """A Metadata API valida a ordem dos elementos (sequência do XSD, alfabética após fullName)."""
    ET.register_namespace("", "http://soap.sforce.com/2006/04/metadata")
    _NS = "{http://soap.sforce.com/2006/04/metadata}"
    for path in glob.glob(os.path.join(ROOT, "objects", "*", "fields", "*.field-meta.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        kids = list(root)
        for k in kids:
            root.remove(k)
        kids.sort(key=lambda el: (el.tag != _NS + "fullName", el.tag.replace(_NS, "")))
        for k in kids:
            root.append(k)
        ET.indent(tree, space="    ")
        with open(path, "w", encoding="utf-8") as f:
            f.write(HDR + ET.tostring(root, encoding="unicode") + "\n")
