---
name: apim-policy-development
description: >-
  Guides Axway Policy Studio policy development (filters, listeners, external
  connections, OAuth, KPS, import/export YAML/XML fragments) using the local RAG
  corpus under docs/rag scraped from Axway open docs apim_policydev. Use when the
  user asks to create/edit policies, filters (Connect to URL, Script, Read
  Organization, routing), Portal Alerts, Auth Profiles, Remote Hosts, listeners,
  configuration fragments, Groovy/Script MIME (ContentType/Body.create), or Policy
  Studio workflows. Prefer MCP resource axway://apim/playbook/policy-development
  and RAG markdown over inventing filter or com.vordel.* APIs.
---

# Axway Policy Development (Policy Studio)

Playbook for agents building or changing **API Gateway policies** with Axway docs RAG + this repo’s fragment patterns.

## Bootstrap (outro workspace / agente)

Se a skill ainda não estiver no workspace alvo (ex. **apim-policies**), execute no repo **apim-mcp**:

```powershell
powershell -File scripts/install-policy-dev-skills.ps1 -TargetWorkspace "<path-apim-policies>" -Platform All -Force
```
Ou no Linux/macOS:
```bash
./scripts/install-policy-dev-skills.sh -TargetWorkspace "/path/to/apim-policies" -Platform All -Force
```

Docs: `docs/pt-BR/instalar-skills-policy-dev.md` / `docs/en/install-policy-dev-skills.md`. Always attach `axway://apim/playbook/policy-development` when MCP is connected.

## 📋 Mandatory Environment Prerequisites

