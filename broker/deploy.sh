#!/usr/bin/env bash
# Deploys the token broker of MonitorEO (main.py) on Cloud Run, with gcloud signed in with an owner of PROJECT:
#
#     broker/deploy.sh PROJECT [REGION]
#
# PROJECT must be registered in Earth Engine and have billing (Cloud Run). It can be run again: what exists is kept.
# It deploys only from main as GitHub has it now, with nothing uncommitted in broker/: the broker is shared by everyone,
# so it is deployed after the merge of its pull request (git switch main && git pull), never from a branch, which may
# lack what the others added to it (team decision, 2026-11-27). ALLOW_ANY=1 skips that check, only for a test project:
# never for ee-ugr-default-project, the project of the shared account, where it is refused.
# USER_LIMIT (default 100, since 2026-12-10; 25 before) is the research EECU-hours of each user of the shared account a
# month: who spends them gets no more tokens until the next month. LIMIT (default 240, since 2026-12-10; 60 before) is
# the tokens per address and hour: the participants of a workshop all come from the same address. The monthly EECU quota
# of PROJECT is read from the quota counters of Cloud Monitoring (quota/limit and quota/allocation/usage of
# earthengine.googleapis.com/monthly_eecu_usage_time, as Earth Engine counts it); EECU_LIMIT, the EECU-hours a month of
# the Earth Engine tier of PROJECT (150 Community, 1000 Contributor, up to 100000 Partner; default 100000), is only a fallback
# when they cannot be read. The users of the shared account stop getting tokens when the computations completed of the
# project have spent all of it but PROJECT_RESERVE (default 10 % of EECU_LIMIT, scaled to the limit of the quota
# counters), kept for the app of Earth Engine and the team. REQUIRE_USER=0 gives tokens to the versions of the tools
# without the ID of their user (before 0.3.21), outside those limits. The shared account is only for the tools of
# MonitorEO: REQUIRE_APP=1 (until the versions of the tools without their name, before v0.3.103, package 0.3.113 and
# MonitorEO Campo 0.5.4, are few) gives neither tokens nor answers to requests that do not say their tool of MonitorEO
# (?app=), and BLOCKED (comma-separated addresses, IDs of users or tools) lists those that get neither, e.g.
# BLOCKED=203.0.113.7,mo-0123456789abcdef. Both are kept from the broker deployed when they are not given (0 and none
# the first time), so that the next deploy does not end a block: REQUIRE_APP=0 and BLOCKED= (empty) undo them.
# It creates two service accounts, without keys:
#   monitoreo-public  computes in Earth Engine with the quota of PROJECT and nothing else (the role monitoreoCompute,
#                     below); the broker gives tokens of 1 hour of this account.
#   monitoreo-broker  runs the service and may only create tokens of monitoreo-public and read the metrics of
#                     PROJECT (Monitoring Viewer: the EECUs spent this month by each user and the quota counters).
#   monitoreo-build   builds its container in Cloud Build (role run.builder), instead of the default service account.
# monitoreoCompute is not earthengine.viewer on purpose: that role would also let anyone with a token read every asset
# of PROJECT and list its tasks. This one only computes (values, pixels, maps, thumbnails and tables of the public
# catalog of Earth Engine): no assets, no tasks, no exports.
#
# To stop the shared account at once (the tokens given stop working):
#     gcloud iam service-accounts disable monitoreo-public@PROJECT.iam.gserviceaccount.com --project PROJECT
# and `enable` to restart it.
#
# The language model of the assistant (/chat): Gemini of the Gemini API with the billing of PROJECT (its paid tier in
# Google AI Studio). The first time, it creates the API key monitoreo-gemini, which only opens the Gemini API, and keeps
# it in the secret monitoreo-gemini-key of Secret Manager, which only monitoreo-broker may read: the key is never
# printed nor written anywhere else. Claude (models claude-*) needs the key of the API of Anthropic in the secret
# monitoreo-claude-key, created once by hand from the Console of Anthropic, without showing it (copy the key, then):
#     pbpaste | gcloud secrets create monitoreo-claude-key --project PROJECT --replication-policy automatic --data-file -
# GLM (Z.ai), the backup key of the second model of the assistant (models glm-*, GLM_MODELS of main.py), needs a
# standard key of the API of Z.ai (z.ai/manage-apikey/apikey-list) in the secret monitoreo-glm-key, created the same
# way:
#     pbpaste | gcloud secrets create monitoreo-glm-key --project PROJECT --replication-policy automatic --data-file -
# CHAT_MODELS (comma-separated, in order: the first one answers, the next ones only while it has no credit; default
# claude-sonnet-5-5,gemini-3.8-flash, chosen on 2026-11-05 by a comparison of the models on a bank of questions; the
# users do not choose: CHAT_CHOOSE stays 0), CHAT_REASONING (default low),
# CHAT_MAX_TOKENS (default 8192), CHAT_LIMIT (requests per address and hour, default 480), CHAT_USER_DAY (requests of
# each user a day, default 1600) and CHAT_DAY (requests of everyone a day, default 4000; 78 at most in November 2026)
# are variables of main.py. The defaults here of USER_LIMIT, LIMIT, CHAT_LIMIT, CHAT_USER_DAY and CHAT_DAY are four
# times those of main.py since 2026-12-10, when they were raised for a workshop and kept. Set spend caps in AI Studio
# (Spend) and in the Console of Anthropic: they are what limit the cost. To stop the language model at once:
#     gcloud services api-keys delete monitoreo-gemini --project PROJECT
# (`undelete` within 30 days), or disable the key of Anthropic in its Console (and that of Z.ai in its page of keys).
set -euo pipefail
PROJECT=${1:?usage: deploy.sh PROJECT [REGION]}
REGION=${2:-europe-west1}
EECU_LIMIT=${EECU_LIMIT:-100000}
USER_LIMIT=${USER_LIMIT:-100}
LIMIT=${LIMIT:-240}
PROJECT_RESERVE=${PROJECT_RESERVE:-$(( EECU_LIMIT / 10 ))}
REQUIRE_USER=${REQUIRE_USER:-1}
CHAT_MODELS=${CHAT_MODELS:-claude-sonnet-5-5,gemini-3.8-flash}
CHAT_REASONING=${CHAT_REASONING:-low}
CHAT_MAX_TOKENS=${CHAT_MAX_TOKENS:-8192}
CHAT_LIMIT=${CHAT_LIMIT:-480}
CHAT_USER_DAY=${CHAT_USER_DAY:-1600}
CHAT_DAY=${CHAT_DAY:-4000}
KEY=monitoreo-gemini
SECRET=monitoreo-gemini-key
CLAUDE_SECRET=monitoreo-claude-key
GLM_SECRET=monitoreo-glm-key
HERE=$(cd "$(dirname "$0")" && pwd)
PUBLIC=monitoreo-public@$PROJECT.iam.gserviceaccount.com
BROKER=monitoreo-broker@$PROJECT.iam.gserviceaccount.com
BUILD=monitoreo-build@$PROJECT.iam.gserviceaccount.com

