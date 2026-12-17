"use strict";
/* Tattoo ink chat. Everything a visitor or the chatbot writes is added to the page as text, never as HTML. */
(function () {
  var root = document.getElementById("ink-chat");
  if (!root) { return; }
  var $ = function (id) { return document.getElementById("ink-" + id); };
  var api = (root.getAttribute("data-api") || "").replace(/\/+$/, "");
  var base = api ? api + "/" : "";
  var session = null, busy = false, records = false;
  // Only these sources, which the program itself cites, become links.
  var SOURCES = /^https:\/\/(doi\.org|www\.ecfr\.gov|pubchem\.ncbi\.nlm\.nih\.gov|ice\.ntp\.niehs\.nih\.gov|www\.chem-info\.nite\.go\.jp|www\.fda\.gov|eur-lex\.europa\.eu|chem\.echa\.europa\.eu|www\.bfr\.bund\.de)\//i;

  function call(path, body) {
    var options = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    return fetch(base + path, options).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { d.status = r.status; return d; });
    });
  }

  function text(parent, s) {
    String(s).split(/(https:\/\/[^\s)]+)/g).forEach(function (p, i) {
      if (i % 2 && SOURCES.test(p)) {
        var a = document.createElement("a");
        a.href = p; a.textContent = p; a.rel = "noopener noreferrer nofollow"; a.target = "_blank";
        parent.appendChild(a);
      } else if (p) {
        parent.appendChild(document.createTextNode(p));
      }
    });
  }

  // A reply's section names (COLOR ADDITIVES, NOTICES ...) are set in the site's small label type.
  function add(kind, who, s) {
    var el = document.createElement("div");
    el.className = "ink-msg ink-" + kind;
    if (who) {
      var tag = document.createElement("span");
      tag.className = "label"; tag.textContent = who;
      el.appendChild(tag);
    }
    String(s).split("\n").forEach(function (line, i, all) {
      if (/^[A-Z][A-Z ,&\/-]{5,}$/.test(line)) {
        var h = document.createElement("span");
        h.className = "label"; h.textContent = line;
        el.appendChild(h);
      } else {
        text(el, line + (i < all.length - 1 ? "\n" : ""));
      }
    });
    $("log").appendChild(el);
    $("log").scrollTop = kind === "bot" ? el.offsetTop - $("log").offsetTop : $("log").scrollHeight;
    return el;
  }

  function saved(on) {
    $("saved").textContent = on ? "This conversation is being saved without your name." : "This conversation is not being saved.";
    $("forget-hint").hidden = !on;
  }

  function ready() {
    $("begin").disabled = !$("agree").checked;
    $("status").textContent = $("agree").checked ? "" : "Tick the box to start.";
  }
  $("agree").addEventListener("change", ready);
  ready();

  call("api/info").then(function (d) {
    if (d.status !== 200) { throw new Error("offline"); }
    if (d.disclaimer) { $("agree-text").textContent = d.disclaimer; }
    if (d.max_chars) { $("box").maxLength = d.max_chars; }
    records = !!d.records;
    if (records) { $("consent-text").textContent = d.notice; $("consent-box").hidden = false; }
  }).catch(function () {
    $("agree").disabled = true; $("begin").disabled = true;
    $("status").textContent = "The chat is offline at the moment. Please try again later.";
  });

  $("begin").addEventListener("click", function () {
    if (!$("agree").checked) { return; }
    $("begin").disabled = true;
    $("status").textContent = "Starting\u2026";
    call("api/start", { agreed: true, consent: records && $("consent").checked }).then(function (d) {
      if (!d.session) {
        $("status").textContent = d.error || "The chat could not be reached. Please try again later.";
        $("begin").disabled = false;
        return;
      }
      session = d.session;
      $("welcome").hidden = true;
      $("panel").hidden = false;
      d.messages.forEach(function (m, i) { add(i < d.messages.length - 1 ? "note" : "bot", i < d.messages.length - 1 ? "" : "Chatbot", m); });
      saved(d.saved);
      $("box").focus();
    }).catch(function () {
      $("status").textContent = "The chat could not be reached. Please try again later.";
      $("begin").disabled = false;
    });
  });

  function ask(q) {
    if (busy || !q || !session) { return; }
    busy = true;
    $("send").disabled = true;
    add("you", "You", q);
    var wait = add("note", "", "Looking that up\u2026 an answer can take up to a minute when the chat is busy.");
    call("api/chat", { session: session, message: q }).then(function (d) {
      wait.remove();
      if (d.reply) { add("bot", "Chatbot", d.reply); saved(d.saved); }
      else { add("error", "", d.error || "The chat could not answer. Please try again."); }
      if (d.status === 404) { $("form").hidden = true; add("note", "", "Reload the page to start a new conversation."); }
    }).catch(function () {
      wait.remove();
      add("error", "", "The chat could not be reached. Please check your connection and try again.");
    }).then(function () { busy = false; $("send").disabled = false; $("box").focus(); });
  }

  $("form").addEventListener("submit", function (e) {
    e.preventDefault();
    var q = $("box").value.trim();
    $("box").value = "";
    ask(q);
  });
  $("box").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("form").requestSubmit(); }
  });
})();
