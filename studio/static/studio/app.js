"use strict";
const $ = (selector) => document.querySelector(selector);
const toast = (text) => {
  const node = $("#toast");
  node.textContent = text;
  node.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => {
    node.hidden = true;
  }, 3200);
};
document.addEventListener("click", async (event) => {
  const copy = event.target.closest("[data-copy]");
  if (copy) {
    const target = $(copy.dataset.copy);
    try {
      await navigator.clipboard.writeText(target.value ?? target.textContent);
      toast("Prompt copied.");
    } catch {
      toast("Clipboard access was denied. Select the text and copy it manually.");
    }
  }
  if (event.target.closest("[data-close]")) $("#prompt-dialog").close();
  const eye = event.target.closest("[data-eye]");
  if (eye) {
    const field = $("#pass");
    field.type = field.type === "password" ? "text" : "password";
    eye.setAttribute(
      "aria-label",
      field.type === "text" ? "Hide password" : "Show password",
    );
  }
});
for (const form of document.querySelectorAll("[data-confirm]")) {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
}

function configureEditor() {
  const form = $("#generation");
  const source = $("#source");
  const preview = $("#input-preview");
  const editor = $("#prompt");
  const counter = () => {
    $("#count").textContent = Array.from(editor.value).length + " characters";
  };
  counter();
  editor.addEventListener("input", counter);
  $("#prompt-list").addEventListener("change", (event) => {
    if (event.target.value) {
      editor.value = event.target.value;
      counter();
    }
  });
  $("#clear").onclick = () => {
    editor.value = "";
    counter();
    editor.focus();
  };
  let objectUrl;
  const references = Array.from(document.querySelectorAll("[data-reference]"));
  const monitorImage = $(".monitor-art");
  const stillTitle = $("#still-title");
  let selectionVersion = 0;

  function updateMonitor(file, reference) {
    references.forEach(button => {
      button.setAttribute("aria-pressed", String(button === reference));
    });
    if (!stillTitle || !monitorImage) return;
    const image = references[0].querySelector("img");
    monitorImage.src = file ? objectUrl : image.src;
    monitorImage.alt = file ? "Selected source image" : "Cosmic Cliffs in the Carina Nebula";
    monitorImage.classList.toggle("source-frame", Boolean(file));
    stillTitle.textContent = reference?.querySelector("span").textContent ?? file?.name ?? "Cosmic Cliffs";
    $("#still-credit").textContent = reference?.dataset.credit ?? (file ? "Source image" : "Carina Nebula · NASA, ESA, CSA, STScI");
    $(".monitor-status").textContent = file ? "Source image" : "Reference still";
  }
  function clearImage() {
    selectionVersion++;
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    source.value = "";
    form.elements.reuse.value = "";
    preview.removeAttribute("src");
    preview.hidden = true;
    $("#drop-hint").hidden = false;
    $("#replace").hidden = $("#remove").hidden = true;
    $("#filename").textContent = "";
    updateMonitor(null, null);
  }
  function selectImage(reference = null) {
    selectionVersion++;
    const file = source.files[0];
    if (!file) return;
    if (
      !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
      file.size > 10 * 1024 * 1024
    ) {
      clearImage();
      toast("Choose a JPG, PNG, or WebP image up to 10 MB.");
      return;
    }
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = URL.createObjectURL(file);
    preview.src = objectUrl;
    preview.hidden = false;
    $("#drop-hint").hidden = true;
    $("#replace").hidden = $("#remove").hidden = false;
    $("#filename").textContent =
      file.name + " · " + Math.ceil(file.size / 1024) + " KB";
    updateMonitor(file, reference);
  }
  source.onchange = () => selectImage();
  for (const button of references) {
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("click", async () => {
      const version = ++selectionVersion;
      try {
        const response = await fetch(button.querySelector("img").src);
        if (!response.ok) throw new Error();
        const blob = await response.blob();
        if (version !== selectionVersion) return;
        const transfer = new DataTransfer();
        transfer.items.add(new File([blob], button.dataset.reference + ".webp", {type:"image/webp"}));
        source.files = transfer.files;
        selectImage(button);
        toast("Source image selected.");
      } catch {
        if (version === selectionVersion) toast("Could not load this reference. Choose another image.");
      }
    });
  }
  preview.onerror = () => {
    clearImage();
    toast("The image could not be read.");
  };
  $("#replace").onclick = () => source.click();
  $("#remove").onclick = clearImage;
  const drop = $("#drop");
  drop.ondragover = (e) => {
    e.preventDefault();
    drop.classList.add("over");
  };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (e) => {
    e.preventDefault();
    drop.classList.remove("over");
    if (e.dataTransfer.files.length) {
      source.files = e.dataTransfer.files;
      source.onchange();
    }
  };
  $("#save-prompt").onclick = () => {
    if (!editor.value.trim()) {
      editor.focus();
      toast("Write a prompt first.");
      return;
    }
    $("#save-form").elements.body.value = editor.value;
    $("#prompt-dialog").showModal();
  };
  $("#save-form").onsubmit = async (e) => {
    e.preventDefault();
    const saving = e.currentTarget;
    const button = saving.querySelector(".primary");
    button.disabled = true;
    try {
      const res = await fetch(saving.action, {
        method: "POST",
        body: new FormData(saving),
        headers: { "X-Requested-With": "XMLHttpRequest" },
      });
      if (
        !res.ok ||
        !res.headers.get("Content-Type").includes("application/json")
      )
        throw Error();
      const p = await res.json();
      $("#prompt-list").add(new Option(p.title, p.body));
      $("#prompt-dialog").close();
      saving.reset();
      toast("Prompt saved.");
    } catch {
      toast("The prompt could not be saved. Check its title and your session.");
    } finally {
      button.disabled = false;
    }
  };
  let sending = false;
  function submitGeneration(event) {
    event.preventDefault();
    if (sending) return;
    const targetForm = event.currentTarget;
    if (
      targetForm === form &&
      !source.files.length &&
      !form.elements.reuse.value
    ) {
      toast("Choose a source image first.");
      source.focus();
      return;
    }
    sending = true;
    const buttons = [
      $("#generate"),
      document.querySelector("[data-again] button"),
    ].filter(Boolean);
    buttons.forEach((b) => (b.disabled = true));
    const error = $("#gen-error");
    error.hidden = true;
    const bar = $("#upload-progress");
    bar.hidden = false;
    bar.value = 0;
    const xhr = new XMLHttpRequest();
    xhr.open("POST", targetForm.action);
    xhr.responseType = "json";
    xhr.timeout = 90000;
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) bar.value = (100 * e.loaded) / e.total;
    };
    xhr.onloadend = () => {
      if (xhr.status === 200 && xhr.response?.id) {
        location.assign("/?view=" + xhr.response.id);
        return;
      }
      sending = false;
      buttons.forEach((b) => (b.disabled = false));
      bar.hidden = true;
      error.textContent =
        xhr.response?.error ||
        "Submission failed. Check your connection or sign in again.";
      error.hidden = false;
    };
    xhr.send(new FormData(targetForm));
  }
  form.onsubmit = submitGeneration;
  const again = $("[data-again]");
  if (again) again.onsubmit = submitGeneration;
  const active = $("#selected-job");
  if (active && ["queued", "processing"].includes(active.dataset.status)) {
    const poll = async () => {
      try {
        const response = await fetch("/jobs/" + active.dataset.id + "/");
        if (response.redirected) {
          location.assign("/login/");
          return;
        }
        if (response.ok) {
          const state = await response.json();
          if (["completed", "failed"].includes(state.status)) {
            location.reload();
            return;
          }
          if (state.status === "processing")
            $(".preview .status").textContent = "Processing";
        }
      } catch {
        /* Retry while the persisted job continues. */
      }
      setTimeout(poll, 1800);
    };
    setTimeout(poll, 1500);
  }
}
if ($("#generation")) configureEditor();
