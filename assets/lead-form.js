/* Newwave Pick — free 2027 1099 Quarterly Deadline Checklist email capture.
 *
 * One INSERT per submit to Supabase (public REST endpoint) using the project's
 * publishable key. That key is made to be public: row level security on
 * public.tax_tool_leads lets the anon role INSERT only — never SELECT, UPDATE or DELETE.
 * No network request is made until a visitor submits the form.
 */
(function () {
  "use strict";

  var SUPABASE_URL = "https://jlppjolcwvpmwcygbvoh.supabase.co";
  var SUPABASE_PUBLISHABLE_KEY = "sb_publishable_B50ozibgHYkZtTrzGnCK_g_9mI6vlVI";
  var LEAD_MAGNET = "2027-1099-quick-checklist";
  var EMAIL_RE = /^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$/;

  var cards = document.querySelectorAll("[data-lead-form]");

  Array.prototype.forEach.call(cards, function (card) {
    var form = card.querySelector("form.lead-form");
    if (!form) return;
    var input = form.querySelector('input[name="email"]');
    var honeypot = form.querySelector('input[name="company_website"]');
    var submit = form.querySelector("button[type=submit]");
    var errorBox = form.querySelector(".lead-error");
    var successBox = card.querySelector(".lead-success");
    var noteBox = card.querySelector("[data-lead-note]");
    var checklistLink = card.querySelector("[data-lead-checklist]");
    var sourcePage = (card.getAttribute("data-lead-source") || "unknown").slice(0, 120);
    var checklistHref = checklistLink ? checklistLink.getAttribute("href") : "checklist-free.html";
    var sending = false;

    function hideError() {
      if (!errorBox) return;
      errorBox.hidden = true;
      errorBox.textContent = "";
    }

    function showError(text, withChecklistLink) {
      if (!errorBox) return;
      errorBox.textContent = text;
      if (withChecklistLink) {
        errorBox.appendChild(document.createTextNode(" "));
        var a = document.createElement("a");
        a.href = checklistHref;
        a.textContent = "Open the free checklist";
        errorBox.appendChild(a);
        errorBox.appendChild(document.createTextNode("."));
      }
      errorBox.hidden = false;
    }

    function showSuccess(note) {
      hideError();
      form.hidden = true;
      if (noteBox) noteBox.textContent = note || "";
      if (successBox) successBox.hidden = false;
      if (successBox && successBox.scrollIntoView) {
        try { successBox.scrollIntoView({ block: "nearest" }); } catch (e) { /* older browsers */ }
      }
    }

    function setBusy(busy) {
      sending = busy;
      if (submit) {
        submit.disabled = busy;
        submit.textContent = busy ? "Sending…" : "Send Free Checklist";
      }
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (sending) return;
      hideError();

      // Honeypot: a real visitor never fills this hidden field. Pretend success and send nothing.
      if (honeypot && honeypot.value) {
        showSuccess("");
        return;
      }

      var email = (input && input.value ? input.value : "").trim().toLowerCase();
      if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
        showError("Please enter a valid email address, like you@example.com.");
        if (input) input.focus();
        return;
      }

      setBusy(true);
      fetch(SUPABASE_URL + "/rest/v1/tax_tool_leads", {
        method: "POST",
        headers: {
          "apikey": SUPABASE_PUBLISHABLE_KEY,
          "Authorization": "Bearer " + SUPABASE_PUBLISHABLE_KEY,
          "Content-Type": "application/json",
          "Prefer": "return=minimal"
        },
        body: JSON.stringify({
          email: email,
          source_page: sourcePage,
          lead_magnet: LEAD_MAGNET
        })
      }).then(function (res) {
        setBusy(false);
        if (res.status === 201 || res.status === 200 || res.status === 204) {
          showSuccess("");
        } else if (res.status === 409) {
          // Unique (email, lead_magnet): this address already asked for the checklist.
          showSuccess("You were already on the list — here is your checklist again.");
        } else if (res.status === 400) {
          showError("That email doesn't look right. Check it and try again.");
          if (input) input.focus();
        } else {
          showError("We couldn't save your email just now. Please try again in a moment — or", true);
        }
      }).catch(function () {
        setBusy(false);
        showError("We couldn't reach the server just now. Check your connection and try again — or", true);
      });
    });
  });
})();