1. **Axway APIM MCP Server Connected:**
   - Official server: [https://github.com/jbarrosaxway/apim-mcp.git](https://github.com/jbarrosaxway/apim-mcp.git)
   - Exposed via MCP (`axway_apim_*` tools and resources `axway://apim/...`) for runtime discovery, active FED extraction (`axway_apim_deployment_archive_get`), and fragment validation.
2. **Axway API Gateway JARs in Local Environment:**
   - Local Gateway installation (`apigateway/system/lib/*.jar` and `apigateway/system/lib/plugins/*.jar`), referenced in `$AXWAY_GATEWAY_HOME` (e.g. `C:\Axway-7.7.0` or `C:\Axway-7.7.20260228`).
   - Required for bytecode reverse engineering (`com.vordel.*`), script execution with native Jython (`jython.bat`), fragment compilation (`yamles.bat`), and FED packaging (`projpack.bat`).
3. **Axway Policy Studio Installed:**
   - Official Policy Studio desktop GUI for fragment imports (`.yaml` and `.xml`), visual hierarchy inspection, and canonical Deployment Package (`.fed`) export.

## When to load

- Create/change policies, filters, listeners, Remote Hosts, Auth Profiles, Portal Alerts
- Import/export configuration fragments (YAML or XML)
- OAuth / KPS / external connections in Policy Studio
- Questions about filter semantics (routing, script, API Management Read *)

## RAG corpus (source of truth for product docs)

Local mirror of [Develop in Policy Studio](https://docs.axway.com/bundle/axway-open-docs/page/docs/apim_policydev/index.html) and child pages:

| Path | Use |
|------|-----|
| [docs/rag/_manifest.md](docs/rag/_manifest.md) | Index of all scraped pages |
| [docs/rag/*.md](docs/rag/) | One file per docs page (frontmatter `source:` = canonical URL) |

**Rules for RAG use**

1. Open `_manifest.md`, pick the page(s) matching the task.
2. `Read` those `.md` files — treat body text as the product documentation.
3. Cite the `source:` URL when answering the user.
4. Re-scrape if docs may be stale: `node skills/apim-policy-development/scripts/crawl-policydev-docs.mjs`

## MCP exposure

| Kind | Name |
|------|------|
| Resource | `axway://apim/playbook/policy-development` |
| Resource | `axway://apim/docs/policydev/{slug}` (RAG page by slug) |
| Prompt | `axway_apim_policy_develop` |
| Tool | `axway_apim_fragment_packages_list` — listar pacotes **instalados na imagem** MCP |
| Tool | `axway_apim_fragment_validate` — validar pacote instalado; Tier 0 offline; Tier 1 com gatewayHome |
| Tool | `axway_apim_fragment_validate_submit` — validar pacote **só no workspace do agente** (`files` ou `archiveBase64`) |
| Tool | `axway_apim_fragment_yaml_to_xml` — Tier 1 (YAML→XML Federated); scope **observe** (ficheiros locais/temp; não altera APIM) |
| Tool | `axway_apim_fragment_sync_ps_project` — Tier 0 (alinhar ps-project); scope **observe** (não altera APIM) |
| Tool | `axway_apim_fragment_gateway_resolve` — diagnosticar mapeamento versão→gatewayHome |
| Resource | `axway://apim/policies/packages` — índice de pacotes instalados |

Attach the playbook resource before designing non-trivial policies.

## Policy packages (apim-policies repo)

Policy **implementations** are **not** in apim-mcp. They live in the separate **apim-policies** repo (path configured by the agent/workspace).

| Item | Location |
|------|----------|
| Example package | `apim-policies/policies/example-policy-package/README.md` |
| New package template | `apim-policies/policies/PACKAGE-README-TEMPLATE.md` |
| Shared scripts | `apim-policies/policies/_shared/scripts/` |
| K8s / deploy scripts | `apim-policies/k8s/`, `apim-policies/scripts/` |

Open **apim-policies** for package READMEs, E2E tests, and deploy workflows. Do not copy client-specific packages into apim-mcp.

## Playbook — develop a policy (order)

```
Progress:
- [ ] 1. Download active FED & Detect format (XML vs YAML Entity Store)
- [ ] 2. Clarify goal (Send alert? Receive HTTP? Lookup local APIM? Route?)
- [ ] 3. RAG: open matching docs/rag pages (filters, listeners, import)
- [ ] 4. Choose filter types (prefer API Management Read * for local registry reads)
- [ ] 5. Author fragment (YAML structure 3b: Root, System, types junction, HTTP listener, `_fragment.yaml`)
- [ ] 6. Validate: checklist → validate-fragment-generic.py / MCP validate_submit
- [ ] 7. Adapt to target FED format: if XML FED, convert via `axway_apim_fragment_yaml_to_xml`
- [ ] 8. Import / Merge into active FED (Policy Studio or automated package merge)
- [ ] 9. Local Validation via Podman Compose Sandbox (Pre-Deploy Test without Cassandra)
- [ ] 10. Deploy to K8s `/merge` volume & verify rollout
```

### 0. Download Active FED & Format Detection (XML vs YAML)

Before authoring, converting, or importing policies, the agent **MUST** download the active FED and verify whether the runtime entity store is **XML** or **YAML**.

#### A. Download Active FED

1. Discover `instanceId` and topology:
   - Run MCP tool `axway_apim_topology_list` (note `instanceId` and `serviceType`).
2. Download deployment archive (`.fed`):
   - **Via MCP tool (recommended):**
     ```json
     axway_apim_deployment_archive_get(
       "serviceId": "<instanceId>",
       "savePath": "./current-active.fed"
     )
     ```
   - **Via Shell / REST API:**
     ```bash
     curl -sk -u "${AXWAY_GATEWAY_USERNAME}:${AXWAY_GATEWAY_PASSWORD}" \
       "${AXWAY_GATEWAY_URL}/deployment/archive/service/${INSTANCE_ID}" \
       -H "Accept: application/json" -o /tmp/fed-response.json
     # extract data base64 into current-active.fed
     ```

#### B. Extract & Detect Entity Store Format (XML vs YAML)

Extract the downloaded FED (ZIP format):
```powershell
# Windows
powershell -File skills/apim-gateway-code-analysis/scripts/extract-fed.ps1 -FedPath "current-active.fed" -OutDir "fed-extract"
```
```bash
# Linux
bash skills/apim-gateway-code-analysis/scripts/extract-fed.sh current-active.fed /tmp/fed-extract
```

Inspect the extracted root files:

| File Signature in Archive | Entity Store Format | Action Required Before Import |
|---------------------------|---------------------|-------------------------------|
| `PrimaryStore.xml` / `EntityStore.xml` / `Configs.xml` | **XML FED (Federated Store)** | **MANDATORY CONVERSION:** Author fragment in YAML, validate, then convert to XML Federated format via `axway_apim_fragment_yaml_to_xml` (or `yaml-frag-to-xml.py`) before importing into the FED. Direct injection of YAML into XML store is invalid. |
| `PrimaryStore.yaml` / `configs.yaml` / `values/` | **YAML FED (YAML Entity Store)** | Fragments in YAML can be validated and merged directly into the YAML store. |

> ⚠️ **CRITICAL AGENT ALERT:**
> Always inform the user of the detected format (e.g. *"Target FED format detected: XML Federated Entity Store"* or *"YAML Entity Store"*) and explicitly state the conversion / import strategy before modifying or importing policies.

### 1. Goal → pattern

| Goal | Pattern |
|------|---------|
| React to API Manager event | Portal Alerts → Send policy (enrich with **Read Organization/Application/…**) → HTTP to peer |
| Accept sync/admin HTTP | Listener + path → Receive policies |
| Lookup org/app/proxy **on same** APIM | **Read Organization** (`selects: Name`\|`ID`), Read Application, Read API Proxy — not ConnectToURL |
| Mutate APIM registry | Portal REST via ConnectToURL / Call Local APIM (POST/PUT/DELETE) |
| Call another Gateway | RemoteHost + Auth Profile + ConnectToURL |

### 2. Filter selection (high value)

Prefer product filters over custom script when docs + palette cover the need:

- **API Management**: Read Organization, Read Application, Read Application Credential, Read API Proxy, Read API Access
- **Routing**: Connect to URL, Connection, Change Message
- **Utility**: Set Attribute, Script (Groovy/JS), Circuit Shortcut, False/True
- **Attributes**: Compare Attribute, etc. — see RAG `apigw_polref__*`

Only **Read Organization** supports lookup by **Name** (`selects: Name`). App/Proxy Read filters are **ID-only**; for cross-env name resolve use local DAO/script or Portal search REST.

### 3. Authoring Formats & YAML Package Architecture

#### Complete Anatomy of a YAML Policy Fragment Package:
A Policy Studio fragment package is organized into modular files. The engine resolves all files recursively starting from the package root:

```text
policies/<package-name>/
├── META-INF/
│   └── _fragment.yaml       <-- Mandatory fragment manifest (directives: addIfAbsent / addOrReplace)
├── Policies/
│   ├── _parent.yaml         <-- CircuitContainer placement in Policy Studio tree (e.g. "Root Policies")
│   ├── 01_OAuth_RS256.yaml  <-- FilterCircuit definition with filters, startNode, successNode
│   ├── 02_JWE_JWS.yaml      <-- FilterCircuit definition
│   └── 03_FaultHandler.yaml <-- FilterCircuit definition (Fault Handler RFC 7807)
├── scripts/                 <-- External Groovy / JavaScript source files
│   ├── sign_jwt.groovy      <-- Referenced in YAML via: script: '{{file "scripts/sign_jwt.groovy"}}'
│   ├── encrypt_jwe.groovy   <-- Referenced in YAML via: script: '{{file "scripts/encrypt_jwe.groovy"}}'
│   └── format_rfc7807.groovy
└── fragment-xml/            <-- Destination directory for compiled XML fragments (if XML export is needed)
    └── <package>-fragment.xml
```

#### How External File References Work in YAML (`{{file "..."}}`):
In Axway YAML Entity Store format, any filter attribute (like `script` in a `JavaScriptFilter` or `body` in a `ChangeMessageFilter`) can reference an external file in the package using `{{file "relative/path/to/file"}}`.
When Policy Studio or `yamles` processes the fragment:
1. It reads the YAML declaration.
2. It discovers the `{{file "..."}}` placeholder.
3. It loads the referenced file from the relative path in the package.
4. It inlines the content into the EntityStore in memory.

---

| Format | When | Notes |
|--------|------|-------|
| YAML fragment folder | Policy Studio YAML project / Single source of truth | `_parent.yaml` Root + `META-INF/_fragment.yaml` (`addIfAbsent` / `addOrReplace`) |
| XML fragment `.xml` | Policy Studio XML / FED | Export via Federated Entity Store or Policy Studio UI — never ship YAML inside `realizedTypes` |
| Passwords | YAML import | `Entity Store Configuration` + `passphraseTest`; BasicProfile com placeholder `httpAuthPass` |

Repo examples: **apim-policies** repo (e.g. `example-policy-package/`). Template: `apim-policies/policies/PACKAGE-README-TEMPLATE.md`.


### 3a. CRITICAL RULE: HOW XML FRAGMENTS MUST BE GENERATED (Anti-pattern Alert & False-Positive Traps)

> ⛔ **ABSOLUTE PROHIBITION FOR AGENTS:**
> **NEVER generate raw `.xml` policy fragments by hand, text templates, or Python string/hash scripts.**
> Hand-crafting XML files (such as `*-fragment.xml`) without the Axway compilation engine always causes catastrophic failures (*"Entity type not registered"*, *"Invalid ESPK reference"*, *"Cannot find entity for PK"*, *"Unresolved entity reference"*, *"Policy Studio XML unmarshalling error"*).

#### Why Hand-crafted XML Fails in Policy Studio:
1. **Strict Type Hierarchy & Schemas:** Every entity `<entity type="...">` must match the exact class schema registered in Axway's `system/conf/types.xml`. Hallucinated or guessed names like `ExtractRESTAttributesFilter`, `JWTSignFilter`, `JWEEncryptFilter`, `StreamPayloadFilter`, or `ReflectedMessageFilter` **do not exist** in the Axway runtime and will immediately crash the Gateway / Policy Studio upon import.
2. **Missing Relational EntityStore Graph & PKs:** Axway Configuration Fragment XML files require genuine internal Entity Store references. Random numerical hashes generated by Python scripts (e.g. `entityPK="-8916015095833851314"`, `parentPK="0"`, `category: 6638361031037611616`) **do not exist** in the target Policy Studio project. Policy Studio rejects these orphan keys immediately.
3. **Internal Execution Graph:** Axway `FilterCircuit` entities require complex internal graphs: `startNode` pointer, `<key type="Filter">` references, success/failure branches (`successNode`, `failureNode`), and valid PK resolution.

#### ⚠️ Beware of False-Positive Validation Reports (Validation Tiers):
- **Tier 0 (Syntactic Linter):** `validate-fragment-generic.py` or `axway_apim_fragment_validate_submit` without Axway binaries only verifies if the XML is well-formed XML syntax (`xml.etree.ElementTree.fromstring`).
- **CRITICAL:** A Tier 0 "OK" **DOES NOT MEAN** the XML is valid or importable in Policy Studio! Agents must **NEVER** claim a hand-crafted XML is "validated and ready for Policy Studio" based solely on Tier 0 parsing.
- **Tier 1 (Axway Compiler):** Uses Axway runtime binaries (`yamles validate`, `yamles import`, or `EntityStoreFactory`) to validate types against `types.xml`.
- **Tier 2 (Policy Studio / Runtime Deployment):** Direct import into Policy Studio GUI or headless container merge.

---

#### 🛠️ Step-by-Step: How to Generate & Import XML Configuration Fragments

When you or a customer require a valid **XML Configuration Fragment** (e.g., for an existing XML Federated `.fed` project), follow these official procedures:

##### Método 1: Via Policy Studio GUI (O Mais Simples e Seguro)
1. **Criar a política sempre em YAML** (ex: `policies/dillards-poc`).
2. Abrir o projeto (XML ou YAML) no **Policy Studio**.
3. Ir em **File** ➔ **Import** ➔ **Configuration Fragment**.
4. Selecionar a **pasta do fragmento YAML**. O Policy Studio lê o YAML, valida todos os tipos e constrói o grafo na memória.
5. *(Opcional - Exportar XML)*: Se precisar do arquivo `.xml` avulso para distribuir a terceiros:
   - Clique com o botão direito sobre a política / container importado na árvore.
   - Selecione **Export** ➔ **Configuration Fragment**.
   - Escolha o formato **XML** e defina o nome do arquivo (ex: `fragment-xml/dillards-poc-fragment.xml`).
   - O Policy Studio gerará o XML oficial com os ponteiros e hashes do EntityStore perfeitamente calculados.

##### Método 2: Via Linha de Comando / Automação Local (`yamles.bat` / `jython.bat`)
Com a instalação do Axway API Gateway local (padrão: `C:\Axway-7.7.20260228`):
1. **Validar o fragmento YAML:**
   ```powershell
   & "C:\Axway-7.7.20260228\apigateway\Win32\bin\yamles.bat" validate -s "C:\Users\jbarros\Dillards APIM POC\policies\dillards-poc"
   ```
2. **Importar diretamente no projeto destino (sem precisar de XML intermediário):**
   ```powershell
   & "C:\Axway-7.7.20260228\apigateway\Win32\bin\yamles.bat" import -s "C:\Users\jbarros\Dillards APIM POC\policies\dillards-poc" -t "C:\caminho\projeto-destino" -ar -c -r
   ```
3. **Converter YAML para XML via Jython Oficial:**
   Utilizar o compilador Jython do Gateway (`$AXWAY_GATEWAY_HOME/apigateway/Win32/bin/jython.bat`) chamando a biblioteca `com.vordel.es.EntityStoreFactory`.

##### Método 3: Via MCP Tool (`axway_apim_fragment_yaml_to_xml`)
Quando o container do MCP possuir o runtime Axway montado:
```json
axway_apim_fragment_yaml_to_xml({
  "fragmentPath": "policies/dillards-poc",
  "xmlOutputPath": "fragment-xml/dillards-poc-fragment.xml"
})
```

#### Common Filter Type Mapping (Real vs Hallucinated)

| Intended Goal | ❌ DO NOT USE (Hallucinated) | ✅ REAL AXWAY FILTER / PATTERN |
|---------------|------------------------------|--------------------------------|
| Return response to client | `ReflectedMessageFilter` | `ReflectMessageFilter` |
| Stream large payloads | `StreamPayloadFilter` | `ConnectToURLFilter` with `streamRequest: 1` / `streamResponse: 1` |
| Generate / Sign JWT | `JWTSignFilter` | `GenerateJWTFilter` (or Groovy script using Nimbus JOSE `com.nimbusds.jwt.*`) |
| Encrypt payload (JWE) | `JWEEncryptFilter` | `JWEFilter` (or Groovy script) |
| Extract REST query/path attributes | `ExtractRESTAttributesFilter` | `ExtractAttributesFilter` / `SetAttributeFilter` / Path template on HTTP Service |
| Transform JSON / Form | `TransformFilter` | `ChangeMessageFilter` (`name: Set Message`, `outputContentType: ...`) |
| Execute Groovy script | `JavaScriptFilter` with fake fields | `JavaScriptFilter` with `engineName: groovy` and `script: {{file "script.groovy"}}` |
| Mask errors / Fault handler | Guessed fault handlers | `FaultHandler` / `CompareAttributeFilter` + `ChangeMessageFilter` (RFC 7807) |


### 3b. Enterprise Scenario Recipes & Canonical Axway Filter Patterns

When designing policies for common enterprise and PoC requirements, use the canonical Axway patterns below:

#### Recipe 1: B2B Identity, Dynamic JWT Signing & Form Transformation
- **Dynamic JWT Signing (RS256):** Use `GenerateJWTFilter` referencing the private key in the Certificate Store (or a Groovy `JavaScriptFilter` using Nimbus JOSE `com.nimbusds.jose.*` / `com.nimbusds.jwt.*` with Gateway private key).
  - Runtime variables (UUID, `exp = now + 60s`, `aud`, `iss`) should be set in Gateway message attributes (`jti`, `jwt.exp`) via `SetAttributeFilter` or Groovy.
- **JSON to `application/x-www-form-urlencoded` Transformation:**
  - Extract fields with `ExtractAttributesFilter` / Groovy into message attributes.
  - Set the outbound form body using `ChangeMessageFilter` (`name: Set Message`, `body: grant_type=client_credentials&client_assertion_type=...&client_assertion=${client_assertion}`, `outputContentType: application/x-www-form-urlencoded`).
- **Outbound mTLS:** `ConnectToURLFilter` with `sslClientCertAlias: <alias-of-client-cert-in-store>`.

#### Recipe 2: High-Security Payload Cryptography (Nested JWE/JWS)
- **Inbound mTLS Enforcement:** Configure `clientAuth: 2` (Require Client Certificate) on the `InetInterface` or use `ExtractCertificateAttributesFilter` on the `XMLFirewall`.
- **Path Bypass (`/ping`):** Use `CompareAttributeFilter` matching `http.request.uri` with regex `^/acctmgmt/ping.*` routing immediately to the ping backend.
- **Inbound JWE Decrypt + JWS Verify:**
  - Decrypt JWE: `JWEFilter` (Action: Decrypt) with `keyAlias: <gateway-private-key>` ➔ reveals signed JWS payload.
  - Verify JWS: `VerifyJWTFilter` / `JWSFilter` with `verificationKeyAlias: <partner-public-cert>`.
- **Outbound JWS Sign + JWE Encrypt:**
  - Sign response: `GenerateJWTFilter` with `privateKeyAlias: <gateway-jws-signing>`.
  - Encrypt response: `JWEFilter` (Action: Encrypt, Alg: `RSA-OAEP-256`, Enc: `A256GCM`) with `recipientCertAlias: <partner-public-cert>` and `outputContentType: application/jose`.

#### Recipe 3: High-Throughput & Large Payload Streaming (Up to 100MB)
- Never buffer large files in memory or Groovy strings.
- In `ConnectToURLFilter`, configure:
  - `streamRequest: 1`
  - `streamResponse: 1`
  - In `HTTP Interface` / `XMLFirewall`, set max message payload threshold and disk-spool threshold.

#### Recipe 4: Enterprise Error Masking (RFC 7807 Problem Details)
- Intercept 4xx/5xx responses from backend:
  - In `ConnectToURLFilter` or downstream, evaluate `http.response.status >= 400` using `CompareAttributeFilter`.
  - Format RFC 7807 response using `ChangeMessageFilter`:
    ```json
    {
      "type": "https://api.dillards.com/errors/gateway-upstream-error",
      "title": "Bad Gateway",
      "status": 502,
      "detail": "An error occurred while communicating with the upstream service.",
      "instance": "/errors/${circuit.invocation.id}"
    }
    ```
  - Set `outputContentType: application/problem+json` and `httpResponseStatus: 502`.

### 3b. Configuration Fragment — estrutura importável (PS 7.7)

Obrigatório para import YAML sem *Could not load YAML Entity Store*:

| Item | Detalhe |
|------|---------|
| `fragment/_parent.yaml` | `type: Root` |
| Cadeia `_parent` | `Service` → `NetService`; serviço HTTP → `HTTP`; `Policies/{grupo}` → `CircuitContainer` |
| `System/` | `Filter Categories`, `Policy Categories`, `Entity Store Configuration` |
| `META-INF/types/` | Junction via `apim-policies/policies/_shared/scripts/link-meta-inf-types.ps1` → BlankConfiguration do **GatewayHome alinhado ao productVersion do ambiente alvo**; **não commitar** |
| Listeners | `HTTP` + `InetInterface` (porta) + `XMLFirewall` (path) — padrão `portaltraffic`; **nunca** `CircuitContainer` no nó de serviço |
| `_fragment.yaml` | `addIfAbsent` = ancestrais (`/System`, `/Environment Configuration/Service`); `addOrReplace` = políticas/serviço/auth — **sem overlap** de PKs |
| PKs | Não listar PKs inválidos (ex. `//contact` se filho já está em `//api/v1,*`) |
| Passphrase | `passphraseTest: aHR0cDsvL3d3dy52b3JkZWwuY29t` + `httpAuthPass: Y2hhbmdlbWU=` em BasicProfile |
| Groovy | Cada `{{file "…groovy"}}` → ficheiro existente em `…-Files/`; **não inventar** `import` Axway |

### Groovy / Script filter — imports (obrigatório)

**Nunca inventar classes `com.vordel.*`.** Só usar APIs vistas em scripts que já compilam no Gateway (repo `policies/`, Script library do PS, RAG).

| Precisa de… | Usar | **Não** usar |
|-------------|------|--------------|
| Trace em circuito | **TraceFilter** inline no FilterCircuit (`traceMsg`, `traceAttributes`, `traceBody`, `doIndent`, `traceLevel`) | Groovy `Trace.info`; policy separada só para trace; `CircuitDelegateFilter` → trace (YamlPK import) |
| Log em script | `import com.vordel.trace.Trace` → `Trace.info` / `debug` / `error` (só quando TraceFilter não couber) | `com.vordel.trace.Tracker` (não existe) |
| Body JSON outbound | Groovy → atributo (ex. `outbound.json`) → **ChangeMessageFilter** `name: Set Message` | `Body.create` no Groovy se Set Message existe downstream |
| Body HTTP (fallback) | `Body`, `ContentType(Authority.MIME, …)`, `HeaderSet` + `ByteArrayContentSource` (só sem Set Message) | `ContentType(String,String)`; `Body.create(ct, true)` |
| Headers MIME | `HeaderSet.getHeaders(String)` | `getHeaderValues(String)` (não existe no Gateway) |
| JSON | `org.codehaus.jettison.json.*` ou APIs MIME já usadas no repo | |
| `envSettings.props` | **Set Attribute** com `${env.NOME}` → depois `msg.get("attr")` no Groovy | `Tracker.getProperty`, `System.getenv` para `env.*` |

#### Trace — TraceFilter inline

Para trace em circuitos de policy, usar **`type: TraceFilter`** como filho **inline** do `FilterCircuit` — **não** policy FilterCircuit separada só para trace, **não** `CircuitDelegateFilter` para delegar a um circuito de trace.

Campos: `traceMsg`, `traceAttributes`, `traceBody`, `doIndent`, `traceLevel` (ex. `5`).

#### Padrão preferido: Groovy → JSON attribute → Set Message

Para montar body JSON outbound, **não** usar `Body.create` no Groovy quando o circuito tem **ChangeMessageFilter** downstream:

1. **Groovy** monta JSON string → atributo de mensagem (ex. `msg.put("outbound.json", …)`)
2. **ChangeMessageFilter** `name: Set Message`, `outputContentType: application/json`, `body: ${outbound.json}`
3. **TraceFilter** inline (opcional)
4. **Connect to URL**: `body: ${content.body}`, `sendReceivedContentHeaders: false`

Exemplos completos: **apim-policies** → `example-policy-package/README.md` (ou README do pacote em questão).

#### Portal API v1.4 payloads

Consultar OpenAPI do ambiente (`api-manager-*.json` / docs Axway) e exemplos validados no README do pacote em **apim-policies**.

#### `ContentType` / `Body.create` (fallback — só quando **não** há Set Message downstream)

JAR: `apigateway/system/lib/plugins/vordel-mime-*.jar`. Construtor real:

```java
public ContentType(Authority authorityCT, String basicMime)  // Authority: MIME | URI
public static Body create(HeaderSet headers, ContentType ct, ContentSource source)
```

Padrão correto (Groovy):

```groovy
import com.vordel.mime.Body
import com.vordel.mime.ContentType
import com.vordel.dwe.ByteArrayContentSource

def ct = new ContentType(ContentType.Authority.MIME, "application/json")
def body = Body.create(null, ct, new ByteArrayContentSource(payload.getBytes("UTF-8")))
msg.put("content.body", body)
```

**Connect to URL após body inbound consumido (Receive):** ver exemplos em **apim-policies** (Set Message + Prepare Outbound + Connect localhost:8075).

**JSR223 Groovy:** `def` no nível do script **não** fica visível em métodos auxiliares (`MissingPropertyException`). Constantes usadas em helpers → variável local **dentro** do método.

```groovy
import com.vordel.mime.HeaderSet
msg.put("http.headers", headers)  // Content-Type + Content-Length
msg.put("http.content.headers", new HeaderSet())
```

**Não** usar (falha em runtime — aborta Portal Alert / circuit):

```groovy
new ContentType("application", "json")   // Could not find matching constructor
Body.create(ct, true); body.write(...); body.rewind()  // create(ct,boolean) não existe
```

**Sintoma em Traffic Monitor (Portal Alert):** entidade APIM criada (INFO), depois policy `On Application Approved` (ou similar) → filter Scripting Language **ABORTED** → HTTP **500** na UI; trace: `Could not find matching constructor for: com.vordel.mime.ContentType(String, String)`. A app/org pode existir no registry; o alerta/sync falhou no envelope.

**Sintoma Portal API (resposta errada):** alert Send síncrono + Connect ao peer pode substituir a resposta Portal. Ver fix com **Store Message** / **Restore Message** no README do pacote em **apim-policies**.

Erros típicos:

```
unable to resolve class com.vordel.trace.Tracker
Could not find matching constructor for: com.vordel.mime.ContentType(String, String)
```

Checklist Script filter:
1. Copiar imports de um `.groovy` existente no mesmo pacote ou Script Group (ver **apim-policies**).
2. Preferir filtros Axway (Set Attribute, Connect to URL) a lógica inventada no script.
3. `def invoke(msg)` obrigatório; variáveis locais (não globais).
4. Confirmar que cada `{{file "…groovy"}}` existe no disco.
5. APIs `com.vordel.mime.*`: confirmar no JAR (`plugins/vordel-mime-*.jar`) / CFR — não inventar construtores.
6. Após corrigir `.groovy`, regenerar XML Federated (`yaml-frag-to-xml` / `axway_apim_fragment_yaml_to_xml`) — o XML embute o script; YAML sozinho não actualiza FED XML.

Referências de layout: `BlankConfiguration-VordelGateway`, FactoryConfiguration `portaltraffic`, `config`.

#### Erros de import → correção

| Mensagem | Fix |
|----------|-----|
| Could not load YAML Entity Store | `META-INF/types` (junction via `link-meta-inf-types.ps1`) |
| NetService does not allow CircuitContainer | Serviço = `HTTP`, não `CircuitContainer` |
| Override and addition directive sets cannot overlap | Separar `addIfAbsent` vs `addOrReplace` |
| No Passphrase Details | Entity Store + `passphraseTest` + BasicProfile `httpAuthPass: Y2hhbmdlbWU=` |
| No YAML entity found for PK … | YAML ausente ou PK errada em `_fragment.yaml` |
| Cannot resolve reference /Policies/… | Policy/`_parent.yaml` ausente ou nome divergente |
| `fragmentPath` rejected (security) | `validate_submit` + `files`, não path Windows em `fragment_validate` |
| `ContentType(String, String)` / Script ABORTED / Alert 500 | Preferir Set Message; fallback: `ContentType(Authority.MIME, …)` + `Body.create(null, ct, ByteArrayContentSource)` |
| `getHeaderValues` / MissingMethodException em HeaderSet | Usar `headers.getHeaders(name)` (Prepare Outbound APIM Call) |
| Portal **400 Bad Request** / Connect to URL sem body (só `Expect: 100-continue`) | Set Message + Prepare Outbound (`Content-Length`); limpar `http.content.headers`; URL `https://localhost:8075` |
| Portal **409** upsert / loop bidirecional | Aceitar **409** no soft-call → marcar idempotência → 200 |
| Loop enable/disable após status PUT | Marcar “já sincronizado” antes do PUT; skip call se já no estado alvo |
| `${var}` em string Groovy = selector Axway | Usar `+ var +` (concatenação); validar script embutido no `PrimaryStore.xml` após export FED |
| `unable to resolve class …Tracker` | TraceFilter para trace; `com.vordel.trace.Trace` só em script; env via Set Attribute `${env.*}` |
| `Unable to find YamlPK …/Trace After …` | TraceFilter **inline**; regenerar XML Federated — não `CircuitDelegateFilter` para trace |
| `Widget is disposed` (import XML) | Erro UI Eclipse/SWT — ver log PS; passphrase **vazia**; XML = `fragment-xml/*-fragment.xml` via `yaml-frag-to-xml.py` |
| `Couldn't locate sub-entity: [SaveToFileFilter]name=Persistence Details` | Filtros complexos (ex: `SaveToFileFilter`) exigem sub-entidade filha (`Persistence Details`). Ao criar via YAML/XML, incluir o filho correspondente ou configurar via Policy Studio GUI. |
| `Unknown Entity for key: /[CacheManager].../[Cache]name=...` | Filtros de cache (`IsCachedAttributeFilter`, `CacheAttributeFilter`) referenciam caches que não existem no `Cache Manager` alvo. Criar a Cache antes ou incluí-la no fragmento. |
| `javax.el.ELException: Could not resolve function '...'` (ex: `bodyPreview`) | Expressão `${function()}` não é uma função EL válida no Axway UEL parser. Usar atributos padrão `${attr}` ou calcular o valor dentro do script Groovy/JS antes do filtro. |
| `No value to substitute for ${env.*}` | Variáveis de ambiente `${env.*}` sem valor padrão em `EnvSettingsStore.xml` / `Environment Settings`. Adicionar valor ou configurar no Target Environment. |
| Import `from-yaml.xml` mid-step | **Não** importar export intermédio — só XML final Federated |
| `Cannot import due to version mismatch for type 'RemoteHost'` (ex. 20→21) | Versões de tipo vêm do **ambiente alvo** (FED/types), não de guess local — ver §5 |

#### 3e. Best Practices & Critical Rules for XML & FED Fragments

1. **Always Keep Both Formats (.YAML and .XML) Synchronized:**
   - **Modular Development (YAML):** Used for authoring, clean Git versioning, and decoupled scripts (`{{file "..."}}`).
   - **Deployment & Legacy Import (XML):** Required for direct Policy Studio GUI import without full YAML migration, and for legacy XML-based FEDs.
   - Whenever editing a `.groovy`, `.js`, or `.yaml` file, the matching XML fragment (`cases/<case>/policies/<pkg>-xml/<pkg>-fragment.xml`) **MUST** be regenerated via `FederatedEntityStore.exportContents` or official build tooling.

2. **Dependency Isolation (Caches, KPS, Certs):**
   - Policies depending on global resources (e.g., Caches in `Cache Manager`, Key Property Stores in `Key Property Stores`, or Certificates in `Certificates and Keys`) will fail upon Policy Studio load (`Unknown Entity for key`) if those resources do not exist in the base project.
   - **Rule:** Include supporting resources in the fragment or document them as environment provisioning prerequisites.

3. **Mandatory Sub-Entities in Composite Filters:**
   - Certain Axway filters are composite (Parent Filter + Sub-Entities). Example: `SaveToFileFilter` requires a `Persistence Details` sub-entity defining directory and format.
   - Never instantiate incomplete composite filters manually. Always derive from official Policy Studio reference exports.

4. **UEL (Unified Expression Language) Selector Syntax:**
   - Do not invent non-existent custom functions like `${bodyPreview()}`, `${formatDate()}` in log fields or filter attributes.
   - All custom manipulation must occur inside `Scripting Language` filters (Groovy/JS), writing results to message attributes (`msg.put("attr.name", val)`), which are then consumed via `${attr.name}`.

5. **REST API Repository (Native Gateway Mode without API Manager):**
   - **Mandatory Route Registration:** In Native Gateway mode (without API Manager), APIs are registered directly in the **REST API Repository** (`CoreAPIBroker` and child `CoreAPIMethod` nodes).
   - **Premature 404 Trap:** Every route invoked by client or test suites (including fault test paths like `/unhandled-internal-fault`) **MUST** have a corresponding `CoreAPIMethod` registered. If the path does not exist in the REST repository, `APIBroker` immediately returns **HTTP 404 (Resource Not Found)** before invoking any routing policy or global fault handler.
   - **Dual-Mode Routing via Elvis Operator (`?:`):**
     To allow policies to execute seamlessly under both **API Manager** (where the target URL arrives dynamically in `${destinationURL}`) and **REST API Repository** (where `${destinationURL}` is null):
     ```xml
     <!-- ConnectToURLFilter url -->
     ${destinationURL ?: 'https://backend.internal.example.com/oauth/token'}
     ```
     Axway's UEL selector (`com.vordel.el.Selector`) natively supports the Elvis operator. If `${destinationURL}` is populated, it takes precedence; if null, it smoothly falls back to the configured URL without execution errors.

6. **The `[invalid field]` Interpolation Trap in Fault Handlers:**
   - In `ChangeMessageFilter` (such as RFC 7807 problem details generators), referencing `${http.response.status}` or `${http.request.path}` during internal failures where **no backend call was made** causes the selector to evaluate to the literal string `[invalid field]` in the output JSON.
   - **Rule:** Use Elvis fallbacks (`${http.response.status ?: 500}`) or hardcode fixed status codes in internal fault templates to guarantee sanitized output.

7. **Explicit Failure Routing (`failureNode`) on Critical Filters:**
   - Intermediate validation filters (`ExtractAttributesFilter`, Bearer prefix stripping, `JWEFilter` decryption, `VerifyJWTFilter` signature verification) **MUST NEVER** fail unhandled.
   - Configure the `failureNode` attribute explicitly pointing to dedicated error formatting filters (e.g. 400 Bad Request for malformed JWE, 401 Unauthorized for invalid tokens with RFC 7807 payloads).
   - Without `failureNode`, validation failures abort the entire circuit and return generic unformatted 500 errors.

8. **Proper Composition of `CompareAttributeFilter` (`AttributeCompare` Sub-Entities):**
   - In the Axway EntityStore, `CompareAttributeFilter` does not store rules as flat fields. It requires child entities of type `AttributeCompare` linked via `parentPK`.
   - Canonical pattern to validate backend HTTP 2xx status:
     - Parent Filter: `CompareAttributeFilter` (`matchingRule: MATCH_ALL`)
     - Child Entity: `AttributeCompare` (`attrName: ${http.response.status}`, `matchType: MATCHES`, `expression: ^2[0-9]{2}$`).

9. **Subject DN Format Variations in mTLS (`extclients`):**
   - When authenticating client certificates via API Manager (`/api/portal/v1.4/applications/{id}/extclients`), different TLS libraries format Subject DNs with or without spaces after commas:
     - `CN=partner-client, O=Partner Org, C=US`
     - `CN=partner-client,O=Partner Org,C=US`
     - `/CN=partner-client/O=Partner Org/C=US`
     - `partner-client` (CN only)
   - Register all expected format variations in `extclients` or normalize the Subject DN attribute inside policy before authentication lookups.

10. **Direct FED Manipulation via MCP & Mandatory SHA256 Re-Hashing:**
    - When downloading the active FED via `axway_apim_deployment_archive_get` and modifying entity XMLs (`PrimaryStore-*.xml`, `ListenersStore-*.xml`):
    - The `.fed` archive contains matching `.sha256` checksum files for each store XML.
    - Any direct edit **MUST** recalculate and overwrite the matching `.sha256` checksum (`hashlib.sha256(content).hexdigest()`) before re-zipping the `.fed`. Otherwise, the Gateway rejects the deployment due to integrity verification failure.

### 4. Validate

Prefer MCP tools when the agent runs against this MCP server (Python 3 on MCP host). **Não depende de yamles no PC do utilizador** — Tier 1 usa Gateway no container (`/opt/Axway`).

#### Ladder de validação (ordem)

1. **Checklist estático** — estrutura, `_fragment.yaml`, groovy, types (ver secção 3b)
2. **`yamles validate -s yaml:file:./fragment`** — local com Axway **ou** MCP Tier 1
3. **Policy Studio** — File → Import → Configuration Fragment → pasta `fragment/`
4. **MCP** — pacote na imagem: `packages_list` → `fragment_validate`; só local: `validate_submit` + mapa `files`

#### Árvore de decisão (não inventar `fragmentPath`)

```
Pacote na imagem MCP?  → packages_list → fragment_validate(fragmentPath)
Política só local?     → validate_submit:
                           Preferir files: { "fragment/META-INF/_fragment.yaml": "<base64>", ... }
                           Ou archiveBase64 se já tem tar.gz ou agente pode criar tar localmente
Nunca inventar fragmentPath como /app/teste/... no MCP
```

| Situação | Tool | `fragmentPath` / upload |
|----------|------|-------------------------|
| Instalado na imagem | `axway_apim_fragment_packages_list` → `axway_apim_fragment_validate` | `fragmentPath` = package ROOT (from packages_list) |
| Só no workspace do agente | `axway_apim_fragment_validate_submit` | `files` map ou `archiveBase64`; opcional `packageLabel` |

**`fragmentPath` (pacotes instalados):** raiz do pacote relativa ao repo — **não** o subdiretório `fragment/`. Paths fora de `policies/` (whitelist) são rejeitados.

#### Workflow agente — política local (`validate_submit`)

1. Ler ficheiros do path indicado pelo utilizador (ex. `C:\projeto\minha-policy\...`).
2. Construir mapa `files` com paths **relativos ao package root** e conteúdo em **base64** (ou gerar um arquivo `.tar.gz` e enviar via `archiveBase64`).
3. Chamar `axway_apim_fragment_validate_submit`.

##### Exemplo de Payload JSON para `axway_apim_fragment_validate_submit`:
```json
{
  "packageLabel": "dillards-poc",
  "files": {
    "META-INF/_fragment.yaml": "<base64_content>",
    "Policies/_parent.yaml": "<base64_content>",
    "Policies/01_OAuth_RS256.yaml": "<base64_content>",
    "Policies/02_JWE_JWS.yaml": "<base64_content>",
    "Policies/03_Streaming.yaml": "<base64_content>",
    "Policies/04_FaultHandler.yaml": "<base64_content>",
    "scripts/sign_jwt.groovy": "<base64_content>",
    "scripts/encrypt_jwe.groovy": "<base64_content>",
    "scripts/format_rfc7807.groovy": "<base64_content>"
  },
  "strict": false
}
```

##### Como o MCP processa o envio:
1. Descompacta/grava todos os arquivos na estrutura exata de diretórios dentro de um sandbox temporário (`policies/.sandbox/<label>`).
2. Executa a validação sintática (Tier 0) e, se o `gatewayHome` estiver disponível, executa a validação com o compilador Axway `yamles validate` (Tier 1).
3. Ao finalizar, remove automaticamente o diretório sandbox para evitar resíduos.

**Limites:** máx. **500 ficheiros**, **10 MB** total; sandbox ephemeral em `policies/.sandbox/` (purge automático após validação).

#### Tiers de validação

| Tier | Tools | Requisitos |
|------|-------|------------|
| **0 — Offline** | `axway_apim_fragment_validate`, `axway_apim_fragment_validate_submit`, `axway_apim_fragment_sync_ps_project` | Python 3 apenas |
| **1 — Axway libs** | yamles/import dry-run via validate; `axway_apim_fragment_yaml_to_xml` | `gatewayHome` resolvido: parâmetro, `instanceId`+mapeamento, `AXWAY_GATEWAY_HOME`, ou `config/axway-gateway-homes.json` |

Diagnóstico de mapeamento: `axway_apim_fragment_gateway_resolve`. Copiar `config/axway-gateway-homes.example.json` → `config/axway-gateway-homes.json`.
> 💡 **Default Local Axway Installation (Windows):**
> On Windows workstations, the standard Axway Gateway runtime is installed at `C:\Axway-7.7.20260228` with binaries at `C:\Axway-7.7.20260228\apigateway\Win32\bin` (`jython.bat`, `yamles.bat`, `projpack.bat`). Agents can invoke these utilities directly or configure `gatewayHome: "C:\\Axway-7.7.20260228"`.

> - Complete JARs library (all product plugins, core, and API Manager modules): `C:\Axway-7.7.0\apigateway` (including `system/lib/*.jar` and `system/lib/plugins/*.jar`). Agents can inspect these JARs for deep bytecode reverse-engineering and runtime filter mechanics.

### API Manager Outbound mTLS Integration Pattern
When configuring custom routing or policies that invoke backends via API Manager Authentication Profiles with mTLS (Mutual TLS):
- The API Manager engine automatically injects SSL context into `ConnectToURLFilter` / `ConnectionFilter` through `SslAuthNProfileAttributesProvider`.
- **Mandatory Filter Naming Rule:** The filter name must match `isCompliantFilter`, which checks if `filter.getName().startsWith("apimanager.outbound.ssl")` (or contains `.outbound.ssl`).
- When this naming prefix is used, the gateway runtime dynamically binds `params.ssl.cacertificates` and the client SSL certificates defined in the Virtualized API's Outbound Authentication Profile.


Local shell equivalents:

```bat
yamles validate -s yaml:file:.\fragment -p ""

### 8. Import & Merge into FED (Workflows)

Once the fragment is authored, validated, and converted (if needed):

#### Workflow A: Import via Policy Studio (UI)
1. **Open Active FED:** In Policy Studio, select `File` → `Open` → `Deployment Archive (.fed)` and select the downloaded `current-active.fed`.
2. **Import Fragment:**
   - **If XML FED:** Select `File` → `Import` → `Configuration Fragment` → select the converted XML fragment file (e.g. `fragment-xml/*-fragment.xml`). Leave passphrase empty.
   - **If YAML FED:** Select `File` → `Import` → `Configuration Fragment` → select the `fragment/` folder root.
3. **Verify Imported Artifacts:**
   - Confirm policies are visible under `Policies` tree.
   - Confirm Listeners / Paths are registered under `Environment Configuration` → `Listeners`.
   - If Portal Alerts were added, check `API Manager Traffic` → `Portal Alerts`.
4. **Export Updated FED:**
   - Select `File` → `Export` → `Deployment Package (.fed)`.
   - Save as `fed.fed` (ready for deployment).

#### Workflow B: Automated `ps-project` Sync (Headless / Repo)
When working with policy packages containing a `ps-project-with-sync/` structure:
1. Run `axway_apim_fragment_sync_ps_project` to synchronize `fragment/` modifications into `ps-project-with-sync/`.
2. Package the project into a `.fed` using `projpack` (or Axway CI build pipeline).

# Package-specific scripts: see apim-policies/policies/<package>/scripts/
```


---

## 8b. Local Sandbox Testing (Podman Compose — Pre-Deploy Validation)

Before pushing policies to remote Kubernetes environments (`/merge` volume rollout) or production clusters, the agent should validate the newly compiled FED in a **local containerized sandbox**.

### Key Advantages of Local Sandbox Testing:
1. **Zero Impact on Shared Clusters:** Prevents breaking shared lab or production deployments if a policy has runtime initialization errors (missing certificate, syntax error in Groovy script, unresolved filter reference).
2. **Fast Feedback Loop:** Rebuilding and restarting containers locally takes under 15 seconds compared to several minutes for remote K8s rollouts.
3. **No Cassandra Required:** When validating policies, routing, and filters on standard HTTP traffic interfaces (port 8080), **Cassandra is completely unnecessary**. Cassandra is only required when exercising the API Manager developer portal (port 8075) and its virtualized traffic interface (port 8065).

### Architecture of the Minimal Local Sandbox:
* **`anm` (Admin Node Manager):**
  * Port `8090` (UI and REST Management API), `8091`.
  * Default credentials: `admin` / `changeme`.
  * Manages the local topology and provides live trace/metrics visibility.
* **`apigateway` (API Gateway Traffic Runtime):**
  * Port `8080` (HTTP traffic nativo).
  * *(Port 8065 is exclusively for API Manager virtualized traffic and requires Cassandra).*
  * Automatically registers into ANM (`QuickStartGroup`).
  * Executes policies, Groovy scripts, filters, and routing.

### Podman on Windows / WSL2 Setup & Fixes:
1. **Compose Provider:**
   `podman compose` expects an external provider. Download official `docker-compose-windows-x86_64.exe` to `C:\Users\<user>\AppData\Local\Programs\Podman\docker-compose.exe`. Optionally create `docker.bat` with `@podman %*` for seamless `docker` CLI compatibility.
2. **WSL2 cgroup v2 controller fix (`crun: controller pids is not available`):**
   In WSL2, create `/etc/containers/containers.conf.d/cgroup.conf` inside the Podman VM:
   ```toml
   [engine]
   cgroup_manager = "cgroupfs"
   ```
   Then restart the Podman socket: `systemctl restart podman.socket`.
3. **WSL2 Network Access:**
   Rootful Podman containers bind to the WSL2 virtual adapter. Retrieve the WSL IP dynamically:
   ```powershell
   $wslIp = (wsl -d podman-machine-default ip -4 addr show eth0 | Select-String "inet\s+(\d+\.\d+\.\d+\.\d+)").Matches.Groups[1].Value
   ```
   Access URLs:
   * ANM: `https://$($wslIp):8090` (Login: `admin` / `changeme`)
   * Traffic HTTP: `http://$($wslIp):8080`

### Sandbox Compose Specification (`local-apim/docker-compose.yml`):
```yaml
version: "3.7"

services:
  anm:
    image: docker.repository.axway.com/apigateway-docker-prod/7.7/admin-nodemanager:7.7.0.20260228-3-BN0317-ubi9
    container_name: anm
    hostname: anm
    ports:
      - "8090:8090"
      - "8091:8091"
    environment:
      - ACCEPT_GENERAL_CONDITIONS=yes
      - ACCEPT_EULA=yes
      - DOMAIN_KEY_PASSPHRASE=SECRET123
      - EMT_HEAP_SIZE_MB=1024
      - EMT_TRACE_LEVEL=INFO
      - APIGW_LOG_TRACE_TO_FILE=true
      - APIGW_LOG_TRACE_JSON_TO_STDOUT=false
    volumes:
      - ./licenses:/opt/Axway/apigateway/conf/licenses:Z
    restart: unless-stopped

  apigateway:
    image: docker.repository.axway.com/apigateway-docker-prod/7.7/gateway:7.7.0.20260228-3-BN0317-ubi9
    container_name: apigateway
    hostname: apigateway
    depends_on:
      - anm
    ports:
      - "8080:8080"
      - "8065:8065"
    environment:
      - ACCEPT_GENERAL_CONDITIONS=yes
      - DOMAIN_KEY_PASSPHRASE=SECRET123
      - EMT_DEPLOYMENT_ENABLED=true
      - EMT_ANM_HOSTS=anm:8090
      - GROUP_ID=QuickStartGroup
      - DOMAIN_ID=prod
      - EMT_HEAP_SIZE_MB=1024
      - EMT_TRACE_LEVEL=INFO
      - APIGW_LOG_TRACE_TO_FILE=true
      - APIGW_LOG_TRACE_JSON_TO_STDOUT=false
      - APIGW_LOG_OPENTRAFFIC_OUTPUT=none
    volumes:
      - ./licenses:/opt/Axway/apigateway/conf/licenses:Z
      - ./fed.fed:/merge/fed:Z
      - ./mandatoryFiles.yaml:/merge/mandatoryFiles:Z
      - ./merge/apigateway:/merge/apigateway:Z
    restart: unless-stopped
```

### Validation Procedure (Pre-Deploy Step):
1. **Start the local sandbox:**
   ```powershell
   Push-Location local-apim
   podman compose up -d
   Pop-Location
   ```
2. **Verify ANM Topology Registration:**
   ```powershell
   curl.exe -k -s -u admin:changeme https://${wslIp}:8090/api/topology
   ```
   Ensure `apigateway` appears under `QuickStartGroup` with status `enabled: true`.
3. **Execute Policy Traffic Tests:**
   Send test HTTP/HTTPS requests to `http://${wslIp}:8080/<path>` or run automated test suites (`python tests/run_all_tests.py`).
4. **Inspect Runtime Logs & Traces:**
   ```powershell
   podman logs -f apigateway
   ```
   Confirm no unhandled exceptions, Groovy class loading errors, or policy failure aborts occur.
5. **Proceed to Step 9:** Once local validation succeeds, promote the tested `.fed` to Kubernetes.

---

## 9. Deploy Strategy & Kubernetes `/merge` Volume Lifecycle

When deploying newly authored or modified policies (`.fed` or YAML packages) to Axway API Gateway environments running on Kubernetes (e.g. `apim-lab` or production), the AI agent must base its deployment strategy on the canonical scripts in this repository:

### Core Scripts Reference

1. **Validation Engine:** [`resources/fragment/scripts/validate-fragment-generic.py`](../../resources/fragment/scripts/validate-fragment-generic.py)
   - Python / Jython validator for checking entity graph integrity, `_parent.yaml`, `META-INF/_fragment.yaml` directives (`addIfAbsent`/`addOrReplace`), and PK references before packaging into a FED.
   - Usable locally via Python 3 / Jython or remotely via MCP tool `axway_apim_fragment_validate_submit`.

2. **K8s Deploy & Rollout Helper:** [`scripts/deploy-gateway-fed-helpers.ps1`](../../scripts/deploy-gateway-fed-helpers.ps1)
   - Encapsulates target pod resolution (`Get-ApimgrPodName`), artifact copying (`Copy-ArtifactToPod`), and rollout orchestration (`Restart-Deployments` / `Wait-DeploymentsReady`).

### The Kubernetes `/merge` Architecture

In Axway Gateway containerized topologies (see `values-apim-lab-*.yaml` / `values-*.yaml`):
- Both `apimgr` and `apitraffic` pods mount a persistent configuration volume at **/merge** (`mountPath: /merge`, e.g. `gw-external-config-lab` PVC).
- Upon pod startup / restart, the Axway Gateway engine merges external FED archives located at `/merge/fed.fed` or YAML packages at `/merge/yaml.tar.gz`.

### Standard Deployment Lifecycle (Agent Playbook)

Follow this 4-step sequence for end-to-end policy rollout:

```
[ Step 1: Validate ] ──────> [ Step 2: Package/Export ] ──────> [ Step 3: Copy to /merge ] ──────> [ Step 4: Rollout & Verify ]
 validate-fragment-generic.py    Generate .fed or yaml.tar.gz    deploy-gateway-fed-helpers.ps1     rollout restart + MCP checks
```

#### Step 1: Pre-flight Validation
Run the generic fragment validator against the policy workspace:
```bash
python3 resources/fragment/scripts/validate-fragment-generic.py --fragment-path <path/to/fragment>
# OR via MCP tool:
# axway_apim_fragment_validate_submit(files={...})
```

#### Step 2: Artifact Preparation
Ensure the compiled `.fed` (e.g. `fed.fed`) or `yaml.tar.gz` is present in the staging folder.

#### Step 3: Inject Artifact into Pod Volume (`/merge`)
Use `scripts/deploy-gateway-fed-helpers.ps1` to upload the artifact directly to the `/merge` mount point of the target Gateway manager pod:
```powershell
# Dot-source the helper functions
. scripts/deploy-gateway-fed-helpers.ps1

# Define environment profile
$profile = @{
    Key           = "lab"
    InstanceLabel = "apim-lab"
    FedDest       = "/merge/fed.fed"
    ApimgrDeploy  = "apim-lab-gateway-apimgr"
    ApitrafficDeploy = "apim-lab-gateway-apitraffic"
}

# Copy FED to pod
Copy-EnvironmentArtifacts -Profile $profile -Namespace "axway" -FedFile "path/to/fed.fed"
```
*(Under the hood, this executes `kubectl cp ./fed.fed axway/<pod-apimgr>:/merge/fed.fed -c gateway`)*.

#### Step 4: Orchestrate Rollout & Verify Health
Restart the Gateway deployments to apply the new merged configuration and monitor status:
```powershell
Restart-AndWait-Environment -Profile $profile -Namespace "axway" -TimeoutSeconds 300
```
Verify the active runtime state with MCP tools:
- `axway_apim_topology_list`: Confirm all instances report active and running.
- `axway_apim_deployment_archive_get`: Confirm the merged `.fed` active in the runtime.
- `axway_apim_traffic_search`: Validate live proxy responses.

### 5. Import

Policy Studio → **File → Import → Configuration Fragment**.

| Formato | O que importar |
|---------|----------------|
| **YAML** | Pasta `fragment/` com `META-INF/types` junction do **target** (`link-meta-inf-types.ps1`) |
| **XML** | Só `fragment-xml/*-fragment.xml` gerado por `yaml-frag-to-xml.py` / `axway_apim_fragment_yaml_to_xml` — **não** `from-yaml.xml` intermédio |
| Passphrase | **Vazia** (`passphraseTest` no fragmento) |

Exemplo completo: **apim-policies/policies/example-policy-package/** (YAML + XML FED).

#### Type catalog versions (obrigatório antes de importar no target)

Antes de ship/import de um Configuration Fragment no Gateway/PS do **ambiente alvo**, as versões do catálogo de tipos (`RemoteHost`, Cache, etc.) têm de coincidir com o Entity Store **desse** ambiente — **não** com um guess a partir da install Axway local do agente.

**Como obter do ambiente (via MCP):**

1. Preferir live: `axway_apim_topology_list` → `productVersion` / `instanceId` → `axway_apim_deployment_archive_get` (FED) → extrair (agente) → inspecionar `META-INF/types` / defs (ou YAML fed2yaml) pela `version` do tipo (ex. RemoteHost). Opcional: comparar com `realizedTypes` / `META-INF/types` do fragmento ou tar.gz.
2. Se houver mapeamento Gateway home (`axway_apim_fragment_gateway_resolve` / `config/axway-gateway-homes.json`): usar BlankConfiguration `META-INF/types` desse `gatewayHome` **só** se o `productVersion` for o da topologia — ainda ancorado no env, não numa cópia aleatória local.
3. **Não** assumir que o build Axway no PC do agente = lab/prod. Sintoma: `Cannot import due to version mismatch for type 'RemoteHost'. Changing version is not allowed upgrading from 20 to 21.` (números **exemplo** de um catálogo Blank 7.7 — ler a versão real no FED/types do target).
4. Fix: regenerar fragment/tar.gz com catálogo alinhado à versão do **target**; ou importar XML Federated regenerado contra esse gatewayHome. Nunca bump cego de campos `version` sem os fields dessa versão de tipo.

### Groovy — **não** usar `${variável}` em strings do script

O Gateway pré-processa `${…}` no **texto do script** como selector Axway (não como GString Groovy). Ex.: `path = "/applications/${targetAppId}/extclients"` → `applications/[invalid field]/extclients` em runtime.

| Errado | Correto |
|--------|---------|
| `"/api/.../applications/${targetAppId}/extclients"` | `"/api/.../applications/" + targetAppId + "/extclients"` |

Padrão do repo: `Build App Status Request`, `Build Delete App Request` usam concatenação. Após editar `.groovy`, regenerar XML Federated.

**FED/XML:** import repetido do fragment XML pode **não** substituir scripts já embutidos em `PrimaryStore.xml` — validar no projeto (`PrimaryStore.xml` ou grep no pod) antes de `export-fed`. Se necessário, patch manual + re-export.

## Headless Policy Studio (Programmatic & CLI Automation)

O Policy Studio Desktop não possui um executável CLI direto próprio, mas a Axway fornece os binários e JARs runtime oficiais dentro do diretório do **API Gateway (`$AXWAY_GATEWAY_HOME/apigateway`)** para manipulação 100% programática de projetos e FEDs:

---

### 1. Toolchain Programático Disponível

| Tecnologia / Binário | Onde Executa | Tipo de Projeto | Objetivo Principal |
|---|---|---|---|
| **`yamles`** | `apigateway/posix/bin/yamles` (ou `Win32\bin\yamles.bat`) | YAML Entity Store | Validação e importação programática de fragmentos YAML em projetos YAML. |
| **Jython + `EntityStoreAPI`** | `apigateway/posix/bin/jython` (ou `Win32\bin\jython.bat`) | XML Federated & YAML | Executa scripts Python usando os JARs da Axway (`vordel-core.jar`, `vordel-es.jar`, `vordel-archive.jar`). |
| **`projpack`** | `apigateway/posix/bin/projpack` | Qualquer Projeto | Empacota uma pasta de projeto Policy Studio diretamente em arquivo `.fed`. |
| **MCP Tools (`Tier 1`)** | Servidor MCP (`axway-mcp`) | YAML & XML | `axway_apim_fragment_yaml_to_xml` executa o compilador Axway dentro do container. |

---

### 2. Automação Programática em Projetos YAML (`yaml.tar.gz`)

1. **Importar o fragmento YAML no projeto:**
   ```bash
   yamles import -s ./policies/dillards-poc -t ./gateway-yaml-project -ar -c -r
   ```
   *(Flags: `-ar` = addOrReplace, `-c` = commit, `-r` = recursive)*

2. **Empacotar para deploy em Kubernetes `/merge`:**
   ```bash
   tar -czf yaml.tar.gz -C ./gateway-yaml-project .
   ```

---

### 3. Automação Programática em Projetos XML Federated (`.fed`)

Para importar fragmentos XML em um projeto FED Federated sem abrir a interface gráfica do Policy Studio, utiliza-se o Jython nativo do Gateway carregando as classes `com.vordel.es.*` e `com.vordel.archive.*`:

#### Exemplo Canônico de Script Jython (`import_fragment_and_pack.py`):
```python
import sys
from com.vordel.es import EntityStoreFactory
from com.vordel.es.impl.federated import FederatedEntityStore
from com.vordel.archive import DeploymentArchive

# 1. Carregar Entity Store do Projeto XML
project_dir = sys.argv[1]   # ex: ./gateway-fed-project
fragment_xml = sys.argv[2]  # ex: ./policies/dillards-poc-xml/dillards-poc-fragment.xml
output_fed = sys.argv[3]    # ex: ./gateway.fed

url = "federated:file:" + project_dir + "/configs.xml"
es = EntityStoreFactory.createEntityStore(url)
es.connect(url, {})

# 2. Importar o fragmento XML validado
print("[i] Importing XML fragment into Federated Entity Store...")
es.importConfiguration(fragment_xml)

# 3. Gerar o FED empacotado (.fed) com a classe DeploymentArchive nativa
print("[i] Packaging into Deployment Archive (.fed)...")
archive = DeploymentArchive(project_dir)
archive.write(output_fed)
print("[✔] Successfully generated FED: " + output_fed)
```

#### Como executar via CLI/Script:
```powershell
# Windows
& "$env:AXWAY_GATEWAY_HOME\apigateway\Win32\bin\jython.bat" import_fragment_and_pack.py ./gateway-fed-project ./policies/dillards-poc-xml/dillards-poc-fragment.xml ./gateway.fed
```
```bash
# Linux / Container
$AXWAY_GATEWAY_HOME/apigateway/posix/bin/jython import_fragment_and_pack.py ./gateway-fed-project ./policies/dillards-poc-xml/dillards-poc-fragment.xml ./gateway.fed
```

---

### 4. Empacotamento via `projpack` CLI

Se o projeto já contém os arquivos sincronizados:
```bash
projpack --project ./gateway-fed-project --output ./gateway.fed
```

**PRD `yaml.tar.gz`:** baseline do pod (snapshot) → `yamles upgrade` → **single** `yamles import` do `fragment/` (fix type `Cache` se v2→v3). Não re-exportar o projeto YAML após múltiplos imports.

## Deploy K8s e operações por pacote

Deploy, K8s manifests, KPS matrices, E2E tests: ver **apim-policies** repo.

| Item | Location |
|------|----------|
| Deploy script | `apim-policies/scripts/deploy-gateway-fed.ps1` |
| K8s / E2E / README | `apim-policies/k8s/`, `apim-policies/policies/<package>/` |

## Logs e trace (foco apimgr)

```bash
kubectl logs -n axway deploy/apim-gateway-apimgr -c apigateway --since=10m
```

Portal alerts no trace: `Filter status PASSED/FAILED`, `correlationId` no header `X-CorrelationID`. Payload completo: Traffic Monitor no pod ou MCP `axway_apim_traffic_search`.

**grep útil (genérico):** nomes de filtros/políticas do pacote, `Connect to URL`, `[invalid field]`, falhas de Scripting Language.

**Test entities no pod:** Portal `curl -sk -u apiadmin:changeme https://localhost:8075/api/portal/v1.4/...`; KPS `curl -sk -u admin:changeme https://localhost:8090/api/router/service/INSTANCE/api/kps/...`

## Loop de correção (policy package — apim-policies)

1. Reproduzir (E2E script do pacote ou Portal/curl)
2. Fix fragment groovy/yaml no repo **apim-policies**
3. Regenerar XML Federated se necessário
4. Validar (`validate-fragment.py` ou MCP `validate_submit`)
5. Deploy via `apim-policies/scripts/deploy-gateway-fed.ps1` (ver README do pacote)

## Ao corrigir bug de policy (obrigatório)

Após fix em fragment no repo **apim-policies**, actualizar README do pacote e validar:

```
Progress:
- [ ] 1. Corrigir YAML / .groovy / Connect fields em apim-policies
- [ ] 2. Actualizar apim-policies/policies/{pacote}/README.md
- [ ] 3. Regenerar XML Federated se necessário
- [ ] 4. Validar: validate-fragment.py ou axway_apim_fragment_validate_submit
- [ ] 5. Deploy via scripts do pacote (apim-policies/scripts/)
```

Se guidance MCP genérica mudar, actualizar skill/reference/playbook em **apim-mcp** e `npm run build`.

## Agent deliverables

When building policies for the user, deliver:

1. Short design (flow diagram or bullet chain of filters)
2. Files (YAML and/or XML fragment)
3. Post-import checklist (hosts, ports, Auth Profiles, alerts enabled)
4. Doc citations (`source:` URLs from RAG frontmatter)
5. Após fix: docs/skill/playbook/mcp-guidance/validador actualizados (secção acima)

## 10. Lições Arquiteturais Avançadas, Casos Reais de Produção & Scripts Utilitários (Dillard's PoC & Axway 7.7)

Esta seção consolida lições arquiteturais críticas e práticas comprovadas em ambiente de produção (Axway API Gateway 7.7 / API Manager no Kubernetes e Topologias Físicas com ANM), servindo como guia prático e detalhado para que qualquer outro agente reproduza com total autonomia e assertividade.

---

### 10.1 Inbound mTLS Multi-Tenant (Two-Way SSL) vs Rejeição na Camada 4 (Socket TCP)

#### A. O Dilema Arquitetural
Em arquiteturas corporativas de API Gateway, portas HTTPS de tráfego de API (como a porta padrão `8065` do Axway) são **compartilhadas entre centenas de APIs (multi-tenant)**:
- Algumas APIs exigem estritamente autenticação mTLS (Two-Way SSL com certificado de cliente).
- Outras APIs exigem apenas API Key no header (`KeyId`), HTTP Basic Auth, ou OAuth 2.0 Bearer Token.

Se a interface HTTPS (`SSLInterface` / `Portal Traffic HTTPS Interface`) for configurada na camada de rede com `clientAuth="required"`, o handshake TLS **abortará a conexão TCP na Camada 4** (`SSL alert certificate required` ou `Connection reset by peer`) para qualquer cliente que não apresentar certificado. Isso inviabilizaria todas as outras APIs do catálogo que dependem apenas de API Key ou OAuth.

#### B. A Solução Padrão Axway: Negociação na Camada 7
Para viabilizar multi-tenancy com segurança estrita:
1. **Configuração da Interface SSL (`ListenersStore`):**
   ```xml
   <entity type="SSLInterface" name="Portal Traffic HTTPS Interface">
       <fval name="port"><value>${env.PORT.PORTAL.TRAFFIC}</value></fval> <!-- 8065 -->
       <fval name="clientAuth"><value>optional</value></fval>
   </entity>
   ```
   Com `clientAuth="optional"`, o gateway solicita o certificado do cliente durante o TLS handshake. Se o cliente não possuir certificado, o handshake TLS **conclui com sucesso**, permitindo que os bytes HTTP cheguem ao Gateway.

2. **Inspeção e Rejeição no API Broker:**
   Quando a requisição atinge a API configurada com *Inbound Security: Two-way SSL*, o filtro `API Transaction` / `API Broker` do API Manager executa o processador SSL:
   ```text
   SslProcessor.invoke: No SSL cert available
   Failed to authenticate method <method> from API <API Name>. All authentication devices failed
   The message logged Failure with description: Authentication Failure (Filter: API Transaction)
   ```
   O API Broker barra a requisição graciosamente na camada de aplicação e gera o status **HTTP 401 Unauthorized**.

3. **Captura no Enterprise Fault Handler & RFC 7807 Problem Details:**
   O Gateway direciona a falha para a política de Fault Handler associada à API (`Dillards - Enterprise Error Masking and Fault Handler`):
   - O filtro `1. Check if HTTP Status is 401` intercepta a resposta.
   - O filtro `ChangeMessageFilter` (`Format 401 Client Certificate Required Body`) formata a mensagem conforme a **RFC 7807**:
     ```json
     {
       "type": "https://api.dillards.com/errors/client-cert-required",
       "title": "Client Certificate Required (mTLS Authentication Failed)",
       "status": 401,
       "detail": "Two-way SSL (mTLS) authentication failed: No valid client certificate was presented in the TLS handshake. Dillard's APIM security policy requires a trusted X.509 client certificate for this API.",
       "code": "DILLARDS-SSL-401-CERT-REQUIRED",
       "instance": "${http.request.path}",
       "correlationId": "${id}"
     }
     ```
   - O cabeçalho `X-CorrelationID` é preservado, permitindo rastreamento ponta a ponta sem expor stack traces ou dados sensíveis internos.

---

### 10.2 Outbound mTLS Dinâmico via API Manager (Convenção `.outbound.ssl`)

#### A. Problema
Se certificados mTLS de saída forem embutidos fixamente nos filtros do Policy Studio, qualquer rotação anual de certificados no backend exigirá abrir o Policy Studio, recompilar o FED e refazer o deploy.

#### B. Solução: Nomenclatura Canônica e Injeção em Tempo de Execução
No Axway API Gateway, quando uma API publicada no API Manager utiliza uma **Routing Policy** personalizada:
- O Gateway intercepta qualquer filtro `ConnectToURLFilter` cujo nome termine exatamente com `.outbound.ssl` (ex.: `apimanager.outbound.ssl` ou `apimanager.outbound.ssl.ping`).
- Em tempo de execução, o engine do Gateway **injeta automaticamente o perfil SSL de cliente e credenciais** configurados na aba **Outbound Profiles** do API Manager.
- Isso permite que as equipes de infraestrutura e operações renovem certificados de backend diretamente pelo portal Web do API Manager, com zero downtime e zero necessidade de editar o FED.

---
### 10.3 Resolução Criptográfica JWS com Groovy & Nimbus JOSE vs `JWTVerifyFilter`

#### A. A Armadilha do `JWTVerifyFilter` Nativo
O filtro nativo `JWTVerifyFilter` do Axway tenta resolver a chave pública por PK no Federated Entity Store. Quando políticas e chaves são provisionadas programaticamente ou migradas entre ambientes, falhas sutis no mapeamento de relacionamento de PK impedem que o filtro nativo encontre a chave correspondente, gerando `Unable to find certificate for alias`.

#### B. Solução Canônica: Filtro Groovy com Nimbus JOSE Embutido
O Axway Gateway 7.7 já inclui nativamente nos seus JARs a biblioteca `com.nimbusds.jose.*`. A solução definitiva e 100% resiliente consiste em utilizar um `JavaScriptFilter` (engine Groovy) que busca o certificado pelo alias diretamente no `CertStore.getInstance()`:

```groovy
import com.vordel.store.cert.CertStore;
import java.security.cert.X509Certificate;
import com.nimbusds.jwt.SignedJWT;
import com.nimbusds.jose.crypto.RSASSAVerifier;
import java.security.interfaces.RSAPublicKey;

def invoke(msg) {
    // 1. Extrai o JWS do contexto anterior ou do body da mensagem
    def jwsString = msg.get("jwt.body");
    if (jwsString == null) {
        def content = msg.get("content.body");
        jwsString = content != null ? content.toString() : null;
    }
    if (jwsString == null) return false;

    // 2. Localiza o certificado do parceiro pelo Alias no CertStore corporativo
    def cs = CertStore.getInstance();
    def certs = cs.findCertificatesByAlias("partner-jws-signing");
    if (certs == null || certs.isEmpty()) {
        msg.put("circuit.failure.reason", "Public key for alias partner-jws-signing not found in CertStore");
        return false;
    }

    def cert = certs.iterator().next();
    def pubKey = (RSAPublicKey) cert.getPublicKey();

    // 3. Valida a assinatura criptográfica RS256 e extrai os claims JSON
    try {
        def signedJwt = SignedJWT.parse(jwsString);
        def verifier = new RSASSAVerifier(pubKey);

        if (signedJwt.verify(verifier)) {
            def claims = signedJwt.getJWTClaimsSet();
            def payloadString = signedJwt.getPayload().toString();
            msg.put("jwt.claims", claims);
            msg.put("jwt.payload", payloadString);
            msg.put("jwt.verified", true);
            return true;
        }
    } catch (Exception e) {
        msg.put("circuit.failure.reason", "Cryptographic verification exception: " + e.getMessage());
        return false;
    }
    return false;
}
```

---

### 10.4 Propagação Correta de Payload (`content.body` vs `jwt.payload`)

#### A. A Armadilha
Filtros de validação criptográfica (seja nativos ou Groovy) armazenam o conteúdo limpo e verificado em variáveis de contexto (ex.: `jwt.payload`). Porém, o filtro de roteamento outbound (`ConnectToURLFilter`) lê e transmite o atributo `content.body`. Se `content.body` não for explicitamente sobrescrito, o Gateway enviará o token criptográfico bruto para o backend corporativo em vez do JSON em texto claro, resultando em rejeição no backend.

#### B. Solução: `ChangeMessageFilter` Pré-Roteamento
Imediatamente após a verificação de assinatura e antes do `ConnectToURLFilter`, insira um filtro `ChangeMessageFilter`:
- **Nome:** `3c. Set JSON Body from Verified JWS`
- **Output Content Type:** `application/json`
- **Body:** `${jwt.payload}`

---


### 10.5 Eliminação do Diálogo "No Passphrase Details" no Policy Studio

#### A. Causa Raiz
Ao importar fragmentos XML gerados externamente, o Policy Studio executa `com.vordel.client.rcp.common.actions.io.ImportItemAction` chamando `FederatedEntityStore.importData()`. Se a entidade raiz de configuração (`ESConfiguration`) não estiver declarada no XML, o wizard do Eclipse RCP bloqueia a importação exibindo o diálogo de erro *"No Passphrase Details"*.

#### B. Solução Canônica
Inclua no cabeçalho do XML exportado a entidade `ESConfiguration` com o token canônico não-criptografado `passphraseTest = "aHR0cDsvL3d3dy52b3JkZWwuY29t"` (base64 de `http://www.vordel.com`):
```xml
<entity xmlns="http://www.vordel.com/2005/06/24/entityStore" type="ESConfiguration" entityPK="-2" parentPK="-1">
    <fval name="passphraseTest"><value>aHR0cDsvL3d3dy52b3JkZWwuY29t</value></fval>
    <fval name="typeVersion"><value>42</value></fval>
</entity>
```
E declare o PK `-2` na lista de `exportRoots` e `typeVersions` (versão 42). O Policy Studio importará o fragmento instantaneamente com sucesso absoluto.

---

### 10.6 FED Packaging and Deployment Methods

When the `projpack.bat` command encounters unresolved environment variables (`${env.PORT.*}`), the agent has 3 deterministic options:

| Method | When to Use | Mechanism |
|---|---|---|
| **Method 1: Direct ZIP + SHA256** | Rapid entity XML modifications in existing FED | The `.fed` archive is a standard ZIP containing XMLs and SHA256 checksums (`PrimaryStore-*.sha256`). Modify the target XML inside the ZIP and recalculate the matching `.sha256` checksum using `update_fed_xml.py`. |
| **Method 2: NodeManager Deploy API (Jython)** | Deployment to Gateways managed by ANM (Port 8090) without container restart | Invokes Axway embedded Jython (`jython.bat`) calling `nmdeployment.NodeManagerDeployAPI.create(url, user, pass).deployFileToGroup("QuickStart Group", fed_file)`. Deployment completes in under 3 seconds. |
| **Method 3: Kubernetes In-Cluster Deploy** | Containerized Kubernetes topologies | 1. Update Secret: `kubectl create secret generic fed-secret --from-file=fed=my-fed.fed -n axway`<br>2. Run Job: `kubectl apply -f k8s-deploy-fed-job.yaml`<br>3. Rolling restart: `kubectl rollout restart deployment/apim-gateway-apitraffic -n axway`. |

---

### 10.7 Real-Time Tracing by Correlation ID via ANM REST API

To inspect filter execution and debug rejected or approved transactions without opening the UI:
- **Endpoint:** `GET https://<ANM-HOST>:8090/api/router/service/<instance>/ops/trace/<clean_correlation_id>`
- **Authentication:** HTTP Basic with ANM credentials (`admin` / password).
- **Correlation ID Sanitization:** If the header is formatted as `Id-9474bc6a62350280ce9a31c3 0`, strip the prefix `Id-` and the trailing suffix ` 0`, querying `9474bc6a62350280ce9a31c3`.
- Returns the complete execution sequence and filter outcome reasons.

---

### 10.8 Agnostic Utility Scripts Catalog (`scripts/`)

The following executable utility scripts are provided in the skill's `scripts/` directory:

1. **`deploy_fed_nodemanager.py`**:
   - *Purpose:* Performs atomic deployment of `.fed` archives directly to Axway Node Manager via Jython API without restarting containers.
   - *Execution:* `cmd.exe /c "C:\Axway-7.7.20260228\apigateway\Win32\bin\jython.bat" scripts/deploy_fed_nodemanager.py <fed_file> [group_name]`
   - *Parameters:* Interactively prompts for Node Manager URL (`AXWAY_NM_URL`) and password (`AXWAY_NM_PASSWORD`) if not set in environment variables.

2. **`update_fed_xml.py`**:
   - *Purpose:* Surgically replaces any entity XML inside a `.fed` archive and automatically recalculates SHA256 checksums without depending on `projpack`.
   - *Execution:* `python scripts/update_fed_xml.py --fed base.fed --out updated.fed --pk <entityPK> --replacement entity.xml`

3. **`fetch_gateway_trace.py`**:
   - *Purpose:* Queries internal Gateway execution traces for a specific Correlation ID via Node Manager REST API.
   - *Execution:* `python scripts/fetch_gateway_trace.py <Correlation-ID> --anm <ANM_URL> [--user admin] [--password <PASSWORD>]`
   - *Parameters:* Prompts for ANM URL and password if omitted.

4. **`verify_mtls_endpoints.py`**:
   - *Purpose:* Automated verification of mTLS and security controls (testing requests with client certificate, without certificate, and negative authentication flows).
   - *Execution:* `python scripts/verify_mtls_endpoints.py --traffic <GATEWAY_URL> --path <ENDPOINT_PATH> --cert <CLIENT_CERT> --cert-key <CLIENT_KEY>`

5. **`check_apimanager_proxies.py`**:
   - *Purpose:* Inspects published proxies, inbound security devices (Two-Way SSL, API Key, PassThrough), and outbound routing profiles via API Manager Portal REST API.
   - *Execution:* `python scripts/check_apimanager_proxies.py --portal <PORTAL_URL> [--user <USER>] [--pass <PASSWORD>]`

---

### 10.9 Security & Agnostic Guidelines for Skill Scripts

> ⚠️ **MANDATORY AGENT DIRECTIVE:**
> All utility scripts in the skill's `scripts/` directory are **strictly agnostic** and contain no hardcoded credentials, passwords, tokens, or environment URLs.
> When an AI agent or developer executes them:
> 1. **MUST prompt the user** for real target environment URLs and credentials (or retrieve them from MCP tools / current session environment variables).
> 2. **NEVER assume or guess client credentials** or demo environment hostnames.
> 3. All scripts implement interactive fallbacks (`input` and `getpass`) if CLI parameters or environment variables are omitted.

---

## 11. Repository Governance & Script Hygiene (Mandatory Taxonomy)

To maintain an audit-ready, standardized, and clean workspace for any developer, architect, or AI agent cloning the repository, it is **strictly prohibited** to create loose scripts, logs, dumps, or temporary files in the repository root.

### 11.1 Clean & Agnostic Root Golden Rule
* The **root** directory must remain strictly agnostic and reusable for any project or client. It contains only canonical baseline documentation (`README.md`, `CLAUDE.md`, `AGENTS.md`, `POLICY_DEV.md`), dependencies (`requirements.txt`), and environment configuration (`.gitignore`).
* **Capsule Architecture (`cases/<case_name>/`):** All client-specific or project-specific artifacts (policies, PKI certificates, mock backends, presenter dashboards, scenario test suites, and documentation) **MUST** reside encapsulated within their designated folder under `cases/<case_name>/` (e.g. `cases/dillards/`).
* **Zero Clutter in Root:** No Python (`*.py`), Node.js (`*.js`), log (`*.log`), trace (`yamles.trc*`), dump (`*.txt`/`*.json`), or loose `.fed` files may be saved in the root.

### 11.2 Mandatory Directory Taxonomy

| Directory / Path | Purpose & Allowed File Types | Examples |
|---|---|---|
| **`cases/<case_name>/`** | **Self-contained project/client capsule.** Encapsulates everything required for a case: `policies/`, `certs/`, `mock_backend/`, `presenter/`, `tests/`, `postman/`, `docs/`. | `cases/dillards/`, `cases/client_b/` |
| **`cases/_template/`** | **Standard case boilerplate.** Blueprint template to clone (`cases/_template` $\to$ `cases/<new-case>`) when starting a new engagement. | Clean folder layout with instructions |
| **`local-apim/`** | **Local runtime sandbox (Podman Compose).** Agnostic environment without Cassandra (ANM 8090 + Gateway 8080) for pre-deploy validation. | `docker-compose.yml`, `status.ps1`, `licenses/license.lic` |
| **`scripts/build/`** | Shared tools for fragment compilation, XML/YAML assembly, FED packaging, `projpack` sync. | `build_canonical_xml.py`, `assemble_fragment.py`, `pack_fed.py`, `run_projpack_sync.py` |
| **`scripts/deploy/`** | Deployment automation for Kubernetes/Gateway, `/merge` volume injection, jobs, and rollout orchestration. | `deploy_fed.py`, `sync_and_deploy_complete.py`, `k8s-deploy-fed-job.yaml` |
| **`scripts/apim/`** | API Manager automation: proxies, `extclients` (mTLS) configuration, API keys, catalog replication. | `add_subject_variations.py`, `provision_dillards_apis.py`, `setup_all_extclients.py` |
| **`scripts/diagnostics/`** | Shared inspection scripts, Axway bytecode reverse engineering, disasm, certificate checks, trace queries. | `inspect_connect_filter.py`, `disasm_certstore.py`, `find_entity.py`, `check_gw_deployment.py` |
| **`scripts/browser/`** | Playwright/Node.js automation for visual audits, login simulations, and screen captures. | `capture_all_live.js`, `debug_page_load.js`, `test_real_login_and_screens.js` |
| **`artifacts/fed/`** | Compiled, downloaded, or historical `.fed`, `.pol`, `.env` archives for any case. | `current-mcp-active.fed`, `dillards-packaged.fed`, `gateway-lab.fed` |
| **`artifacts/logs/`** | Test outputs, execution logs, captured traces, and API dumps (git-ignored). | `*.log`, `*_out.txt`, `backend_test_results.txt`, `captured_traffic_traces.json` |
| **`artifacts/projects/`** | Unpacked Policy Studio project folders for inspection or import testing (git-ignored). | `mcp-fed-project/`, `gateway-fed-project/`, `target-env-project/` |

### 11.3 Directives for AI Agents
1. **Authoring new scripts:** Always consult the taxonomy above and write the script directly in the matching subfolder. For example, a route inspection script belongs in `scripts/diagnostics/check_routes.py`.
2. **One-off inspection commands:** For ephemeral checks, run one-liners in memory (`python -c "..."`) or write to `scripts/temp/` (git-ignored).
3. **Execution paths:** Always invoke scripts using their complete relative path (e.g., `python scripts/diagnostics/inspect_connect_filters.py`).

---

## Related

- Skill `apim-gateway-code-analysis` — diagnose live APIs + FED + decompile (not for authoring)
- MCP tools `axway_apim_*` — live Manager/Gateway data while designing receive paths / alerts
- Slug cheat sheet: [reference.md](reference.md)
