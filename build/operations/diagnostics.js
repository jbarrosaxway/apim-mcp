/**
 * @module src/operations/diagnostics
 * @description Read-only diagnostic operations that complement traffic/metrics tools:
 * domain status, KPS store inspection (OAuth token store, quotas, custom stores) via the
 * Router REST API, and Domain Audit search. All operations are GET-only and require no
 * host/SSH/SSM access — they are reachable with the standard AXWAY_GATEWAY_* credentials.
 */
/**
 * Returns the status of every Node Manager in the domain.
 * @param api AxwayApi instance.
 * @param refresh When true (default) each Node Manager is contacted for a fresh status;
 *   when false the last cached DomainStatus is returned.
 */
export async function getDomainStatus(api, refresh = true) {
    try {
        const data = await api.getDomainStatus(refresh);
        return {
            refresh,
            domainStatus: data,
            message: `Domain status retrieved (refresh=${refresh}).`,
            relatedTools: [
                {
                    tool_name: "axway_apim_topology_list",
                    description: "List groups/instances and current instanceId values.",
                    parameters: [],
                },
            ],
        };
    }
    catch (error) {
        // Externally Managed Topology (Kubernetes/Docker) disables this ANM endpoint with HTTP 405.
        // That is an environment property, NOT a Gateway outage — report it as "unavailable".
        if (error?.response?.status === 405 || /Externally Managed Topology/i.test(String(error?.message))) {
            return {
                refresh,
                available: false,
                reason: "Externally Managed Topology (EMT) is enabled: GET /topology/domainStatus is not supported (HTTP 405). This is expected on Kubernetes/Docker and does not indicate a failure.",
                message: "Domain status unavailable in EMT; use axway_apim_topology_list and axway_apim_instancetraffic_get for node health.",
                relatedTools: [
                    {
                        tool_name: "axway_apim_topology_list",
                        description: "List groups/instances and current instanceId values.",
                        parameters: [],
                    },
                ],
            };
        }
        console.error("Error getting domain status:", error);
        throw error;
    }
}
/**
 * Lists the KPS stores available on a Gateway instance — METADATA ONLY.
 *
 * SECURITY: this tool is `observe`-scoped and MUST NOT leak store contents or connection
 * secrets. The raw KPS model endpoint returns a `config` object per store that can hold
 * backend/connection details, so we project a safe view: store identity/alias/description/type
 * and the declared type properties only. No object data, no `config`. This is enough to answer
 * "can this instance reach and enumerate its KPS stores?" (a host-free liveness signal) without
 * exposing anything sensitive.
 *
 * @param api AxwayApi instance.
 * @param instanceId Gateway instance ID from axway_apim_topology_list.
 */
export async function listKpsStores(api, instanceId) {
    try {
        const data = await api.listKpsStores(instanceId);
        // Safe projection — strip `config` (may contain connection/secret material) and never
        // include store object data (this endpoint does not return it, but be explicit).
        const stores = Array.isArray(data?.stores)
            ? data.stores.map((s) => ({
                identity: s?.identity,
                description: s?.description,
                typeId: s?.typeId,
                implId: s?.implId,
            }))
            : [];
        const aliases = Array.isArray(data?.aliases)
            ? data.aliases.map((a) => ({ alias: a?.alias, identity: a?.identity }))
            : [];
        const types = Array.isArray(data?.types)
            ? data.types.map((t) => ({
                identity: t?.identity,
                description: t?.description,
                // property NAMES only (schema), not values
                propertyNames: t?.properties ? Object.keys(t.properties) : [],
            }))
            : [];
        return {
            instanceId,
            kpsReachable: true,
            storeCount: stores.length,
            stores,
            aliases,
            types,
            note: "Metadata only (store aliases/types). KPS object contents are NOT returned by this tool.",
            message: `KPS stores for instance ${instanceId} enumerated (metadata only).`,
            relatedTools: [
                {
                    tool_name: "axway_apim_topology_list",
                    description: "Refresh instanceId if this call fails after a pod restart.",
                    parameters: [],
                },
            ],
        };
    }
    catch (error) {
        console.error(`Error listing KPS stores on instance ${instanceId}:`, error);
        throw error;
    }
}
/** Store aliases/identities whose contents are credential/token material → redact by default. */
const SENSITIVE_KPS_HINTS = ["oauth", "token", "secret", "credential", "apikey", "api_key", "password", "refresh"];
function looksSensitive(storeAlias) {
    const a = (storeAlias || "").toLowerCase();
    return SENSITIVE_KPS_HINTS.some((h) => a.includes(h));
}
/** Recursively redact values of keys that look like secrets, regardless of store. */
function redactSecrets(value) {
    const SECRET_KEY = /(token|secret|password|passwd|refresh|access[_-]?token|client[_-]?secret|api[_-]?key|authorization|bearer|credential)/i;
    if (Array.isArray(value))
        return value.map(redactSecrets);
    if (value && typeof value === "object") {
        const out = {};
        for (const [k, v] of Object.entries(value)) {
            out[k] = SECRET_KEY.test(k) ? "[REDACTED]" : redactSecrets(v);
        }
        return out;
    }
    return value;
}
/**
 * Queries objects inside a KPS store (read-only). Useful to confirm OAuth token store
 * reachability and content, quota counters, or custom KPS data WITHOUT host access —
 * when the store is unreachable, Cassandra/KPS is the suspect without needing nodetool.
 * @param api AxwayApi instance.
 * @param args.instanceId Gateway instance ID.
 * @param args.storeAlias KPS store alias (discover via axway_apim_kps_store_list).
 * @param args.filter Optional server-side filter.
 * @param args.sortBy Optional sort key (prefix with '-' for descending).
 */
