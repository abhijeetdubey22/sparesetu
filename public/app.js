const $ = (id) => document.getElementById(id);

function safeGet(key) {
  try { return window.localStorage.getItem(key); } catch { return null; }
}
function safeSet(key, val) {
  try { window.localStorage.setItem(key, val); } catch { /* ignore private mode */ }
}

function getOrCreateClientId() {
  let cid = safeGet("sparesetu_client_id");
  if (!cid) {
    cid = (window.crypto && crypto.randomUUID)
      ? crypto.randomUUID().slice(0, 16)
      : `c_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
    safeSet("sparesetu_client_id", cid);
  }
  return cid;
}

const CLIENT_ID = getOrCreateClientId();
const DELIVERY_FEES = { "Bike Boy Pickup": 0, "MIDC Runner": 40, "Shop Delivery": 0 };

function isIstNightNow() {
  const now = new Date();
  const istMins = (now.getUTCHours() * 60 + now.getUTCMinutes() + 330) % 1440;
  return istMins >= 20 * 60 || istMins < 8 * 60;
}

let currentLang = "en";
let nightShift = isIstNightNow();
let nightShiftManual = false;
let pendingOrder = null;
let selectedQuickCat = "Bearing";
let currentFactoryStep = 1;
let currentScreen = "welcome";
let brokenPhotoData = "";
let lastPassText = "";
let cachedSuppliers = {};
let cachedRequests = {};
let cachedParts = {};
let draftQuotes = {};
let toastTimer = null;
let nsActiveEvent = null;
let nsTimerHandle = null;
let nsPinHash = safeGet("sparesetu_ns_pin_hash") || "9c6be31260454e5d2a7c8be4b7f826444c19a6e8274a34f570d1cb5e1c3f1d09";

const STATUS_LABELS = {
  "Waiting Shop Confirmation": ["Waiting Shop Confirmation", "दुकान की पुष्टि बाकी"],
  "Broadcast Sent": ["Broadcast Sent", "सभी दुकानों को भेजा गया"],
  "Offer Received": ["Offer Received", "कीमत ऑफर मिला"],
  "Packing Now": ["Packing Now", "पैक हो रहा है"],
  "Runner Dispatched": ["Runner Dispatched", "रास्ते में है"],
  "Delivered": ["Delivered", "गेट पर पहुंचा"],
  "Declined": ["Declined by Shop", "दुकान में उपलब्ध नहीं"],
  "Cancelled": ["Cancelled", "रद्द किया गया"],
};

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
    trust3T: "Distance-Based MIDC ETA",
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
    twistTitle: "TWIST S1: Sunday 11 PM · Dealers Closed & Stores In-Charge Asleep",
    twistSub: "Showing 24×7 Peer Factories with Emergency Gate Lockbox PIN & Night-Shift Supervisor Escalation.",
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
    step2Sub: "Check ₹ Cost and Distance-Based ETA, then tap Order.",
    searchGoBtn: "Search",
    yourFactoryLbl: "Your Factory",
    runnerRadius: "Ranked by Match, ETA & Cost",
    nearestStockLbl: "Nearest Stock",
    cantFindTitle: "Part not here? Ask all nearby shops",
    cantFindSub: "Nearby shops will reply with Price & Delivery Time.",
    askAllBtn: "Ask All Shops",
    myOrdersTitle: "My Orders & Gate Pass",
    myOrdersScopeNote: "Showing orders placed from this device only. Updates automatically.",
    newPartBtn: "+ Need Another Part",
    earnedToday: "Today's Sales (IST):",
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
    shopOrderGuide: "Tap Listen to hear the order. Confirm packing, decline if out of stock, or upload a counter photo.",
    sellTitle: "Add Any Part to Sell (2 Quick Steps)",
    step2CatLbl: "Step 1: What kind of part is it?",
    partNumLbl: "Step 2: Type ANY Part Name or Number",
    qtyLbl: "How many?",
    priceLbl: "Price (₹)",
    sellModeLbl: "Type",
    orderQtyLbl: "How many pieces do you need?",
    putOnSaleBtn: "Put on Sale Now ✓",
    notebookToggle: "Have many parts in a Notebook or WhatsApp? Paste here",
    uploadFileBtn: "Upload File",
    addNotebookBtn: "Add All Parts",
    myShelfTitle: "My Listed Parts (Tap − / + to Update Stock)",
    jSavedLbl: "Est. Downtime Saved",
    jSavedNote: "est. rate × 6 hrs",
    jEtaLbl: "Avg Pickup Time",
    jPartsLbl: "Active Local Parts",
    jNodesLbl: "Active Shops",
    jScaleTitle: "Start Small → Grow (Nagpur Industrial Rollout)",
    jScaleSub: "Live node distribution across Vidarbha industrial zones from SQLite (seeded demo + self-registered):",
    jParseTitle: "Imperfect-Data Normalizer (Paper / WhatsApp / Excel)",
    jParseSub: "Test how SpareSetu keeps shopkeeper wording readable while normalizing aliases for search:",
    jRunParseBtn: "Run Messy-Data Parser",
    jAllOrdersTitle: "All Demo Orders (Cluster Overview)",
    jAllOrdersSub: "Read-only overview across all factories for judges (individual phones only manage their own orders):",
    nsPill: "11 PM · STORE CLOSED?",
    nsBannerTitle: "Night SOS — Scan Machine QR & Unlock Emergency Box",
    nsBannerSub: "Checks 4 places in order · Supervisor PIN (works offline) · 5-min Head Engineer escalation · Monday report",
    nsStart: "Open Night SOS →",
    nsTabSos: "1. Scan QR & 4-Tier SOS",
    nsTabReport: "2. Monday Morning Report",
    nsTitle: "Night SOS: Scan Machine QR Sticker",
    nsSub: "Store closed? Pick a machine QR sticker below or type its code to check 4 places in order.",
    nsQrLbl: "Machine QR Code",
    nsPartLbl: "Or Override Part Name / Code (Optional)",
    nsCheckBtn: "Check 4 Places in Order →",
    nsQrStickers: "View Printable QR Sticker Links",
    nsPinTitle: "Night Supervisor PIN / Escalation",
    nsPinLbl: "Enter Supervisor PIN (Works Even Offline · Demo PIN: 2407)",
    nsUnlockBtn: "Unlock Locked Box ✓",
    nsSimTimeoutBtn: "Simulate 5-Min Timeout",
    nsEscTitle: "No Supervisor Reply in 5 Mins — Calling Head Engineer!",
    nsCallEng: "Call Head Engineer",
    nsEngApproveBtn: "Head Engineer Approve ✓",
    nsMonTitle: "Monday Morning — Store In-Charge Report",
    nsMonSub: "Full overnight log of parts taken from the Emergency Box or idle machines, plus ready reorder list.",
    nsReorderTitle: "Ready Reorder List",
    nsCopyReorderBtn: "Copy Reorder List for WhatsApp",
    nsReplenishBtn: "Mark Replenished & Restock Box ✓",
    nsEventsTitle: "Overnight Night SOS Events",
    modalDelivTitle: "Choose Delivery & Time",
    deliv1S: "Shop packs it now; your boy picks up at counter.",
    deliv2S: "Runner brings it to your factory gate.",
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
    trust3T: "दूरी के हिसाब से MIDC समय",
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
    twistTitle: "ट्विस्ट S1: रविवार रात 11 बजे · दुकानें बंद और स्टोर इंचार्ज सो रहे हैं",
    twistSub: "24×7 खुली फैक्ट्रियों से इमरजेंसी लॉकबॉक्स PIN और नाइट शिफ्ट सुपरवाइजर से तुरंत पार्ट लें।",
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
    step2Sub: "₹ कीमत और दूरी के हिसाब से डिलीवरी समय देखें, फिर ऑर्डर दबाएं।",
    searchGoBtn: "खोजें",
    yourFactoryLbl: "आपकी फैक्ट्री",
    runnerRadius: "मैच, समय और कीमत के क्रम में",
    nearestStockLbl: "सबसे पास स्टॉक",
    cantFindTitle: "पार्ट नहीं मिला? पास की सभी दुकानों से पूछें",
    cantFindSub: "पास की दुकानें कीमत और डिलीवरी समय बताएंगी।",
    askAllBtn: "सभी दुकानों से पूछें",
    myOrdersTitle: "मेरे ऑर्डर और गेट पास",
    myOrdersScopeNote: "केवल इस फोन/ब्राउज़र से किए गए ऑर्डर दिख रहे हैं। अपने आप अपडेट होते हैं।",
    newPartBtn: "+ नया पार्ट खोजें",
    earnedToday: "आज की बिक्री (IST):",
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
    shopOrderGuide: "ऑर्डर सुनने के लिए 'सुनें' दबाएं। पैक करने की पुष्टि करें, स्टॉक न हो तो मना करें, या काउंटर फोटो भेजें।",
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
    jSavedLbl: "अनुमानित बचाया नुकसान",
    jSavedNote: "अनुमान: दर × 6 घंटे",
    jEtaLbl: "औसत डिलीवरी समय",
    jPartsLbl: "सक्रिय पार्ट्स",
    jNodesLbl: "सक्रिय दुकानें",
    jScaleTitle: "छोटी शुरुआत → बड़ा विस्तार (नागपुर औद्योगिक रोलआउट)",
    jScaleSub: "SQLite से लाइव दुकान और फैक्ट्री नेटवर्क (डेमो + नई रजिस्टर):",
    jParseTitle: "कच्चे डेटा नॉर्मलाइज़र (कॉपी / व्हाट्सएप / एक्सेल)",
    jParseSub: "देखें कि SpareSetu दुकानदार के असली शब्द रखते हुए खोज के लिए एलियस कैसे बनाता है:",
    jRunParseBtn: "पार्सर चलाएं",
    jAllOrdersTitle: "सभी डेमो ऑर्डर (क्लस्टर अवलोकन)",
    jAllOrdersSub: "जजों के लिए सभी फैक्ट्रियों का रीड-ओनली विवरण:",
    nsPill: "रात 11 बजे · स्टोर बंद?",
    nsBannerTitle: "नाइट SOS — मशीन QR स्कैन करें और इमरजेंसी बॉक्स खोलें",
    nsBannerSub: "4 जगह क्रम से जांच · सुपरवाइजर PIN (बिना इंटरनेट भी चले) · 5 मिनट में हेड इंजीनियर कॉल · सोमवार रिपोर्ट",
    nsStart: "नाइट SOS खोलें →",
    nsTabSos: "1. QR स्कैन और 4-स्टेप जांच",
    nsTabReport: "2. सोमवार सुबह की रिपोर्ट",
    nsTitle: "नाइट SOS: मशीन QR स्टिकर स्कैन करें",
    nsSub: "स्टोर बंद है? नीचे मशीन चुनें या QR कोड डालकर 4 जगह क्रम से जांचें।",
    nsQrLbl: "मशीन QR कोड",
    nsPartLbl: "या पार्ट का नाम / नंबर लिखें (वैकल्पिक)",
    nsCheckBtn: "4 जगह क्रम से जांचें →",
    nsQrStickers: "प्रिंट करने योग्य QR स्टिकर लिंक देखें",
    nsPinTitle: "नाइट सुपरवाइजर PIN / एस्केलेशन",
    nsPinLbl: "सुपरवाइजर PIN डालें (ऑफलाइन भी चलेगा · डेमो PIN: 2407)",
    nsUnlockBtn: "लॉक बॉक्स खोलें ✓",
    nsSimTimeoutBtn: "5-मिनट टाइमआउट दिखाएं",
    nsEscTitle: "5 मिनट में जवाब नहीं — हेड इंजीनियर को कॉल करें!",
    nsCallEng: "हेड इंजीनियर को कॉल",
    nsEngApproveBtn: "हेड इंजीनियर मंजूरी ✓",
    nsMonTitle: "सोमवार सुबह — स्टोर इंचार्ज रिपोर्ट",
    nsMonSub: "रात में इमरजेंसी बॉक्स या खाली मशीन से लिए गए पार्ट्स और तैयार ऑर्डर लिस्ट।",
    nsReorderTitle: "तैयार री-ऑर्डर लिस्ट",
    nsCopyReorderBtn: "व्हाट्सएप के लिए लिस्ट कॉपी करें",
    nsReplenishBtn: "स्टॉक भर दिया गया ✓",
    nsEventsTitle: "रात के नाइट SOS इवेंट्स",
    modalDelivTitle: "डिलीवरी और समय चुनें",
    deliv1S: "दुकान अभी पैक करेगी; आपका लड़का काउंटर से लेगा।",
    deliv2S: "रनर आपके फैक्ट्री गेट तक पहुंचाएगा।",
    deliv3S: "गेट पर कैश / UPI से भुगतान करें।",
    cancelBtn: "रद्द करें",
    confirmOrderBtn: "ऑर्डर पक्का करें",
    gatePassHead: "SPARESETU गेट पास / बिल",
    copyWaBtn: "व्हाट्सएप / ड्राइवर के लिए कॉपी करें",
    closeBtn: "बंद करें",
  },
};

const T = (en, hi) => (currentLang === "hi" ? hi : en);
const statusLabel = (s) => {
  const pair = STATUS_LABELS[s];
  return pair ? T(pair[0], pair[1]) : s;
};

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg, isError = false) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.toggle("error", isError);
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 3400);
}

async function apiFetch(url, options = {}) {
  try {
    const res = await fetch(url, options);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showToast(data.error || T("Request failed. Please try again.", "अनुरोध विफल हुआ। फिर से कोशिश करें।"), true);
      return { ok: false, status: res.status, data };
    }
    return { ok: true, status: res.status, data };
  } catch {
    showToast(T("Network error. Check connection and try again.", "नेटवर्क समस्या। कनेक्शन जांचें और फिर कोशिश करें।"), true);
    return { ok: false, status: 0, data: {} };
  }
}

function resizeImageFile(file, maxSide = 480) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Could not read image"));
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => reject(new Error("Unsupported image format"));
      img.onload = () => {
        const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
        const c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(img.width * scale));
        c.height = Math.max(1, Math.round(img.height * scale));
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        resolve(c.toDataURL("image/jpeg", 0.78));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

function applyLanguage() {
  document.documentElement.lang = currentLang;
  const d = I18N[currentLang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    if (d[el.dataset.i18n]) el.textContent = d[el.dataset.i18n];
  });
  $("btnNightShift").textContent = nightShift
    ? T("Sunday 11 PM (Twist S1)", "रविवार रात 11 बजे (S1)")
    : T("Day Shift (Manual Toggle)", "डे शिफ्ट (मैनुअल बदलें)");
  $("btnNightShift").classList.toggle("night", nightShift);
  $("twistBanner")?.classList.toggle("hidden", !nightShift);
  $("insidePlantBox")?.classList.toggle("hidden", !nightShift);
  if (pendingOrder) updateModalLabelsAndTotal();
}

window.speakText = (text) => {
  if (!("speechSynthesis" in window)) { showToast(text); return; }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = currentLang === "hi" ? "hi-IN" : "en-IN";
  window.speechSynthesis.speak(u);
};

function showScreen(name) {
  currentScreen = name;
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

// Persist Factory Name safely
const savedFname = safeGet("sparesetu_factory_name");
if (savedFname) $("factoryNameInput").value = savedFname;
$("factoryNameInput").addEventListener("change", () => safeSet("sparesetu_factory_name", $("factoryNameInput").value.trim()));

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
  nightShiftManual = true;
  nightShift = !nightShift;
  applyLanguage();
  runSearch();
});

// Broken Part Photo Resize/Preview
$("brokenPhotoInput").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    brokenPhotoData = await resizeImageFile(file, 480);
    $("brokenPhotoPreview").src = brokenPhotoData;
    $("brokenPhotoPreview").classList.remove("hidden");
    showToast(T("Broken part photo attached!", "टूटे पार्ट की फोटो जुड़ गई!"));
  } catch {
    showToast(T("Please choose a valid JPEG/PNG/WebP image.", "कृपया सही JPEG/PNG/WebP फोटो चुनें।"), true);
  }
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

function formatReliability(item) {
  const tot = Number(item.total_orders ?? 0);
  const ok = Number(item.trust_deliveries ?? 0);
  if (tot <= 0) return T("New", "नया");
  return `★ ${ok}/${tot} ${T("On-Time", "समय पर")}`;
}

async function runSearch() {
  const q = $("searchQuery").value.trim();
  $("step2SearchInput").value = q;
  const zone = $("zoneSelect").value;
  $("step2Heading").textContent = q ? T(`Shops with "${q}"`, `"${q}" वाली दुकानें`) : T(`All Nearby Parts (${zone})`, `पास के सभी पार्ट (${zone})`);
  $("rvOrigin").textContent = zone;
  const { ok, data } = await apiFetch(`/api/search?q=${encodeURIComponent(q)}&zone=${encodeURIComponent(zone)}&night=${nightShift ? "1" : "0"}`);
  if (!ok) return;
  if (!nightShiftManual && typeof data.ist_hour === "number") {
    nightShift = data.ist_hour >= 20 || data.ist_hour < 8;
    applyLanguage();
  }
  const items = data.results || [];
  const hrLoss = Number($("downtimeRate").value) || 12000;
  $("rvCount").textContent = T(
    `${items.length} Match${items.length === 1 ? "" : "es"} · Est. Save ₹${(hrLoss * 6).toLocaleString("en-IN")}`,
    `${items.length} दुकान · अनुमानित बचत ₹${(hrLoss * 6).toLocaleString("en-IN")}`
  );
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
    const priceTxt = isBorrow ? T("₹0 (Borrow)", "₹0 (उधार)") : (item.price_inr > 0 ? `₹${item.price_inr}` : T("Price on call", "कीमत कॉल पर"));
    const timeTxt = isClosed ? T("Closed Now", "अभी बंद") : `Est. ~${item.eta_minutes} ${T("mins", "मिनट")}`;
    const freshTxt = item.freshness_label || T("Confirm first", "पुष्टि करें");
    const relTxt = formatReliability(item);
    return `
      <article class="part-card ${isClosed ? "closed-shop" : ""}">
        <div class="part-top">
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <span class="badge ${isClosed ? "closed" : (isBorrow ? "borrow" : "buy")}">
              ${isClosed ? T("Closed (Night)", "रात में बंद") : (isBorrow ? T("24×7 Borrow & Return", "24×7 उधार और वापसी") : T("Buy Now", "खरीदें"))}
            </span>
            <span class="badge open">${esc(freshTxt)}</span>
            ${item.verified ? "" : `<span class="badge unverified">${T("Unverified", "सत्यापन बाकी")}</span>`}
            ${item.is_substitute ? `<span class="badge sub">${T("Same-Size Substitute", "समान साइज विकल्प")}</span>` : ""}
          </div>
          <button class="speak-btn" type="button" onclick="speakPart(${item.id})">${T("Listen", "सुनें")}</button>
        </div>
        <h3 class="part-title">${esc(item.part_name)}</h3>
        <div class="part-meta"><strong>${esc(item.supplier_name)}</strong> · ${esc(relTxt)} · ${item.distance_km} km · ${T("Qty", "मात्रा")}: ${item.quantity}</div>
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
  pendingOrder = {
    partId: item.id,
    supplierId: item.supplier_id,
    mode: item.fulfillment_mode,
    price: item.price_inr,
    maxQty: item.quantity,
    partName: item.part_name,
    supplierName: item.supplier_name,
    distanceKm: item.distance_km,
    deliveryEtas: item.delivery_etas || { "Bike Boy Pickup": item.eta_minutes, "MIDC Runner": item.eta_minutes + 4, "Shop Delivery": item.eta_minutes + 12 },
  };
  $("orderQtyInput").value = "1";
  $("orderQtyInput").max = String(Math.max(1, item.quantity || 1));
  $("modalPartInfo").textContent = `${item.part_name} — ${item.supplier_name} (${item.distance_km} km · ${T("Max", "अधिकतम")}: ${item.quantity})`;
  updateModalLabelsAndTotal();
  $("orderModal").classList.remove("hidden");
};

function updateModalLabelsAndTotal() {
  if (!pendingOrder) return;
  const etas = pendingOrder.deliveryEtas || {};
  $("deliv1Title").textContent = T(
    `My Bike Boy Pickup (Est. ~${etas["Bike Boy Pickup"] ?? 8} mins · No delivery fee)`,
    `मेरा बाइक बॉय ले आएगा (लगभग ${etas["Bike Boy Pickup"] ?? 8} मिनट · कोई शुल्क नहीं)`
  );
  $("deliv2Title").textContent = T(
    `Send Local Runner (Est. ~${etas["MIDC Runner"] ?? 14} mins · ₹40 fee)`,
    `लोकल रनर भेजें (लगभग ${etas["MIDC Runner"] ?? 14} मिनट · ₹40 शुल्क)`
  );
  $("deliv3Title").textContent = T(
    `Shopkeeper Delivery (Est. ~${etas["Shop Delivery"] ?? 20} mins · No extra fee)`,
    `दुकानदार डिलीवरी (लगभग ${etas["Shop Delivery"] ?? 20} मिनट · कोई अतिरिक्त शुल्क नहीं)`
  );
  const opt = document.querySelector("input[name='delivOpt']:checked").value;
  const fee = DELIVERY_FEES[opt] ?? 0;
  const qty = Math.max(1, Math.min(pendingOrder.maxQty || 1, Number($("orderQtyInput").value) || 1));
  $("orderQtyInput").value = String(qty);
  const sub = pendingOrder.price * qty;
  $("modalTotalLine").textContent = pendingOrder.mode === "Borrow & Replace"
    ? T(`Borrow Pledge (${qty} pc): ₹0 part + ₹${fee} delivery (Return in 48 hrs IST)`, `उधार (${qty} पीस): ₹0 + ₹${fee} डिलीवरी (48 घंटे में वापसी)`)
    : T(`Total (${qty} pc): ₹${sub} + ₹${fee} delivery = ₹${sub + fee} (Pay at Gate)`, `कुल (${qty} पीस): ₹${sub} + ₹${fee} = ₹${sub + fee} (गेट पर भुगतान)`);
}
$("orderQtyInput").addEventListener("input", updateModalLabelsAndTotal);
document.querySelectorAll("input[name='delivOpt']").forEach((r) => r.addEventListener("change", updateModalLabelsAndTotal));
$("btnCancelOrder").addEventListener("click", () => $("orderModal").classList.add("hidden"));

$("btnConfirmOrder").addEventListener("click", async () => {
  if (!pendingOrder || $("btnConfirmOrder").disabled) return;
  $("btnConfirmOrder").disabled = true;
  const opt = document.querySelector("input[name='delivOpt']:checked").value;
  const eta = pendingOrder.deliveryEtas?.[opt] ?? 18;
  const zone = $("zoneSelect").value;
  const fname = $("factoryNameInput").value.trim() || `Factory (${zone})`;
  const qty = Math.max(1, Number($("orderQtyInput").value) || 1);
  try {
    const { ok } = await apiFetch("/api/requests", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        client_id: CLIENT_ID,
        requester_factory: `${fname} (${zone})`,
        requester_zone: zone,
        part_query: pendingOrder.partName,
        part_id: pendingOrder.partId,
        mode: pendingOrder.mode,
        delivery_option: opt,
        quantity: qty,
        downtime_cost_hr: Number($("downtimeRate").value) || 12000,
        broken_photo_data: brokenPhotoData,
      }),
    });
    $("orderModal").classList.add("hidden");
    if (ok) {
      brokenPhotoData = "";
      $("brokenPhotoPreview").classList.add("hidden");
      showToast(T(`Order placed! Est. ~${eta} mins.`, `ऑर्डर हो गया! लगभग ${eta} मिनट में आएगा।`));
      setFactoryStep(3);
    }
  } finally {
    $("btnConfirmOrder").disabled = false;
  }
});

