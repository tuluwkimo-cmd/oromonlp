"use strict";
const PAGES = [["home","Home"],["process","Process"],["tokenize","Tokenizer"],["analyze","Analyzer"],
  ["spelling","Spelling"],["practice","Practice"],["translation","Translation check"],["language","Language ID"],["dataset","Dataset"],["experiments","Experiments"],
  ["research","Research"],["docs","Docs"],["about","About"]];
const REPO = "https://github.com/tuluwkimo-cmd/oromonlp";
const $ = (s, el = document) => el.querySelector(s);
const esc = v => String(v).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = v => (100 * v).toFixed(1) + "%";
let api = null, results = {}, corpus = null, sample = "";
const typed = {};

const DEMO_TEXT = "Barattoonni mana barumsaa keenyaa har\u2019a barnota isaanii eegalan.\nDr. Caalaan bara 2015 A.L.I keessa barattoota kutaa 12ffaa barsiise.";

// Two deliberate mistakes: barnota, and lafaa (a real word) where lafa belongs.
const SPELL_TEXT = "Barattoonni mana barumsaa keenyaa har\u2019a barnota isaanii eegalan.\nLafaa irratti bishaan baay\u2019een jira.";

async function getJSON(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error("Could not load " + path);
  return r.json();
}

async function boot() {
  $("nav").innerHTML = PAGES.map(([id, name]) => `<a href="#${id}">${name}</a>`).join("");
  window.addEventListener("hashchange", render);
  try {
    [results, corpus] = await Promise.all([getJSON("data/results.json"), getJSON("data/corpus.json")]);
  } catch (e) { $("#status").textContent = e.message; }
  render();
  try {
    const py = await loadPyodide();
    py.FS.mkdirTree("/lib/oromonlp");
    for (const f of ["__init__","preprocessing","tokenization","analytics","spelling","context","practice","translation","langid","dataset","evaluation","web_api","cli"]) {
      const r = await fetch(`py/oromonlp/${f}.py`);
      if (!r.ok) throw new Error("missing " + f);
      py.FS.writeFile(`/lib/oromonlp/${f}.py`, await r.text());
    }
    py.runPython("import sys; sys.path.insert(0, '/lib')");
    api = py.pyimport("oromonlp.web_api");
    const [lexicon, langid, context] = await Promise.all(
      ["data/lexicon.json","data/langid.json","data/context.json"].map(p => fetch(p).then(r => r.text())));
    api.load_models(lexicon, langid, context);
    api.load_english(await fetch("data/english.json").then(r => r.text()));
    $("#status").textContent = "Ready · your text stays in this browser";
    document.querySelectorAll("button[data-run]").forEach(b => b.disabled = false);
  } catch (e) {
    $("#status").textContent = "The engine could not load. Check your connection and reload.";
    console.error(e);
  }
}

function call(name, ...args) {
  try { return JSON.parse(api[name](...args)); }
  catch (e) {
    const lines = String(e.message).trim().split("\n");
    throw new Error(lines[lines.length - 1].replace(/^\w*Error: /, ""));
  }
}

const head = (title, om, lead) => `<h1>${title}</h1><p class="om" lang="om">${om}</p><p>${lead}</p>`;
const inputBox = (id, extra = "") => `
  <label for="${id}"><b>Your text</b></label>
  <textarea id="${id}" placeholder="Barreeffama keessan asitti galchaa… (type or paste text)">${esc(typed[id] || "")}</textarea>
  <div class="row">${extra}<button data-run ${api ? "" : "disabled"}>Run</button>
  <button class="quiet" data-demo>Example text</button><button class="quiet" data-wiki>Wikipedia sample</button>
  <button class="quiet" data-clear>Clear</button></div><p class="error" id="err" role="alert"></p>`;
const opt = (id, label, on) => `<label class="opt"><input type="checkbox" id="${id}" ${on ? "checked" : ""}> ${label}</label>`;
const exportRow = () => `<div class="row"><button class="quiet" data-copy>Copy result</button>
  <button class="quiet" data-save>Export</button></div>`;
const bars = items => {
  const max = Math.max(1, ...items.map(i => i[1]));
  return `<div class="bars">` + items.map(([k, v]) =>
    `<div><span title="${esc(k)}">${esc(k)}</span><span><i style="width:${100 * v / max}%"></i></span><span>${v}</span></div>`).join("") + `</div>`;
};
const table = (headers, rows) => `<div class="scroll"><table><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr>` +
  rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("") + `</table></div>`;