export async function queryKpsStore(api, args) {
    try {
        const data = await api.queryKpsStore(args.instanceId, args.storeAlias, {
            filter: args.filter,
            sortBy: args.sortBy,
        });
        const rawObjects = Array.isArray(data) ? data : data?.data ?? data;
        const count = Array.isArray(rawObjects) ? rawObjects.length : undefined;
        const sensitiveStore = looksSensitive(args.storeAlias);
        const includeSensitive = args.includeSensitive === true;
        // Default posture: never return raw secret material.
        // - Sensitive store (oauth/token/credential…) without explicit opt-in → metadata only, no objects.
        // - Otherwise → return objects with secret-looking fields redacted.
        let objects = undefined;
        let disclosure;
        if (sensitiveStore && !includeSensitive) {
            objects = undefined;
            disclosure =
                "WITHHELD: this store holds credential/token material. Only the object count is returned. " +
                    "Re-run with includeSensitive=true (admin, audited) to retrieve redacted contents.";
        }
        else {
            objects = redactSecrets(rawObjects);
            disclosure = sensitiveStore
                ? "REDACTED: secret-looking fields replaced with [REDACTED] (includeSensitive=true on a sensitive store)."
                : "REDACTED: secret-looking fields replaced with [REDACTED] as a precaution.";
        }
        return {
            instanceId: args.instanceId,
            storeAlias: args.storeAlias,
            filter: args.filter ?? null,
            sensitiveStore,
            objectCount: count,
            disclosure,
            objects,
            message: `KPS store '${args.storeAlias}' queried on instance ${args.instanceId} (admin; data-protected).`,
            relatedTools: [
                {
                    tool_name: "axway_apim_kps_store_list",
                    description: "List KPS store aliases/metadata (observe, exposes nothing sensitive).",
                    parameters: [{ name: "instanceId", value: args.instanceId }],
                },
            ],
        };
    }
    catch (error) {
        console.error(`Error querying KPS store ${args.storeAlias} on instance ${args.instanceId}:`, error);
        throw error;
    }
}
/**
 * Searches Domain Audit events (who changed what, when) — the authoritative source for
 * post-deployment / post-upgrade regression attribution. Read-only.
 * @param api AxwayApi instance.
 * @param args.instanceId Gateway instance ID (typically the Node Manager/Admin instance).
 * @param args.ago Relative lookback window such as '1h' or '24h'.
 * @param args.count Max events to return.
 * @param args.beginTimestamp / endTimestamp Absolute bounds (epoch millis as string).
 */
export async function searchDomainAudit(api, args) {
    try {
        const data = await api.searchDomainAudit(args.instanceId, {
            ago: args.ago,
            count: args.count,
            beginTimestamp: args.beginTimestamp,
            endTimestamp: args.endTimestamp,
            beginId: args.beginId,
            endId: args.endId,
        });
        // The Router API returns { events: [...] }; keep tolerant fallbacks for other shapes.
        const events = Array.isArray(data) ? data : data?.events ?? data?.data ?? data;
        const eventCount = Array.isArray(events) ? events.length : undefined;
        return {
            instanceId: args.instanceId,
            window: args.ago ?? null,
            eventCount,
            events,
            message: `Domain audit search returned ${eventCount ?? "?"} events on instance ${args.instanceId}.`,
            relatedTools: [
                {
                    tool_name: "axway_apim_deployments_list",
                    description: "Correlate audit events with deployed archive IDs.",
                    parameters: [],
                },
            ],
        };
    }
    catch (error) {
        console.error(`Error searching domain audit on instance ${args.instanceId}:`, error);
        throw error;
    }
}
//# sourceMappingURL=diagnostics.js.map