$("btnBroadcast").addEventListener("click", async () => {
  const q = $("searchQuery").value.trim() || "Urgent Spare Part Needed";
  const zone = $("zoneSelect").value;
  const fname = $("factoryNameInput").value.trim() || `Factory (${zone})`;
  const { ok } = await apiFetch("/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      client_id: CLIENT_ID,
      requester_factory: `${fname} (${zone})`,
      requester_zone: zone,
      part_query: q,
      part_id: null,
      mode: "Urgent Broadcast",
      broken_photo_data: brokenPhotoData,
    }),
  });
  if (ok) {
    brokenPhotoData = "";
    $("brokenPhotoPreview").classList.add("hidden");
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
  if (!code) { showToast(T("Type any part name or number first.", "पहले पार्ट का नाम लिखें।"), true); return; }
  const qty = Math.max(0, Number($("quickQty").value) || 1);
  const price = Math.max(0, Number($("quickPrice").value) || 0);
  const suffix = selectedQuickCat === "General Spare" ? "" : ` ${selectedQuickCat}`;
  const { ok, data } = await apiFetch("/api/import-stock", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ supplier_id: Number($("shopSelect").value), raw_text: `${code}${suffix} ${qty} nos Rs ${price}`, fulfillment_mode: $("quickMode").value }),
  });
  if (ok) {
    $("quickPartCode").value = "";
    const msg = data.updated > 0 && data.inserted === 0
      ? T("Existing part stock & price updated!", "मौजूदा पार्ट का स्टॉक और कीमत अपडेट हुई!")
      : T("Part is live for nearby factories!", "पार्ट बिक्री के लिए लाइव हो गया!");
    showToast(msg);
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
  const { ok, data } = await apiFetch("/api/import-stock", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ supplier_id: Number($("shopSelect").value), raw_text: raw, fulfillment_mode: "Buy" }),
  });
  if (ok) {
    $("messyInput").value = "";
    showToast(T(`Added ${data.inserted}, updated ${data.updated} parts!`, `${data.inserted} नए, ${data.updated} अपडेट हुए!`));
    loadDashboard();
  }
});