const stat = (value, label) => `<div class="card"><span class="stat">${value}</span>${label}</div>`;

function tool(main, id, run) {
  const area = $("#" + id), out = $("#out"), err = $("#err");
  let last = null;
  const go = () => {
    typed[id] = area.value; err.textContent = ""; out.innerHTML = ""; last = null;
    if (!api) return;
    try { last = run(area.value, out); } catch (e) { err.textContent = e.message; }
  };
  area.addEventListener("input", () => typed[id] = area.value);
  main.onclick = async ev => {
    const b = ev.target.closest("button");
    if (!b) return;
    if (b.hasAttribute("data-run")) go();
    if (b.hasAttribute("data-demo")) { area.value = id === "in-sp" ? SPELL_TEXT : DEMO_TEXT; go(); }
    if (b.hasAttribute("data-wiki") && corpus) {
      const long = corpus.records.filter(r => r.words > 150);
      const r = long[Math.floor(Math.random() * long.length)];
      area.value = r.excerpt; go();
      out.insertAdjacentHTML("afterbegin", `<p>Sample from <a href="${r.url}">${esc(r.title)}</a>, Wikipedia, CC BY-SA 4.0.</p>`);
    }
    if (b.hasAttribute("data-clear")) { area.value = ""; typed[id] = ""; out.innerHTML = ""; err.textContent = ""; }
    if (b.hasAttribute("data-copy") && last) { await navigator.clipboard.writeText(last.copy); b.textContent = "Copied"; }
    if (b.hasAttribute("data-save") && last) {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([last.file], {type: "text/plain;charset=utf-8"}));
      a.download = last.name; a.click(); URL.revokeObjectURL(a.href);
    }
  };
}

