/* Local-only hypothetical labour scenario calculator. No network or storage. */
(function (root) {
  "use strict";
  const currencies = new Set(["INR", "USD", "CAD", "GBP", "AUD", "CNY", "JPY", "EUR"]);
  function number(raw, maximum, integer = false) {
    const value = String(raw).trim();
    if (!/^\d+(?:\.\d{1,2})?$/.test(value)) return null;
    const n = Number(value);
    if (!Number.isFinite(n) || n < 0 || n > maximum || (integer && !Number.isInteger(n))) return null;
    return n;
  }
  function estimate({ count, current, observed, hourly, currency }) {
    const volume = number(count, 100000, true);
    const before = number(current, 1440);
    const after = number(observed, 1440);
    const hasCost = String(hourly).trim() !== "";
    const rate = hasCost ? number(hourly, 100000) : null;
    if (volume === null || volume < 1 || before === null || after === null ||
        (hasCost && rate === null) || !currencies.has(currency)) {
      return { error: "Enter a whole monthly volume from 1 to 100,000; minutes from 0 to 1,440; and, if used, an hourly cost from 0 to 100,000. Use at most two decimal places." };
    }
    const hours = volume * (before - after) / 60;
    return { hours, equivalent: rate === null ? null : hours * rate, currency };
  }
  function round(n) {
    return new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(Math.abs(n));
  }
  function resultText(v) {
    if (v.error) return v.error;
    let result = v.hours > 0 ? round(v.hours) + " hours/month less time" :
      v.hours < 0 ? round(v.hours) + " hours/month additional time" : "No monthly time difference";
    if (v.equivalent !== null) {
      const amount = new Intl.NumberFormat("en-US", {style:"currency",currency:v.currency, maximumFractionDigits:2}).format(Math.abs(v.equivalent));
      result += "\n" + (v.equivalent < 0 ? "Additional labour-time equivalent: " : "Labour-time equivalent: ") + amount + "/month.";
    }
    return result + "\nHypothetical only. Not a quote, measured saving or return on investment.";
  }
  function initialize(panel) {
    const fields = ["count", "current", "observed", "hourly", "currency"];
    const inputs = Object.fromEntries(fields.map(key => [key, panel.querySelector('[data-field="' + key + '"]')]));
    const output = panel.querySelector("[data-result]");
    function calculate() {
      const values = Object.fromEntries(fields.map(key => [key, inputs[key].value]));
      output.textContent = resultText(estimate(values));
    }
    panel.querySelector('[data-action="calculate"]').addEventListener("click", calculate);
    panel.querySelector('[data-action="example"]').addEventListener("click", () => {
      const values = panel.dataset.example.split(",");
      for (let i = 0; i < 3; i++) inputs[fields[i]].value = values[i];
      inputs.hourly.value = "";
      calculate();
    });
    panel.querySelector('[data-action="clear"]').addEventListener("click", () => {
      for (const key of fields.slice(0, 4)) inputs[key].value = "";
      inputs.currency.value = "INR";
      output.textContent = "Cleared. Enter hypothetical values to compare.";
    });
    for (const key of fields) inputs[key].addEventListener("input", () => {
      output.textContent = "Inputs changed. Calculate again to compare.";
    });
  }
  if (typeof module === "object" && module.exports) module.exports = { estimate, resultText, initialize };
  if (root && root.document) root.document.querySelectorAll("[data-pilot-estimator]").forEach(initialize);
})(typeof window === "undefined" ? null : window);
