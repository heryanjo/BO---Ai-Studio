const videoProviders = {
  kie: { name: "Kie.ai", baseUrl: "https://api.kie.ai", model: "kling-3.0-omni/image-to-video" },
  kling: { name: "Kling AI", baseUrl: "https://api-singapore.klingai.com", model: "kling-3.0" },
};
const encoder = new TextEncoder();
const decodeBase64 = value => Uint8Array.from(atob(value), char => char.charCodeAt(0));

async function klingKeyCipher(env, owner, options) {
  const key = await crypto.subtle.importKey(
    "raw", decodeBase64(env.STUDIO_ENCRYPTION_KEY), "AES-GCM", false,
    [options.plaintext ? "encrypt" : "decrypt"],
  );
  const iv = options.plaintext
    ? crypto.getRandomValues(new Uint8Array(12))
    : decodeBase64(options.ciphertext.split(".")[0]);
  const params = { name: "AES-GCM", iv, additionalData: encoder.encode(owner) };
  if (options.plaintext) {
    const encrypted = await crypto.subtle.encrypt(params, key, encoder.encode(options.plaintext));
    return [iv, new Uint8Array(encrypted)].map(bytes => btoa(String.fromCharCode(...bytes))).join(".");
  }
  const decrypted = await crypto.subtle.decrypt(params, key, decodeBase64(options.ciphertext.split(".")[1]));
  return new TextDecoder().decode(decrypted);
}

async function testProviderConnection(provider, key) {
  const end = Date.now();
  const isKie = provider === "kie";
  const url = new URL(isKie ? "/api/v1/chat/credit" : "/account/costs", videoProviders[provider].baseUrl);
  if (!isKie) url.search = new URLSearchParams({ start_time: end - 60000, end_time: end });
  try {
    const response = await fetch(url, {
      headers: { Authorization: "Bearer " + key, Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(8000),
    });
    const failure = code => ({
      401: "Credentials rejected", 402: "Insufficient credits", 403: "Access denied", 429: "Rate limit reached",
    })[code];
    if (!response.ok) return failure(response.status) || "Provider unavailable";
    const payload = await response.json();
    if (isKie) {
      if (payload?.code === 200 && Number.isFinite(payload.data)) return `Connected · ${payload.data} credits remaining`;
      return failure(payload?.code) || "Rejected by the provider";
    }
    return payload?.code === 0 && payload.data?.code === 0 ? "Connected" : "Rejected by the provider";
  } catch {
    return "Connection failed";
  }
}

function providerAdminForm(provider, settings, notice) {
  const hasKey = Boolean(settings?.encrypted_key);
  const config = videoProviders[provider];
  const picker = Object.entries(videoProviders).map(([id, item]) =>
    `<a class="ghost" href="/admin/?provider=${id}" ${provider === id ? 'aria-current="page"' : ""}>${item.name}</a>`
  ).join("");
  return `<section class="panel card-body form-panel">
    <h2>API configuration</h2>
    <nav class="actions" aria-label="API provider">${picker}</nav>
    <p class="muted">${config.name} · ${esc(settings?.connection || "Not configured")}</p>
    ${notice ? '<p role="status">' + esc(notice) + '</p>' : ""}
    <form method="post">
      <input type="hidden" name="action" value="save">
      <label>API Base URL<input readonly value="${config.baseUrl}"></label>
      <label>Model identifier<input name="model" required maxlength="100" value="${esc(settings?.model || config.model)}"></label>
      <label>API key<input name="key" type="password" maxlength="4096" autocomplete="new-password"
        placeholder="${hasKey ? "Key saved" : "Enter API key"}" ${hasKey ? "" : "required"}></label>
      <button class="primary">Save configuration</button>
    </form>
    ${hasKey ? `<div class="actions">
      <form method="post"><button class="ghost" name="action" value="test">Test connection (free)</button></form>
      <form method="post" data-confirm="Remove this API configuration from the studio?">
        <button class="textbtn danger" name="action" value="remove">Remove configuration</button>
      </form>
    </div>` : ""}
    <p class="muted">Live generation is locked. The studio runs in simulation mode.</p>
  </section>`;
}

async function handleProviderAdmin(request, env, owner, stmt, render, redirect) {
  const url = new URL(request.url);
  const provider = url.searchParams.get("provider") === "kling" ? "kling" : "kie";
  const returnPath = "/admin/?provider=" + provider;
  const keyScope = provider === "kling" ? owner : "kie:" + owner;
  const table = provider === "kling" ? "kling_settings" : "kie_settings";
  const title = "Admin panel";
  const findSettings = () => stmt(
    `SELECT model, encrypted_key, connection FROM ${table} WHERE owner=?`,
  ).first();
  const formPage = (settings, notice) => render(title, providerAdminForm(provider, settings, notice));
  if (request.method === "GET") {
    const notice = { saved: "Configuration saved.", removed: "Configuration removed." }[url.searchParams.get("result")];
    return formPage(await findSettings(), typeof notice === "string" ? notice : "");
  }
  if (request.method !== "POST") return new Response(null, { status: 405, headers: { Allow: "GET, POST" } });
  if (request.headers.get("origin") !== url.origin) return new Response("Reload the page and try again.", { status: 403 });
  if (!request.headers.get("content-type")?.startsWith("application/x-www-form-urlencoded")) {
    return new Response("Unsupported form.", { status: 415 });
  }
  const form = await request.formData();
  const action = form.get("action");
  if (action === "remove") {
    await stmt(`DELETE FROM ${table} WHERE owner=?`).run();
    return redirect(returnPath + "&result=removed");
  }

  if (action === "save") {
    const model = String(form.get("model") || "").trim();
    const key = String(form.get("key") || "").trim();
    if (!/^[a-zA-Z0-9._\/-]{1,100}$/.test(model) || (key && !/^[!-~]{8,4096}$/.test(key))) {
      return formPage(await findSettings(), "Check the model identifier and API key format.");
    }
    if (key) {
      const encrypted = await klingKeyCipher(env, keyScope, { plaintext: key });
      await stmt(
        `INSERT INTO ${table}(owner, model, encrypted_key, connection) VALUES (?, ?, ?, 'Not tested') ` +
        "ON CONFLICT(owner) DO UPDATE SET model=excluded.model, encrypted_key=excluded.encrypted_key, connection='Not tested'",
        model, encrypted,
      ).run();
    } else {
      const updated = await stmt(`UPDATE ${table} SET model=?2 WHERE owner=?1`, model).run();
      if (!updated.meta.changes) return formPage(null, "Enter an API key.");
    }
    return redirect(returnPath + "&result=saved");
  }

  const settings = await findSettings();
  if (action !== "test" || !settings) return formPage(settings, "Save an API key to test the connection.");
  let key;
  try {
    key = await klingKeyCipher(env, keyScope, { ciphertext: settings.encrypted_key });
  } catch {
    return formPage(settings, "The saved key could not be decrypted. Enter it again.");
  }
  const result = await testProviderConnection(provider, key);
  await stmt(
    `UPDATE ${table} SET connection=?2 WHERE owner=?1 AND encrypted_key=?3`,
    result, settings.encrypted_key,
  ).run();
  return redirect(returnPath);
}