# only from main as GitHub has it now (git ls-remote: a local origin/main may be from before the merge)
SHARED=ee-ugr-default-project
if [ "${ALLOW_ANY:-0}" = 1 ] && [ "$PROJECT" = "$SHARED" ]; then
  echo "deploy.sh: ALLOW_ANY=1 is only for a test project, never for $SHARED: deploy it from main" >&2
  exit 1
fi
if [ "${ALLOW_ANY:-0}" != 1 ]; then
  head=$(git -C "$HERE" rev-parse HEAD 2>/dev/null) || head=''
  main=$(git -C "$HERE" ls-remote origin refs/heads/main 2>/dev/null | cut -f1) || main=''
  if [ -z "$head" ]; then
    echo "deploy.sh: $HERE is not in a clone of monitoreo: the broker is deployed from main, after the merge" >&2
    exit 1
  elif [ -z "$main" ]; then
    echo "deploy.sh: cannot ask GitHub for its main (git ls-remote origin) to check that the checkout is at it" >&2
    exit 1
  elif [ "$head" != "$main" ]; then
    echo "deploy.sh: the checkout is at ${head:0:7}, not at main as GitHub has it (${main:0:7}): the broker is" \
      "deployed after the merge of its pull request, from main (git switch main && git pull)" >&2
    exit 1
  elif [ -n "$(git -C "$HERE" status --porcelain -- .)" ]; then
    echo "deploy.sh: broker/ has uncommitted changes (git status broker): the broker is deployed from what main" \
      "has" >&2
    exit 1
  fi
