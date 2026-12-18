const $ = (id) => document.getElementById(id);

let currentLang = "en";
let nightShift = false;
let pendingOrder = null;
let selectedQuickCat = "Bearing";
let currentFactoryStep = 1;
let brokenPhotoData = "";
let lastPassText = "";
let cachedSuppliers = {};
let cachedRequests = {};
let cachedParts = {};

const I18N = {
  en: {
    tagline: "Simple Spare Parts · Nagpur MIDC",
    welcomeTitle: "Welcome! Who are you?",
    welcomeSub: "Tap one big box below to start. Easy 3-step app — no computer skills needed.",
    cardFactoryTitle: "I Need a Part (Factory)",
    cardFactorySub: "Machine stopped? Find a nearby shop in 3 simple steps.",
    cardShopTitle: "I Sell Parts (Shopkeeper)",
    cardShopSub: "Add your parts in 30 seconds and get factory orders on phone.",
    startGo: "Start →",
    trust1T: "Works on Paper & WhatsApp",
    trust1S: "No complex software needed",
    trust2T: "24×7 Night-Shift Ready",
    trust2S: "Borrow from nearby open factories",
    trust3T: "~18 Min MIDC Delivery",
    trust3S: "Bike boy, Runner or Shop delivery",
    judgeBtn: "View Impact, Hingna→MIHAN Scale & Messy-Data Demo (For Judges) →",
    backBtn: "← Back",
    homeBtn: "← Home",
    fInd1: "1. What Broke?",
    fInd2: "2. Pick Shop",
    fInd3: "3. Track Order",
    fStep1Title: "Step 1: What part do you need?",
    fStep1Sub: "Tap a picture below, OR type/speak any part name (even if it is not in the pictures).",
    factoryNameLbl: "Your Factory Name",
    yourArea: "Where is your factory?",
    downtimeRateLbl: "Line Loss / Hour",
    catBearing: "Bearing",
    catBelt: "V-Belt",
    catSensor: "Sensor",
    catValve: "Valve",
    catOther: "Other / Type Name",
    catOtherShort: "Other Part",
    searchLbl: "Type or speak part name / number",
    attachBrokenPhoto: "Attach Broken Part Photo (Optional)",
    findBtn: "See Shops & Prices →",
    viewMyOrdersBtn: "View My Active Orders",
    step2Sub: "Check ₹ Cost and Delivery Time, then tap Order.",
    searchGoBtn: "Search",
    yourFactoryLbl: "Your Factory",
    runnerRadius: "~8–22 min runner radius",
    nearestStockLbl: "Nearest Stock",
    cantFindTitle: "Part not here? Ask all nearby shops",
    cantFindSub: "Nearby shops will reply with Price & Delivery Time.",
    askAllBtn: "Ask All Shops",
    myOrdersTitle: "My Orders & Gate Pass",
    newPartBtn: "+ Need Another Part",
    earnedToday: "Today's Sales:",
    yourShopLbl: "Active Shop / Store",
    regShopBtn: "+ Register New Shop",
    newShopNameLbl: "New Shop / Factory Name",
    areaLbl: "Area",
    phoneLbl: "Phone",
    saveShopBtn: "Save My Shop",
    shopOrdersTabLbl: "1. Factory Orders",
    shopTabAdd: "2. Add & Edit My Parts",
    incomingOrdersTitle: "Orders For Your Shop",
    refreshBtn: "Refresh",
    shopOrderGuide: "Tap Listen to hear the order. Attach a counter photo & tap YES to pack.",
    sellTitle: "Add Any Part to Sell (2 Quick Steps)",
    step2CatLbl: "Step 1: What kind of part is it?",
    partNumLbl: "Step 2: Type ANY Part Name or Number",
    qtyLbl: "How many?",
    priceLbl: "Price (₹)",
    sellModeLbl: "Sharing Type",
    orderQtyLbl: "How many pieces do you need?",
    putOnSaleBtn: "Put on Sale Now ✓",
    notebookToggle: "Have many parts in a Notebook or WhatsApp? Paste here",
    uploadFileBtn: "Upload File",
    addNotebookBtn: "Add All Parts",
    myShelfTitle: "My Listed Parts (Tap − / + to Update Stock)",
    jSavedLbl: "Downtime Saved",
    jEtaLbl: "Avg Pickup Time",
    jPartsLbl: "Active Local Parts",
    jNodesLbl: "Verified Nodes",
    jScaleTitle: "Start Small → Grow (Nagpur Industrial Rollout)",
    jScaleSub: "Live node distribution across Vidarbha industrial zones from SQLite:",
    jParseTitle: "Imperfect-Data Normalizer (Paper / WhatsApp / Excel)",
    jParseSub: "Test how SpareSetu turns unstructured shopkeeper notes into searchable, alias-matched inventory:",
    jRunParseBtn: "Run Messy-Data Parser",
    modalDelivTitle: "Choose Delivery & Time",
    deliv1T: "My Bike Boy Pickup (Est. ~8 mins · No delivery fee)",
    deliv1S: "Shop packs it now; your boy picks up at counter.",
    deliv2T: "Send Local Runner (~18 mins · ₹40 fee)",
    deliv2S: "Runner brings it to your factory gate.",
    deliv3T: "Shopkeeper Delivery (~28 mins)",
    deliv3S: "Pay Cash / UPI at factory gate.",
    cancelBtn: "Cancel",
    confirmOrderBtn: "Confirm Order",
    gatePassHead: "SPARESETU GATE PASS / BILL",
    copyWaBtn: "Copy for WhatsApp / Driver",
    closeBtn: "Close",
  },
  hi: {
    tagline: "आसान स्पेयर पार्ट्स · नागपुर MIDC",
    welcomeTitle: "नमस्ते! आप कौन हैं?",
    welcomeSub: "शुरू करने के लिए नीचे एक बॉक्स चुनें। आसान 3 स्टेप — कोई कंप्यूटर ज्ञान जरूरी नहीं।",
    cardFactoryTitle: "मुझे पार्ट चाहिए (फैक्ट्री)",
    cardFactorySub: "मशीन बंद है? 3 आसान स्टेप में पास की दुकान खोजें।",
    cardShopTitle: "मैं पार्ट बेचता हूँ (दुकानदार)",
    cardShopSub: "30 सेकंड में अपना सामान डालें और फोन पर ऑर्डर पाएं।",
    startGo: "शुरू करें →",
    trust1T: "कॉपी और व्हाट्सएप से चले",
    trust1S: "किसी कठिन सॉफ्टवेयर की जरूरत नहीं",
    trust2T: "24×7 नाइट शिफ्ट सपोर्ट",
    trust2S: "रात में पास की फैक्ट्री से उधार लें",
    trust3T: "~18 मिनट में MIDC डिलीवरी",
    trust3S: "बाइक बॉय, रनर या दुकान डिलीवरी",
    judgeBtn: "प्रभाव, हिंगना→MIHAN विस्तार और मेसी-डेटा डेमो देखें (जज के लिए) →",
    backBtn: "← वापस",
    homeBtn: "← होम",
    fInd1: "1. क्या टूटा?",
    fInd2: "2. दुकान चुनें",
    fInd3: "3. ऑर्डर देखें",
    fStep1Title: "स्टेप 1: आपको कौन सा पार्ट चाहिए?",
    fStep1Sub: "नीचे फोटो चुनें, या कोई भी नाम लिखें / बोलें (भले ही फोटो में न हो)।",
    factoryNameLbl: "आपकी फैक्ट्री का नाम",
    yourArea: "आपकी फैक्ट्री कहाँ है?",
    downtimeRateLbl: "लाइन रुकने का नुकसान",
    catBearing: "बियरिंग",
    catBelt: "वी-बेल्ट",
    catSensor: "सेंसर",
    catValve: "वाल्व",
    catOther: "अन्य / नाम लिखें",
    catOtherShort: "अन्य पार्ट",
    searchLbl: "पार्ट का नाम या नंबर लिखें / बोलें",
    attachBrokenPhoto: "टूटे पार्ट की फोटो लगाएं (वैकल्पिक)",
    findBtn: "दुकान और कीमत देखें →",
    viewMyOrdersBtn: "मेरे ऑर्डर देखें",
    step2Sub: "₹ कीमत और डिलीवरी समय देखें, फिर ऑर्डर दबाएं।",
    searchGoBtn: "खोजें",
    yourFactoryLbl: "आपकी फैक्ट्री",
    runnerRadius: "~8–22 मिनट डिलीवरी दायरा",
    nearestStockLbl: "सबसे पास स्टॉक",
    cantFindTitle: "पार्ट नहीं मिला? पास की सभी दुकानों से पूछें",
    cantFindSub: "पास की दुकानें कीमत और डिलीवरी समय बताएंगी।",
    askAllBtn: "सभी दुकानों से पूछें",
    myOrdersTitle: "मेरे ऑर्डर और गेट पास",
    newPartBtn: "+ नया पार्ट खोजें",
    earnedToday: "आज की बिक्री:",
    yourShopLbl: "आपकी सक्रिय दुकान",
    regShopBtn: "+ नई दुकान जोड़ें",
    newShopNameLbl: "नई दुकान / फैक्ट्री का नाम",
    areaLbl: "क्षेत्र",
    phoneLbl: "फोन नंबर",
    saveShopBtn: "दुकान सेव करें",
    shopOrdersTabLbl: "1. फैक्ट्री ऑर्डर",
    shopTabAdd: "2. पार्ट जोड़ें और बदलें",
    incomingOrdersTitle: "आपकी दुकान के ऑर्डर",
    refreshBtn: "रिफ्रेश",
    shopOrderGuide: "ऑर्डर सुनने के लिए 'सुनें' दबाएं। काउंटर फोटो भेजें और हाँ दबाएं।",
    sellTitle: "बेचने के लिए कोई भी पार्ट जोड़ें (2 आसान स्टेप)",
    step2CatLbl: "स्टेप 1: पार्ट किस तरह का है?",
    partNumLbl: "स्टेप 2: कोई भी पार्ट नाम या नंबर लिखें",
    qtyLbl: "कितने पीस?",
    priceLbl: "कीमत (₹)",
    sellModeLbl: "बिक्री या उधार",
    orderQtyLbl: "आपको कितने पीस चाहिए?",
    putOnSaleBtn: "अभी बिक्री पर डालें ✓",
    notebookToggle: "कॉपी या व्हाट्सएप की लिस्ट यहाँ पेस्ट करें",
    uploadFileBtn: "फाइल चुनें",
    addNotebookBtn: "सभी पार्ट जोड़ें",
    myShelfTitle: "मेरा स्टॉक (मात्रा बदलने के लिए − / + दबाएं)",
    jSavedLbl: "बचाया गया नुकसान",
    jEtaLbl: "औसत डिलीवरी समय",
    jPartsLbl: "सक्रिय पार्ट्स",
    jNodesLbl: "वेरिफाइड दुकानें",
    jScaleTitle: "छोटी शुरुआत → बड़ा विस्तार (नागपुर औद्योगिक रोलआउट)",
    jScaleSub: "SQLite से लाइव दुकान और फैक्ट्री नेटवर्क:",
    jParseTitle: "कच्चे डेटा नॉर्मलाइज़र (कॉपी / व्हाट्सएप / एक्सेल)",
    jParseSub: "देखें कि SpareSetu बिना फॉर्मेट वाले नोट्स को कैसे साफ लिस्ट में बदलता है:",
    jRunParseBtn: "पार्सर चलाएं",
    modalDelivTitle: "डिलीवरी और समय चुनें",
    deliv1T: "मेरा बाइक बॉय ले आएगा (लगभग 8 मिनट · कोई डिलीवरी शुल्क नहीं)",
    deliv1S: "दुकान अभी पैक करेगी; आपका लड़का काउंटर से लेगा।",
    deliv2T: "लोकल रनर भेजें (~18 मिनट · ₹40 शुल्क)",
    deliv2S: "रनर आपके फैक्ट्री गेट तक पहुंचाएगा।",
    deliv3T: "दुकानदार डिलीवरी (~28 मिनट)",
    deliv3S: "गेट पर कैश / UPI से भुगतान करें।",
    cancelBtn: "रद्द करें",
    confirmOrderBtn: "ऑर्डर पक्का करें",
    gatePassHead: "SPARESETU गेट पास / बिल",
    copyWaBtn: "व्हाट्सएप / ड्राइवर के लिए कॉपी करें",
    closeBtn: "बंद करें",
  },
};

