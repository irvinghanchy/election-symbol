(() => {
  const root = document.documentElement;
  const themeBtn = document.getElementById("themeToggle");
  const mediaDark = window.matchMedia("(prefers-color-scheme: dark)");

  function currentTheme() {
    const attr = root.getAttribute("data-theme");
    if (attr === "dark" || attr === "light") return attr;
    return mediaDark.matches ? "dark" : "light";
  }

  function syncThemeLabel() {
    themeBtn.textContent = currentTheme() === "dark" ? "淺色模式" : "深色模式";
  }

  try {
    const saved = localStorage.getItem("es-theme");
    if (saved === "dark" || saved === "light") {
      root.setAttribute("data-theme", saved);
    }
  } catch (_) {}

  syncThemeLabel();

  themeBtn.addEventListener("click", () => {
    const next = currentTheme() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try {
      localStorage.setItem("es-theme", next);
    } catch (_) {}
    syncThemeLabel();
  });

  mediaDark.addEventListener("change", () => {
    if (!root.getAttribute("data-theme")) syncThemeLabel();
  });

  // Weight slider & OpenType ss01-ss03 switcher
  const slider = document.getElementById("wghtSlider");
  const wghtValue = document.getElementById("wghtValue");
  const presetBtns = document.querySelectorAll("[data-wght]");
  const featBtns = document.querySelectorAll("[data-ss]");
  const stampTarget = document.getElementById("liveStamp");
  const cssWeightPreview = document.getElementById("cssWeightVal");

  function setWeight(val) {
    const v = Math.min(900, Math.max(200, Number(val)));
    root.style.setProperty("--wght", String(v));
    slider.value = String(v);
    wghtValue.textContent = String(v);
    if (cssWeightPreview) cssWeightPreview.textContent = String(v);

    presetBtns.forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.wght) === v);
    });
  }

  slider.addEventListener("input", (e) => setWeight(e.target.value));
  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => setWeight(btn.dataset.wght));
  });

  featBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const ss = btn.dataset.ss;
      stampTarget.style.fontFeatureSettings = ss === "default" ? "normal" : `"${ss}" 1`;
      featBtns.forEach((b) => b.classList.toggle("active", b === btn));
    });
  });

  setWeight(400);

  // Copy CSS snippet
  const copyBtn = document.getElementById("copyCss");
  const cssCode = document.getElementById("cssSnippet");
  if (copyBtn && cssCode) {
    copyBtn.addEventListener("click", async () => {
      const text = cssCode.innerText;
      try {
        await navigator.clipboard.writeText(text);
        copyBtn.textContent = "已複製";
      } catch (_) {
        const ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        copyBtn.textContent = "已複製";
      }
      setTimeout(() => {
        copyBtn.textContent = "複製程式碼";
      }, 1600);
    });
  }
})();