fi

gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  iamcredentials.googleapis.com earthengine.googleapis.com monitoring.googleapis.com secretmanager.googleapis.com \
  generativelanguage.googleapis.com apikeys.googleapis.com --project "$PROJECT"

for sa in monitoreo-public monitoreo-broker monitoreo-build; do
  gcloud iam service-accounts describe "$sa@$PROJECT.iam.gserviceaccount.com" --project "$PROJECT" >/dev/null 2>&1 ||
    gcloud iam service-accounts create "$sa" --project "$PROJECT" --display-name "MonitorEO: $sa"
done

PERMISSIONS=earthengine.computations.create,earthengine.maps.create,earthengine.maps.get,\
earthengine.thumbnails.create,earthengine.thumbnails.get,earthengine.tables.create,earthengine.tables.get,\
earthengine.config.get,serviceusage.services.use,resourcemanager.projects.get
if gcloud iam roles describe monitoreoCompute --project "$PROJECT" >/dev/null 2>&1; then
  gcloud iam roles update monitoreoCompute --project "$PROJECT" --permissions "$PERMISSIONS" --quiet >/dev/null
else
  gcloud iam roles create monitoreoCompute --project "$PROJECT" --title "MonitorEO: compute in Earth Engine" \
    --description "Shared account of MonitorEO: computations only (no assets, tasks or exports)" \
    --permissions "$PERMISSIONS" --stage GA --quiet >/dev/null
fi
gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$PUBLIC" \
  --role "projects/$PROJECT/roles/monitoreoCompute" --condition None --quiet >/dev/null
gcloud iam service-accounts add-iam-policy-binding "$PUBLIC" --project "$PROJECT" \
  --member "serviceAccount:$BROKER" --role roles/iam.serviceAccountTokenCreator --quiet >/dev/null
gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$BROKER" --role roles/monitoring.viewer \
  --condition None --quiet >/dev/null
gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$BUILD" --role roles/run.builder \
  --condition None --quiet >/dev/null

# the key of the Gemini API, from its creation straight into Secret Manager
if ! gcloud secrets describe "$SECRET" --project "$PROJECT" >/dev/null 2>&1; then
  gcloud services api-keys describe "$KEY" --project "$PROJECT" >/dev/null 2>&1 ||
    gcloud services api-keys create --key-id "$KEY" --project "$PROJECT" --display-name "MonitorEO: Gemini of the broker" \
      --api-target service=generativelanguage.googleapis.com >/dev/null 2>&1
  gcloud services api-keys get-key-string "$KEY" --project "$PROJECT" --format 'value(keyString)' |
    tr -d '\n' | gcloud secrets create "$SECRET" --project "$PROJECT" --replication-policy automatic --data-file -
fi
gcloud secrets add-iam-policy-binding "$SECRET" --project "$PROJECT" --member "serviceAccount:$BROKER" \
  --role roles/secretmanager.secretAccessor --condition None --quiet >/dev/null
