// Shared by every page: language, header and footer.
(() => {
  const KEY = "souqna_lang";
  const root = document.documentElement;

  let lang = "en";
  try { if (localStorage.getItem(KEY) === "ar") lang = "ar"; } catch {}

  // Runs in <head>, before first paint, so the page never flashes in the wrong direction.
  const applyLang = () => { root.lang = lang; root.dir = lang === "ar" ? "rtl" : "ltr"; };
  applyLang();

  const TEXT = {
    en: {
      store: "Menu",
      orders: "Orders",
      plan: "Scoping plan",
      api: "API",
      swagger: "Swagger UI",
      source: "GitHub",
      credits: "Photo credits",
      switchTo: "العربية",
      about: "Home-cooked meals from Saudi home chefs, paid for in one tap and shared fairly with the kitchen that made them.",
      shop: "Souqna",
      build: "Developers",
      payWith: "We accept",
      legal: "© 2026 Souqna. Payments are processed by Tap.",
      by: "Designed and built by Abdullah Alqahtani",
    },
    ar: {
      store: "القائمة",
      orders: "الطلبات",
      plan: "خطة العمل",
      api: "API",
      swagger: "Swagger UI",
      source: "GitHub",
      credits: "مصادر الصور",
      switchTo: "English",
      about: "أكل بيت من طهاة سعوديين، تدفع بضغطة واحدة ويصل نصيب المطبخ الذي أعده بعدل.",
      shop: "سوقنا",
      build: "للمطورين",
      payWith: "نقبل",
      legal: "© 2026 سوقنا. تتم معالجة المدفوعات عبر Tap.",
      by: "تصميم وتنفيذ عبدالله القحطاني",
    },
  };

  const MARK =
    '<svg viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="14" fill="#A3261F"/>' +
    '<path d="M13 33h38a19 19 0 0 1-38 0z" fill="#FAF7F2"/><path d="M32 11.5l7.5 7.5-7.5 7.5-7.5-7.5z" fill="#E9A820"/></svg>';

  const PAY = ["mada", "visa", "mastercard", "apple_pay", "tabby"];
  const payLogos = () => PAY.map((p) => `<img src="/static/brand/pay/${p}.svg" alt="${p.replace("_", " ")}" loading="lazy">`).join("");

  const brand = () =>
    `<a class="brand" href="/" aria-label="Souqna">${MARK}<span class="brand-name">` +
    '<span class="brand-ar" lang="ar" dir="rtl">سوقنا</span><span class="brand-en" lang="en" dir="ltr">SOUQNA</span></span></a>';

  function header(active) {
    const t = TEXT[lang];
    const link = (href, key) => `<a href="${href}"${active === key ? ' aria-current="page"' : ""}>${t[key]}</a>`;
    return (
      '<header class="site-header"><div class="wrap site-header-in">' +
      brand() +
      `<nav class="site-nav" aria-label="Souqna">${link("/", "store")}${link("/console", "orders")}${link("/scoping", "plan")}${link("/scalar", "api")}</nav>` +
      `<button class="lang-btn" type="button" data-lang-toggle lang="${lang === "ar" ? "en" : "ar"}">${t.switchTo}</button>` +
      '</div><div class="sadu" aria-hidden="true"></div></header>'
    );
  }

  function footer() {
    const t = TEXT[lang];
    return (
      '<footer class="site-footer"><div class="sadu" aria-hidden="true"></div><div class="wrap site-footer-in"><div>' +
      brand() +
      `<p>${t.about}</p><div class="footer-pay" aria-label="${t.payWith}"><img class="tap-logo" src="/static/brand/tap.svg" alt="Tap">${payLogos()}</div></div>` +
      `<nav aria-label="${t.shop}"><b>${t.shop}</b><a href="/">${t.store}</a><a href="/console">${t.orders}</a><a href="/scoping">${t.plan}</a></nav>` +
      `<nav aria-label="${t.build}"><b>${t.build}</b><a href="/scalar">${t.api}</a><a href="/docs">${t.swagger}</a>` +
      `<a href="https://github.com/anqorithm/souqna-tap" rel="noopener">${t.source}</a>` +
      `<a href="https://github.com/anqorithm/souqna-tap#photo-credits" rel="noopener">${t.credits}</a></nav>` +
      `</div><div class="site-legal"><div class="wrap"><span>${t.legal}</span><span>${t.by}</span></div></div></footer>`
    );
  }

  function mount() {
    const h = document.getElementById("site-header");
    const f = document.getElementById("site-footer");
    if (h) h.innerHTML = header(h.dataset.active);
    if (f) f.innerHTML = footer();
  }

  function setLang(next) {
    lang = next === "ar" ? "ar" : "en";
    try { localStorage.setItem(KEY, lang); } catch {}
    applyLang();
    mount();
    document.dispatchEvent(new CustomEvent("souqna:lang"));
  }

  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-lang-toggle]")) setLang(lang === "ar" ? "en" : "ar");
  });
  document.addEventListener("DOMContentLoaded", mount);

  // ---------- Helpers the pages share ----------

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n) => Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const num = (s) => `<span class="num">${esc(s)}</span>`;
  const money = (n) => (lang === "ar" ? `${num(fmt(n))} ر.س` : num(`SAR ${fmt(n)}`));
  const pick = (obj, key) => (lang === "ar" && obj[key + "_ar"]) || obj[key];
  const pct = (rate) => `${+(rate * 100).toFixed(2)}%`;

  async function api(path, options) {
    const res = await fetch(path, options);
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = body.detail;
      throw new Error(typeof d === "string" ? d : d?.message || `HTTP ${res.status}`);
    }
    return body;
  }

  const SPLIT = {
    en: { where: "Where your money goes", chef: "Chef receives", souqna: "Souqna commission", tap: "Payment fee (Tap)", ofOrder: "of the order", fromChef: "taken from the chef's share" },
    ar: { where: "أين يذهب مبلغك", chef: "يستلم الشيف", souqna: "عمولة سوقنا", tap: "رسوم الدفع (Tap)", ofOrder: "من قيمة الطلب", fromChef: "تخصم من نصيب الشيف" },
  };

  // The bar and its three rows: chef, Souqna, Tap. Used by the order summary, the receipt and the console.
  function splitRows(split, chef) {
    const t = SPLIT[lang];
    const h = split.halalas;
    const row = (cls, label, amount, sub) =>
      `<div class="r-row"><i class="sw ${cls}"></i><span>${label}</span><span class="amt">${money(amount)}</span><span class="sub">${sub}</span></div>`;
    return (
      `<p class="r-label">${t.where}</p>` +
      `<div class="bar" role="img" aria-label="${t.where}">` +
      `<i class="c-chef" style="flex-grow:${h.chef_net}" title="${t.chef}"></i>` +
      `<i class="c-souqna" style="flex-grow:${h.souqna_commission}" title="${t.souqna}"></i>` +
      `<i class="c-tap" style="flex-grow:${h.tap_fee_total}" title="${t.tap}"></i></div><div class="r-rows">` +
      row("c-chef", t.chef, split.chef_net_sar, esc(pick(chef, "name"))) +
      row("c-souqna", t.souqna, split.souqna_commission_sar, `${num(pct(split.commission_rate))} ${t.ofOrder}`) +
      row("c-tap", t.tap, split.tap_fee_total_sar, t.fromChef) +
      "</div>"
    );
  }

  window.Souqna = { get lang() { return lang; }, setLang, payLogos, esc, fmt, num, money, pick, pct, api, splitRows };
})();