const VIEWS = {
  home(main) {
    const s = results.spelling, t = results.tokenization;
    main.innerHTML = head("Text tools for Afaan Oromoo", "Meeshaalee barreeffama Afaan Oromoo",
      "Clean, split, analyse and check Afaan Oromoo text written in Qubee. Everything runs in your browser.") +
      `<div class="grid">${corpus ? stat(corpus.report.records.toLocaleString(), "licensed articles in the corpus") +
        stat(corpus.report.words.toLocaleString(), "words collected") : ""}
      ${t ? stat(t.words_with_hudhaa_percent + "%", "of words carry hudhaa ( ' ), which a naive \\w+ tokenizer splits") : ""}
      ${results.context ? stat((100 * results.context.systems.context.real_word_errors.detection_recall).toFixed(0) + "%", "of length mistakes that form another word are caught by reading the neighbouring words") : ""}</div>
      <div class="card"><h2>Why long and double letters</h2>
      <p>In Qubee, a long vowel or a doubled consonant can change the meaning: <b lang="om">lafa</b> (earth) and
      <b lang="om">laafaa</b> (soft). A spell checker that treats these as small typos can push a writer to the wrong word.
      OromoNLP's checker compares only words that differ in letter length, and uses the neighbouring words to choose.</p>
      <div class="row"><a href="#spelling"><button>Try the spelling helper</button></a>
      <a href="#practice"><button>Practise with real sentences</button></a> <a href="#experiments"><button class="quiet">See the measured results</button></a></div></div>`;
    main.onclick = null;
  },
  process(main) {
    main.innerHTML = head("Text processor", "Qulqulleessuu barreeffamaa",
      "Applies documented normalization rules and keeps hudhaa, punctuation and spelling.") +
      inputBox("in-process", opt("quotes", "Straighten curly quotes")) + `<div id="out"></div>`;
    tool(main, "in-process", (text, out) => {
      const r = call("process", text, $("#quotes").checked);
      out.innerHTML = `<div class="grid"><div class="card"><h3>Original</h3><div class="output">${esc(text)}</div></div>
        <div class="card"><h3>Processed</h3><div class="output">${esc(r.text)}</div></div></div>
        <div class="card"><h3>What changed</h3>${r.changes.length ?
          table(["Rule","What it does","Times"], r.changes.map(c => [c.rule, esc(c.description), c.count])) : "<p>Nothing needed changing.</p>"}
        <h3>Possibly malformed text</h3>${r.issues.length ?
          table(["Problem","Where"], r.issues.map(i => [esc(i.kind), esc(i.excerpt)])) : "<p>None found by the current checks.</p>"}</div>` + exportRow();
      return {copy: r.text, file: r.text, name: "oromonlp-clean.txt"};
    });
  },
  tokenize(main) {
    main.innerHTML = head("Tokenizer", "Himootaa fi jechoota adda baasuu",
      "Splits sentences and words. Hudhaa stays inside the word; titles and initials do not end a sentence.") +
      inputBox("in-tok", opt("lower","Lowercase") + opt("punct","Keep punctuation", true) + opt("hyph","Split hyphens")) +
      `<div id="out"></div>`;
    tool(main, "in-tok", (text, out) => {
      const r = call("split_text", text, $("#lower").checked, $("#punct").checked, $("#hyph").checked);
      out.innerHTML = `<div class="card"><h3>${r.sentences.length} sentence(s)</h3><ol>${r.sentences.map(s => `<li>${esc(s)}</li>`).join("")}</ol>
        <h3>${r.tokens.length} token(s)</h3>${r.tokens.map(t => `<span class="chip ${t.kind}" title="${t.kind}">${esc(t.text)}</span>`).join("")}</div>` + exportRow();
      const csv = "token,type\n" + r.tokens.map(t => `"${t.text.replace(/"/g,'""')}",${t.kind}`).join("\n");
      return {copy: r.tokens.map(t => t.text).join("\n"), file: "\ufeff" + csv, name: "oromonlp-tokens.csv"};
    });
  },
  analyze(main) {
    main.innerHTML = head("Text analyzer", "Xiinxala barreeffamaa",
      "Statistics computed from your text. Add a second text to compare them.") +
      inputBox("in-an", opt("stop","Hide common function words (draft list)")) +
      `<label for="other"><b>Second text (optional)</b></label><textarea id="other" style="min-height:80px">${esc(typed.other || "")}</textarea><div id="out"></div>`;
    tool(main, "in-an", (text, out) => {
      typed.other = $("#other").value;
      const r = call("statistics", text, typed.other, $("#stop").checked), s = r.stats, c = r.comparison;
      out.innerHTML = `<div class="grid">${stat(s.words,"words")}${stat(s.unique_words,"unique words")}${stat(s.sentences,"sentences")}
        ${stat(s.average_sentence_length,"words per sentence")}${stat(s.type_token_ratio,"type-token ratio")}${stat(s.words_with_hudhaa,"words with hudhaa")}</div>
        <div class="grid" style="margin-top:12px"><div class="card"><h3>Most frequent words</h3>${bars(s.top_words)}</div>
        <div class="card"><h3>Characters</h3>${bars(s.character_distribution.slice(0,20))}</div>
        <div class="card"><h3>Word lengths</h3>${bars(s.word_lengths)}</div></div>` +
        (c ? `<div class="card"><h3>Comparison</h3><p>${c.shared_words} shared words; Jaccard similarity ${c.jaccard_similarity}.</p>
          ${table(["","First","Second"], [["Words",c.first.words,c.second.words],["Unique",c.first.unique_words,c.second.unique_words],
          ["Words per sentence",c.first.average_sentence_length,c.second.average_sentence_length],
          ["Used relatively more",esc(c.more_in_first.join(", ")),esc(c.more_in_second.join(", "))]])}</div>` : "") + exportRow();
      const json = JSON.stringify(r, null, 2);
      return {copy: json, file: json, name: "oromonlp-statistics.json"};
    });
  },
  spelling(main) {
    main.innerHTML = head("Long vowel and double consonant helper", "Sagalee dheeraa fi jabaa sakatta\u2019uu",
      "Red: a longer or shorter form of this word fits its neighbours much better. Yellow (optional): other forms exist. Select a word to see why.") +
      `<p class="note">These are suggestions from word pairs in Wikipedia, not grammar rules, and speaker review is in progress.
      The checker looks only at long vowels and doubled consonants, using one word on each side.</p>` +
      inputBox("in-sp", opt("twins", "Also highlight words that have a longer or shorter twin")) +
      `<p>The example has two deliberate mistakes: <b>barnota</b> for <b>barnoota</b>, and <b>lafaa</b> (a real word) where <b>lafa</b> belongs.</p><div id="out"></div>`;
    tool(main, "in-sp", (text, out) => {
      const r = call("spelling", text);
      const marked = r.segments.map((s, i) => s.status === "likely_error" || (s.status === "both_forms" && $("#twins").checked)
        ? `<mark class="${s.status}" tabindex="0" data-i="${i}">${esc(s.text)}</mark>` : esc(s.text)).join("");
      const flagged = r.segments.filter(s => s.status === "likely_error");
      out.innerHTML = `<div class="card output">${marked}</div><div class="card" id="why">${flagged.length} likely mistake(s). Select a highlighted word.</div>` + exportRow();
      const show = el => {
        if (!el.dataset.i) return;
        const s = r.segments[el.dataset.i];
        $("#why").innerHTML = `<b>${esc(s.text)}</b> appears ${s.count} time(s) in the word list. ` +
          (s.status === "likely_error" ? "Did you mean one of these?" : "Other attested forms differ only in letter length:") +
          table(["Form","Times seen"], s.alternatives.map(a => [esc(a[0]), a[1]]));
      };
      out.onclick = ev => show(ev.target);
      out.onkeydown = ev => { if (ev.key === "Enter") show(ev.target); };
      const report = flagged.map(s => `${s.text} -> ${s.alternatives[0][0]}`).join("\n") || "No likely mistakes found.";
      return {copy: report, file: report, name: "oromonlp-spelling.txt"};
    });
  },
  async practice(main) {
    main.innerHTML = head("Practice: long and double letters", "Shaakala sagalee dheeraa fi jabaa",
      "Choose the form that completes a real sentence.") +
      `<p class="note">The answer is what the Wikipedia writer used. It has not been checked by a teacher, so question it.</p>
      <div class="row"><label class="opt">Practise <select id="kind"><option value="inside">inside the word (adda / aadaa)</option>
      <option value="ending">the last vowel (grammar endings)</option></select></label><span id="score"></span></div><div id="out" aria-live="polite"></div>`;
    let all;
    try { all = await getJSON("data/practice.json"); } catch (e) { $("#out").textContent = e.message; return; }
    if (location.hash !== "#practice") return;
    let right = 0, asked = 0, order = [], current = null;
    const next = () => {
      const kind = $("#kind").value;
      if (!order.length) order = all.filter(q => q.kind === kind).sort(() => Math.random() - 0.5);
      current = order.pop();
      $("#out").innerHTML = `<div class="card"><p lang="om" style="font-size:1.15rem">${esc(current.before)}<b> _____ </b>${esc(current.after)}</p>
        <div class="row">${current.options.map(o => `<button class="quiet" data-choice="${esc(o)}">${esc(o)}</button>`).join("")}</div>
        <p id="feedback"></p></div>`;
    };
    $("#kind").onchange = () => { order = []; next(); };
    main.onclick = ev => {
      const b = ev.target.closest("button");
      if (!b) return;
      if (b.hasAttribute("data-next")) return next();
      if (!b.dataset.choice) return;
      const good = b.dataset.choice === current.answer;
      asked++; right += good;
      $("#score").textContent = `Score: ${right} of ${asked}`;
      document.querySelectorAll("[data-choice]").forEach(x => x.disabled = true);
      $("#feedback").innerHTML = `${good ? "✔ Same as the writer." : "✘ The writer used <b>" + esc(current.answer) + "</b>."}
        Source: <a href="${current.url}">${esc(current.title)}</a> (CC BY-SA 4.0) <button data-next>Next</button>`;
    };
    next();
  },
  translation(main) {
    main.innerHTML = head("Translation check", "Hiikkaa sakatta\u2019uu",
      "Paste English text and a machine translation into Afaan Oromoo. The check lists surface problems to look at.") +
      `<p class="note">It cannot judge meaning. No findings does not mean the translation is right.</p>
      <label for="src"><b>English text</b></label><textarea id="src" style="min-height:90px">${esc(typed.src || "")}</textarea>
      <label for="tgt"><b>Afaan Oromoo translation</b></label><textarea id="tgt" style="min-height:90px">${esc(typed.tgt || "")}</textarea>
      <div class="row"><button data-run ${api ? "" : "disabled"}>Run</button><button class="quiet" data-demo>Example text</button>
      <button class="quiet" data-clear>Clear</button></div><p class="error" id="err" role="alert"></p><div id="out"></div>`;
    main.onclick = ev => {
      const b = ev.target.closest("button");
      if (!b) return;
      if (b.hasAttribute("data-demo")) {
        $("#src").value = "The school opened in 1995 and now teaches 800 students.";
        $("#tgt").value = "Manni barumsaa kun bara 1995 baname, amma students 80 barsiisa barsiisa barsiisa.";
      }
      if (b.hasAttribute("data-clear")) { $("#src").value = ""; $("#tgt").value = ""; $("#out").innerHTML = ""; }
      typed.src = $("#src").value; typed.tgt = $("#tgt").value; $("#err").textContent = "";
      if (!(b.hasAttribute("data-run") || b.hasAttribute("data-demo")) || !api) return;
      try {
        const r = call("translation", typed.src, typed.tgt);
        $("#out").innerHTML = `<div class="card">${r.findings.length ?
          table(["Problem found","Detail"], r.findings.map(f => [esc(f.kind), esc(f.detail)])) :
          "<p>No surface problems found. Read it carefully anyway.</p>"}</div>`;
      } catch (e) { $("#out").innerHTML = ""; $("#err").textContent = e.message; }
    };
  },
  language(main) {
    main.innerHTML = head("Language identification", "Afaan adda baasuu",
      "A character n-gram Naive Bayes model that chooses among Afaan Oromoo, Somali, Amharic and English only.") +
      inputBox("in-lang") + `<div id="out"></div>`;
    tool(main, "in-lang", (text, out) => {
      const names = {om:"Afaan Oromoo", so:"Somali", am:"Amharic", en:"English"};
      const p = call("identify", text);
      const rows = Object.entries(p).sort((a, b) => b[1] - a[1]);
      if (!rows.length) throw new Error("The text has no letters to identify.");
      out.innerHTML = `<div class="card"><h3>Best match: ${names[rows[0][0]]}</h3>${bars(rows.map(([k, v]) => [names[k], +(100*v).toFixed(1)]))}
        <p>Scores are relative among these four languages. Text in any other language is still forced into one of them.</p></div>` + exportRow();
      const json = JSON.stringify(p);
      return {copy: json, file: json, name: "oromonlp-language.json"};
    });
  },
  dataset(main) {
    if (!corpus) { main.innerHTML = "<p>Loading…</p>"; return; }
    const r = corpus.report;
    main.innerHTML = head("Dataset explorer", "Kuusaa barreeffamaa",
      `Afaan Oromoo Wikipedia, collected ${esc(corpus.summary.collected_on)} through the official API. License: CC BY-SA 4.0.`) +
      `<div class="grid">${stat(r.records.toLocaleString(),"articles")}${stat(r.words.toLocaleString(),"words")}
      ${stat(r.median_words_per_record,"median words per article")}${stat(corpus.summary.excluded.not_oromo,"pages excluded as not Oromo")}</div>
      <p class="note">Limits: one source and one register (encyclopedia); not reviewed by speakers; contains spelling mistakes and some mixed-language passages.</p>
      <p><a href="${REPO}/blob/main/data/corpus/om_wikipedia.jsonl">Full JSONL file</a> · <a href="${REPO}/blob/main/docs/dataset_documentation.md">Documentation</a></p>
      <input type="search" id="q" placeholder="Search article titles" aria-label="Search article titles"><div id="list"></div>`;
    const list = () => {
      const q = $("#q").value.toLowerCase();
      const found = corpus.records.filter(x => x.title.toLowerCase().includes(q));
      $("#list").innerHTML = `<p>${found.length} article(s); showing up to 25.</p>` + found.slice(0, 25).map(x =>
        `<div class="card"><b><a href="${x.url}">${esc(x.title)}</a></b> · ${x.words} words · revised ${x.revised}<br>${esc(x.excerpt)}…</div>`).join("");
    };
    $("#q").oninput = list; main.onclick = null; list();
  },
  experiments(main) {
    const {spelling: s, tokenization: t, langid: l, topic: p, human_review: h} = results;
    let html = head("Experiments", "Yaaliiwwan", "Every number on this page is read from the result files written by the experiment scripts.");
    const c = results.context;
    if (c) {
      const names = {frequency: "Word counts only", context: "Neighbouring words (used in this demo)", combined: "Both rules"};
      html += `<div class="card"><h2>Main result: reading the neighbouring words</h2><p>${c.cases.toLocaleString()} synthetic errors in held-out articles.</p>` +
        table(["System","Errors detected","False alarms","Right word suggested","Errors that form another word"],
          Object.entries(c.systems).map(([k, v]) => [names[k], pct(v.all.detection_recall), pct(v.all.false_alarm_rate),
            pct(v.all.correct_suggestion_rate), pct(v.real_word_errors.detection_recall)])) +
        `<p>Neighbouring words against word counts, 95% interval of the difference: detection
          ${c.primary_minus_frequency_95ci.detection_recall.map(pct).join(" to ")}, false alarms
          ${c.primary_minus_frequency_95ci.false_alarm_rate.map(pct).join(" to ")}.</p><h3>By kind of error (share detected)</h3>` +
        table(["Error","Cases","Word counts","Neighbouring words"], Object.entries(c.by_error_type).filter(([, v]) => v.cases >= 30)
          .map(([k, v]) => [k, v.cases, pct(v.frequency), pct(v.context)])) +
        `<h3>News text the model never saw</h3>` + table(["System","Errors detected","False alarms"],
          ["frequency","context"].map(k => [names[k], pct(c.news_domain[k].detection_recall), pct(c.news_domain[k].false_alarm_rate)])) +
        `<h3>More text helps</h3>` + table(["Training words","Detected","False alarms"], c.learning_curve.map(v =>
          [v.running_words.toLocaleString(), pct(v.context.detection_recall), pct(v.context.false_alarm_rate)])) +
        `<p>The smaller model in this browser demo detects ${pct(c.demo_model.detection_recall)} with ${pct(c.demo_model.false_alarm_rate)} false alarms.</p></div>`;
    }
    if (s) {
      const names = {length_contrast: "Length-contrast (ours)", edit_distance_1: "Edit distance 1 (baseline)"};
      html += `<div class="card"><h2>1. Spelling: synthetic length errors</h2>
        <p>${s.systems.length_contrast.test.cases.toLocaleString()} words from held-out articles; word list of ${s.lexicon_words.toLocaleString()} words from training articles.</p>` +
        table(["System","Errors detected","False alarms","F1","Right word suggested"], Object.entries(s.systems).map(([k, v]) =>
          [names[k], pct(v.test.detection_recall), pct(v.test.false_alarm_rate), v.test.f1.toFixed(3), pct(v.test.correct_suggestion_rate)])) +
        `<p>${s.percent_of_injected_errors_that_are_attested_words}% of the injected mistakes are themselves attested words. Word lists cannot settle these; context is needed.</p>
        <p class="note">Errors were created by the script, not written by people. Real writers may err differently.</p></div>`;
    }
    if (h && h["spelling_review.csv"].rows_judged) {
      const v = h["spelling_review.csv"];
      html += `<div class="card"><h2>Speaker review of flagged words</h2><p>${v.reviewers} reviewer(s), ${v.rows_judged} words:
        ${v.percent_majority_error}% judged real errors.</p></div>`;
    }
    if (p) html += `<div class="card"><h2>2. News topic classification</h2><p>MasakhaNEWS, ${p.sizes.train} training, ${p.sizes.dev} dev, ${p.sizes.test} test articles.</p>` +
      table(["Model","Accuracy","95% interval","Macro precision","Macro recall","Macro F1"], Object.entries(p.models).map(([k, m]) =>
        [k.replace(/_/g, " "), pct(m.accuracy), m.accuracy_95_ci.map(pct).join(" – "), pct(m.macro_precision), pct(m.macro_recall), m.macro_f1.toFixed(3)])) +
      (() => { const [name, m] = Object.entries(p.models).sort((a, b) => b[1].macro_f1 - a[1].macro_f1)[0];
        return `<h3>Confusion matrix: ${name.replace(/_/g, " ")}</h3>` +
          table(["true \\ predicted", ...m.labels], m.confusion_matrix.map((row, i) => [`<b>${m.labels[i]}</b>`, ...row])); })() + `</div>`;
    if (l) html += `<div class="card"><h2>3. Language identification (om, so, am, en)</h2>` +
      table(["Snippet length (characters)","Naive Bayes","Logistic regression"], Object.entries(l.by_snippet_length).map(([n, v]) =>
        [n, pct(v.naive_bayes.accuracy), pct(v.logistic_regression.accuracy)])) +
      `<p>The model in this demo is a smaller version: ${pct(l.demo_model_accuracy_20_chars)} on 20-character snippets.</p></div>`;
    if (t) html += `<div class="card"><h2>4. What tokenization choices affect</h2>` + table(["Measure","Value"],
      [["Words in the corpus", t.words.toLocaleString()], ["Unique words", t.unique_words.toLocaleString()],
       ["Words containing hudhaa", `${t.words_with_hudhaa.toLocaleString()} (${t.words_with_hudhaa_percent}%)`],
       ["Whitespace chunks with punctuation attached", t.whitespace_split_punctuation_attached_percent + "%"]]) +
      `<p>This counts differences; it is not a tokenizer accuracy score. Accuracy needs the speaker review.</p></div>`;
    main.innerHTML = html; main.onclick = null;
  },
  research(main) {
    main.innerHTML = head("Research", "Qorannoo", "Questions, method, limits and next steps.") +
      `<div class="card"><h3>Questions</h3><ol><li>How often do Afaan Oromoo words differ only in vowel length or consonant doubling?</li>
      <li>Does restricting suggestions to length variants reduce false alarms compared with edit distance?</li>
      <li>How much do the neighbouring words add to word counts?</li>
      <li>How well do simple models classify Afaan Oromoo news and separate it from related languages?</li></ol>
      <h3>Method</h3><p>Articles are split by document before any experiment, settings are chosen on a development split, and the test split is used for reporting.</p>
      <h3>Limitations</h3><ul><li>One encyclopedic source; no dialect information.</li><li>Spelling errors in the evaluation are synthetic.</li>
      <li>The context model sees only one word on each side.</li><li>The translation check cannot judge meaning.</li><li>Lists of abbreviations and function words are drafts awaiting review.</li></ul>
      <h3>Future research (not built)</h3><p>Morphology, lemmatization, part-of-speech tagging, named entity recognition, longer-range context models and parallel Oromo–English data.</p>
      <h3>Related work</h3><p>Afaan Oromo spell checkers, stemmers and tokenizers existed before this project.
      <a href="${REPO}/blob/main/docs/research_report.md">Read the report and references</a>.</p></div>`;
    main.onclick = null;
  },
  docs(main) {
    main.innerHTML = head("Documentation", "Qajeelfama", "Install the library and reproduce the results.") +
      `<div class="card"><pre class="output">git clone ${REPO}
cd oromonlp
pip install -e ".[dev,experiments]"
pytest
python scripts/get_masakhanews.py
python experiments/run_all.py</pre>
      <h3>In Python</h3><pre class="output">from oromonlp import normalize, sentences, words, analyze
text = normalize("Har\u2019a  barnoota eegalle.").text
print(sentences(text), words(text), analyze(text)["words"])</pre>
      <p><a href="${REPO}/blob/main/docs/user_guide.md">User guide</a> · <a href="${REPO}/blob/main/docs/architecture.md">Architecture</a> ·
      <a href="${REPO}/blob/main/docs/methodology.md">Methodology</a></p></div>`;
    main.onclick = null;
  },
  about(main) {
    main.innerHTML = head("About", "Waa\u2019ee", "") +
      `<div class="card"><p>OromoNLP is built by <b>Tulu Wario Kimo</b>. Afaan Oromoo is my home language. I come from a rural farming
      community in Oromia, where educational resources and internet access were limited, and I started Warkim STEAM Squad to help
      younger students with mathematics, English and examination preparation.</p>
      <p>Two problems led to this project: students confusing long vowels and doubled consonants when they write, and translation
      tools that handle Afaan Oromoo badly.</p>
      <h3>Acknowledgments</h3><p>Afaan Oromo Wikipedia contributors; the Masakhane community for MasakhaNEWS; the Pyodide project.</p></div>`;
    main.onclick = null;
  }
};

function render() {
  const id = location.hash.slice(1) in VIEWS ? location.hash.slice(1) : "home";
  document.querySelectorAll("nav a").forEach(a => a.toggleAttribute("aria-current", false));
  $(`nav a[href="#${id}"]`).setAttribute("aria-current", "page");
  VIEWS[id]($("#main"));
  window.scrollTo(0, 0);
}
boot();
