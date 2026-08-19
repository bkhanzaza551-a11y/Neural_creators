

(function () {
  "use strict";

  
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  
  function initPreloader() {
    const preloaderContainer = document.getElementById("preloaderLottie");
    const preloaderOverlay = document.getElementById("sitePreloader");
    if (preloaderContainer && typeof lottie !== "undefined") {
      fetch("assets/preloader.json")
        .then((res) => {
          if (!res.ok) throw new Error("Preloader animation not found");
          return res.json();
        })
        .then((animationData) => {
          lottie.loadAnimation({
            container: preloaderContainer,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
        })
        .catch((err) => {
          console.error("Failed to load preloader animation:", err);
          if (preloaderOverlay) {
            preloaderOverlay.classList.add("fade-out");
            setTimeout(() => preloaderOverlay.remove(), 400);
          }
        });
    }

    
    window.addEventListener("load", () => {
      if (preloaderOverlay) {
        setTimeout(() => {
          preloaderOverlay.classList.add("fade-out");
          setTimeout(() => preloaderOverlay.remove(), 400);
        }, 600);
      }
    });
  }

  
  initPreloader();

  
  const API_BASE = (window.location.protocol === "file:" || !window.location.port)
    ? "http://127.0.0.1:5000"
    : "";

  const SESSION_KEY = "apbot_session_id";
  const THEME_KEY = "apbot_theme";
  const SOUND_KEY = "apbot_sound";
  const VOICE_KEY = "apbot_voice_enabled";

  function getSessionId() {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
      id = "web-" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
      localStorage.setItem(SESSION_KEY, id);
    }
    return id;
  }

  function getTheme() { return localStorage.getItem(THEME_KEY) || "light"; }
  function getSound() { return localStorage.getItem(SOUND_KEY) !== "off"; }
  function getVoice() { return localStorage.getItem(VOICE_KEY) !== "off"; }

  
  function renderMd(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\n/g, "<br/>");
  }

  
  let toastTimer = null;
  function toast(msg) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2800);
  }

  
  let audioCtx = null;
  function beep(freq = 660, dur = 0.07) {
    if (!getSound()) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.type = "sine"; osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.08, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + dur);
      osc.start(); osc.stop(audioCtx.currentTime + dur);
    } catch (_) {  }
  }

  function playSendSound() {
    if (!getSound()) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const t = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.type = "sine";
      osc.frequency.setValueAtTime(880, t);
      osc.frequency.exponentialRampToValueAtTime(1100, t + 0.06);
      gain.gain.setValueAtTime(0.06, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.12);
      osc.start(t); osc.stop(t + 0.12);
    } catch (_) {}
  }

  function playReceiveSound() {
    if (!getSound()) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const t = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.type = "sine";
      osc.frequency.setValueAtTime(600, t);
      osc.frequency.setValueAtTime(800, t + 0.08);
      osc.frequency.setValueAtTime(600, t + 0.16);
      gain.gain.setValueAtTime(0.05, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
      osc.start(t); osc.stop(t + 0.25);
    } catch (_) {}
  }

  function playTypingSound() {
    if (!getSound()) return;
    try {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      const t = audioCtx.currentTime;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.type = "sine";
      osc.frequency.setValueAtTime(500, t);
      osc.frequency.exponentialRampToValueAtTime(600, t + 0.04);
      gain.gain.setValueAtTime(0.03, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.06);
      osc.start(t); osc.stop(t + 0.06);
    } catch (_) {}
  }

  
  const el = {
    launcher: $("#chatLauncher"),
    botContainer: $("#floatingBotContainer"),
    thoughtBubble: $("#thoughtBubble"),
    thoughtText: $("#thoughtText"),
    window: $("#chatWindow"),
    body: $("#chatBody"),
    suggestions: $("#chatSuggestions"),
    input: $("#chatInput"),
    mic: $("#chatMic"),
    send: $("#chatSend"),
    close: $("#chatClose"),
    sound: $("#chatSound"),
    voice: $("#chatVoice"),
    voiceBadge: $("#voiceBadge"),
    voiceWaveBar: $("#voiceWaveBar"),
    voiceStatusText: $("#voiceStatusText"),
    voiceStopBtn: $("#voiceStopBtn"),
    chatStatusText: $("#chatStatusText"),
    langToggle: $("#chatLang"),
    chatInspect: $("#chatInspect"),
    aiDashboard: $("#aiDecisionDashboard"),
    theme: $("#chatTheme"),
    quickHelp: $("#quickHelp"),
    themeToggle: $("#themeToggle"),
    heroChatBtn: $("#heroChatBtn"),
    navChatBtn: $("#navChatBtn"),
    historyBtn: $("#chatHistoryBtn"),
    historyPanel: $("#chatHistoryPanel"),
    historyList: $("#historyList"),
    closeHistory: $("#closeHistoryPanel"),
    clearAllChats: $("#clearAllChats"),
    productGrid: $("#productGrid"),
    featuredProductGrid: $("#featuredProductGrid"),
    categoryTabs: $("#categoryTabs"),
    storeSearchInput: $("#storeSearchInput"),
    lottieContainer: $("#lottieContainer"),
    navCartBtn: $("#navCartBtn"),
    closeCartDrawer: $("#closeCartDrawer"),
    cartDrawer: $("#cartDrawer"),
    cartDrawerItems: $("#cartDrawerItems"),
    cartSubtotal: $("#cartSubtotal"),
    cartTotal: $("#cartTotal"),
    checkoutBtn: $("#checkoutBtn"),
    cartCountBadge: $("#cartCountBadge"),
  };

  
  function initLottieBot() {
    
    const container = document.getElementById("lottieContainer");
    if (container && typeof lottie !== "undefined" && !container._animLoaded) {
      container._animLoaded = true;
      fetch("assets/chatbot_ready.json")
        .then((res) => res.json())
        .then((animationData) => {
          lottie.loadAnimation({
            container: container,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
        })
        .catch((err) => console.warn("Launcher Lottie load err:", err));
    }

    
    const welcomeContainer = document.getElementById("welcomeLottieContainer");
    if (welcomeContainer && typeof lottie !== "undefined" && !welcomeContainer._animLoaded) {
      welcomeContainer._animLoaded = true;
      fetch("assets/welcome_ready.json")
        .then((res) => res.json())
        .then((animationData) => {
          lottie.loadAnimation({
            container: welcomeContainer,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
        })
        .catch((err) => console.warn("Welcome Lottie load err:", err));
    }

    
    const promoContainer = document.getElementById("promoLottieContainer");
    if (promoContainer && typeof lottie !== "undefined" && !promoContainer._animLoaded) {
      fetch("assets/promo_ready.json")
        .then((res) => {
          if (!res.ok) throw new Error("File not found");
          return res.json();
        })
        .then((animationData) => {
          promoContainer._animLoaded = true;
          lottie.loadAnimation({
            container: promoContainer,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
          const fallback = document.querySelector(".lottie-fallback-mock");
          if (fallback) fallback.style.display = "none";
          promoContainer.style.display = "block";
        })
        .catch((err) => {
          console.log("Promo Lottie JSON not found yet. Using CSS mockup fallback.");
        });
    }

    
    const featuresContainer = document.getElementById("featuresLottieContainer");
    if (featuresContainer && typeof lottie !== "undefined" && !featuresContainer._animLoaded) {
      fetch("assets/features_ready.json")
        .then((res) => {
          if (!res.ok) throw new Error("File not found");
          return res.json();
        })
        .then((animationData) => {
          featuresContainer._animLoaded = true;
          lottie.loadAnimation({
            container: featuresContainer,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
          const fallback = document.querySelector(".features-lottie-fallback");
          if (fallback) fallback.style.display = "none";
          featuresContainer.style.display = "block";
        })
        .catch((err) => {
          console.log("Features Lottie JSON not found yet. Using CSS mockup fallback.");
        });
    }

    
    const catalogueHeroContainer = document.getElementById("catalogueHeroLottieContainer");
    if (catalogueHeroContainer && typeof lottie !== "undefined" && !catalogueHeroContainer._animLoaded) {
      fetch("assets/catalogue_hero_ready.json")
        .then((res) => {
          if (!res.ok) throw new Error("File not found");
          return res.json();
        })
        .then((animationData) => {
          catalogueHeroContainer._animLoaded = true;
          lottie.loadAnimation({
            container: catalogueHeroContainer,
            renderer: "svg",
            loop: true,
            autoplay: true,
            animationData: animationData,
          });
          const fallback = document.querySelector(".catalogue-hero-lottie-fallback");
          if (fallback) fallback.style.display = "none";
          catalogueHeroContainer.style.display = "block";
        })
        .catch((err) => {
          console.log("Catalogue Hero Lottie JSON not found yet. Using CSS mockup fallback.");
        });
    }

    
    const brandContainers = document.querySelectorAll(".brand-logo-lottie");
    if (brandContainers.length && typeof lottie !== "undefined") {
      fetch("assets/logo.json")
        .then((res) => res.json())
        .then((animationData) => {
          brandContainers.forEach((container) => {
            if (container._animLoaded) return;
            container._animLoaded = true;
            lottie.loadAnimation({
              container: container,
              renderer: "svg",
              loop: true,
              autoplay: true,
              animationData: animationData,
            });
            container.style.background = "none";
            container.style.boxShadow = "none";
            container.style.border = "none";
          });
        })
        .catch((err) => console.warn("Brand Logo Lottie load err:", err));
    }

    
    const aboutLotties = [
      { id: "aboutMLPLottie", path: "assets/about_mlp.json" },
      { id: "aboutSpeechLottie", path: "assets/about_speech.json" },
      { id: "aboutScoreLottie", path: "assets/about_score.json" },
      { id: "aboutDbLottie", path: "assets/about_db.json" }
    ];

    aboutLotties.forEach((cfg) => {
      const container = document.getElementById(cfg.id);
      if (container && typeof lottie !== "undefined" && !container._animLoaded) {
        fetch(cfg.path)
          .then((res) => {
            if (!res.ok) throw new Error("File not found");
            return res.json();
          })
          .then((animationData) => {
            container._animLoaded = true;
            lottie.loadAnimation({
              container: container,
              renderer: "svg",
              loop: true,
              autoplay: true,
              animationData: animationData,
            });
            const parent = container.parentElement;
            if (parent) {
              const fallback = parent.querySelector(".about-fallback-visual");
              if (fallback) fallback.style.display = "none";
            }
            container.style.display = "block";
          })
          .catch((err) => {
            console.log(`About feature Lottie (${cfg.id}) JSON not found yet. Using CSS mockup fallback.`);
          });
      }
    });
  }

  function initializeApp() {
    initLottieBot();
    if (typeof lucide !== "undefined") {
      lucide.createIcons();
    }
    checkOnboarding();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeApp);
  } else {
    initializeApp();
  }

  const chat = {
    open: false,
    welcomed: false,
    busy: false,
  };

  
  const SESSIONS_KEY = "apbot_chat_sessions";
  let chatSessions = [];
  let currentSessionId = null;

  function loadSessions() {
    try {
      chatSessions = JSON.parse(localStorage.getItem(SESSIONS_KEY) || "[]");
    } catch(e) {
      chatSessions = [];
    }
  }

  function saveSessions() {
    try {
      localStorage.setItem(SESSIONS_KEY, JSON.stringify(chatSessions));
    } catch(e) {
      console.warn("Sessions save failed:", e);
    }
  }

  function createNewSession() {
    const session = {
      id: "session_" + Date.now() + "_" + Math.random().toString(36).slice(2,6),
      name: "New Chat",
      date: new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }),
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      messages: []
    };
    chatSessions.unshift(session);
    currentSessionId = session.id;
    saveSessions();
    return session;
  }

  function getCurrentSession() {
    return chatSessions.find(s => s.id === currentSessionId);
  }

  function updateSessionMessage(role, text) {
    const session = getCurrentSession();
    if (!session) return;
    session.messages.push({ role, text, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
    if (session.messages.length === 1 && role === "user") {
      session.name = text.length > 35 ? text.substring(0, 35) + "..." : text;
    }
    saveSessions();
  }

  function deleteSession(sessionId) {
    chatSessions = chatSessions.filter(s => s.id !== sessionId);
    saveSessions();
    renderHistoryList();
  }

  function loadSessionMessages(sessionId) {
    const session = chatSessions.find(s => s.id === sessionId);
    if (!session) return;
    currentSessionId = sessionId;
    chatHistory = session.messages;
    el.body.innerHTML = "";
    session.messages.forEach((msg) => {
      const div = document.createElement("div");
      div.className = msg.role === "user" ? "msg user" : "msg bot";
      div.innerHTML = `${renderMd(msg.text)}<span class="msg-time">${msg.time}</span>`;
      el.body.appendChild(div);
    });
    setTimeout(() => { el.body.scrollTop = el.body.scrollHeight; }, 30);
  }

  function renderHistoryList() {
    if (!el.historyList) return;
    if (chatSessions.length === 0) {
      el.historyList.innerHTML = '<div class="history-empty">No chat history yet</div>';
      return;
    }
    el.historyList.innerHTML = "";
    chatSessions.forEach(session => {
      const item = document.createElement("div");
      item.className = "history-item";
      const initials = session.name.substring(0, 2).toUpperCase();
      item.innerHTML = `
        <div class="history-item-icon">${initials}</div>
        <div class="history-item-info">
          <p class="history-item-name">${renderMd(session.name)}</p>
          <p class="history-item-date">${session.date} · ${session.time}</p>
        </div>
        <button class="history-item-delete" data-id="${session.id}" title="Delete chat">🗑</button>
      `;
      item.addEventListener("click", (e) => {
        if (e.target.closest(".history-item-delete")) return;
        loadSessionMessages(session.id);
        el.historyPanel.style.display = "none";
        el.body.style.display = "flex";
      });
      const delBtn = item.querySelector(".history-item-delete");
      delBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        deleteSession(session.id);
      });
      el.historyList.appendChild(item);
    });
  }

  if (el.historyBtn) {
    el.historyBtn.addEventListener("click", () => {
      renderHistoryList();
      el.historyPanel.style.display = "flex";
      el.body.style.display = "none";
      if (el.suggestions) el.suggestions.style.display = "none";
    });
  }
  if (el.closeHistory) {
    el.closeHistory.addEventListener("click", () => {
      el.historyPanel.style.display = "none";
      el.body.style.display = "flex";
      if (el.suggestions) el.suggestions.style.display = "flex";
    });
  }
  if (el.clearAllChats) {
    el.clearAllChats.addEventListener("click", () => {
      if (confirm("Delete all chat history? This cannot be undone.")) {
        chatSessions = [];
        saveSessions();
        chatHistory = [];
        try { localStorage.removeItem(CHAT_HISTORY_KEY); } catch(e) {}
        el.body.innerHTML = "";
        renderHistoryList();
        toast("All chat history cleared");
        chat.welcomed = false;
        el.historyPanel.style.display = "none";
        el.body.style.display = "flex";
      }
    });
  }

  loadSessions();

  
  let userProfile = null;
  let CHAT_HISTORY_KEY = "apbot_chat_history";

  try {
    const savedProfile = localStorage.getItem("apbot_user_profile");
    if (savedProfile) {
      userProfile = JSON.parse(savedProfile);
      if (userProfile && userProfile.email) {
        CHAT_HISTORY_KEY = `apbot_chat_history_${userProfile.email}`;
      }
    }
  } catch (e) {}

  const onboardingModal = document.getElementById("onboardingModal");
  const onboardingForm = document.getElementById("onboardingForm");
  const obSuccess = document.getElementById("obSuccess");

  function checkOnboarding() {
    if (!userProfile && onboardingModal) {
      onboardingModal.style.display = "flex";
      setTimeout(() => onboardingModal.classList.add("open"), 10);
    }
  }

  const closeOnboardingBtn = document.getElementById("closeOnboardingBtn");
  
  if (closeOnboardingBtn) {
    closeOnboardingBtn.addEventListener("click", () => {
      onboardingModal.classList.remove("open");
      setTimeout(() => onboardingModal.style.display = "none", 400);
      
      localStorage.setItem("apbot_user_profile", JSON.stringify({ skipped: true }));
    });
  }

  if (onboardingForm) {
    onboardingForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = document.getElementById("obName").value.trim();
      const email = document.getElementById("obEmail").value.trim();
      if (name && email) {
        
        const submitBtn = document.getElementById("obSubmitBtn");
        const originalBtnText = submitBtn.innerHTML;
        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.innerHTML = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="spin-anim" style="vertical-align: middle; margin-right: 8px; animation: spin 1s linear infinite;"><line x1="12" y1="2" x2="12" y2="6"></line><line x1="12" y1="18" x2="12" y2="22"></line><line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line><line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line><line x1="2" y1="12" x2="6" y2="12"></line><line x1="18" y1="12" x2="22" y2="12"></line><line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line><line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line></svg> Setting up your AI...`;
        }

        
        await new Promise(r => setTimeout(r, 1500));

        userProfile = { name, email };
        localStorage.setItem("apbot_user_profile", JSON.stringify(userProfile));
        CHAT_HISTORY_KEY = `apbot_chat_history_${email}`;

        try {
          chatHistory = JSON.parse(localStorage.getItem(CHAT_HISTORY_KEY) || "[]");
        } catch(e) {
          chatHistory = [];
        }
        
        
        try {
          await fetch(API_BASE + "/api/onboarding", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, email })
          });
        } catch (err) {
          console.warn("Could not trigger email sequence", err);
        }

        onboardingForm.style.display = "none";
        const contentP = document.querySelector(".onboarding-content p");
        const contentH2 = document.querySelector(".onboarding-content h2");
        if(contentP) contentP.style.display = "none";
        if(contentH2) contentH2.style.display = "none";
        obSuccess.style.display = "block";

        const successLottie = document.getElementById("obSuccessLottie");
        if (successLottie && typeof lottie !== "undefined") {
          lottie.loadAnimation({
            container: successLottie,
            renderer: "svg",
            loop: false,
            autoplay: true,
            path: "https://lottie.host/79a4dc5a-fb0d-4076-afab-a11be0ea89b9/A0hWjK1pI7.json"
          });
        }

        setTimeout(() => {
          onboardingModal.classList.remove("open");
          setTimeout(() => onboardingModal.style.display = "none", 400);
        }, 3000);
      }
    });
  }

  let allProducts = [];
  let currentCategory = "all";

  
  function applySoundBtn() {
    if (el.sound && typeof lucide !== "undefined") {
      const active = getSound();
      el.sound.innerHTML = `<i data-lucide="${active ? "bell" : "bell-off"}" style="width: 14px; height: 14px;"></i>`;
      lucide.createIcons();
    }
  }
  applySoundBtn();
  if (el.sound) {
    el.sound.addEventListener("click", () => {
      localStorage.setItem(SOUND_KEY, getSound() ? "off" : "on");
      applySoundBtn();
      if (getSound()) beep();
      toast(getSound() ? "🔊 Sound effects enabled" : "🔇 Sound effects muted");
    });
  }

  
  function applyVoiceBtn() {
    const isVoice = getVoice();
    if (el.voice && typeof lucide !== "undefined") {
      el.voice.innerHTML = `<i data-lucide="${isVoice ? "volume-2" : "volume-x"}" style="width: 14px; height: 14px;"></i>`;
      lucide.createIcons();
    }
    if (el.voiceBadge) el.voiceBadge.style.display = isVoice ? "inline-flex" : "none";
    if (el.chatStatusText) {
      el.chatStatusText.innerHTML = isVoice
        ? `<span class="online-dot"></span> Online · Voice enabled`
        : `<span class="online-dot"></span> Online · Voice muted`;
    }
  }
  applyVoiceBtn();

  if (el.voice) {
    el.voice.addEventListener("click", () => {
      const next = !getVoice();
      localStorage.setItem(VOICE_KEY, next ? "on" : "off");
      applyVoiceBtn();
      if (!next) stopSpeaking();
      toast(next ? "🗣️ AI Voice Response ON" : "🤐 AI Voice Response OFF");
    });
  }

  function cleanSpeechText(text) {
    return String(text)
      .replace(/<[^>]+>/g, " ")
      .replace(/\*\*(.+?)\*\*/g, "$1")
      .replace(/\$([0-9,]+(?:\.[0-9]+)?)/g, "$1 dollars")
      .replace(/([0-9]+)\/([0-9]+)/g, "$1 out of $2")
      .replace(/[🤖👋🛍️⭐💻📱🎧⌚👟🎉😊⚡↩️📦💳🎁🌙]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function stopSpeaking() {
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (el.voiceWaveBar) el.voiceWaveBar.style.display = "none";
  }

  if (el.voiceStopBtn) {
    el.voiceStopBtn.addEventListener("click", stopSpeaking);
  }

  
  let availableVoices = [];
  function loadVoices() {
    availableVoices = window.speechSynthesis.getVoices();
  }
  if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = loadVoices;
    loadVoices();
  }

  function speakText(text) {
    if (!getVoice() || !window.speechSynthesis) return;
    stopSpeaking();

    const clean = cleanSpeechText(text);
    if (!clean) return;

    setTimeout(() => {
      try {
        const utter = new SpeechSynthesisUtterance(clean);
        utter.rate = 1.0;
        utter.pitch = 1.05;

        
        if (availableVoices.length === 0) {
          loadVoices();
        }
        const voices = availableVoices;
        
        
        const isRomanUrdu = /bhai|chahiye|chahye|acha|achha|hazar|andar|tak|sasta|saste|mehenga|yaar|shukriya|shukriah|allah hafiz|khuda hafiz|kya|kaise|hai|ko|se|mil|milega|dikhaye|zaroor/i.test(clean);
        
        let targetVoice = null;
        if (isRomanUrdu) {
          targetVoice =
            voices.find((v) => v.lang.startsWith("ur") || v.lang.includes("PK"));
        }
        
        if (!targetVoice) {
          targetVoice =
            voices.find((v) => v.lang.startsWith("en") && (v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("Samantha") || v.name.includes("Zira"))) ||
            voices.find((v) => v.lang.startsWith("en"));
        }
        
        if (targetVoice) {
          utter.voice = targetVoice;
          utter.lang = targetVoice.lang;
        }

        utter.onstart = () => {
          if (el.voiceWaveBar) {
            el.voiceWaveBar.style.display = "flex";
            if (el.voiceStatusText) el.voiceStatusText.textContent = "ApBot is speaking...";
          }
        };
        utter.onend = () => {
          if (el.voiceWaveBar) el.voiceWaveBar.style.display = "none";
        };
        utter.onerror = () => {
          if (el.voiceWaveBar) el.voiceWaveBar.style.display = "none";
        };

        window.speechSynthesis.speak(utter);
      } catch (err) {
        console.error("TTS Error:", err);
      }
    }, 100);
  }

  if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = () => {
      window.speechSynthesis.getVoices();
    };
  }

  
  let recognition = null;
  let isRecording = false;

  function setupSpeechRecognition() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      if (el.mic) {
        el.mic.title = "Speech recognition works best in Chrome/Edge.";
        el.mic.addEventListener("click", () => {
          toast("🎙️ For voice input, please use Google Chrome or Microsoft Edge.");
        });
      }
      return;
    }

    try {
      recognition = new SpeechRec();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = "en-PK";

      let finalTranscript = "";

      recognition.onstart = () => {
        isRecording = true;
        finalTranscript = "";
        if (el.mic) el.mic.classList.add("listening");
        
        if (el.input) el.input.placeholder = "Listening... speak now 🎙️";
        stopSpeaking();
        toast("🎙️ Listening... speak your question!");
      };

      recognition.onresult = (event) => {
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          if (event.results[i].isFinal) {
            finalTranscript += event.results[i][0].transcript;
          } else {
            interim += event.results[i][0].transcript;
          }
        }
        if (el.input) {
          el.input.value = finalTranscript || interim;
        }
      };

      recognition.onerror = (e) => {
        isRecording = false;
        if (el.mic) el.mic.classList.remove("listening");
        if (el.input) el.input.placeholder = "Type or click 🎙️ to speak…";
        if (e.error !== "no-speech" && e.error !== "aborted") {
          toast("🎙️ Mic error: " + e.error);
        }
        if (finalTranscript.trim()) {
          if (el.input) el.input.value = finalTranscript.trim();
          setTimeout(sendMessage, 300);
        }
      };

      recognition.onend = () => {
        isRecording = false;
        if (el.mic) el.mic.classList.remove("listening");
        if (el.input) el.input.placeholder = "Type or click 🎙️ to speak…";
        if (finalTranscript.trim()) {
          if (el.input) el.input.value = finalTranscript.trim();
          setTimeout(sendMessage, 300);
        }
      };

      if (el.mic) {
        el.mic.addEventListener("click", () => {
          if (isRecording) {
            recognition.stop();
          } else {
            try {
              finalTranscript = "";
              recognition.start();
            } catch (err) {
              console.warn(err);
            }
          }
        });
      }
    } catch (err) {
      console.warn("STT Init Error:", err);
    }
  }
  setupSpeechRecognition();

  
  const thoughtPrompts = [
    { text: "👋 Hi! Need help finding the best coding laptop?", ask: "Recommend a laptop under $1200 for programming" },
    { text: "🎙️ Tap me to speak with AI Voice Assistant!", ask: "Recommend top headphones under $300" },
    { text: "📦 Track your order status in real time", ask: "Track my order APB-849120" },
    { text: "⚡ Hot Deal: iPhone 15 Pro vs Samsung S24 Ultra?", ask: "Compare iPhone 15 Pro vs Samsung Galaxy S24 Ultra" },
    { text: "💳 Have questions on shipping or return policy?", ask: "What is your return policy?" },
  ];

  let thoughtIdx = 0;
  function rotateThought() {
    if (!el.thoughtText || chat.open) return;
    thoughtIdx = (thoughtIdx + 1) % thoughtPrompts.length;
    el.thoughtText.textContent = thoughtPrompts[thoughtIdx].text;
  }
  setInterval(rotateThought, 4500);

  if (el.thoughtBubble) {
    el.thoughtBubble.addEventListener("click", () => {
      const ask = thoughtPrompts[thoughtIdx].ask;
      openChat(ask);
    });
  }

  
  
  let chatHistory = [];
  try {
    chatHistory = JSON.parse(localStorage.getItem(CHAT_HISTORY_KEY) || "[]");
  } catch(e) {
    chatHistory = [];
  }

  function saveMessageToHistory(role, text, extra = {}) {
    chatHistory.push({
      role: role,
      text: text,
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      ...extra
    });
    if (chatHistory.length > 40) chatHistory.shift();
    try {
      localStorage.setItem(CHAT_HISTORY_KEY, JSON.stringify(chatHistory));
    } catch(e) {
      console.warn("Storage write failed:", e);
    }
    updateSessionMessage(role, text);
  }

  function loadChatHistoryFromMemory() {
    if (!el.body) return;
    el.body.innerHTML = "";
    chatHistory.forEach((msg, idx) => {
      const div = document.createElement("div");
      div.className = msg.role === "user" ? "msg user" : "msg bot";
      div.innerHTML = `${renderMd(msg.text)}<span class="msg-time">${msg.time}</span>`;
      el.body.appendChild(div);
      
      if (msg.products && msg.products.length) {
        renderProductCardsInChat(msg.products);
      }
      
      if (idx === chatHistory.length - 1) {
        setSuggestions(msg.suggestions || []);
        if (msg.role === "bot") {
          updateAiDashboardMetrics(msg);
        }
      }
    });
    setTimeout(() => {
      el.body.scrollTop = el.body.scrollHeight;
    }, 50);
  }

  function updateAiDashboardMetrics(meta = {}) {
    
  }

  function openChat(initialQuery = "") {
    chat.open = true;
    el.window.classList.add("open");
    el.window.setAttribute("aria-hidden", "false");
    if (el.botContainer) el.botContainer.style.display = "none";

    setTimeout(() => {
      el.body.scrollTop = el.body.scrollHeight;
      el.input.focus();
    }, 60);

    if (initialQuery && !chat.welcomed) {
      createNewSession();
    }

    if (!chat.welcomed) {
      chat.welcomed = true;
      if (chatHistory.length > 0) {
        loadChatHistoryFromMemory();
        if (initialQuery) {
          setTimeout(() => {
            el.input.value = initialQuery;
            sendMessage();
          }, 300);
        }
      } else {
        addBotTyping();
        fetch(API_BASE + "/welcome")
          .then((r) => r.json())
          .then((data) => {
            removeTyping();
            let msg = data.message;
            if (userProfile && userProfile.name) {
              msg = `Hey ${userProfile.name.split(' ')[0]}! ` + msg;
            }
            addBotMessage(msg, true, true, {
              suggestions: data.suggestions || [],
              confidence: 1.0,
              intent: "welcome",
              latency_ms: 0,
              tokens_extracted: []
            });
            setSuggestions(data.suggestions || []);
            if (initialQuery) {
              setTimeout(() => {
                el.input.value = initialQuery;
                sendMessage();
              }, 300);
            }
          })
          .catch(() => {
            removeTyping();
            addBotMessage("👋 Hello! I'm ApBot, your AI Assistant. How can I help you today?", true, true, {
              suggestions: ["Recommend a laptop", "Track my order", "Payment methods"],
              confidence: 1.0,
              intent: "welcome",
              latency_ms: 0,
              tokens_extracted: []
            });
            setSuggestions(["Recommend a laptop", "Track my order", "Payment methods"]);
            if (initialQuery) {
              setTimeout(() => {
                el.input.value = initialQuery;
                sendMessage();
              }, 300);
            }
          });
      }
    } else if (initialQuery) {
      el.input.value = initialQuery;
      sendMessage();
    }
  }

  function closeChat() {
    chat.open = false;
    stopSpeaking();
    el.window.classList.remove("open");
    el.window.setAttribute("aria-hidden", "true");
    if (el.botContainer) el.botContainer.style.display = "flex";
  }

  if (el.launcher) el.launcher.addEventListener("click", () => openChat());
  if (el.close) el.close.addEventListener("click", closeChat);
  if (el.heroChatBtn) el.heroChatBtn.addEventListener("click", () => openChat());
  if (el.navChatBtn) el.navChatBtn.addEventListener("click", () => openChat());

  
  $$(".prompt-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      const ask = btn.dataset.ask || btn.textContent;
      openChat(ask);
    });
  });

  
  function renderSentimentBadge(sentiment) {
    if (!sentiment) return "";
    const colors = {
      positive: { bg: "#DCFCE7", border: "#86EFAC", text: "#166534" },
      negative: { bg: "#FEE2E2", border: "#FECACA", text: "#991B1B" },
      neutral:  { bg: "#F1F5F9", border: "#E2E8F0", text: "#475569" },
    };
    const c = colors[sentiment.sentiment] || colors.neutral;
    return `<span class="sentiment-badge" style="background:${c.bg}; border:1px solid ${c.border}; color:${c.text}; font-size:0.68rem; font-weight:700; padding:2px 8px; border-radius:99px; display:inline-flex; align-items:center; gap:4px; margin-top:4px;">${sentiment.emoji} ${sentiment.sentiment.charAt(0).toUpperCase() + sentiment.sentiment.slice(1)} (${Math.round(sentiment.score * 100)}%)</span>`;
  }

  function renderEntityTags(entities) {
    if (!entities) return "";
    const tags = [];
    if (entities.category) tags.push(entities.category);
    if (entities.priority && entities.priority !== "general") tags.push(entities.priority);
    if (entities.budget) tags.push("$" + Math.round(entities.budget));
    if (entities.brands && entities.brands.length) tags.push(...entities.brands.slice(0, 2));
    if (entities.colors && entities.colors.length) tags.push(...entities.colors.slice(0, 1));
    if (tags.length === 0) return "";
    return `<div class="entity-tags" style="display:flex; flex-wrap:wrap; gap:4px; margin-top:6px;">
      ${tags.map(t => `<span class="entity-tag" style="background:#EFF6FF; border:1px solid #DBEAFE; color:#1E40AF; font-size:0.62rem; font-weight:700; padding:1px 6px; border-radius:99px;">${t}</span>`).join("")}
    </div>`;
  }

  function renderAIInsights(insights) {
    if (!insights) return "";
    const parts = [];
    if (insights.context_resolved) {
      parts.push('<span style="color:#7C3AED;">\u26A1 Context resolved</span>');
    }
    if (insights.proactive_suggestion) {
      parts.push(`<span style="color:#D97706;">\U0001f4a1 ${insights.proactive_suggestion}</span>`);
    }
    if (insights.browsing_pattern && insights.browsing_pattern.length > 1) {
      parts.push(`<span style="color:#0891B2;">\U0001f4c8 Browsing: ${insights.browsing_pattern.join(", ")}</span>`);
    }
    if (parts.length === 0) return "";
    return `<div class="ai-insights-box" style="margin-top:8px; padding:6px 10px; background:#FAFBFC; border:1px solid #F1F5F9; border-radius:8px; font-size:0.68rem; line-height:1.5; color:#475569;">
      ${parts.join('<span style="margin:0 4px; color:#CBD5E1;">\u00B7</span>')}
    </div>`;
  }

  function addBotMessage(text, withSound = true, withVoice = true, meta = {}) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const div = document.createElement("div");
    div.className = "msg bot";

    let aiMetaHtml = "";
    if (meta.sentiment || meta.confidence != null || meta.entities || meta.ai_insights) {
      aiMetaHtml = '<div class="ai-meta-section" style="padding-top:4px;">';
      aiMetaHtml += renderSentimentBadge(meta.sentiment);
      aiMetaHtml += renderEntityTags(meta.entities);
      aiMetaHtml += renderAIInsights(meta.ai_insights);
      aiMetaHtml += '</div>';
    }

    div.innerHTML = `${renderMd(text)}${aiMetaHtml}<span class="msg-time">${time}</span>`;
    el.body.appendChild(div);
    scrollToBottom();
    if (withSound) playReceiveSound();
    if (withVoice) speakText(text);

    
    saveMessageToHistory("bot", text, meta);

    
    updateAiDashboardMetrics(meta);

    return div;
  }

  function addUserMessage(text) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const div = document.createElement("div");
    div.className = "msg user";
    div.innerHTML = `${renderMd(text)}<span class="msg-time">${time}</span>`;
    el.body.appendChild(div);
    scrollToBottom();
    playSendSound();
    
    
    saveMessageToHistory("user", text);
    
    return div;
  }

  function addBotTyping() {
    const div = document.createElement("div");
    div.className = "msg bot typing";
    div.innerHTML = "<span></span><span></span><span></span>";
    el.body.appendChild(div);
    scrollToBottom();
    playTypingSound();
    return div;
  }

  function removeTyping() {
    $$(".typing", el.body).forEach((n) => n.remove());
  }

  function scrollToBottom() {
    el.body.scrollTop = el.body.scrollHeight;
  }

  
  function setSuggestions(items) {
    el.suggestions.innerHTML = "";
    (items || []).forEach((s) => {
      const chip = document.createElement("button");
      chip.className = "chip-reply";
      chip.textContent = s;
      chip.addEventListener("click", () => {
        el.input.value = s;
        sendMessage();
      });
      el.suggestions.appendChild(chip);
    });
  }

  
  function showQuickMenu() {
    const actions = [
      "Recommend a laptop", "Track my order", "Any offers?",
      "Return policy", "Talk to a human", "Tell me a joke",
    ];
    setSuggestions(actions);
    addBotMessage("⚡ Quick actions — choose an option below:", true, true);
  }
  if (el.quickHelp) el.quickHelp.addEventListener("click", showQuickMenu);

  
  function renderProductCardsInChat(products) {
    const wrap = document.createElement("div");
    wrap.className = "product-chips";
    products.forEach((p) => {
      const card = document.createElement("div");
      card.className = "pchip-card";
      const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";
      const matchPill = p.match_score 
        ? `<div class="pchip-match-badge" style="background:#DCFCE7; color:#15803D; font-size:0.68rem; font-weight:800; border-radius:4px; padding:2px 6px; display:inline-block; margin-bottom:4px; border:1px solid #86EFAC;">🎯 ${p.match_score}% MATCH</div>`
        : "";
      const heartClass = isInWishlist(p.id) ? "wishlisted" : "";
      const heartSymbol = isInWishlist(p.id) ? "&#10084;" : "&#9825;";
      card.innerHTML =
        `<div class="pchip-heart-wrap"><button class="wishlist-heart-btn ${heartClass}" data-pid="${p.id}" title="Add to Wishlist">${heartSymbol}</button></div>` +
        `<img src="${imgSrc}" alt="${p.name}" class="pchip-photo" onerror="this.src='https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80'" />` +
        `<div class="pchip-details">` +
          matchPill +
          `<div class="pchip-name">${renderMd(p.name)}</div>` +
          `<div class="pchip-meta">${renderMd(p.brand)} · ⭐ ${p.rating} · ${renderMd(p.stock)}</div>` +
          `<div class="pchip-price-tag">$${p.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>` +
        `</div>`;
      card.addEventListener("click", (e) => {
        if (e.target.closest(".wishlist-heart-btn")) {
          e.stopPropagation();
          toggleWishlist(p);
          return;
        }
        showProductDrawer(p);
      });
      wrap.appendChild(card);
    });
    const holder = document.createElement("div");
    holder.className = "msg bot";
    holder.appendChild(wrap);
    el.body.appendChild(holder);
    scrollToBottom();
    return holder;
  }

  function showProductDrawer(p) {
    const overlay = document.createElement("div");
    overlay.className = "drawer-overlay open";
    const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";
    
    let matchSection = "";
    if (p.match_score && p.insights) {
      matchSection = `
        <div class="ai-match-section" style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:12px; margin:12px 0; text-align:left;">
          <div style="font-weight:800; color:#166534; font-size:0.8rem; display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span>🎯 AI Recommendation Insights</span>
            <span style="background:#DCFCE7; border:1px solid #86EFAC; padding:2px 6px; border-radius:4px; font-size:0.7rem; font-weight:800;">${p.match_score}% MATCH</span>
          </div>
          <ul style="list-style:none; padding:0; margin:0; font-size:0.75rem; color:#1E3A1E; line-height:1.45;">
            ${p.insights.map(ins => `<li style="display:flex; align-items:center; gap:6px; margin-bottom:4px;"><span style="color:#16A34A; font-weight:bold;">✓</span> ${ins}</li>`).join("")}
          </ul>
        </div>
      `;
    }
    
    overlay.innerHTML =
      `<div class="product-drawer">` +
        `<img src="${imgSrc}" alt="${p.name}" class="pd-hero-img" />` +
        `<div class="pd-cat">${renderMd(p.brand)} · ${renderMd(p.category)}</div>` +
        `<h3 class="pd-title">${renderMd(p.name)}</h3>` +
        matchSection +
        `<div class="pd-price-row">` +
          `<span class="pd-price">$${p.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>` +
          (p.old_price ? `<span class="pd-old">$${p.old_price.toLocaleString()}</span>` : "") +
          `<span class="pd-rating">⭐ ${p.rating} (${p.reviews ? p.reviews.toLocaleString() : "2.4k"} reviews)</span>` +
        `</div>` +
        `<p class="pd-desc">${renderMd(p.description)}</p>` +
        `<ul class="pd-specs">${(p.specs || []).map((s) => `<li>✨ ${renderMd(s)}</li>`).join("")}</ul>` +
        `<div class="pd-actions">` +
          `<button class="btn btn-primary" data-act="cart">🛒 Add to cart</button>` +
          `<button class="btn btn-outline" data-act="buy">⚡ Buy now</button>` +
          `<button class="btn btn-ghost" data-act="wishlist" style="color:#E11D48;font-size:1.2rem;" title="Add to Wishlist">${isInWishlist(p.id) ? '&#10084;' : '&#9825;'}</button>` +
        `</div>` +
      `</div>`;
    overlay.addEventListener("click", (e) => {
      const act = e.target.closest("[data-act]");
      if (act) {
        if (act.dataset.act === "cart") {
          addToCart(p, 1);
          toast(`${p.name} added to your cart! 🛒`);
        } else if (act.dataset.act === "wishlist") {
          toggleWishlist(p);
        } else {
          toast(`Proceeding to checkout for ${p.name}…`);
        }
        overlay.remove();
        return;
      }
      if (e.target === overlay) overlay.remove();
    });
    el.window.appendChild(overlay);
  }

  
  async function sendMessage() {
    const text = el.input.value.trim();
    if (!text || chat.busy) return;

    chat.busy = true;
    el.send.disabled = true;
    el.input.value = "";
    el.input.style.fontSize = "0.9rem";
    setSuggestions([]);
    stopSpeaking();

    if (!currentSessionId) {
      createNewSession();
    }

    addUserMessage(text);

    const typing = addBotTyping();

    try {
      const res = await fetch(API_BASE + "/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: getSessionId(), cart: cart }),
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      removeTyping();

      const meta = {
        products: data.products || [],
        suggestions: data.suggestions || [],
        confidence: data.confidence,
        intent: data.intent,
        latency_ms: data.latency_ms,
        tokens_extracted: data.tokens_extracted,
        context: data.context,
        sentiment: data.sentiment,
        entities: data.entities,
        ai_insights: data.ai_insights,
      };
      addBotMessage(data.response || "Here are the top matches for you!", true, true, meta);

      
      if (data.action === "DISCOUNT_APPLY" && data.payload) {
        const rate = data.payload.discount_rate || 0.1;
        window.activePromo = rate;
        localStorage.setItem("apbot_promo", String(rate));
        if (typeof renderCartDrawer === "function") renderCartDrawer();
      } else if (data.action === "ADD_CART" && data.products && data.products.length > 0) {
        if (typeof addToCart === "function") {
          addToCart(data.products[0]);
          const delay = data.payload?.redirect_delay_ms || 1500;
          if (data.payload?.auto_redirect) {
            setTimeout(() => {
              window.location.href = data.payload.redirect_url || "checkout.html";
            }, delay);
          }
        }
      }

      if (data.products && data.products.length) {
        renderProductCardsInChat(data.products);
      }
      setSuggestions(data.suggestions || []);
    } catch (err) {
      removeTyping();
      addBotMessage("⚠️ ApBot server is connecting. Please run `python src/api.py` or double-click `run.bat`.", false, false);
      console.error(err);
    } finally {
      chat.busy = false;
      el.send.disabled = false;
      el.input.focus();
    }
  }

  el.send.addEventListener("click", sendMessage);
  el.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendMessage();
  });
  el.input.addEventListener("input", (e) => {
    const len = e.target.value.length;
    if (len < 30) e.target.style.fontSize = "0.9rem";
    else if (len < 45) e.target.style.fontSize = "0.85rem";
    else if (len < 60) e.target.style.fontSize = "0.78rem";
    else e.target.style.fontSize = "0.7rem";
  });

  
  let currentModalProduct = null;
  let modalQty = 1;
  let proactiveBargainTimer = null;

  const modalEl = {
    backdrop: $("#productDetailModal"),
    closeBtn: $("#closeProductModal"),
    img: $("#modalProductImg"),
    badge: $("#modalProductBadge"),
    brand: $("#modalProductBrand"),
    cat: $("#modalProductCat"),
    title: $("#modalProductTitle"),
    stars: $("#modalProductStars"),
    rating: $("#modalProductRating"),
    reviews: $("#modalProductReviews"),
    stock: $("#modalProductStock"),
    price: $("#modalProductPrice"),
    oldPrice: $("#modalProductOldPrice"),
    discount: $("#modalProductDiscount"),
    aiInsight: $("#modalAiInsight"),
    desc: $("#modalProductDesc"),
    specs: $("#modalProductSpecs"),
    qtyVal: $("#qtyVal"),
    qtyMinus: $("#qtyMinus"),
    qtyPlus: $("#qtyPlus"),
    addToCartBtn: $("#modalAddToCartBtn"),
    askAiBtn: $("#modalAskAiBtn"),
  };

  function openProductModal(p) {
    if (!p || !modalEl.backdrop) return;
    currentModalProduct = p;
    modalQty = 1;
    
    
    clearTimeout(proactiveBargainTimer);
    if (p.price >= 800) {
      proactiveBargainTimer = setTimeout(() => {
        if (!window.activePromo && !localStorage.getItem("apbot_promo")) {
          if (!chat.open && typeof openChat === "function") openChat();
          addBotMessage(`🤑 You're looking at a premium item (${p.name}). Are you looking for a discount? Try bargaining with me or asking for a discount code!`, true, true);
          if (getVoice()) speakText("You are looking at a premium item. Are you looking for a discount? Try bargaining with me.");
        }
      }, 5000); 
    }

    const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";
    if (modalEl.img) modalEl.img.src = imgSrc;
    if (modalEl.badge) {
      modalEl.badge.textContent = p.badge || "Featured Selection";
      modalEl.badge.style.display = p.badge ? "inline-block" : "none";
    }
    if (modalEl.brand) modalEl.brand.textContent = p.brand || "ApBot Prime";
    if (modalEl.cat) modalEl.cat.textContent = p.category ? p.category.toUpperCase() : "ELECTRONICS";
    if (modalEl.title) modalEl.title.textContent = p.name;
    if (modalEl.rating) modalEl.rating.textContent = p.rating || "4.8";
    if (modalEl.reviews) modalEl.reviews.textContent = `(${p.reviews ? p.reviews.toLocaleString() : "1,240"} verified reviews)`;
    
    if (modalEl.stock) {
      const inStock = p.stock === "In Stock";
      modalEl.stock.textContent = p.stock || "In Stock";
      modalEl.stock.className = `stock-badge ${inStock ? "in-stock" : "out-stock"}`;
    }

    if (modalEl.price) {
      modalEl.price.textContent = "$" + Number(p.price || 0).toLocaleString(undefined, { minimumFractionDigits: 2 });
    }
    if (modalEl.oldPrice) {
      if (p.old_price) {
        modalEl.oldPrice.textContent = "$" + Number(p.old_price).toLocaleString();
        modalEl.oldPrice.style.display = "inline";
      } else {
        modalEl.oldPrice.style.display = "none";
      }
    }
    if (modalEl.discount) {
      if (p.old_price && p.old_price > p.price) {
        const pct = Math.round(((p.old_price - p.price) / p.old_price) * 100);
        modalEl.discount.textContent = `${pct}% OFF`;
        modalEl.discount.style.display = "inline-block";
      } else {
        modalEl.discount.style.display = "none";
      }
    }

    
    if (modalEl.aiInsight) {
      const insights = [
        `Highly recommended for power users and tech enthusiasts. Ranked in the top 5% for performance and customer satisfaction.`,
        `Superb value-to-cost ratio with industry-leading efficiency and top customer ratings across verified purchases.`,
        `Featured for superior durability and high-speed responsiveness. Includes ApBot 100% genuine quality assurance.`
      ];
      modalEl.aiInsight.textContent = p.description
        ? `${p.description} ApBot AI guarantees 100% authentic stock with expedited delivery.`
        : insights[Math.floor(Math.random() * insights.length)];
    }

    if (modalEl.desc) {
      modalEl.desc.textContent = p.description || `The ${p.name} is engineered for exceptional reliability, premium aesthetics, and top-tier build materials.`;
    }

    if (modalEl.specs) {
      modalEl.specs.innerHTML = "";
      const specs = p.specs && p.specs.length ? p.specs : [
        "100% Genuine Brand Authenticity",
        "Official 1-Year Local & International Warranty",
        "Fast Express Dispatch within 24 Hours",
        "30-Day Money-Back Guarantee"
      ];
      specs.forEach((s) => {
        const li = document.createElement("li");
        li.textContent = "✓ " + s;
        modalEl.specs.appendChild(li);
      });
    }

    if (modalEl.qtyVal) modalEl.qtyVal.textContent = "1";

    modalEl.backdrop.classList.add("open");
    modalEl.backdrop.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
  }

  function closeProductModal() {
    if (!modalEl.backdrop) return;
    clearTimeout(proactiveBargainTimer);
    modalEl.backdrop.classList.remove("open");
    modalEl.backdrop.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
  }

  if (modalEl.closeBtn) modalEl.closeBtn.addEventListener("click", closeProductModal);
  if (modalEl.backdrop) {
    modalEl.backdrop.addEventListener("click", (e) => {
      if (e.target === modalEl.backdrop) closeProductModal();
    });
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modalEl.backdrop && modalEl.backdrop.classList.contains("open")) {
      closeProductModal();
    }
  });

  if (modalEl.qtyMinus) {
    modalEl.qtyMinus.addEventListener("click", () => {
      if (modalQty > 1) {
        modalQty--;
        modalEl.qtyVal.textContent = modalQty;
      }
    });
  }
  if (modalEl.qtyPlus) {
    modalEl.qtyPlus.addEventListener("click", () => {
      modalQty++;
      modalEl.qtyVal.textContent = modalQty;
    });
  }

  if (modalEl.addToCartBtn) {
    modalEl.addToCartBtn.addEventListener("click", () => {
      if (!currentModalProduct) return;
      addToCart(currentModalProduct, modalQty);
      toast(`✅ Added ${modalQty}x ${currentModalProduct.name} to your Cart! 🛍️`);
      closeProductModal();
    });
  }

  if (modalEl.askAiBtn) {
    modalEl.askAiBtn.addEventListener("click", () => {
      if (!currentModalProduct) return;
      const pName = currentModalProduct.name;
      closeProductModal();
      openChat(`Tell me all details, specs, and current deals for ${pName}`);
    });
  }

  
  function renderProductGrid(products) {
    if (!el.productGrid) return;
    el.productGrid.innerHTML = "";

    if (!products.length) {
      el.productGrid.innerHTML = "<p style='grid-column:1/-1; text-align:center; padding:40px; color:var(--text-muted); font-size:1.05rem;'>No products found in this category.</p>";
      return;
    }

    products.forEach((p) => {
      const card = document.createElement("article");
      card.className = "product-card premium-card";
      const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";

      const heartState = isInWishlist(p.id) ? "wishlisted" : "";
      const heartSym = isInWishlist(p.id) ? "&#10084;" : "&#9825;";
      card.innerHTML =
        `<div class="pc-image-wrap premium-image-wrap" style="cursor:pointer;">` +
          `<img src="${imgSrc}" alt="${p.name}" class="pc-img premium-img" onerror="this.src='https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80'" />` +
          (p.badge ? `<span class="pc-badge premium-badge">${renderMd(p.badge)}</span>` : "") +
          `<button class="pc-wishlist-btn wishlist-heart-btn ${heartState}" data-pid="${p.id}" title="Add to Wishlist">${heartSym}</button>` +
          `<button class="pc-quick-add" aria-label="Quick Add" data-add="${p.id}"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg></button>` +
        `</div>` +
        `<div class="pc-body premium-body">` +
          `<div class="pc-meta">` +
            `<span class="pc-brand">${renderMd(p.brand)}</span>` +
            `<span class="pc-rating-compact">⭐ ${p.rating}</span>` +
          `</div>` +
          `<h3 class="pc-title premium-title" style="cursor:pointer;">${renderMd(p.name)}</h3>` +
          `<p class="pc-desc premium-desc">${renderMd(p.description)}</p>` +
          `<div class="pc-price-row">` +
            `<div class="pc-price-box premium-price">` +
              `<span class="pc-price">$${p.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>` +
              (p.old_price ? `<span class="pc-old">$${p.old_price.toLocaleString()}</span>` : "") +
            `</div>` +
          `</div>` +
          `<div class="pc-buttons premium-buttons">` +
            `<button class="btn-view-details premium-btn-outline" data-details="${p.id}">` +
              `<span>View Details</span>` +
            `</button>` +
            `<button class="btn-ask-ai premium-btn-ai" data-ask="Tell me about the ${p.name}">` +
              `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/><path d="m5 3 1 2.5L8.5 6 6 7 5 9.5 4 7 1.5 6 4 5.5z"/></svg>` +
              `<span>Ask AI</span>` +
            `</button>` +
          `</div>` +
        `</div>`;

      
      card.querySelector(".pc-image-wrap").addEventListener("click", () => openProductModal(p));
      card.querySelector(".pc-title").addEventListener("click", () => openProductModal(p));
      card.querySelector(".btn-view-details").addEventListener("click", () => openProductModal(p));

      card.querySelector(".btn-ask-ai").addEventListener("click", () => {
        openChat(`Tell me about the ${p.name}`);
      });

      const wishBtn = card.querySelector(".pc-wishlist-btn");
      if (wishBtn) {
        wishBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          toggleWishlist(p);
        });
      }

      el.productGrid.appendChild(card);
    });
  }

  function filterCategory(cat) {
    currentCategory = cat;
    $$(".cat-tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.cat === cat);
    });
    if (cat === "all") {
      renderProductGrid(allProducts);
    } else {
      const filtered = allProducts.filter((p) => p.category.toLowerCase() === cat.toLowerCase());
      renderProductGrid(filtered);
    }
  }

  if (el.categoryTabs) {
    el.categoryTabs.addEventListener("click", (e) => {
      const tab = e.target.closest(".cat-tab");
      if (tab) filterCategory(tab.dataset.cat);
    });
  }

  if (el.storeSearchInput) {
    el.storeSearchInput.addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase().trim();
      if (!q) {
        filterCategory(currentCategory);
        return;
      }
      const matches = allProducts.filter((p) =>
        p.name.toLowerCase().includes(q) ||
        p.brand.toLowerCase().includes(q) ||
        p.category.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q)
      );
      renderProductGrid(matches);
    });
  }

  function renderFeaturedProducts(products) {
    if (!el.featuredProductGrid) return;
    el.featuredProductGrid.innerHTML = "";
    products.forEach((p) => {
      const card = document.createElement("article");
      card.className = "product-card";
      const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";
      card.innerHTML =
        `<div class="pc-image-wrap" style="cursor:pointer;">` +
          `<img src="${imgSrc}" alt="${p.name}" class="pc-img" onerror="this.src='https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80'" />` +
          (p.badge ? `<span class="pc-badge">${renderMd(p.badge)}</span>` : "") +
        `</div>` +
        `<div class="pc-body">` +
          `<span class="pc-cat-brand">${renderMd(p.brand)} · ${renderMd(p.category)}</span>` +
          `<h3 class="pc-title" style="cursor:pointer;">${renderMd(p.name)}</h3>` +
          `<p class="pc-desc">${renderMd(p.description)}</p>` +
          `<div class="pc-rating-stock">` +
            `<span>⭐ ${p.rating} (${p.reviews ? p.reviews.toLocaleString() : "1.2k"})</span>` +
            `<span class="pc-stock ${p.stock === "In Stock" ? "in" : "out"}">${p.stock}</span>` +
          `</div>` +
          `<div class="pc-price-box">` +
            `<span class="pc-price">$${p.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>` +
            (p.old_price ? `<span class="pc-old">$${p.old_price.toLocaleString()}</span>` : "") +
          `</div>` +
          `<div class="pc-buttons">` +
            `<button class="btn-view-details" data-details="${p.id}">` +
              `<i data-lucide="eye" style="width: 14px; height: 14px;"></i>` +
              `<span>Details</span>` +
            `</button>` +
            `<button class="btn-ask-ai" data-ask="Tell me about the ${p.name}">` +
              `<i data-lucide="sparkles" style="width: 14px; height: 14px;"></i>` +
              `<span>Ask AI</span>` +
            `</button>` +
          `</div>` +
        `</div>`;

      card.querySelector(".pc-image-wrap").addEventListener("click", () => openProductModal(p));
      card.querySelector(".pc-title").addEventListener("click", () => openProductModal(p));
      card.querySelector(".btn-view-details").addEventListener("click", () => openProductModal(p));
      card.querySelector(".btn-ask-ai").addEventListener("click", () => openChat(`Tell me about the ${p.name}`));
      el.featuredProductGrid.appendChild(card);
    });
    if (typeof lucide !== "undefined") {
      lucide.createIcons();
    }
  }

  
  fetch(API_BASE + "/api/products")
    .then((r) => r.json())
    .then((d) => {
      if (d.products && d.products.length) {
        allProducts = d.products;
        renderProductGrid(allProducts);
        if (el.featuredProductGrid) {
          renderFeaturedProducts(allProducts.slice(0, 4));
        }
      }
    })
    .catch((err) => {
      console.warn("Products load err:", err);
    });

  
  let wishlist = [];
  try {
    wishlist = JSON.parse(localStorage.getItem("apbot_wishlist") || "[]");
  } catch(e) {
    wishlist = [];
  }

  function saveWishlist() {
    localStorage.setItem("apbot_wishlist", JSON.stringify(wishlist));
    updateWishlistBadge();
  }

  function updateWishlistBadge() {
    const badge = document.getElementById("wishlistCountBadge");
    if (badge) badge.textContent = wishlist.length;
  }

  function toggleWishlist(product) {
    const idx = wishlist.findIndex(item => item.id === product.id);
    if (idx > -1) {
      wishlist.splice(idx, 1);
      toast(`${product.name} removed from wishlist`);
    } else {
      wishlist.push({
        id: product.id,
        name: product.name,
        price: product.price,
        image: product.image || "",
        brand: product.brand || "",
        category: product.category || "",
        rating: product.rating || 0,
      });
      toast(`${product.name} added to wishlist`);
    }
    saveWishlist();
    renderWishlistDrawer();
    renderHeartIcons();
  }

  function isInWishlist(productId) {
    return wishlist.some(item => item.id === productId);
  }

  function renderHeartIcons() {
    document.querySelectorAll(".wishlist-heart-btn").forEach(btn => {
      const pid = btn.dataset.pid;
      if (isInWishlist(pid)) {
        btn.classList.add("wishlisted");
        btn.innerHTML = "&#10084;";
      } else {
        btn.classList.remove("wishlisted");
        btn.innerHTML = "&#9825;";
      }
    });
  }

  function removeFromWishlist(productId) {
    wishlist = wishlist.filter(item => item.id !== productId);
    saveWishlist();
    renderWishlistDrawer();
    renderHeartIcons();
  }

  function renderWishlistDrawer() {
    const itemsEl = document.getElementById("wishlistDrawerItems");
    const countEl = document.getElementById("wishlistCountBadge");
    if (!itemsEl) return;
    if (countEl) countEl.textContent = wishlist.length;
    itemsEl.innerHTML = "";
    if (wishlist.length === 0) {
      itemsEl.innerHTML = '<div class="cart-empty-state"><svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg><p>Your wishlist is empty</p></div>';
      return;
    }
    wishlist.forEach(item => {
      const row = document.createElement("div");
      row.className = "cart-item";
      row.innerHTML =
        '<img src="' + item.image + '" alt="' + item.name + '" class="cart-item-img" />' +
        '<div class="cart-item-info">' +
          '<div class="cart-item-name">' + item.name + '</div>' +
          '<div class="cart-item-meta" style="font-size:0.72rem;color:#888;">' + (item.brand||'') + ' · ' + (item.category||'') + '</div>' +
          '<div class="cart-item-price">$' + item.price.toLocaleString(undefined, {minimumFractionDigits:2}) + '</div>' +
          '<div class="cart-item-actions" style="margin-top:8px;display:flex;gap:8px;">' +
            '<button class="btn btn-primary btn-sm wishlist-move-cart" data-id="' + item.id + '" style="font-size:0.72rem;padding:4px 10px;">Add to Cart</button>' +
            '<button class="cart-remove-btn" data-id="' + item.id + '" style="font-size:0.72rem;">Remove</button>' +
          '</div>' +
        '</div>';
      itemsEl.appendChild(row);
    });
    itemsEl.querySelectorAll(".wishlist-move-cart").forEach(btn => {
      btn.addEventListener("click", () => {
        const item = wishlist.find(w => w.id === btn.dataset.id);
        if (item) {
          addToCart(item, 1);
          removeFromWishlist(item.id);
          toast(item.name + " moved to cart!");
        }
      });
    });
    itemsEl.querySelectorAll(".cart-remove-btn").forEach(btn => {
      btn.addEventListener("click", () => removeFromWishlist(btn.dataset.id));
    });
  }

  
  const wishlistBackdrop = document.getElementById("wishlistDrawer");
  const openWishlistBtn = document.getElementById("navWishlistBtn");
  const closeWishlistBtn = document.getElementById("closeWishlistDrawer");
  if (openWishlistBtn) {
    openWishlistBtn.addEventListener("click", () => {
      renderWishlistDrawer();
      if (wishlistBackdrop) wishlistBackdrop.classList.add("open");
    });
  }
  if (closeWishlistBtn) {
    closeWishlistBtn.addEventListener("click", () => {
      if (wishlistBackdrop) wishlistBackdrop.classList.remove("open");
    });
  }
  if (wishlistBackdrop) {
    wishlistBackdrop.addEventListener("click", (e) => {
      if (e.target === wishlistBackdrop) wishlistBackdrop.classList.remove("open");
    });
  }

  
  let cart = [];
  try {
    cart = JSON.parse(localStorage.getItem("apbot_cart") || "[]");
  } catch(e) {
    cart = [];
  }

  function saveCart() {
    localStorage.setItem("apbot_cart", JSON.stringify(cart));
    updateCartBadge();
  }

  function updateCartBadge() {
    if (el.cartCountBadge) {
      const count = cart.reduce((sum, item) => sum + item.qty, 0);
      el.cartCountBadge.textContent = count;
    }
  }

  function addToCart(product, qty = 1) {
    const existing = cart.find(item => item.id === product.id);
    if (existing) {
      existing.qty += qty;
    } else {
      cart.push({
        id: product.id,
        name: product.name,
        price: product.price,
        image: product.image,
        qty: qty
      });
    }
    saveCart();
    renderCartDrawer();
  }

  function updateCartQty(productId, delta) {
    const item = cart.find(i => i.id === productId);
    if (!item) return;
    item.qty += delta;
    if (item.qty <= 0) {
      cart = cart.filter(i => i.id !== productId);
    }
    saveCart();
    renderCartDrawer();
  }

  function removeFromCart(productId) {
    cart = cart.filter(i => i.id !== productId);
    saveCart();
    renderCartDrawer();
  }

  function renderCartDrawer() {
    if (!el.cartDrawerItems) return;
    el.cartDrawerItems.innerHTML = "";

    if (cart.length === 0) {
      el.cartDrawerItems.innerHTML = `
        <div class="cart-empty-state">
          <svg class="lucide lucide-shopping-bag" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>
          <p>Your cart is empty</p>
        </div>
      `;
      if (el.cartSubtotal) el.cartSubtotal.textContent = "$0.00";
      if (el.cartTotal) el.cartTotal.textContent = "$0.00";
      return;
    }

    let subtotal = 0;
    cart.forEach(item => {
      const rowTotal = item.price * item.qty;
      subtotal += rowTotal;

      const itemEl = document.createElement("div");
      itemEl.className = "cart-item";
      itemEl.innerHTML = `
        <img src="${item.image}" alt="${item.name}" class="cart-item-img" />
        <div class="cart-item-info">
          <div class="cart-item-name">${item.name}</div>
          <div class="cart-item-price">$${item.price.toLocaleString(undefined, {minimumFractionDigits: 2})}</div>
          <div class="cart-item-actions" style="margin-top: 8px;">
            <button class="cart-qty-btn qty-minus" data-id="${item.id}">-</button>
            <span class="cart-qty-val">${item.qty}</span>
            <button class="cart-qty-btn qty-plus" data-id="${item.id}">+</button>
            <button class="cart-remove-btn" data-id="${item.id}">Remove</button>
          </div>
        </div>
      `;
      el.cartDrawerItems.appendChild(itemEl);
    });

    let promoDiscount = window.activePromo || parseFloat(localStorage.getItem("apbot_promo")) || 0;
    let finalTotal = subtotal;

    if (el.cartSubtotal) el.cartSubtotal.textContent = `$${subtotal.toLocaleString(undefined, {minimumFractionDigits: 2})}`;
    
    if (promoDiscount > 0) {
      const discountAmt = subtotal * promoDiscount;
      finalTotal = subtotal - discountAmt;
      
      
      let discountRow = el.cartDrawerItems.parentElement.querySelector('.discount-row');
      if (!discountRow) {
        discountRow = document.createElement('div');
        discountRow.className = 'cart-summary-row discount-row';
        discountRow.style.color = '#10B981';
        el.cartDrawerItems.parentElement.querySelector('.cart-summary-divider').before(discountRow);
      }
      discountRow.innerHTML = `<span>AI Promo (10% OFF)</span><span>-$${discountAmt.toLocaleString(undefined, {minimumFractionDigits: 2})}</span>`;
    }

    if (el.cartTotal) el.cartTotal.textContent = `$${finalTotal.toLocaleString(undefined, {minimumFractionDigits: 2})}`;
    
    updateCartIntelligence();
  }

  async function updateCartIntelligence() {
    const intelBox = document.getElementById("cartIntelligenceBox");
    if (!intelBox) return;
    
    if (cart.length === 0) {
      intelBox.innerHTML = "";
      intelBox.style.display = "none";
      return;
    }
    
    try {
      const res = await fetch("/api/cart_intelligence", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cart: cart, lang: "EN" })
      });
      const data = await res.json();
      if (data.ok && data.intelligence) {
        const intel = data.intelligence;
        const isWarning = intel.type === "warning";
        const icon = isWarning ? "alert-triangle" : "sparkles";
        const iconColor = isWarning ? "#EF4444" : "#6366F1";
        const bg = isWarning ? "rgba(239, 68, 68, 0.04)" : "rgba(99, 102, 241, 0.04)";
        const border = isWarning ? "rgba(239, 68, 68, 0.2)" : "rgba(99, 102, 241, 0.2)";
        const color = isWarning ? "#991B1B" : "#312E81";
        
        intelBox.style.display = "block";
        intelBox.innerHTML = `
          <div style="background:${bg}; border:1.5px solid ${border}; border-radius:16px; padding:14px; color:${color}; font-size:0.8rem; line-height:1.45; text-align:left; position:relative; overflow:hidden; box-shadow: 0 4px 12px rgba(99, 102, 241, 0.02);">
            <div style="font-weight:800; display:flex; gap:6px; align-items:center; margin-bottom:6px; font-size:0.84rem; text-transform:uppercase; letter-spacing:0.5px; color:${iconColor};">
              <i data-lucide="${icon}" style="width: 14px; height: 14px; flex-shrink:0;"></i>
              <span>${intel.title}</span>
            </div>
            <div style="color:#475569; font-weight: 500;">${intel.text}</div>
          </div>
        `;
        if (typeof lucide !== "undefined") {
          lucide.createIcons();
        }
      } else {
        intelBox.innerHTML = "";
        intelBox.style.display = "none";
      }
    } catch (e) {
      console.warn("Cart intel err:", e);
      intelBox.style.display = "none";
    }
  }

  
  if (el.navCartBtn) {
    el.navCartBtn.addEventListener("click", () => {
      renderCartDrawer();
      if (el.cartDrawer) el.cartDrawer.classList.add("active");
    });
  }

  if (el.closeCartDrawer) {
    el.closeCartDrawer.addEventListener("click", () => {
      if (el.cartDrawer) el.cartDrawer.classList.remove("active");
    });
  }

  if (el.cartDrawer) {
    el.cartDrawer.addEventListener("click", (e) => {
      if (e.target === el.cartDrawer) {
        el.cartDrawer.classList.remove("active");
      }
    });
  }

  if (el.cartDrawerItems) {
    el.cartDrawerItems.addEventListener("click", (e) => {
      const btn = e.target;
      const pid = btn.dataset.id;
      if (!pid) return;

      if (btn.classList.contains("qty-minus")) {
        updateCartQty(pid, -1);
      } else if (btn.classList.contains("qty-plus")) {
        updateCartQty(pid, 1);
      } else if (btn.classList.contains("cart-remove-btn")) {
        removeFromCart(pid);
      }
    });
  }

  if (el.checkoutBtn) {
    el.checkoutBtn.addEventListener("click", () => {
      if (cart.length === 0) {
        toast("⚠️ Your cart is empty. Add some products first!");
        return;
      }
      
      window.location.href = "checkout.html";
    });
  }

  
  if (typeof IntersectionObserver !== "undefined") {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
        }
      });
    }, { threshold: 0.1 });
    const demoSection = document.querySelector(".video-demo-section");
    if (demoSection) observer.observe(demoSection);
  }

  
  updateCartBadge();
  updateWishlistBadge();
  renderWishlistDrawer();
  renderHeartIcons();

  
  const heroChatBtn = document.getElementById("heroChatBtn");
  if (heroChatBtn) {
    heroChatBtn.addEventListener("click", () => {
      openChat();
    });
  }

  const promptPills = document.querySelectorAll(".prompt-pill");
  promptPills.forEach(pill => {
    pill.addEventListener("click", () => {
      const query = pill.getAttribute("data-ask");
      if (query) {
        openChat(query);
      }
    });
  });

  
  window.ApBot = {
    openChat,
    closeChat,
    sendMessage,
    filterCategory,
    speakText,
    stopSpeaking,
    addToCart,
    toggleWishlist,
    cart,
    wishlist,
  };
})();
