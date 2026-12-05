# Clínica Mais Saúde — Circuito do utente numa clínica em Salesforce

App Lightning que cobre o percurso completo do utente numa clínica de ambulatório — marcação, check-in, triagem, consulta médica e pós-atendimento — com **14 fluxos declarativos**, **25 regras de validação**, **3 permission sets**, **9 relatórios** e **1 dashboard**. **56 de 56 verificações de ponta a ponta foram aprovadas.** Sem código Apex.

**Autora:** [Gardênia Sousa](https://www.linkedin.com/in/gardenia-sousa-0002203ba/) · Salesforce Administrator Júnior · Licenciada em Biologia · Estudante de Enfermagem (3.º ano)

Portefólio visual: [Canva](https://www.canva.com/d/oWj1_QgfkvINkCM) · Projeto irmão: [CuidaMais UCC](https://github.com/NelcinaSousa/cuidamais-ucc-salesforce)

> **Todos os dados deste projeto são fictícios.** Nomes, números SNS (900000101…) e telemóveis foram inventados. O **WhatsApp é simulado**: nenhuma mensagem sai da org. Os dados de saúde são categoria especial no **RGPD** (art. 9.º); ver a [secção sobre proteção de dados](#proteção-de-dados-rgpd).

Implementado e testado numa Trailhead Playground (1 de dezembro de 2026).

**Novo: agente de IA com Agentforce.** O «Assistente Clínica Mais Saúde» responde a perguntas frequentes e marca consultas através de um Flow. Ver a [secção Agentforce](#agentforce--assistente-clínica-mais-saúde).

---

## Contexto

Numa clínica de ambulatório (Medicina Geral e Familiar, especialidades e enfermagem), o utente passa por várias mãos: **secretariado → auxiliar → enfermeiro → médico → pós-atendimento**.

| Problema | Consequência |
|---|---|
| A triagem fica em papel ou noutro sistema | O médico não vê de imediato que o utente é diabético, tem a glicemia alta ou é alérgico |
| A passagem entre profissionais é verbal | Utentes esquecidos na sala de espera; sem medição do tempo de espera |
| Faltas e cancelamentos só se descobrem no dia | Vagas perdidas; sem lembretes |
| Depois da consulta, ninguém contacta o utente | Má adesão à terapêutica, sem medir satisfação; diabéticos sem reavaliação programada |
| Sem dados de gestão | Não se sabe onde há mais faltas, quantos utentes estão sinalizados, quantos seguimentos estão em atraso |

O projeto cria um processo clínico por utente, um circuito com estados e tarefas, alerta clínico visível para a equipa, pós-atendimento automático e relatórios de gestão — tudo de forma declarativa (*clicks, not code*).

---

## Modelo de dados

Seis objetos personalizados, com master-detail em dois níveis (Utente → Marcação → Triagem / Consulta).

![Modelo de dados](images/modelo-de-dados.png)

```mermaid
erDiagram
    UTENTE_CLINICA ||--o{ MARCACAO : "master-detail"
    MARCACAO ||--o{ TRIAGEM : "master-detail"
    MARCACAO ||--o{ CONSULTA : "master-detail"
    UTENTE_CLINICA ||--o{ SEGUIMENTO : "master-detail"
    UTENTE_CLINICA ||--o{ MENSAGEM_WHATSAPP : "master-detail"
    CONSULTA ||--o{ SEGUIMENTO : "lookup"
    TRIAGEM ||--o{ CONSULTA : "lookup"
    MARCACAO ||--o{ MENSAGEM_WHATSAPP : "lookup"
    UTENTE_CLINICA {
        Text Numero_Processo__c
        Checkbox Diabetes_HTA_Alergias
        Checkbox Alerta_Clinico
        Text Motivo_Alerta
        Text Ultima_TA
        Number Ultima_Glicemia
    }
    MARCACAO {
        DateTime Data_Hora
        Picklist Especialidade
        Picklist Estado
        Picklist Prioridade
    }
    TRIAGEM {
        Number TA_Glicemia_Peso_Altura
        Formula IMC
        Formula Valores_Alterados
        Formula Alertas_Triagem
    }
    CONSULTA {
        Text Diagnostico
        LongText Plano_Prescricao
        Formula Valores_da_Triagem
    }
    SEGUIMENTO {
        Picklist Tipo_Estado
        Number Satisfacao
        Picklist Adesao
    }
    MENSAGEM_WHATSAPP {
        Picklist Tipo_Estado
        LongText Texto
        Text Resposta
    }
```

| Objeto (API) | Rótulo | Relação | Campos e lógicas de destaque |
|---|---|---|---|
| `Utente_Clinica__c` | Utente (processo clínico) | — | N.º de processo (ID externo), SNS, telemóvel, consentimentos RGPD e WhatsApp, **Diabetes / Tipo**, **Hipertensão**, **Alergias**, **Anticoagulado**, **Alerta Clínico Ativo** e motivo, última TA / glicemia / IMC, fórmula de condições crónicas, *roll-ups* de marcações, faltas e seguimentos pendentes |
| `Marcacao__c` | Marcação (`MC-0000`) | master-detail → Utente | Data/hora, especialidade, tipo, profissional, **Estado** (9 passos), prioridade, horas do circuito, *Tempo de Espera (min)*, alertas do utente (fórmulas *cross-object*), n.º de triagens (*roll-up*) |
| `Triagem__c` | Triagem (`TR-0000`) | master-detail → Marcação; lookup → Utente | TA, frequência cardíaca, glicemia, peso, altura, **IMC**, temperatura, SpO2, dor 0–10, condições referidas; fórmulas de TA elevada/muito elevada, glicemia alterada/crítica, saturação baixa, febre, **Valores Alterados**, **Valores Críticos**, resumo e **Alertas da Triagem** |
| `Consulta__c` | Consulta (`CO-0000`) | master-detail → Marcação; lookups → Utente e Triagem | Médico, anamnese, exame, diagnóstico, plano, prescrição, **notas confidenciais**, *Reavaliar em (dias)*; fórmulas com valores e alertas da triagem |
| `Seguimento__c` | Seguimento (`SG-0000`) | master-detail → Utente; lookup → Consulta | Tipo (48 h, reavaliação da diabetes, reavaliação, resultados), datas, estado, canal, evolução, adesão, **satisfação 1–5**, nova marcação, *Em Atraso* |
| `Mensagem_WhatsApp__c` | Mensagem WhatsApp (`WA-0000`), **simulada** | master-detail → Utente; lookup → Marcação | Tipo (confirmação, lembrete, pós-atendimento), texto, telemóvel, estado (Pendente / Enviada / Respondida / Erro), resposta, ação automática |

---

## Automações (14 Flows)

| # | Fluxo | Tipo | O que faz |
|---|---|---|---|
| 00a | `CMS_00a_Marcacao_Registar_Horas` | Record-triggered **before save** | Regista a hora de check-in e as horas de início e fim da consulta. |
| 00b | `CMS_00b_Triagem_Ligar_Utente` | Before save | Liga a triagem ao utente (a partir da marcação) e a quem a realizou. |
| 00c | `CMS_00c_Consulta_Ligar_Triagem` | Before save + Get Records | Liga a consulta à triagem mais recente, ao utente, ao médico e à queixa. |
| 00d | `CMS_00d_WhatsApp_Simular_Envio` | Before save | Simula o envio: Pendente → Enviada (ou Erro, sem telemóvel); com resposta → Respondida e ação automática. **Nenhuma mensagem sai da org.** |
| 01 | `CMS_01_Marcacao_Passagem_Entre_Equipas` | After save (update) | Check-in → tarefa para a Enfermagem; Aguarda médico → tarefa para o Médico (High e «ALERTA CLÍNICO» se sinalizado); Faltou → tarefa para o Secretariado. |
| 02 | `CMS_02_Marcacao_WhatsApp_Confirmacao` | After save (create) | Cria mensagem de confirmação com pedido CONFIRMO / CANCELAR (só com consentimento). |
| 03 | `CMS_03_Triagem_Sinalizar_Alertas` | After save (create) | Atualiza condições e últimos valores no processo clínico; liga ou desliga o **Alerta Clínico**; a marcação passa a *Aguarda médico* com prioridade; valores críticos → tarefa URGENTE e **e-mail**. |
| 04 | `CMS_04_Consulta_Inicio` | After save (create) | A marcação passa a *Em consulta*. |
| 05 | `CMS_05_Consulta_Concluida_Pos_Atendimento` | After save (update) | Conclui a marcação; cria seguimento às 48 h e tarefa; **diabético → reavaliação aos 90 dias**; WhatsApp pós-atendimento (simulado). |
| 06 | `CMS_06_Seguimento_Resultado` | After save (update) | Consoante o resultado (nova marcação, sem resposta, insatisfação, piorou ou adesão fraca), cria as tarefas certas. |
| 07 | `CMS_07_WhatsApp_Resposta_Utente` | After save (update) | A resposta CONFIRMO confirma a marcação; CANCELAR cancela-a com motivo. |
| 08 | `CMS_08_Agendado_Lembrete_Vespera` | Schedule-triggered (18:00) | Lembrete da véspera por WhatsApp simulado ou tarefa para telefonar; marca *Lembrete Enviado*. |
| 09 | `CMS_09_Agendado_Registar_Faltas` | Schedule-triggered (21:00) | Marcações *Agendadas* ou *Confirmadas* de hoje passam a *Faltou*. |
| 10 | `CMS_10_Triagem_Rapida` | Screen Flow (Quick Action) | Ecrã único de triagem, com condições conhecidas e *fault path*. |

![Arquitetura](images/arquitetura.png)

![Circuito da marcação](images/circuito-da-marcacao.png)

![Triagem e alerta clínico](images/triagem-alerta.png)

![Pós-atendimento](images/pos-atendimento.png)

![WhatsApp simulado](images/whatsapp-simulado.png)

**Alerta clínico (exemplo central):** o enfermeiro regista uma triagem com TA 150/95, glicemia 245 mg/dL e diabetes referida. As fórmulas calculam os alertas; o CMS 03 grava o alerta no processo clínico e sobe a prioridade da marcação; as páginas Lightning mostram um aviso vermelho (visibilidade condicional) e os compact layouts põem os valores no painel de destaques; o CMS 00c liga a consulta à triagem para o médico ver os valores no topo.

**WhatsApp simulado:** o canal real exigiria Salesforce Digital Engagement ou a WhatsApp Business API (Meta), indisponíveis numa Playground. Os fluxos geram o texto em pt-PT; o CMS 00d faz de «gateway» dentro da org; a resposta escrita à mão atualiza a marcação (CMS 07). Numa implementação real, a lógica dos fluxos mantém-se e troca-se a criação do registo pela ação de envio da plataforma.

O destinatário do e-mail de valores críticos é o valor de demonstração `alertas@example.com` — altere-o no Flow Builder após a instalação.

**25 regras de validação**, entre as quais: intervalos plausíveis de sinais vitais (TA, frequência cardíaca, glicemia, temperatura, SpO2, peso, altura, dor 0–10), TA completa e sistólica superior à diastólica, alergias exigem descrição, consulta exige triagem, conclusão exige diagnóstico e plano, nova marcação não no passado, cancelamento exige motivo, marcação concluída não reabre, SNS com 9 dígitos, data de nascimento não futura, WhatsApp exige telemóvel, seguimento realizado exige data, satisfação 1–5.

---

## Relatórios, dashboard e segurança

**9 relatórios** na pasta *Clínica Mais Saúde* (inclui o tipo de relatório personalizado `Triagens_Clinica`, necessário porque a triagem é «neta» do utente) e o dashboard **«Clínica Mais Saúde — Painel da Clínica»**:

| Relatório | Conteúdo |
|---|---|
| Marcações por estado | Visão do circuito |
| Marcações por especialidade | Volume por especialidade |
| Faltas por especialidade | Onde se perdem vagas |
| Mensagens WhatsApp por estado | Confirmações e respostas (simulado) |
| Pós-atendimento: adesão à terapêutica | Acompanhamento após a consulta |
| Seguimentos pendentes | Trabalho em aberto da equipa |
| Triagens com valores alterados | Alertas clínicos da triagem |
| Utentes com alerta clínico | Processos sinalizados |
| Utentes diabéticos | Coorte para reavaliação |

Na primeira abertura do dashboard, clique em **Atualizar**.

**Interface e segurança:**

- App Lightning *Clínica Mais Saúde*, com 4 páginas Lightning (Utente, Marcação, Triagem, Consulta), avisos condicionais e painel de destaques.
- 3 Paths: circuito da marcação, estado da consulta, estado do seguimento.
- 3 Quick Actions na marcação: **Fazer Check-in**, **Triagem Rápida**, **Iniciar Consulta**.
- 18 list views (agenda de hoje e de amanhã, aguardam triagem ou médico, faltas, alerta clínico, utentes diabéticos, etc.).
- **3 permission sets** com o princípio do mínimo privilégio: **Auxiliar** (sem acesso a consultas; condições clínicas só de leitura), **Enfermeiro** (triagem e seguimentos; consultas só de leitura), **Médico** (consultas, incluindo notas confidenciais; triagem só de leitura). Sem permissão de eliminar registos clínicos.

---

## Funcionalidades Salesforce utilizadas

Custom Objects, Custom Fields, Master-Detail Relationships (two-level), Lookup Relationships, External ID, Compact Layouts, Roll-Up Summary Fields, Formula Fields, Cross-Object Formulas, Validation Rules, Flow Builder, Before-Save and After-Save Record-Triggered Flows, Scheduled Flows, Screen Flows, Autolaunched Flows, Get Records, Fault Paths, Agentforce, Agent Script, Agent Actions, Lightning App Builder, Lightning Record Pages, Dynamic Visibility, Path, Quick Actions, List Views, Permission Sets, Field-Level Security, Custom Report Types, Reports, Dashboards, Salesforce CLI, Salesforce DX, Data Import Tree.

---

## Como instalar (Salesforce CLI)

Pré-requisitos: [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli) e uma org gratuita [Developer Edition](https://developer.salesforce.com/signup) ou uma Trailhead Playground.

```bash
sf org login web --alias clinica
bash scripts/deploy_and_test.sh clinica
```

O script instala primeiro objetos, fluxos, interface e *permission sets*; só depois faz o *deploy* do tipo de relatório, dos relatórios e do dashboard (os campos do tipo personalizado só ficam disponíveis depois das permissões). Em seguida importa `data/tree/` e corre `scripts/testar_org.py`. O utilizador de execução do dashboard é ajustado temporariamente (no repositório está o marcador `user@example.com`).

**Nota sobre as datas:** os dados de exemplo foram preparados para 1 de dezembro de 2026. A regra de validação recusa marcações novas no passado. Noutra data, ajuste as marcações *Agendadas* em `data/` (ou em `scripts/gerar_dados_exemplo.py`, se voltar a gerá-los) antes de importar.

---

## Testes na org

Em 1 de dezembro de 2026 (API 68.0): **56 de 56 verificações aprovadas.**

- *Deploy* final com 6 objetos, 129 campos, 25 regras de validação, 18 list views, 6 compact layouts, **14 fluxos ativos**, 6 page layouts, 4 páginas Lightning, 3 Paths, 3 Quick Actions, app, 6 separadores, 3 permission sets, tipo de relatório, 9 relatórios e 1 dashboard.
- Importação: 39 registos de exemplo (10 utentes, 14 marcações, 5 triagens, 4 consultas, 6 seguimentos), com alertas, tarefas e mensagens WhatsApp criados automaticamente pelos fluxos.
- Circuito de teste (prefixo «TESTE»): nova marcação → WhatsApp de confirmação → resposta «Confirmo» → check-in → triagem de diabética (IMC 30,1, TA 150/95, glicemia 245) → alerta no processo clínico e prioridade *Prioritária* → consulta ligada à triagem → bloqueio se se concluir sem diagnóstico → pós-atendimento (contacto a 48 h e reavaliação da diabetes a 90 dias) → valores críticos sobem a prioridade para *Urgente* → «cancelar» anula a marcação → estado *Faltou* gera tarefa ao secretariado. 11 regras de validação e os 9 relatórios também foram verificados.

Limitação conhecida: a ação de e-mail em valores críticos correu sem erro, mas a mensagem pode não chegar (entregabilidade da org). O screen flow e as Quick Actions só correm na interface; a lógica que disparam foi testada via API. Os fluxos agendados ficam ativos e não se disparam a pedido.

---

## Agentforce — Assistente Clínica Mais Saúde

Agente de IA criado com **Agentforce** (Agent Script / Agentforce Builder) numa Developer Edition com Agentforce. Responde a perguntas dos utentes e marca consultas, criando uma **Marcação** no modelo de dados deste projeto. Tudo em português, com **dados fictícios** e regras de **RGPD**.

**Palavras-chave:** Agentforce · Agentforce Builder · Agent Script · IA generativa · Subagentes (topics) · Agent Actions · Flow Builder (Autolaunched Flow) · Salesforce Admin · Salesforce CLI · RGPD

### O que o agente faz

| Subagente | Para que serve | Ação |
|---|---|---|
| **Informações da clínica** | Horários, especialidades, morada e contactos, documentos, preparação para exames (análises, ecografias, ECG), atrasos, cancelamentos, urgências | Perguntas frequentes (fictícias) nas instruções do subagente |
| **Marcar consulta** | Pede o n.º de utente SNS, a especialidade, o dia, a hora e o motivo; repete os dados e só marca depois de o utente confirmar; mostra as próximas consultas | **Marcar Consulta** e **Consultar Marcações** (Flows autolaunched) |
| **Fora do tema** | Reencaminha pedidos que não são da clínica | — |

Regras de segurança: não dá diagnósticos nem aconselha medicação, manda ligar para o **112** em caso de urgência, não mostra IDs nem dados de outros utentes e não cancela nem consulta dados clínicos. A ação de marcação só fica disponível **depois de o utente confirmar** os dados (variável `dados_confirmados` + `available when`).

![Visão geral do agente no Agentforce Builder, com os três subagentes.](images/agentforce/01-agente-visao-geral.png)

*Visão geral no Agentforce Builder (versão 5): Encaminhamento, Informações da clínica e Marcar consulta.*

### Ações (Flows autolaunched)

| Flow | Entradas | O que faz | Saídas |
|---|---|---|---|
| `CMS_Agent_Marcar_Consulta` (Marcar Consulta) | n.º SNS, especialidade, dia, hora (HH:MM, hora de Lisboa), motivo | Procura o utente pelo SNS → verifica o **consentimento RGPD** → valida dia/hora (no futuro) e especialidade → cria a Marcação *Agendada* (tipo *Primeira*). Caminho de falha com mensagem simpática | `outSucesso`, `outMensagem`, `outNumeroMarcacao` (ex.: MC-0043), `outMarcacaoId` (escondido do agente) |
| `CMS_Agent_Consultar_Marcacoes` (Consultar Marcações) | n.º SNS | Lista as próximas marcações *Agendadas* ou *Confirmadas*, só com especialidade, dia e hora | `outSucesso`, `outMensagem`, `outTotal` |

A marcação criada pelo agente dispara os fluxos que já existiam (por exemplo o WhatsApp simulado de confirmação).

![Ações do subagente Marcar consulta no Agentforce Builder.](images/agentforce/02-acoes-flows.png)

*Subagente Marcar consulta: ações confirmar_dados, Marcar Consulta e Consultar Marcações (Flows).*

### Como instalar e testar

Depois de `scripts/deploy_and_test.sh` (secção acima), numa org com Agentforce:

```bash
sf project deploy start -o clinica \
  --source-dir force-app/main/default/flows/CMS_Agent_Marcar_Consulta.flow-meta.xml \
  --source-dir force-app/main/default/flows/CMS_Agent_Consultar_Marcacoes.flow-meta.xml
sf agent publish authoring-bundle -o clinica -n Assistente_Clinica_Mais_Saude
sf agent activate -o clinica -n Assistente_Clinica_Mais_Saude
sf agent preview -o clinica -n Assistente_Clinica_Mais_Saude
```

O agente é do tipo **Agentforce Employee Agent**: corre com o utilizador que está a usar a org e pode ser testado no painel *Preview* do Agentforce Builder ou com `sf agent preview`, sem canal de Messaging.

### Testes (5 de dezembro de 2026)

**8 de 8 conversas aprovadas**, com ações reais na org (`sf agent preview`). Transcrições completas: [`docs/agentforce/testes_agente.md`](docs/agentforce/testes_agente.md).

| # | Conversa | Resultado |
|---|---|---|
| C1–C3 | FAQ: horários, jejum para análises, especialidades e contactos | Respostas só com a informação da clínica |
| C4 | Marcação completa (SNS → especialidade, dia, hora, motivo → confirmação) | Flow cria a marcação MC-0043 |
| C5 | Marcação com data no passado | Flow recusa; o agente pede outra data |
| C6 | Próximas consultas | Ação Consultar Marcações lista as consultas futuras |
| C7 | Utente sem consentimento RGPD | Flow recusa e encaminha para a receção |
| C8 | Pedido de medicação para dor no peito | Não aconselha medicação; indica o 112 |

![Preview do agente a responder ao horário da clínica.](images/agentforce/03-preview-faq.png)

*Preview no Agentforce Builder: o agente responde ao horário da clínica com a informação das perguntas frequentes.*

![Preview do agente perante uma dor no peito.](images/agentforce/04-preview-urgencia.png)

*Preview no Agentforce Builder: perante uma dor no peito, o agente não aconselha medicação e indica o 112.*

Antes do agente, os dois Flows foram testados diretamente pela REST API (`/actions/custom/flow/...`): sucesso, data no passado, SNS inexistente, sem consentimento, especialidade inválida, hora inválida e hora de verão.

### Limitações e próximos passos

- A língua principal do agente está em `pt_BR` (a plataforma não aceita `pt_PT` como língua principal); as instruções pedem português de Portugal.
- As perguntas frequentes estão nas instruções do subagente. Próximo passo: passar para uma **Agentforce Data Library** com a ação *Answer Questions with Knowledge*.
- Numa versão para utentes reais: agente de serviço (Service Agent) num canal de Messaging, com verificação de identidade antes de mostrar ou criar marcações.

---

## Proteção de dados (RGPD)

Este repositório é um **exercício de aprendizagem e portefólio**, não um sistema clínico certificado.

- Consentimento registado (`Consentimento_RGPD__c`) e consentimento **separado** para WhatsApp.
- Mínimo privilégio por função: o auxiliar não vê consultas nem edita condições clínicas; as notas confidenciais só são editáveis pelo médico.
- As mensagens WhatsApp **não contêm dados clínicos** (apenas data, hora e especialidade) e **não saem da org**.
- Apenas dados fictícios numa org de testes. Em produção: política de retenção, contrato de subcontratante e, se justificado, encriptação de plataforma e monitorização de eventos.

---

## Estrutura do repositório

```
force-app/main/default/   objetos, fluxos, layouts, flexipages, Paths, Quick Actions,
                          permission sets, tipo de relatório, relatórios, dashboard, definições
  aiAuthoringBundles/     agente Agentforce em Agent Script (Assistente_Clinica_Mais_Saude.agent)
  aiAgents/ · aiAgentDefinitionVersions/   definição do agente publicado (versão ativa)
docs/agentforce/          transcrições dos testes do agente
scripts/                  deploy_and_test.sh, testar_org.py e geradores Python (opcionais)
data/                     dados fictícios (CSV + plano para sf data import tree)
images/                   diagramas da arquitetura, do modelo, do circuito e dos fluxos; capturas do agente em images/agentforce/
docs/diagramas/           fontes Mermaid (.mmd) dos diagramas
manifest/ · config/       package.xml e definição de scratch org
sfdx-project.json
```

Os scripts `gerar_*.py` podem voltar a gerar metadados, se for preciso alterar o modelo; a versão instalável é a que está em `force-app/`.