function renderPhotoPair(r) {
  if (!r.has_broken_photo && !r.has_counter_photo) return "";
  return `<div class="photo-pair">
    ${r.has_broken_photo ? `<div class="photo-box"><small>${T("Factory Broken Part", "टूटा पार्ट (फैक्ट्री)")}</small><img src="/api/photo?request_id=${r.id}&kind=broken" class="order-photo" alt="Broken part photo" /></div>` : ""}
    ${r.has_counter_photo ? `<div class="photo-box"><small>${T("Counter Photo (Manual Check)", "काउंटर फोटो (जांचें)")}</small><img src="/api/photo?request_id=${r.id}&kind=counter" class="order-photo" alt="Counter photo" /></div>` : ""}
  </div>`;
}

// ==================== DASHBOARD & SHELF ====================
async function loadDashboard() {
  const { ok, data } = await apiFetch(`/api/dashboard?client_id=${encodeURIComponent(CLIENT_ID)}`);
  if (!ok) return;

  if (!nightShiftManual && typeof data.ist_hour === "number") {
    nightShift = data.ist_hour >= 20 || data.ist_hour < 8;
    $("btnNightShift").textContent = nightShift
      ? T("Sunday 11 PM (Twist S1)", "रविवार रात 11 बजे (S1)")
      : T("Day Shift (Auto IST)", "डे शिफ्ट (ऑटो IST)");
    $("btnNightShift").classList.toggle("night", nightShift);
    $("twistBanner")?.classList.toggle("hidden", !nightShift);
    $("insidePlantBox")?.classList.toggle("hidden", !nightShift);
  }

  const sel = $("shopSelect");
  const prevVal = sel.value || "1";
  cachedSuppliers = {};
  data.suppliers.forEach((s) => { cachedSuppliers[s.id] = s; });
  sel.innerHTML = data.suppliers.map((s) => {
    const tag = s.verified ? "" : ` [${T("Unverified", "सत्यापन बाकी")}]`;
    return `<option value="${s.id}">${esc(s.name)} (${esc(s.zone)})${tag}</option>`;
  }).join("");
  if ([...sel.options].some((o) => o.value === prevVal)) sel.value = prevVal;
  const activeShopId = Number(sel.value);
  cachedRequests = {};
  data.requests.forEach((r) => { cachedRequests[r.id] = r; });
  loadMyShelf();

  const todayIst = data.today_ist || "";
  const shopReqs = data.requests.filter((r) => !r.supplier_id || Number(r.supplier_id) === activeShopId);
  const shopEarnedToday = shopReqs
    .filter((r) => ["Packing Now", "Runner Dispatched", "Delivered"].includes(r.status) && String(r.created_at || "").startsWith(todayIst))
    .reduce((acc, r) => acc + (r.unit_price_inr || 0) * (r.quantity || 1), 0);
  $("shopEarned").textContent = `₹${shopEarnedToday.toLocaleString("en-IN")}`;
  $("shopOrderCount").textContent = shopReqs.length;

  // Judge metrics
  $("jSaved").textContent = `₹${data.metrics.downtime_saved_inr.toLocaleString("en-IN")}`;
  $("jEta").textContent = `${data.metrics.avg_eta_minutes} min`;
  $("jParts").textContent = data.metrics.active_parts;
  $("jNodes").textContent = data.metrics.suppliers_count;
  $("jVerifiedSub").textContent = `${data.metrics.verified_suppliers_count} ${T("seeded verified", "वेरिफाइड (डेमो)")}`;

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
      <strong>${zoneCounts[c.zone] || 0} ${T("Listed Shops", "जुड़ी दुकानें")}</strong>
    </div>
  `).join("");

  $("judgeOrdersList").innerHTML = !data.requests.length
    ? `<div class="empty-note">${T("No orders recorded yet.", "अभी कोई ऑर्डर नहीं है।")}</div>`
    : data.requests.slice(0, 15).map((r) => `
      <div class="shelf-item">
        <div><strong>${esc(r.gate_pass_code)}</strong> · ${esc(r.part_query)} (×${r.quantity || 1})<br/><small>${esc(r.requester_factory)} → ${esc(r.supplier_name || T("Broadcast", "ब्रॉडकास्ट"))} · ${esc(r.created_at)} IST</small></div>
        <span class="badge ${r.status === "Delivered" ? "buy" : (["Cancelled", "Declined"].includes(r.status) ? "closed" : "open")}">${esc(statusLabel(r.status))}</span>
      </div>
    `).join("");

  // Factory Orders — SCOPED to this device's client_id!
  const myReqs = data.my_requests || [];
  const fBox = $("factoryOrdersList");
  fBox.innerHTML = !myReqs.length
    ? `<div class="empty-note">${T("No orders from this device yet. Go back to Step 1 and pick a part.", "इस डिवाइस से अभी कोई ऑर्डर नहीं है। स्टेप 1 पर जाकर पार्ट चुनें।")}</div>`
    : myReqs.map((r) => {
      const s = r.status;
      const isClosed = s === "Cancelled" || s === "Declined";
      const isPack = ["Packing Now", "Runner Dispatched", "Delivered"].includes(s);
      const isRun = ["Runner Dispatched", "Delivered"].includes(s);
      const isDel = s === "Delivered";
      const qty = r.quantity || 1;
      const totalAmt = (r.unit_price_inr || 0) * qty + (r.delivery_fee_inr || 0);
      const priceLabel = (s === "Broadcast Sent" || s === "Offer Received") && !r.unit_price_inr
        ? T("Waiting Quote", "कीमत की प्रतीक्षा")
        : `₹${totalAmt} (${qty} pc)`;
      return `
      <article class="req-card ${isClosed ? "closed-shop" : ""}">
        <div class="req-top">
          <div>
            <strong>${esc(r.part_query)}</strong>
            <div class="part-meta">${esc(r.supplier_name || T("Nearby Shops", "पास की दुकानें"))} · ${esc(r.delivery_option)} (~${r.eta_minutes} min) · <strong>${priceLabel}</strong> · ${r.has_counter_photo ? T("Counter Photo Attached ✓", "काउंटर फोटो मिली ✓") : T("Waiting Shop Photo", "दुकान फोटो की प्रतीक्षा")}</div>
            ${r.lockbox_pin ? `<div class="part-meta"><span class="badge borrow">${T("Emergency Lockbox PIN:", "लॉकबॉक्स PIN:")} #${esc(r.lockbox_pin)}</span> (${T("Guard / Night Supervisor Release", "नाइट गार्ड / सुपरवाइजर द्वारा")})</div>` : ""}
            ${r.return_due ? `<div class="part-meta"><strong>${T("Return Due:", "वापसी तिथि:")}</strong> ${esc(r.return_due)}</div>` : ""}
            ${r.expires_at && s === "Waiting Shop Confirmation" ? `<div class="part-meta">${T("Auto-cancels at", "ऑटो-रद्द समय:")} ${esc(r.expires_at)} IST</div>` : ""}
          </div>
          <span class="badge ${isDel ? "buy" : (isClosed ? "closed" : "open")}">${esc(statusLabel(s))}</span>
        </div>
        ${renderPhotoPair(r)}
        ${!isClosed ? `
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
          ${isPack && !isDel && !isClosed ? `<button class="btn green sm" type="button" onclick="setOrderStatus(${r.id}, 'Delivered')">${T("Part Received at Gate ✓", "पार्ट गेट पर मिला ✓")}</button>` : ""}
          ${!isDel && !isClosed ? `<button class="btn ghost sm" type="button" onclick="setOrderStatus(${r.id}, 'Cancelled')">${T("Cancel", "रद्द करें")}</button>` : ""}
        </div>
      </article>
    `;
    }).join("");

  // Shopkeeper Orders (Filtered for active shop + open broadcasts)
  const sBox = $("shopOrdersList");
  sBox.querySelectorAll("input[id^='quotePrice_']").forEach((inp) => {
    draftQuotes[inp.id] = inp.value;
  });
  sBox.innerHTML = !shopReqs.length
    ? `<div class="empty-note">${T("No orders for this shop yet.", "इस दुकान के लिए अभी कोई ऑर्डर नहीं है।")}</div>`
    : shopReqs.map((r) => {
      const sup = cachedSuppliers[activeShopId];
      const alreadyReplied = (r.replies || []).some((rep) => sup && rep.supplier_name === sup.name);
      const isClosed = r.status === "Cancelled" || r.status === "Declined";
      return `
        <article class="req-card ${isClosed ? "closed-shop" : ""}">
          <div class="req-top">
            <div>
              <strong>${esc(r.part_query)}</strong>
              <div class="part-meta">${esc(r.requester_factory)} · <strong>₹${(r.unit_price_inr || 0) * (r.quantity || 1)}</strong> (${r.quantity || 1} pc) · ${esc(r.delivery_option)} · <span class="badge ${r.status === "Delivered" ? "buy" : (isClosed ? "closed" : "open")}">${esc(statusLabel(r.status))}</span></div>
            </div>
            <button class="speak-btn" type="button" onclick="speakOrder(${r.id})">${T("Listen", "सुनें")}</button>
          </div>
          ${renderPhotoPair(r)}
          <div class="btn-row">
            ${["Broadcast Sent", "Offer Received"].includes(r.status) && !alreadyReplied ? `
              <input id="quotePrice_${r.id}" type="number" value="${esc(draftQuotes[`quotePrice_${r.id}`] ?? "430")}" min="1" oninput="draftQuotes[this.id]=this.value" style="width:96px;min-height:44px;padding:6px 8px;" aria-label="Quote price" />
              <button class="btn green sm" type="button" onclick="replyBroadcast(${r.id})">${T("YES, I HAVE IT", "हाँ, मेरे पास है")}</button>
            ` : (alreadyReplied && r.status === "Offer Received" ? `<span class="badge open">${T("Quote Sent — Waiting Factory", "कीमत भेजी गई")}</span>` : "")}
            ${r.status === "Waiting Shop Confirmation" ? `
              <button class="btn green sm" type="button" onclick="setOrderStatus(${r.id}, 'Packing Now')">${T("YES, PACKING NOW", "हाँ, पैक कर रहे हैं")}</button>
              <button class="btn danger sm" type="button" onclick="setOrderStatus(${r.id}, 'Declined')">${T("Don't Have It", "स्टॉक नहीं है")}</button>
            ` : ""}
            ${!r.has_counter_photo && !isClosed && r.status !== "Broadcast Sent" ? `
              <label class="btn ghost sm file-btn">
                ${T("Upload Counter Photo", "काउंटर फोटो भेजें")}
                <input type="file" accept="image/jpeg,image/png,image/webp" hidden onchange="uploadCounterPhoto(${r.id}, this)" />
              </label>
            ` : (r.has_counter_photo ? `<span class="badge buy">${T("Counter Photo Sent ✓", "काउंटर फोटो भेजी ✓")}</span>` : "")}
            ${r.status === "Packing Now" ? `<button class="btn primary sm" type="button" onclick="setOrderStatus(${r.id}, 'Runner Dispatched')">${r.delivery_option === "Bike Boy Pickup" ? T("Ready for Bike Boy", "बाइक बॉय के लिए तैयार") : T("Handed to Rider", "राइडर को दिया")}</button>` : ""}
          </div>
        </article>
      `;
    }).join("");
}

