const klingBaseUrl = "https://api-singapore.klingai.com";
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

async function testKlingConnection(key) {
  const end = Date.now();
  const url = new URL("/account/costs", klingBaseUrl);
  url.search = new URLSearchParams({ start_time: end - 60000, end_time: end });
  try {
    const response = await fetch(url, {
      headers: { Authorization: "Bearer " + key, Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return {
      401: "Credentials rejected", 403: "Access denied", 429: "Rate limit reached",
    }[response.status] || "Provider unavailable";
    const payload = await response.json();
    return payload?.code === 0 && payload.data?.code === 0 ? "Connected" : "Rejected by the provider";
  } catch {
    return "Connection failed";
  }
}

function klingAdminForm(settings, notice) {
  const hasKey = Boolean(settings?.encrypted_key);
  return `<section class="panel card-body form-panel">
    <h2>API configuration</h2>
    <p class="muted">Kling AI · ${esc(settings?.connection || "Not configured")}</p>
    ${notice ? '<p role="status">' + esc(notice) + '</p>' : ""}
    <form method="post">
      <input type="hidden" name="action" value="save">
      <label>API Base URL<input readonly value="${klingBaseUrl}"></label>
      <label>Model identifier<input name="model" required maxlength="100" value="${esc(settings?.model || "kling-3.0")}"></label>
      <label>API key<input name="key" type="password" maxlength="4096" autocomplete="new-password"
        placeholder="${hasKey ? "Key saved" : "Enter API key"}" ${hasKey ? "" : "required"}></label>
      <button class="primary">Save configuration</button>
    </form>
    ${hasKey ? `<div class="actions">
      <form method="post"><button class="ghost" name="action" value="test">Test connection (free)</button></form>
      <form method="post" data-confirm="Remove the Kling configuration from this studio?">
        <button class="textbtn danger" name="action" value="remove">Remove configuration</button>
      </form>
    </div>` : ""}
    <p class="muted">Live generation is locked. The studio runs in simulation mode.</p>
  </section>`;
}

async function handleKlingAdmin(request, env, owner, stmt, render, redirect) {
  const url = new URL(request.url);
  const title = "Admin panel";
  const findSettings = () => stmt(
    "SELECT model, encrypted_key, connection FROM kling_settings WHERE owner=?",
  ).first();
  if (request.method === "GET") {
    const notice = { saved: "Configuration saved.", removed: "Configuration removed." }[url.searchParams.get("result")];
    return render(title, klingAdminForm(await findSettings(), typeof notice === "string" ? notice : ""));
  }
  if (request.method !== "POST") return new Response(null, { status: 405, headers: { Allow: "GET, POST" } });
  if (request.headers.get("origin") !== url.origin) return new Response("Reload the page and try again.", { status: 403 });
  if (!request.headers.get("content-type")?.startsWith("application/x-www-form-urlencoded")) {
    return new Response("Unsupported form.", { status: 415 });
  }
  const form = await request.formData();
  const action = form.get("action");
  if (action === "remove") {
    await stmt("DELETE FROM kling_settings WHERE owner=?").run();
    return redirect("/admin/?result=removed");
  }

  if (action === "save") {
    const model = String(form.get("model") || "").trim();
    const key = String(form.get("key") || "").trim();
    if (!/^[a-zA-Z0-9._-]{1,100}$/.test(model) || (key && !/^[!-~]{8,4096}$/.test(key))) {
      return render(title, klingAdminForm(await findSettings(), "Check the model identifier and API key format."));
    }
    if (key) {
      const encrypted = await klingKeyCipher(env, owner, { plaintext: key });
      await stmt(
        "INSERT INTO kling_settings(owner, model, encrypted_key, connection) VALUES (?, ?, ?, 'Not tested') " +
        "ON CONFLICT(owner) DO UPDATE SET model=excluded.model, encrypted_key=excluded.encrypted_key, connection='Not tested'",
        model, encrypted,
      ).run();
    } else {
      const updated = await stmt("UPDATE kling_settings SET model=?2 WHERE owner=?1", model).run();
      if (!updated.meta.changes) return render(title, klingAdminForm(null, "Enter an API key."));
    }
    return redirect("/admin/?result=saved");
  }

  const settings = await findSettings();
  if (action !== "test" || !settings) return render(title, klingAdminForm(settings, "Save an API key to test the connection."));
  let key;
  try {
    key = await klingKeyCipher(env, owner, { ciphertext: settings.encrypted_key });
  } catch {
    return render(title, klingAdminForm(settings, "The saved key could not be decrypted. Enter it again."));
  }
  const result = await testKlingConnection(key);
  await stmt(
    "UPDATE kling_settings SET connection=?2 WHERE owner=?1 AND encrypted_key=?3",
    result, settings.encrypted_key,
  ).run();
  return redirect("/admin/");
}