const T = (en, hi) => (currentLang === "hi" ? hi : en);

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function resizeImageFile(file, maxSide = 480) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
        const c = document.createElement("canvas");
        c.width = Math.round(img.width * scale);
        c.height = Math.round(img.height * scale);
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        resolve(c.toDataURL("image/jpeg", 0.78));
      };
      img.onerror = () => resolve(reader.result);
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

function applyLanguage() {
  const d = I18N[currentLang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    if (d[el.dataset.i18n]) el.textContent = d[el.dataset.i18n];
  });
  $("btnNightShift").textContent = nightShift ? T("Night Shift (Shops Closed)", "नाइट शिफ्ट (24×7)") : T("Day Shift", "डे शिफ्ट");
}

function showToast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 3200);
}

window.speakText = (text) => {
  if (!("speechSynthesis" in window)) { showToast(text); return; }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = currentLang === "hi" ? "hi-IN" : "en-IN";
  window.speechSynthesis.speak(u);
};

function showScreen(name) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  $(`screen-${name}`).classList.add("active");
}

function setFactoryStep(step) {
  currentFactoryStep = step;
  [1, 2, 3].forEach((n) => {
    $(`f-step-${n}`).classList.toggle("active", n === step);
    $(`fInd${n}`).classList.toggle("active", n === step);
  });
  if (step === 3) loadDashboard();
}