window.uploadCounterPhoto = async (reqId, inputEl) => {
  const file = inputEl.files[0];
  if (!file) return;
  try {
    const compressed = await resizeImageFile(file, 480);
    const { ok } = await apiFetch("/api/requests/photo-verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: reqId, counter_photo_data: compressed }),
    });
    if (ok) {
      showToast(T("Counter photo sent to factory!", "काउंटर फोटो फैक्ट्री को भेज दी गई!"));
      loadDashboard();
    }
  } catch {
    showToast(T("Please choose a valid JPEG/PNG/WebP image.", "कृपया सही JPEG/PNG/WebP फोटो चुनें।"), true);
  }
};

window.acceptOffer = async (request_id, reply_id) => {
  const { ok } = await apiFetch("/api/broadcast/accept", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id, reply_id }),
  });
  if (ok) {
    showToast(T("Offer accepted! Shop is packing now.", "ऑफर पक्का हुआ!"));
    loadDashboard();
  }
};

window.setOrderStatus = async (request_id, status) => {
  const { ok } = await apiFetch("/api/requests/status", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id, status }),
  });
  if (ok) {
    showToast(T(`Updated: ${statusLabel(status)}`, `अपडेट हुआ: ${statusLabel(status)}`));
    loadDashboard();
  }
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
  const { ok } = await apiFetch("/api/broadcast/reply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id, supplier_name: sup.name, zone: sup.zone, phone: sup.phone, offer_mode: "Buy", price_inr: price, eta_minutes: 14, note: `Ready at ${sup.zone}` }),
  });
  if (ok) {
    showToast(T(`Reply sent (₹${price})!`, `जवाब भेजा गया (₹${price})!`));
    loadDashboard();
  }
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
    <strong>${T("Delivery:", "डिलीवरी:")}</strong> ${esc(r.delivery_option)} (~${r.eta_minutes} min)<br/>
    <strong>${T("Total:", "कुल:")}</strong> ₹${partTotal} + ₹${fee} = <strong>₹${partTotal + fee}</strong><br/>
    ${r.lockbox_pin ? `<strong>${T("Lockbox PIN:", "लॉकबॉक्स PIN:")}</strong> #${esc(r.lockbox_pin)}<br/>` : ""}
    ${r.return_due ? `<strong>${T("48-Hr Return Due:", "वापसी अंतिम समय:")}</strong> ${esc(r.return_due)}<br/>` : ""}
    <strong>${T("Time:", "समय:")}</strong> ${esc(r.created_at)} IST
  `;
  lastPassText = `SpareSetu Gate Pass ${r.gate_pass_code}\nPart: ${r.part_query} (x${qty})\nPickup From: ${r.supplier_name || "MIDC Partner"}\nDelivery: ${r.delivery_option} (~${r.eta_minutes} min)\nTotal: Rs ${partTotal + fee}${r.return_due ? `\nReturn Due: ${r.return_due}` : ""}`;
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
  if (!name) { showToast(T("Enter your shop name", "दुकान का नाम लिखें"), true); return; }
  const { ok, data } = await apiFetch("/api/suppliers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, zone: $("newShopZone").value, phone: $("newShopPhone").value.trim() || "+91-98230-00000" }),
  });
  if (ok) {
    $("newShopName").value = "";
    $("newShopBox").classList.add("hidden");
    await loadDashboard();
    $("shopSelect").value = String(data.supplier_id);
    loadDashboard();
    showToast(T(`Shop "${name}" registered (pending verification)!`, `"${name}" दुकान जुड़ गई (सत्यापन बाकी)!`));
  }
});

async function loadMyShelf() {
  const sid = $("shopSelect").value;
  if (!sid) return;
  const { ok, data } = await apiFetch(`/api/supplier-parts?supplier_id=${encodeURIComponent(sid)}`);
  if (!ok) return;
  const parts = (data.parts || []).filter((p) => p.quantity > 0);
  $("myShelfList").innerHTML = !parts.length
    ? `<div class="empty-note">${T("No active parts in this shop. Add your first part above!", "अभी कोई पार्ट नहीं है। ऊपर से जोड़ें!")}</div>`
    : parts.map((p) => `
      <div class="shelf-item">
        <div><strong>${esc(p.part_name)}</strong> <span class="badge open">${esc(p.category)}</span><br/><small>${T("Qty", "मात्रा")}: <strong>${p.quantity}</strong></small></div>
        <div class="shelf-controls">
          <span style="font-size:12px;font-weight:700;">₹</span>
          <input type="number" value="${p.price_inr}" min="0" style="width:76px;min-height:44px;padding:4px 6px;font-size:14px;" onchange="updateShelfPrice(${p.id}, this.value)" aria-label="Edit price" />
          <button class="mini-btn" type="button" onclick="updateShelf(${p.id}, ${p.quantity - 1})">−</button>
          <button class="mini-btn" type="button" onclick="updateShelf(${p.id}, ${p.quantity + 1})">+</button>
          <button class="mini-btn del" type="button" onclick="updateShelf(${p.id}, 0)" title="Mark Out of Stock">✕</button>
        </div>
      </div>
    `).join("");
}

window.updateShelfPrice = async (part_id, price_inr) => {
  const { ok } = await apiFetch("/api/parts/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ part_id, price_inr: Math.max(0, Number(price_inr) || 0) }),
  });
  if (ok) showToast(T("Price updated", "कीमत अपडेट हुई"));
};

window.updateShelf = async (part_id, quantity) => {
  const { ok } = await apiFetch("/api/parts/update", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ part_id, quantity: Math.max(0, quantity) }),
  });
  if (ok) {
    loadMyShelf();
    showToast(quantity <= 0 ? T("Marked out of stock", "स्टॉक खत्म किया गया") : T("Stock updated", "स्टॉक अपडेट हुआ"));
  }
};

$("shopSelect").addEventListener("change", loadDashboard);

$("btnJudgeParse").addEventListener("click", async () => {
  const { ok, data } = await apiFetch("/api/parse-messy", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ raw_text: $("jMessyInput").value }),
  });
  if (!ok) return;
  $("jParseOut").innerHTML = (data.parsed || []).map((p) => `
    <div class="shelf-item">
      <div><strong>${esc(p.part_name)}</strong> (${esc(p.category)}) · ${T("Code:", "कोड:")} <code>${esc(p.part_code || "—")}</code></div>
      <div>${T("Qty:", "मात्रा:")} <strong>${esc(p.quantity)}</strong> · <strong>₹${esc(p.price_inr)}</strong></div>
    </div>
  `).join("");
});

// Live polling so broadcast replies, photos & status updates appear automatically
setInterval(() => {
  if (document.hidden) return;
  const modalOpen = !$("orderModal").classList.contains("hidden") || !$("passModal").classList.contains("hidden");
  if (modalOpen) return;
  const active = document.activeElement;
  if (active && ($("shopOrdersList").contains(active) || $("myShelfList").contains(active))) return;
  const onFactoryOrders = currentScreen === "factory" && currentFactoryStep === 3;
  const onShopOrders = currentScreen === "shop" && $("sTabOrders").classList.contains("active");
  if (onFactoryOrders || onShopOrders) {
    loadDashboard();
  }
}, 6000);

applyLanguage();
loadDashboard();

// ==================== NIGHT SOS (11 PM EMERGENCY FLOW) ====================
async function sha256Hex(str) {
  if (window.crypto && crypto.subtle) {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  return "";
}

function updateOnlineBadge() {
  const badge = $("nsOfflineBadge");
  if (!badge) return;
  const online = navigator.onLine !== false;
  badge.textContent = online ? T("Online · Synced", "ऑनलाइन · सिंक") : T("Offline · PIN Still Works", "ऑफलाइन · PIN अभी भी काम करेगा");
  badge.className = `badge ${online ? "buy" : "borrow"}`;
}
window.addEventListener("online", async () => {
  updateOnlineBadge();
  const queued = safeGet("sparesetu_ns_offline_queue");
  if (queued) {
    try {
      const items = JSON.parse(queued);
      for (const item of items) {
        await apiFetch("/api/night-sos/unlock", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(item),
        });
      }
      safeSet("sparesetu_ns_offline_queue", "");
      showToast(T("Offline Night SOS unlock synced!", "ऑफलाइन अनलॉक सिंक हो गया!"));
    } catch { /* retry next time */ }
  }
});
window.addEventListener("offline", updateOnlineBadge);

$("pickNightSos").addEventListener("click", () => {
  showScreen("night-sos");
  updateOnlineBadge();
  runNightSosCascade();
});
$("btnNsBack").addEventListener("click", () => showScreen("welcome"));
$("nsTabSos").addEventListener("click", () => {
  $("nsTabSos").classList.add("active"); $("nsTabReport").classList.remove("active");
  $("ns-pane-sos").classList.add("active"); $("ns-pane-report").classList.remove("active");
});
$("nsTabReport").addEventListener("click", () => {
  $("nsTabReport").classList.add("active"); $("nsTabSos").classList.remove("active");
  $("ns-pane-report").classList.add("active"); $("ns-pane-sos").classList.remove("active");
  loadNightSosReport();
});

document.querySelectorAll(".ns-qr-pills .qcat").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".ns-qr-pills .qcat").forEach((x) => x.classList.remove("active"));
    btn.classList.add("active");
    $("nsQrInput").value = btn.dataset.qr;
    $("nsPartOverride").value = "";
    runNightSosCascade();
  });
});
$("btnNsCheck").addEventListener("click", runNightSosCascade);

async function runNightSosCascade() {
  const qr = $("nsQrInput").value.trim();
  const q = $("nsPartOverride").value.trim();
  const zone = $("zoneSelect") ? $("zoneSelect").value : "Hingna MIDC";
  const { ok, data } = await apiFetch(`/api/night-sos/cascade?qr=${encodeURIComponent(qr)}&q=${encodeURIComponent(q)}&zone=${encodeURIComponent(zone)}`);
  if (!ok) return;
  if (data.pin_hash_sha256) {
    nsPinHash = data.pin_hash_sha256;
    safeSet("sparesetu_ns_pin_hash", nsPinHash);
  }
  const m = data.machine;
  const header = m
    ? `<div class="shelf-item" style="background:#EFF6FF;border-color:#BFDBFE;">
         <div><strong>${esc(m.machine_name)}</strong> (<code>${esc(m.qr_code)}</code>) · ${esc(m.zone)}<br/><small>${T("Needs:", "जरूरी पार्ट:")} <strong>${esc(m.critical_part_name)}</strong></small></div>
         <span class="badge open">${esc(data.query)}</span>
       </div>`
    : "";

  const t1 = data.tier1_locked_box || [];
  const t2 = data.tier2_matching_part || [];
  const t3 = data.tier3_idle_machine || [];
  const t4 = data.tier4_open_factory || [];

  $("nsCascadeOut").innerHTML = header + [
    `<article class="req-card tier-card t1">
      <div class="req-top"><strong>1. ${T("Emergency Locked Box", "इमरजेंसी लॉक बॉक्स")}</strong><span class="badge ${t1.length ? "buy" : "closed"}">${t1.length ? T("Available", "उपलब्ध") : T("Not in Box", "बॉक्स में नहीं")}</span></div>
      ${t1.length ? t1.map((b) => `
        <div class="shelf-item">
          <div><strong>${esc(b.part_name)}</strong> · ${esc(b.box_name)}<br/><small>${T("Qty:", "मात्रा:")} ${b.quantity} · ₹${b.unit_price_inr}</small></div>
          <button class="btn green sm" type="button" onclick="startNightSosPin('${esc(qr || "FLOOR")}', '${esc(b.part_name)}', '${esc(b.part_code)}', '1_LOCKED_BOX', '${esc(b.box_name)}', ${b.id}, ${b.unit_price_inr})">${T("Use Box + Supervisor PIN", "बॉक्स खोलें (PIN)")}</button>
        </div>`).join("") : `<div class="muted" style="margin:0;">${T("Exact part not in locked box — checking Tier 2.", "बॉक्स में नहीं है — अगला विकल्प देखें।")}</div>`}
    </article>`,
    `<article class="req-card tier-card t2">
      <div class="req-top"><strong>2. ${T("Matching / Substitute Part", "मिलता-जुलता / विकल्प पार्ट")}</strong><span class="badge ${t2.length ? "open" : "closed"}">${t2.length ? T("Match Found", "विकल्प मिला") : T("None", "नहीं")}</span></div>
      ${t2.length ? t2.map((b) => `
        <div class="shelf-item">
          <div><strong>${esc(b.part_name)}</strong> · ${esc(b.source_type || b.box_name)}<br/><small>${T("Qty:", "मात्रा:")} ${b.quantity} · ₹${b.unit_price_inr || b.price_inr || 0}</small></div>
          <button class="btn primary sm" type="button" onclick="startNightSosPin('${esc(qr || "FLOOR")}', '${esc(b.part_name)}', '${esc(b.part_code)}', '2_MATCHING_PART', '${esc(b.source_type || b.box_name)}', ${b.box_name ? b.id : "null"}, ${b.unit_price_inr || b.price_inr || 0})">${T("Select Substitute", "यह विकल्प चुनें")}</button>
        </div>`).join("") : `<div class="muted" style="margin:0;">${T("No substitute needed or found.", "कोई विकल्प नहीं।")}</div>`}
    </article>`,
    `<article class="req-card tier-card t3">
      <div class="req-top"><strong>3. ${T("Idle Machine (Only If Engineer Approves)", "खाली मशीन (इंजीनियर की मंजूरी पर)")}</strong><span class="badge ${t3.length ? "borrow" : "closed"}">${t3.length ? T("Needs Engineer OK", "इंजीनियर मंजूरी जरूरी") : T("No Idle Match", "कोई खाली मशीन नहीं")}</span></div>
      ${t3.length ? t3.map((im) => `
        <div class="shelf-item">
          <div><strong>${esc(im.machine_name)}</strong> (<code>${esc(im.qr_code)}</code> · IDLE)<br/><small>${esc(im.critical_part_name)}</small></div>
          <button class="btn warn sm" type="button" onclick="startNightSosPin('${esc(qr || "FLOOR")}', '${esc(im.critical_part_name)}', '${esc(im.critical_part_code)}', '3_IDLE_MACHINE', 'Idle Machine: ${esc(im.machine_name)}', null, 0, true)">${T("Request Engineer OK", "इंजीनियर से पूछें")}</button>
        </div>`).join("") : `<div class="muted" style="margin:0;">${T("No idle machine with this part.", "इस पार्ट वाली कोई खाली मशीन नहीं।")}</div>`}
    </article>`,
    `<article class="req-card tier-card t4">
      <div class="req-top"><strong>4. ${T("Nearby Open 24×7 Factory", "पास की खुली 24×7 फैक्ट्री")}</strong><span class="badge ${t4.length ? "buy" : "closed"}">${t4.length ? `${t4.length} ${T("Open Now", "अभी खुली")}` : T("None", "नहीं")}</span></div>
      ${t4.length ? t4.map((f) => `
        <div class="shelf-item">
          <div><strong>${esc(f.supplier_name)}</strong> (${f.distance_km} km · ~${f.eta_minutes} min)<br/><small>${esc(f.part_name)} · Qty ${f.quantity}</small></div>
          <a class="call-link" href="tel:${esc(f.phone)}">${T("Call", "कॉल")}</a>
        </div>`).join("") : `<div class="muted" style="margin:0;">${T("No 24×7 peer factory listed this part.", "कोई 24×7 फैक्ट्री लिस्ट नहीं है।")}</div>`}
    </article>`,
  ].join("");
}

window.startNightSosPin = async (machine_qr, part_query, part_code, tier_used, source_label, box_item_id, unit_price_inr, immediateEscalate = false) => {
  const { ok, data } = await apiFetch("/api/night-sos/request", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ machine_qr, part_query, part_code, tier_used, source_label, box_item_id, quantity: 1, unit_price_inr }),
  });
  if (!ok) return;
  nsActiveEvent = { event_id: data.event_id, box_item_id, part_query, source_label };
  $("nsPinBox").classList.remove("hidden");
  $("nsPinInput").value = "";
  $("nsEventMeta").textContent = `${part_query} · ${source_label}`;
  $("nsEscalatedBox").classList.toggle("hidden", !immediateEscalate);
  $("nsPinControls").classList.toggle("hidden", immediateEscalate);
  if (immediateEscalate) {
    await apiFetch("/api/night-sos/escalate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event_id: data.event_id }),
    });
  } else {
    startNsCountdown(300);
  }
  $("nsPinBox").scrollIntoView({ behavior: "smooth", block: "nearest" });
};

function startNsCountdown(seconds) {
  clearInterval(nsTimerHandle);
  let rem = seconds;
  const render = () => {
    const m = String(Math.floor(rem / 60)).padStart(2, "0");
    const s = String(rem % 60).padStart(2, "0");
    $("nsTimerPill").textContent = `${m}:${s}`;
  };
  render();
  nsTimerHandle = setInterval(() => {
    rem -= 1;
    render();
    if (rem <= 0) {
      clearInterval(nsTimerHandle);
      if (nsActiveEvent) escalateNsNow();
    }
  }, 1000);
}

async function escalateNsNow() {
  if (!nsActiveEvent) return;
  clearInterval(nsTimerHandle);
  $("nsTimerPill").textContent = "ESCALATED";
  $("nsEscalatedBox").classList.remove("hidden");
  await apiFetch("/api/night-sos/escalate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event_id: nsActiveEvent.event_id }),
  });
  showToast(T("5 mins up — escalating to Head Engineer!", "5 मिनट पूरे — हेड इंजीनियर को कॉल!"));
}

$("btnNsSimulateTimeout").addEventListener("click", escalateNsNow);

$("btnNsUnlock").addEventListener("click", async () => {
  if (!nsActiveEvent) return;
  const pin = $("nsPinInput").value.trim();
  if (!pin) { showToast(T("Enter Supervisor PIN", "सुपरवाइजर PIN डालें"), true); return; }

  // Offline-capable PIN verification using cached SHA-256 hash
  if (navigator.onLine === false) {
    const enteredHash = await sha256Hex(pin);
    if (enteredHash && enteredHash === nsPinHash) {
      clearInterval(nsTimerHandle);
      const q = JSON.parse(safeGet("sparesetu_ns_offline_queue") || "[]");
      q.push({ event_id: nsActiveEvent.event_id, pin });
      safeSet("sparesetu_ns_offline_queue", JSON.stringify(q));
      $("nsPinBox").classList.add("hidden");
      showToast(T("Box unlocked OFFLINE! Will sync when online.", "ऑफलाइन बॉक्स खुल गया! इंटरनेट आने पर सिंक होगा।"));
    } else {
      showToast(T("Wrong Supervisor PIN", "गलत सुपरवाइजर PIN"), true);
    }
    return;
  }

  const { ok } = await apiFetch("/api/night-sos/unlock", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event_id: nsActiveEvent.event_id, pin }),
  });
  if (ok) {
    clearInterval(nsTimerHandle);
    $("nsPinBox").classList.add("hidden");
    showToast(T("Box unlocked! Logged for Monday morning report.", "बॉक्स खुल गया! सोमवार रिपोर्ट में दर्ज हुआ।"));
    runNightSosCascade();
  }
});

$("btnNsEngApprove").addEventListener("click", async () => {
  if (!nsActiveEvent) return;
  const { ok } = await apiFetch("/api/night-sos/engineer-approve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event_id: nsActiveEvent.event_id }),
  });
  if (ok) {
    clearInterval(nsTimerHandle);
    $("nsPinBox").classList.add("hidden");
    showToast(T("Head Engineer approved! Restart line now.", "हेड इंजीनियर की मंजूरी मिली! लाइन चालू करें।"));
    runNightSosCascade();
  }
});

let lastReorderText = "";
async function loadNightSosReport() {
  const { ok, data } = await apiFetch("/api/night-sos/report");
  if (!ok) return;
  $("nsBoxStatusList").innerHTML = (data.box_items || []).map((b) => `
    <div class="shelf-item">
      <div><strong>${esc(b.part_name)}</strong> (<code>${esc(b.part_code)}</code>)<br/><small>${esc(b.box_name)}</small></div>
      <span class="badge ${b.quantity < b.min_threshold ? "closed" : "buy"}">${T("Stock:", "स्टॉक:")} ${b.quantity}/${b.min_threshold}</span>
    </div>
  `).join("");

  const reorders = data.reorder_list || [];
  lastReorderText = reorders.map((r) => `- ${r.part_name} (${r.part_code}) x${r.reorder_qty} [Est Rs ${r.est_cost_inr}]`).join("\n");
  $("nsReorderList").innerHTML = !reorders.length
    ? `<div class="empty-note">${T("Emergency box is full. Nothing to reorder!", "इमरजेंसी बॉक्स पूरा भरा है। अभी कुछ ऑर्डर नहीं करना।")}</div>`
    : reorders.map((r) => `
      <div class="shelf-item">
        <div><strong>${esc(r.part_name)}</strong> (<code>${esc(r.part_code)}</code>)<br/><small>${esc(r.reason)}</small></div>
        <div><strong>+${r.reorder_qty}</strong> · Est. ₹${r.est_cost_inr}</div>
      </div>
    `).join("");

  const evs = data.events || [];
  $("nsEventsList").innerHTML = !evs.length
    ? `<div class="empty-note">${T("No Night SOS events yet.", "अभी कोई नाइट SOS इवेंट नहीं है।")}</div>`
    : evs.map((e) => `
      <div class="shelf-item">
        <div><strong>${esc(e.machine_name)}</strong> · ${esc(e.part_query)}<br/><small>${esc(e.tier_used)} · ${esc(e.created_at)} IST</small></div>
        <span class="badge ${["UNLOCKED", "ENGINEER_APPROVED", "REPLENISHED"].includes(e.status) ? "buy" : "borrow"}">${esc(e.status)}</span>
      </div>
    `).join("");
}

$("btnNsRefreshReport").addEventListener("click", loadNightSosReport);
$("btnNsCopyReorder").addEventListener("click", async () => {
  if (!lastReorderText) { showToast(T("Nothing to reorder right now.", "अभी कुछ ऑर्डर नहीं करना है।")); return; }
  try {
    await navigator.clipboard.writeText(`SpareSetu Monday Morning Reorder:\n${lastReorderText}`);
    showToast(T("Reorder list copied for WhatsApp!", "री-ऑर्डर लिस्ट कॉपी हो गई!"));
  } catch { showToast(T("Copy ready!", "लिस्ट तैयार!")); }
});
$("btnNsReplenish").addEventListener("click", async () => {
  const { ok } = await apiFetch("/api/night-sos/replenish", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  if (ok) {
    showToast(T("Emergency box restocked & report cleared!", "इमरजेंसी बॉक्स भर दिया गया!"));
    loadNightSosReport();
  }
});

// Support QR deep link: ?machine=PACK-LINE-02
const urlMachine = new URLSearchParams(window.location.search).get("machine");
if (urlMachine) {
  $("nsQrInput").value = urlMachine.trim().toUpperCase();
  showScreen("night-sos");
  updateOnlineBadge();
  runNightSosCascade();
}

window.escalateSupervisor = async (request_id) => {
  await fetch("/api/requests/escalate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id }),
  });
  showToast(T("Escalated to 24×7 Night Shift Supervisor + Guard Lockbox!", "नाइट शिफ्ट सुपरवाइजर को अलर्ट भेजा गया!"));
  loadDashboard();
};

$("chkEngApprove")?.addEventListener("change", (e) => {
  if ($("btnIdleTake")) $("btnIdleTake").disabled = !e.target.checked;
});

window.claimInternal = async (tierLabel) => {
  const q = $("searchQuery").value.trim() || "SKF 6205-2Z Bearing";
  const zone = $("zoneSelect").value;
  const fname = $("factoryNameInput").value.trim() || `Plant (${zone})`;
  const res = await fetch("/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      requester_factory: `${fname} (${zone})`,
      requester_zone: zone,
      part_query: `${q} — ${tierLabel}`,
      part_id: null,
      supplier_id: null,
      mode: "Internal Plant Recovery",
      delivery_option: tierLabel,
      delivery_fee_inr: 0,
      eta_minutes: 5,
      unit_price_inr: 0,
      downtime_cost_hr: Number($("downtimeRate").value) || 12000,
      sunday_night: true,
    }),
  });
  if (res.ok) {
    showToast(`Logged ${tierLabel}! Logged for Monday 9 AM Store Report.`);
    setFactoryStep(3);
  }
};

$("btnMondayReport")?.addEventListener("click", async () => {
  const res = await fetch("/api/monday-report");
  const data = await res.json();
  const pos = data.draft_pos || [];
  $("mondayBody").innerHTML = !pos.length
    ? "<p class=\"muted\">No Sunday night / emergency withdrawals yet.</p>"
    : pos.map((p) => `
      <div class="shelf-item" style="margin-bottom:8px;">
        <div>
          <strong>${esc(p.po_number)}</strong> · ${esc(p.part_query)} (×${p.quantity})<br/>
          <small>Source: ${esc(p.source)} · PIN: #${esc(p.lockbox_pin)} ${p.escalated ? "· Maint. Head Escalated" : ""}</small>
        </div>
        <strong>Est. ₹${p.est_cost_inr}</strong>
      </div>
    `).join("");
  $("mondayModal").classList.remove("hidden");
});
$("btnCloseMonday")?.addEventListener("click", () => $("mondayModal").classList.add("hidden"));