# each key at the newest version of its secret that is enabled, not at `latest`: latest is the newest version even if
# it is disabled or destroyed (monitoreo-claude-key:3, destroyed on 2026-12-04), and the broker would start without it.
# A new key (a new version) reaches the broker when this is run again. To take the key of Claude or GLM out of service,
# disable every version of its secret and run this again: the broker goes on without that model (Gemini is needed).
newest() {  # the newest enabled version of the secret $1 ('' without one)
  gcloud secrets versions list "$1" --project "$PROJECT" --filter 'state=ENABLED' --sort-by '~createTime' --limit 1 \
    --format 'value(name.basename())'
}
version=$(newest "$SECRET")
[ -n "$version" ] || { echo "deploy.sh: the secret $SECRET has no enabled version" >&2; exit 1; }
SECRETS="GEMINI_API_KEY=$SECRET:$version"
for key in "ANTHROPIC_API_KEY=$CLAUDE_SECRET" "ZAI_API_KEY=$GLM_SECRET"; do  # Claude and GLM, if their keys are there
  secret=${key#*=}
  gcloud secrets describe "$secret" --project "$PROJECT" >/dev/null 2>&1 || continue
  gcloud secrets add-iam-policy-binding "$secret" --project "$PROJECT" --member "serviceAccount:$BROKER" \
    --role roles/secretmanager.secretAccessor --condition None --quiet >/dev/null
  version=$(newest "$secret")
  if [ -n "$version" ]; then
    SECRETS="$SECRETS,$key:$version"
  else
    echo "deploy.sh: the secret $secret has no enabled version: the broker goes on without its model" >&2
  fi
done

# REQUIRE_APP and BLOCKED, when not given, as the broker deployed has them (0 and none the first time, without a
# broker). If they cannot be read, nothing is deployed: it would end a block.
running=''
if [ -z "${REQUIRE_APP+given}" ] || [ -z "${BLOCKED+given}" ]; then
  err=$(mktemp)
  if ! running=$(gcloud run services describe monitoreo-broker --project "$PROJECT" --region "$REGION" \
      --flatten 'spec.template.spec.containers[0].env' \
      --format 'value(spec.template.spec.containers[0].env.name,spec.template.spec.containers[0].env.value)' \
      2>"$err"); then
    if grep -q 'Cannot find service' "$err"; then
      running=''
    else
      echo "deploy.sh: cannot read REQUIRE_APP and BLOCKED of the broker deployed, which are kept (give both to" \
        "deploy without them): $(cat "$err")" >&2
      rm -f "$err"
      exit 1
    fi
  fi
  rm -f "$err"
fi
deployed() {
  printf '%s\n' "$running" | awk -F'\t' -v name="$1" '$1 == name {print $2}'
}
REQUIRE_APP=${REQUIRE_APP-$(deployed REQUIRE_APP)}
REQUIRE_APP=${REQUIRE_APP:-0}
BLOCKED=${BLOCKED-$(deployed BLOCKED)}
echo "deploy.sh: REQUIRE_APP=$REQUIRE_APP BLOCKED=${BLOCKED:-(none)}" >&2

# ^;^: the variables are separated by ; (CHAT_MODELS and BLOCKED have commas)
gcloud run deploy monitoreo-broker --source "$HERE" --project "$PROJECT" --region "$REGION" \
  --build-service-account "projects/$PROJECT/serviceAccounts/$BUILD" \
  --service-account "$BROKER" --allow-unauthenticated --max-instances 2 --memory 256Mi --cpu 1 \
  --set-env-vars "^;^PUBLIC_SA=$PUBLIC;EE_PROJECT=$PROJECT;EECU_LIMIT=$EECU_LIMIT;USER_LIMIT=$USER_LIMIT;LIMIT=$LIMIT;PROJECT_RESERVE=$PROJECT_RESERVE;REQUIRE_USER=$REQUIRE_USER;CHAT_MODELS=$CHAT_MODELS;CHAT_REASONING=$CHAT_REASONING;CHAT_MAX_TOKENS=$CHAT_MAX_TOKENS;CHAT_LIMIT=$CHAT_LIMIT;CHAT_USER_DAY=$CHAT_USER_DAY;CHAT_DAY=$CHAT_DAY;REQUIRE_APP=$REQUIRE_APP;BLOCKED=$BLOCKED" \
  --set-secrets "$SECRETS" \
  --quiet

gcloud run services describe monitoreo-broker --project "$PROJECT" --region "$REGION" --format 'value(status.url)'