// Persist Factory Name
const savedFname = localStorage.getItem("sparesetu_factory_name");
if (savedFname) $("factoryNameInput").value = savedFname;
$("factoryNameInput").addEventListener("change", () => localStorage.setItem("sparesetu_factory_name", $("factoryNameInput").value.trim()));

$("btnHome").addEventListener("click", () => showScreen("welcome"));
$("pickFactory").addEventListener("click", () => { showScreen("factory"); setFactoryStep(1); });
$("pickShop").addEventListener("click", () => { showScreen("shop"); loadDashboard(); });
$("pickJudge").addEventListener("click", () => { showScreen("judge"); loadDashboard(); });
$("btnShopBack").addEventListener("click", () => showScreen("welcome"));
$("btnJudgeBack").addEventListener("click", () => showScreen("welcome"));
$("btnFactoryBack").addEventListener("click", () => {
  if (currentFactoryStep > 1) setFactoryStep(currentFactoryStep - 1);
  else showScreen("welcome");
});
$("btnGoToOrders").addEventListener("click", () => setFactoryStep(3));
$("btnNewSearch").addEventListener("click", () => setFactoryStep(1));

$("btnLang").addEventListener("click", () => {
  currentLang = currentLang === "en" ? "hi" : "en";
  applyLanguage();
  if (currentFactoryStep === 2) runSearch();
  loadDashboard();
});

$("btnNightShift").addEventListener("click", () => {
  nightShift = !nightShift;
  $("btnNightShift").classList.toggle("night", nightShift);
  applyLanguage();
  runSearch();
});

// Broken Part Photo Resize/Preview
$("brokenPhotoInput").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  brokenPhotoData = await resizeImageFile(file, 480);
  $("brokenPhotoPreview").src = brokenPhotoData;
  $("brokenPhotoPreview").classList.remove("hidden");
  showToast(T("Photo attached!", "फोटो जुड़ गई!"));
});

// Voice Mic
$("btnVoiceSearch").addEventListener("click", () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { showToast(T("Type part name and tap See Shops.", "पार्ट का नाम लिखें और बटन दबाएं।")); return; }
  const rec = new SR();
  rec.lang = currentLang === "hi" ? "hi-IN" : "en-IN";
  rec.onresult = (e) => {
    $("searchQuery").value = e.results[0][0].transcript;
    runSearch();
    setFactoryStep(2);
  };
  rec.start();
});

document.querySelectorAll(".cat-card").forEach((c) => {
  c.addEventListener("click", () => {
    document.querySelectorAll(".cat-card").forEach((x) => x.classList.remove("active"));
    c.classList.add("active");
    if (c.classList.contains("other-card")) {
      $("searchQuery").value = "";
      $("searchQuery").focus();
      showToast(T("Type any part name below.", "नीचे किसी भी पार्ट का नाम लिखें।"));
    } else {
      $("searchQuery").value = c.dataset.q;
      runSearch();
      setFactoryStep(2);
    }
  });
});

