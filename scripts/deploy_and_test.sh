#!/usr/bin/env bash
# Instala a Clínica Mais Saúde numa org, atribui os 3 permission sets,
# importa os dados fictícios e (opcionalmente) corre os testes de ponta a ponta.
# Uso:  bash scripts/deploy_and_test.sh <alias-da-org>
# Pré-requisito: sf org login web --alias <alias>
# Os metadados em force-app/ são a fonte a instalar (o script não os volta a gerar).
set -euo pipefail
ALIAS="${1:?Indique o alias da org (ex.: clinica)}"
cd "$(dirname "$0")/.."

DASH="force-app/main/default/dashboards/Clinica_Mais_Saude_Dashboards/Painel_Clinica_Mais_Saude.dashboard-meta.xml"
export SF_RUNNING_USER
SF_RUNNING_USER="$(sf org display --target-org "$ALIAS" --json | python3 -c "import json,sys; print(json.load(sys.stdin)['result']['username'])")"

restore_placeholder() {
  python3 -c "
import os, pathlib
p = pathlib.Path('$DASH')
u = os.environ.get('SF_RUNNING_USER', '')
if u:
    p.write_text(p.read_text(encoding='utf-8').replace(u, 'user@example.com'), encoding='utf-8')
"
}
trap restore_placeholder EXIT

python3 -c "
import os, pathlib
p = pathlib.Path('$DASH')
p.write_text(p.read_text(encoding='utf-8').replace('user@example.com', os.environ['SF_RUNNING_USER']), encoding='utf-8')
"

echo "== 1. Deploy dos objetos, fluxos, interface e segurança"
sf project deploy start --target-org "$ALIAS" \
  --source-dir force-app/main/default/objects \
  --source-dir force-app/main/default/flows \
  --source-dir force-app/main/default/layouts \
  --source-dir force-app/main/default/flexipages \
  --source-dir force-app/main/default/pathAssistants \
  --source-dir force-app/main/default/quickActions \
  --source-dir force-app/main/default/tabs \
  --source-dir force-app/main/default/applications \
  --source-dir force-app/main/default/permissionsets \
  --source-dir force-app/main/default/settings \
  --wait 30

echo "== 2. Permission sets (Auxiliar, Enfermeiro, Médico)"
sf org assign permset --target-org "$ALIAS" \
  --name Clinica_Auxiliar --name Clinica_Enfermeiro --name Clinica_Medico || true

echo "== 3. Tipo de relatório, relatórios e dashboard (depois das permissões)"
sf project deploy start --target-org "$ALIAS" --source-dir force-app/main/default/reportTypes --wait 10
sf project deploy start --target-org "$ALIAS" \
  --source-dir force-app/main/default/reports \
  --source-dir force-app/main/default/dashboards --wait 20

echo "== 4. Dados fictícios (os fluxos correm durante a importação)"
sf data import tree --target-org "$ALIAS" --plan data/tree/plano-importacao.json

echo "== 5. Testes de ponta a ponta"
python3 scripts/testar_org.py "$ALIAS"
echo "Instalação e testes concluídos. Abra o dashboard «Clínica Mais Saúde — Painel da Clínica» e clique em Atualizar."
