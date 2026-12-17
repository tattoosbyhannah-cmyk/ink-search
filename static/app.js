"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var session = null, busy = false, maxChars = 800;

  function post(path, body) {
    return fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) { d.status = r.status; return d; });
      });
  }

  // Text is always added as text. Only an address on the list of sources the program cites becomes a link.
  function add(kind, text) {
    var el = document.createElement("div");
    el.className = "msg " + kind;
    var parts = String(text).split(/(https:\/\/[^\s)]+)/g);
    parts.forEach(function (p, i) {
      if (i % 2 && /^https:\/\/(doi\.org|www\.ecfr\.gov|pubchem\.ncbi\.nlm\.nih\.gov|ice\.ntp\.niehs\.nih\.gov|www\.chem-info\.nite\.go\.jp|www\.fda\.gov|eur-lex\.europa\.eu|chem\.echa\.europa\.eu|www\.bfr\.bund\.de)\//i.test(p)) {
        var a = document.createElement("a");
        a.href = p; a.textContent = p; a.rel = "noopener noreferrer nofollow"; a.target = "_blank";
        el.appendChild(a);
      } else {
        el.appendChild(document.createTextNode(p));
      }
    });
    $("log").appendChild(el);
    el.scrollIntoView({ block: "nearest" });
    return el;
  }

  function saved(on) {
    $("saved").textContent = on ? "This conversation is being saved without your name." : "This conversation is not being saved.";
    $("forget-hint").hidden = !on;
  }

  fetch("/api/info").then(function (r) { return r.json(); }).then(function (d) {
    maxChars = d.max_chars || maxChars;
    $("box").maxLength = maxChars;
    if (d.records) {
      $("consent-text").textContent = d.notice;
      $("consent-box").hidden = false;
    }
  }).catch(function () {});

  $("begin").addEventListener("click", function () {
    $("begin").disabled = true;
    post("/api/start", { consent: $("consent").checked }).then(function (d) {
      if (!d.session) {
        $("begin").disabled = false;
        $("welcome").appendChild(document.createTextNode(d.error || "The chatbot could not be reached. Please try again."));
        return;
      }
      session = d.session;
      $("welcome").hidden = true;
      $("chat").hidden = false;
      d.messages.forEach(function (m, i) { add(i < d.messages.length - 1 ? "note" : "bot", m); });
      saved(d.saved);
      $("box").focus();
    }).catch(function () { $("begin").disabled = false; });
  });

  function ask(text) {
    if (busy || !text) { return; }
    busy = true;
    $("send").disabled = true;
    add("you", text);
    var wait = add("note", "Looking that up\u2026");
    post("/api/chat", { session: session, message: text }).then(function (d) {
      wait.remove();
      if (d.reply) { add("bot", d.reply); saved(d.saved); }
      else { add("error", d.error || "The chatbot could not answer. Please try again."); }
      if (d.status === 404) { $("form").hidden = true; add("note", "Reload the page to start a new conversation."); }
    }).catch(function () {
      wait.remove();
      add("error", "The chatbot could not be reached. Please check your connection and try again.");
    }).then(function () { busy = false; $("send").disabled = false; $("box").focus(); });
  }

  $("form").addEventListener("submit", function (e) {
    e.preventDefault();
    var text = $("box").value.trim();
    $("box").value = "";
    ask(text);
  });
  $("box").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("form").requestSubmit(); }
  });
})();