$("btnSearch").addEventListener("click", () => { runSearch(); setFactoryStep(2); });
$("btnStep2Search").addEventListener("click", () => {
  $("searchQuery").value = $("step2SearchInput").value;
  runSearch();
});
$("step2SearchInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { $("searchQuery").value = $("step2SearchInput").value; runSearch(); }
});

async function runSearch() {
  const q = $("searchQuery").value.trim();
  $("step2SearchInput").value = q;
  const zone = $("zoneSelect").value;
  $("step2Heading").textContent = q ? T(`Shops with "${q}"`, `"${q}" वाली दुकानें`) : T(`All Nearby Parts (${zone})`, `पास के सभी पार्ट (${zone})`);
  $("rvOrigin").textContent = zone;
  const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&zone=${encodeURIComponent(zone)}&night=${nightShift ? "1" : "0"}`);
  const data = await res.json();
  const items = data.results || [];
  const hrLoss = Number($("downtimeRate").value) || 12000;
  $("rvCount").textContent = T(`${items.length} Match${items.length === 1 ? "" : "es"} · Est. Save ₹${(hrLoss * 6).toLocaleString("en-IN")}`, `${items.length} दुकान · बचत ₹${(hrLoss * 6).toLocaleString("en-IN")}`);
  renderResults(items);
}

function renderResults(items) {
  const box = $("resultsList");
  if (!items.length) {
    box.innerHTML = `<div class="empty-note">${T("No shop listed this exact part yet. Tap <strong>Ask All Shops</strong> below!", "यह पार्ट अभी लिस्ट में नहीं है। नीचे <strong>सभी दुकानों से पूछें</strong> दबाएं!")}</div>`;
    return;
  }
  box.innerHTML = items.map((item) => {
    cachedParts[item.id] = item;
    const isBorrow = item.fulfillment_mode === "Borrow & Replace";
    const isClosed = !item.is_open_now;
    const priceTxt = isBorrow ? T("₹0 (Borrow)", "₹0 (उधार)") : `₹${item.price_inr}`;
    const timeTxt = isClosed ? T("Closed Now", "अभी बंद") : `Est. ~${item.eta_minutes} ${T("mins", "मिनट")}`;
    const freshTxt = item.freshness_label || T("Confirm first", "पुष्टि करें");
    const relOk = item.trust_deliveries || 12;
    const relTot = item.total_orders || relOk;
    return `
      <article class="part-card ${isClosed ? "closed-shop" : ""}">
        <div class="part-top">
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <span class="badge ${isClosed ? "closed" : (isBorrow ? "borrow" : "buy")}">
              ${isClosed ? T("Closed (Night)", "रात में बंद") : (isBorrow ? T("24×7 Borrow & Return", "24×7 उधार और वापसी") : T("Buy Now", "खरीदें"))}
            </span>
            <span class="badge open">${esc(freshTxt)}</span>
            ${item.is_substitute ? `<span class="badge sub">${T("Same-Size Substitute", "समान साइज विकल्प")}</span>` : ""}
          </div>
          <button class="speak-btn" type="button" onclick="speakPart(${item.id})">${T("Listen", "सुनें")}</button>
        </div>
        <h3 class="part-title">${esc(item.part_name)}</h3>
        <div class="part-meta"><strong>${esc(item.supplier_name)}</strong> · ★ ${relOk}/${relTot} ${T("On-Time (Demo)", "समय पर")} · ${item.distance_km} km · ${T("Qty", "मात्रा")}: ${item.quantity}</div>
        <div class="price-time-hero">
          <div class="pt-cell"><small>${T("Cost", "कीमत")}</small><strong>${priceTxt}</strong></div>
          <div class="pt-cell"><small>${T("Delivery Time", "डिलीवरी समय")}</small><strong>${timeTxt}</strong></div>
        </div>
        <div class="part-actions">
          <a class="call-link" href="tel:${esc(item.phone)}">${T("Call", "कॉल")}</a>
          <button class="btn ${isClosed ? "ghost" : "green"} grow-btn" ${isClosed ? "disabled" : ""}
            onclick="openOrderById(${item.id})">
            ${isClosed ? T("Closed", "बंद") : T("Order Now", "ऑर्डर करें")}
          </button>
        </div>
      </article>
    `;
  }).join("");
}

window.speakPart = (id) => {
  const item = cachedParts[id];
  if (!item) return;
  speakText(T(
    `${item.part_name}, ${item.price_inr} rupees, ${item.distance_km} km away, ${item.eta_minutes} minutes`,
    `${item.part_name}, कीमत ${item.price_inr} रुपये, ${item.distance_km} किलोमीटर, ${item.eta_minutes} मिनट`
  ));
};

window.openOrderById = (id) => {
  const item = cachedParts[id];
  if (!item) return;
  openOrderModal(item.id, item.supplier_id, item.fulfillment_mode, item.price_inr, item.quantity, item.part_name, item.supplier_name);
};

window.openOrderModal = (partId, supplierId, mode, price, maxQty, partName, supplierName) => {
  pendingOrder = { partId, supplierId, mode, price, maxQty, partName, supplierName };
  $("orderQtyInput").value = "1";
  $("orderQtyInput").max = String(Math.max(1, maxQty || 1));
  $("modalPartInfo").textContent = `${partName} — ${supplierName} (${T("Max", "अधिकतम")}: ${maxQty})`;
  updateModalTotal();
  $("orderModal").classList.remove("hidden");
};

function updateModalTotal() {
  if (!pendingOrder) return;
  const c = document.querySelector("input[name='delivOpt']:checked").value.split("|");
  const fee = Number(c[1]);
  const qty = Math.max(1, Math.min(pendingOrder.maxQty || 1, Number($("orderQtyInput").value) || 1));
  $("orderQtyInput").value = String(qty);
  const sub = pendingOrder.price * qty;
  $("modalTotalLine").textContent = pendingOrder.mode === "Borrow & Replace"
    ? T(`Borrow Pledge (${qty} pc): ₹0 part + ₹${fee} delivery (Return in 48 hrs)`, `उधार (${qty} पीस): ₹0 + ₹${fee} डिलीवरी (48 घंटे में वापसी)`)
    : T(`Total (${qty} pc): ₹${sub} + ₹${fee} delivery = ₹${sub + fee} (Pay at Gate)`, `कुल (${qty} पीस): ₹${sub} + ₹${fee} = ₹${sub + fee} (गेट पर भुगतान)`);
}
$("orderQtyInput").addEventListener("input", updateModalTotal);
document.querySelectorAll("input[name='delivOpt']").forEach((r) => r.addEventListener("change", updateModalTotal));
$("btnCancelOrder").addEventListener("click", () => $("orderModal").classList.add("hidden"));

$("btnConfirmOrder").addEventListener("click", async () => {
  if (!pendingOrder) return;
  const c = document.querySelector("input[name='delivOpt']:checked").value.split("|");
  const zone = $("zoneSelect").value;
  const fname = $("factoryNameInput").value.trim() || `Factory (${zone})`;
  const qty = Math.max(1, Number($("orderQtyInput").value) || 1);
  const res = await fetch("/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      requester_factory: `${fname} (${zone})`,
      requester_zone: zone,
      part_query: pendingOrder.partName,
      part_id: pendingOrder.partId,
      supplier_id: pendingOrder.supplierId,
      mode: pendingOrder.mode,
      delivery_option: c[0],
      delivery_fee_inr: Number(c[1]),
      eta_minutes: Number(c[2]),
      unit_price_inr: pendingOrder.price,
      quantity: qty,
      downtime_cost_hr: Number($("downtimeRate").value) || 12000,
      photo_data: brokenPhotoData,
    }),
  });
  $("orderModal").classList.add("hidden");
  if (res.ok) {
    showToast(T(`Order placed! Arrives in ~${c[2]} mins.`, `ऑर्डर हो गया! ~${c[2]} मिनट में आएगा।`));
    setFactoryStep(3);
  }
});

$("btnBroadcast").addEventListener("click", async () => {
  const q = $("searchQuery").value.trim() || "Urgent Spare Part Needed";
  const zone = $("zoneSelect").value;
  const fname = $("factoryNameInput").value.trim() || `Factory (${zone})`;
  const res = await fetch("/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      requester_factory: `${fname} (${zone})`,
      requester_zone: zone,
      part_query: q,
      part_id: null,
      supplier_id: null,
      mode: "Urgent Broadcast",
      eta_minutes: 15,
      photo_data: brokenPhotoData,
    }),
  });
  if (res.ok) {
    showToast(T("Asked all nearby shops! Opening tracker...", "सभी दुकानों से पूछा गया!"));
    setFactoryStep(3);
  }
});

// ==================== SHOPKEEPER CONTROLS ====================
$("sTabOrders").addEventListener("click", () => {
  $("sTabOrders").classList.add("active"); $("sTabAdd").classList.remove("active");
  $("s-pane-orders").classList.add("active"); $("s-pane-add").classList.remove("active");
  loadDashboard();
});
$("sTabAdd").addEventListener("click", () => {
  $("sTabAdd").classList.add("active"); $("sTabOrders").classList.remove("active");
  $("s-pane-add").classList.add("active"); $("s-pane-orders").classList.remove("active");
});

document.querySelectorAll(".qcat").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".qcat").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    selectedQuickCat = b.dataset.cat;
  });
});
$("qtyMinus").addEventListener("click", () => { $("quickQty").value = Math.max(1, Number($("quickQty").value) - 1); });
$("qtyPlus").addEventListener("click", () => { $("quickQty").value = Number($("quickQty").value) + 1; });

$("btnQuickSell").addEventListener("click", async () => {
  const code = $("quickPartCode").value.trim();
  if (!code) { showToast(T("Type any part name or number first.", "पहले पार्ट का नाम लिखें।")); return; }
  const qty = Number($("quickQty").value) || 1;
  const price = Number($("quickPrice").value) || 0;
  const suffix = selectedQuickCat === "General Spare" ? "" : ` ${selectedQuickCat}`;
  const res = await fetch("/api/import-stock", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ supplier_id: $("shopSelect").value, raw_text: `${code}${suffix} ${qty} nos Rs ${price}`, fulfillment_mode: $("quickMode").value }),
  });
  if (res.ok) {
    $("quickPartCode").value = "";
    showToast(T("Part is live for nearby factories!", "पार्ट बिक्री के लिए लाइव हो गया!"));
    loadDashboard();
  }
});

$("csvFile").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  if (f) $("messyInput").value = await f.text();
});
$("btnSaveNotebook").addEventListener("click", async () => {
  const raw = $("messyInput").value.trim();
  if (!raw) return;
  const res = await fetch("/api/import-stock", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ supplier_id: $("shopSelect").value, raw_text: raw, fulfillment_mode: "Buy" }),
  });
  const data = await res.json();
  if (res.ok) {
    $("messyInput").value = "";
    showToast(T(`Added ${data.inserted} parts!`, `${data.inserted} पार्ट जुड़ गए!`));
    loadDashboard();
  }
});

// ==================== DASHBOARD & SHELF ====================
async function loadDashboard() {
  const res = await fetch("/api/dashboard");
  const data = await res.json();

  const sel = $("shopSelect");
  const prevVal = sel.value || "1";
  cachedSuppliers = {};
  data.suppliers.forEach((s) => { cachedSuppliers[s.id] = s; });
  sel.innerHTML = data.suppliers.map((s) => `<option value="${s.id}">${esc(s.name)} (${esc(s.zone)})</option>`).join("");
  if ([...sel.options].some((o) => o.value === prevVal)) sel.value = prevVal;
  const activeShopId = Number(sel.value);
  cachedRequests = {};
  data.requests.forEach((r) => { cachedRequests[r.id] = r; });
  loadMyShelf();

  // Filter Shopkeeper Orders to ONLY selected shop + open Broadcasts
  const shopReqs = data.requests.filter((r) => !r.supplier_id || Number(r.supplier_id) === activeShopId);
  const shopEarned = shopReqs
    .filter((r) => ["Packing Now", "Runner Dispatched", "Delivered"].includes(r.status))
    .reduce((acc, r) => acc + (r.unit_price_inr || 0), 0);
  $("shopEarned").textContent = `₹${shopEarned.toLocaleString("en-IN")}`;
  $("shopOrderCount").textContent = shopReqs.length;

  // Judge metrics
  $("jSaved").textContent = `₹${data.metrics.downtime_saved_inr.toLocaleString("en-IN")}`;
  $("jEta").textContent = `${data.metrics.avg_eta_minutes} min`;
  $("jParts").textContent = data.metrics.active_parts;
  $("jNodes").textContent = data.metrics.suppliers_count;

  const zoneCounts = {};
  data.suppliers.forEach((s) => { zoneCounts[s.zone] = (zoneCounts[s.zone] || 0) + 1; });
  $("clusterRollout").innerHTML = [
    { phase: "Phase 1 (Seed Live)", zone: "Hingna MIDC", desc: "Core MSME & Bearing cluster" },
    { phase: "Phase 2 (Expanding)", zone: "MIHAN SEZ", desc: "Automation & Pharma units" },
    { phase: "Phase 3 (Scale)", zone: "Butibori MIDC", desc: "Heavy textile & mill belt" },
  ].map((c, idx) => `
    <div class="cluster-card ${idx === 0 ? "seed" : ""}">
      <small class="badge ${idx === 0 ? "buy" : "open"}">${c.phase}</small>
      <div style="font-weight:800; margin-top:6px;">${c.zone}</div>
      <div class="muted" style="margin:2px 0;">${c.desc}</div>
      <strong>${zoneCounts[c.zone] || 0} Verified Nodes</strong>
    </div>
  `).join("");

  // Factory Orders
  const fBox = $("factoryOrdersList");
  fBox.innerHTML = !data.requests.length
    ? `<div class="empty-note">${T("No orders yet. Go back to Step 1 and pick a part.", "अभी कोई ऑर्डर नहीं है।")}</div>`
    : data.requests.map((r) => {
      const s = r.status;
      const isCancelled = s === "Cancelled";
      const isPack = ["Packing Now", "Runner Dispatched", "Delivered"].includes(s);
      const isRun = ["Runner Dispatched", "Delivered"].includes(s);
      const isDel = s === "Delivered";
      const qty = r.quantity || 1;
      const totalAmt = (r.unit_price_inr || 0) * qty + (r.delivery_fee_inr || 0);
      const priceLabel = (s === "Broadcast Sent" || s === "Offer Received") && !r.unit_price_inr
        ? T("Waiting Quote", "कीमत की प्रतीक्षा")
        : `₹${totalAmt} (${qty} pc)`;
      return `
      <article class="req-card ${isCancelled ? "closed-shop" : ""}">
        <div class="req-top">
          <div>
            <strong>${esc(r.part_query)}</strong>
            <div class="part-meta">${esc(r.supplier_name || T("Nearby Shops", "पास की दुकानें"))} · ${esc(r.delivery_option)} (~${r.eta_minutes} min) · <strong>${priceLabel}</strong> · ${r.photo_verified ? T("Photo Verified ✓", "फोटो जांच पूरी ✓") : T("Waiting Shop Photo", "फोटो की प्रतीक्षा")}</div>
            ${r.return_due ? `<div class="part-meta"><strong>${T("Return Due:", "वापसी तिथि:")}</strong> ${esc(r.return_due)}</div>` : ""}
          </div>
          <span class="badge ${isDel ? "buy" : (isCancelled ? "closed" : "open")}">${esc(s)}</span>
        </div>
        ${r.photo_data ? `<img src="${r.photo_data}" class="order-photo" alt="Part verification photo" />` : ""}
        ${!isCancelled ? `
        <div class="progress-bar">
          <span class="p-step done">${T("1. Ordered", "1. ऑर्डर")}</span>
          <span class="p-step ${isPack ? "done" : "curr"}">${T("2. Packing", "2. पैकिंग")}</span>
          <span class="p-step ${isRun ? "done" : ""}">${T("3. On Way", "3. रास्ते में")}</span>
          <span class="p-step ${isDel ? "done" : ""}">${T("4. At Gate", "4. गेट पर")}</span>
        </div>` : ""}
        ${(r.replies || []).map((rep) => `
          <div class="reply-box">
            <div><strong>${esc(rep.supplier_name)}</strong>: ₹${rep.price_inr} · ${rep.eta_minutes} min — "${esc(rep.note)}"</div>
            ${s === "Offer Received" ? `<button class="btn green sm" style="margin-top:6px;" type="button" onclick="acceptOffer(${r.id}, ${rep.id})">${T("Accept Offer & Pack Now", "ऑफर स्वीकार करें")}</button>` : ""}
          </div>
        `).join("")}
        <div class="btn-row">
          <button class="btn ghost sm" type="button" onclick="openGatePassById(${r.id})">${T("Gate Pass / Bill", "गेट पास / बिल")}</button>
          ${!isDel && !isCancelled ? `<button class="btn green sm" type="button" onclick="setOrderStatus(${r.id}, 'Delivered')">${T("Part Received at Gate ✓", "पार्ट गेट पर मिला ✓")}</button>` : ""}
          ${!isDel && !isCancelled ? `<button class="btn ghost sm" type="button" onclick="setOrderStatus(${r.id}, 'Cancelled')">${T("Cancel", "रद्द करें")}</button>` : ""}
        </div>
      </article>
    `;
    }).join("");

  // Shopkeeper Orders (Filtered for active shop!)
  const sBox = $("shopOrdersList");
  sBox.innerHTML = !shopReqs.length
    ? `<div class="empty-note">${T("No orders for this shop yet.", "इस दुकान के लिए अभी कोई ऑर्डर नहीं है।")}</div>`
    : shopReqs.map((r) => {
      const sup = cachedSuppliers[activeShopId];
      const alreadyReplied = (r.replies || []).some((rep) => sup && rep.supplier_name === sup.name);
      return `
        <article class="req-card">
          <div class="req-top">
            <div>
              <strong>${esc(r.part_query)}</strong>
              <div class="part-meta">${esc(r.requester_factory)} · <strong>₹${(r.unit_price_inr || 0) * (r.quantity || 1)}</strong> (${r.quantity || 1} pc) · ${esc(r.delivery_option)}</div>
            </div>
            <button class="speak-btn" type="button" onclick="speakOrder(${r.id})">${T("Listen", "सुनें")}</button>
          </div>
          ${r.photo_data ? `<img src="${r.photo_data}" class="order-photo" alt="Attached photo" />` : ""}
          <div class="btn-row">
            ${["Broadcast Sent", "Offer Received"].includes(r.status) && !alreadyReplied ? `
              <input id="quotePrice_${r.id}" type="number" value="430" min="1" style="width:92px;min-height:36px;padding:4px 8px;" aria-label="Quote price" />
              <button class="btn green sm" type="button" onclick="replyBroadcast(${r.id})">${T("YES, I HAVE IT", "हाँ, मेरे पास है")}</button>
            ` : (alreadyReplied && r.status === "Offer Received" ? `<span class="badge open">${T("Quote Sent — Waiting Factory", "कीमत भेजी गई")}</span>` : "")}
            ${r.status === "Waiting Shop Confirmation" ? `<button class="btn green sm" type="button" onclick="setOrderStatus(${r.id}, 'Packing Now')">${T("YES, PACKING NOW", "हाँ, पैक कर रहे हैं")}</button>` : ""}
            ${!r.photo_verified && r.status !== "Cancelled" ? `
              <label class="btn ghost sm file-btn">
                ${T("Upload Counter Photo", "काउंटर फोटो भेजें")}
                <input type="file" accept="image/*" hidden onchange="uploadCounterPhoto(${r.id}, this)" />
              </label>
            ` : (r.photo_verified ? `<span class="badge buy">${T("Photo Sent ✓", "फोटो भेजी गई ✓")}</span>` : "")}
            ${r.status === "Packing Now" ? `<button class="btn primary sm" type="button" onclick="setOrderStatus(${r.id}, 'Runner Dispatched')">${r.delivery_option === "Bike Boy Pickup" ? T("Ready for Bike Boy", "बाइक बॉय के लिए तैयार") : T("Handed to Rider", "राइडर को दिया")}</button>` : ""}
          </div>
        </article>
      `;
    }).join("");
}

window.uploadCounterPhoto = async (reqId, inputEl) => {
  const file = inputEl.files[0];
  if (!file) return;
  const compressed = await resizeImageFile(file, 480);
  await fetch("/api/requests/photo-verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id: reqId, photo_data: compressed }),
  });
  showToast(T("Real counter photo sent to factory!", "फोटो फैक्ट्री को भेज दी गई!"));
  loadDashboard();
};

window.acceptOffer = async (request_id, reply_id) => {
  await fetch("/api/broadcast/accept", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id, reply_id }),
  });
  showToast(T("Offer accepted! Shop is packing now.", "ऑफर पक्का हुआ!"));
  loadDashboard();
};

window.setOrderStatus = async (request_id, status) => {
  await fetch("/api/requests/status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ request_id, status }) });
  showToast(`Updated: ${status}`);
  loadDashboard();
};

window.speakOrder = (id) => {
  const r = cachedRequests[id];
  if (!r) return;
  const tot = (r.unit_price_inr || 0) * (r.quantity || 1);
  speakText(T(`Order for ${r.part_query}, ${r.quantity || 1} piece, ${tot} rupees`, `${r.part_query} का ऑर्डर, ${r.quantity || 1} पीस, ${tot} रुपये`));
};

window.replyBroadcast = async (request_id) => {
  const sup = cachedSuppliers[Number($("shopSelect").value)] || { name: "MIDC Store", zone: "Hingna MIDC", phone: "+91-98230-22109" };
  const price = Number($(`quotePrice_${request_id}`)?.value) || 430;
  await fetch("/api/broadcast/reply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id, supplier_name: sup.name, zone: sup.zone, phone: sup.phone, offer_mode: "Buy", price_inr: price, eta_minutes: 14, note: `Ready at ${sup.zone}` }),
  });
  showToast(T(`Reply sent (₹${price})!`, `जवाब भेजा गया (₹${price})!`));
  loadDashboard();
};

window.openGatePassById = (id) => {
  const r = cachedRequests[id];
  if (!r) return;
  const qty = r.quantity || 1;
  const partTotal = (r.unit_price_inr || 0) * qty;
  const fee = r.delivery_fee_inr || 0;
  $("passCode").textContent = r.gate_pass_code || "SS-NAG-1001";
  $("passBody").innerHTML = `
    <strong>${T("Part:", "पार्ट:")}</strong> ${esc(r.part_query)} (×${qty})<br/>
    <strong>${T("Seller:", "दुकान:")}</strong> ${esc(r.supplier_name || "MIDC Partner")}<br/>
    <strong>${T("Delivery:", "डिलीवरी:")}</strong> ${esc(r.delivery_option)}<br/>
    <strong>${T("Total:", "कुल:")}</strong> ₹${partTotal} + ₹${fee} = <strong>₹${partTotal + fee}</strong><br/>
    ${r.return_due ? `<strong>${T("48-Hr Return Due:", "वापसी अंतिम समय:")}</strong> ${esc(r.return_due)}<br/>` : ""}
    <strong>${T("Time:", "समय:")}</strong> ${esc(r.created_at)}
  `;
  lastPassText = `SpareSetu Gate Pass ${r.gate_pass_code}\nPart: ${r.part_query} (x${qty})\nPickup From: ${r.supplier_name || "MIDC Partner"}\nDelivery: ${r.delivery_option}\nTotal: Rs ${partTotal + fee}${r.return_due ? `\nReturn Due: ${r.return_due}` : ""}`;
  $("passModal").classList.remove("hidden");
};
$("btnCopyWa").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(lastPassText); showToast(T("Copied for WhatsApp!", "व्हाट्सएप के लिए कॉपी हुआ!")); }
  catch { showToast(T("Gate pass ready!", "गेट पास तैयार!")); }
});
$("btnClosePass").addEventListener("click", () => $("passModal").classList.add("hidden"));
$("btnRefreshShop").addEventListener("click", loadDashboard);

// Shop Registration & Editable Shelf
$("btnToggleNewShop").addEventListener("click", () => $("newShopBox").classList.toggle("hidden"));
$("btnCreateShop").addEventListener("click", async () => {
  const name = $("newShopName").value.trim();
  if (!name) { showToast(T("Enter your shop name", "दुकान का नाम लिखें")); return; }
  const res = await fetch("/api/suppliers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, zone: $("newShopZone").value, phone: $("newShopPhone").value.trim() || "+91-98230-00000" }),
  });
  const data = await res.json();
  if (res.ok) {
    $("newShopName").value = "";
    $("newShopBox").classList.add("hidden");
    await loadDashboard();
    $("shopSelect").value = String(data.supplier_id);
    loadDashboard();
    showToast(T(`Shop "${name}" registered!`, `"${name}" दुकान जुड़ गई!`));
  }
});

async function loadMyShelf() {
  const sid = $("shopSelect").value;
  if (!sid) return;
  const res = await fetch(`/api/supplier-parts?supplier_id=${encodeURIComponent(sid)}`);
  const data = await res.json();
  const parts = (data.parts || []).filter((p) => p.quantity > 0);
  $("myShelfList").innerHTML = !parts.length
    ? `<div class="empty-note">${T("No active parts in this shop. Add your first part above!", "अभी कोई पार्ट नहीं है। ऊपर से जोड़ें!")}</div>`
    : parts.map((p) => `
      <div class="shelf-item">
        <div><strong>${esc(p.part_name)}</strong> <span class="badge open">${esc(p.category)}</span><br/><small>${T("Qty", "मात्रा")}: <strong>${p.quantity}</strong></small></div>
        <div class="shelf-controls">
          <span style="font-size:12px;font-weight:700;">₹</span>
          <input type="number" value="${p.price_inr}" min="0" style="width:74px;min-height:32px;padding:3px 6px;font-size:13px;" onchange="updateShelfPrice(${p.id}, this.value)" aria-label="Edit price" />
          <button class="mini-btn" type="button" onclick="updateShelf(${p.id}, ${p.quantity - 1})">−</button>
          <button class="mini-btn" type="button" onclick="updateShelf(${p.id}, ${p.quantity + 1})">+</button>
          <button class="mini-btn del" type="button" onclick="updateShelf(${p.id}, 0)" title="Mark Out of Stock">✕</button>
        </div>
      </div>
    `).join("");
}

window.updateShelfPrice = async (part_id, price_inr) => {
  await fetch("/api/parts/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ part_id, price_inr: Math.max(0, Number(price_inr) || 0) }),
  });
  showToast(T("Price updated", "कीमत अपडेट हुई"));
};

window.updateShelf = async (part_id, quantity) => {
  await fetch("/api/parts/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ part_id, quantity: Math.max(0, quantity) }),
  });
  loadMyShelf();
  showToast(quantity <= 0 ? T("Marked out of stock", "स्टॉक खत्म किया गया") : T("Stock updated", "स्टॉक अपडेट हुआ"));
};

$("shopSelect").addEventListener("change", loadDashboard);

$("btnJudgeParse").addEventListener("click", async () => {
  const res = await fetch("/api/parse-messy", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ raw_text: $("jMessyInput").value }),
  });
  const data = await res.json();
  $("jParseOut").innerHTML = (data.parsed || []).map((p) => `
    <div class="shelf-item">
      <div><strong>${p.part_name}</strong> (${p.category}) · Code: <code>${p.part_code || "—"}</code></div>
      <div>Qty: <strong>${p.quantity}</strong> · <strong>₹${p.price_inr}</strong></div>
    </div>
  `).join("");
});

applyLanguage();
loadDashboard();
