const presets = {
  software: {
    low: {clients: 3, contract: 120, service: 15, cost: 60, fixed: 350},
    high: {clients: 8, contract: 180, service: 25, cost: 35, fixed: 300}
  },
  vpp: {
    low: {signed: 25, availability: 45, calls: 20, hours: 2, performance: 70, price: 1, arbitrage: 10, share: 45, opex: 65, capex: 200},
    high: {signed: 25, availability: 80, calls: 60, hours: 2.5, performance: 92, price: 1.8, arbitrage: 60, share: 60, opex: 55, capex: 200}
  }
};

function softwareResult(p) {
  const build = p.clients * p.contract;
  const recurring = p.clients * p.service;
  const margin = p.contract * (1 - p.cost / 100) + p.service;
  return {
    revenue: build + recurring, profit: build + recurring - build * p.cost / 100 - p.fixed,
    recurring, breakEven: p.fixed === 0 ? 0 : margin > 0 ? Math.ceil(p.fixed / margin) : null
  };
}

function vppResult(p) {
  const capacity = p.signed * p.availability / 100;
  const response = capacity * p.calls * p.hours * p.performance / 100 * p.price / 10;
  const profit = (response + p.arbitrage) * p.share / 100 - p.opex;
  return {capacity, response, profit, payback: profit > 0 ? p.capex / profit : null};
}

const formatNumber = new Intl.NumberFormat("zh-CN", {maximumFractionDigits: 2});
const outputUnits = {breakEven: "家", capacity: "MW", payback: "年"};

function resultText(key, value) {
  return value === null ? (key === "payback" ? "无法回收" : "无法平衡")
    : `${formatNumber.format(value)} ${outputUnits[key] || "万元"}`;
}

function renderSensitivity(target, model, params, calculate) {
  const input = model === "software" ? "clients" : "calls";
  const step = model === "software" ? 1 : 10;
  const low = model === "software" ? 1 : 0;
  const high = model === "software" ? 40 : 180;
  const samples = [...new Set([-2, -1, 0, 1, 2].map(offset =>
    Math.max(low, Math.min(high, params[input] + offset * step))
  ))];
  const profits = samples.map(value => calculate({...params, [input]: value}).profit);
  const max = Math.max(1, ...profits.map(Math.abs));
  target.replaceChildren(...samples.map((value, index) => {
    const profit = profits[index];
    const row = document.createElement("div");
    row.className = "sensitivity-row";
    const name = document.createElement("span");
    const current = value === params[input];
    name.textContent = `${value} ${model === "software" ? "家" : "次"}`;
    if (current) {
      const marker = document.createElement("small");
      marker.className = "sensitivity-current";
      marker.textContent = "当前假设";
      name.append(marker);
    }
    const plot = document.createElement("span");
    plot.className = "sensitivity-plot";
    plot.setAttribute("aria-hidden", "true");
    const bar = document.createElement("i");
    bar.dataset.negative = String(profit < 0);
    bar.dataset.current = String(current);
    bar.style.width = `${Math.abs(profit) / max * 50}%`;
    plot.append(bar);
    const amount = document.createElement("strong");
    amount.textContent = formatNumber.format(profit);
    row.append(name, plot, amount);
    return row;
  }));
}

function fieldError(field) {
  const {validity, min, max, step, dataset} = field;
  const {label, unit} = dataset;
  if (validity.badInput || validity.valueMissing) return `请输入${label}（${unit}）。`;
  if (validity.rangeUnderflow || validity.rangeOverflow) return `${label}请输入 ${min}–${max} ${unit}。`;
  if (validity.stepMismatch) return `${label}请输入从 ${min} 开始、间隔为 ${step} ${unit}的数值。`;
  return "";
}

function wireSimulator(form) {
  const model = form.dataset.model;
  const calculate = model === "software" ? softwareResult : vppResult;
  const fields = [...form.querySelectorAll("input[type=number]")];
  const buttons = [...form.querySelectorAll("[data-scenario]")];
  const outputs = [...form.querySelectorAll("[data-result]")];
  const chart = form.querySelector("[data-sensitivity]");
  const exportButton = form.querySelector("[data-export]");
  const message = form.querySelector("[data-calc-message]");
  const status = form.querySelector("[data-calc-status]");
  const results = form.querySelector(".calc-results");
  const figure = chart.closest("figure");
  const chartNote = form.querySelector("[data-sensitivity-note]");
  const announce = text => {
    if (status.textContent !== text) status.textContent = text;
  };

  const update = (scenario, notify = true) => {
    const errors = [];
    fields.forEach(field => {
      const error = fieldError(field);
      const detail = form.querySelector(`#${field.getAttribute("aria-describedby")}`);
      if (error) {
        field.setAttribute("aria-invalid", "true");
        errors.push(error);
      } else {
        field.removeAttribute("aria-invalid");
      }
      if (detail.textContent !== error) detail.textContent = error;
      detail.hidden = !error;
    });
    const valid = !errors.length;
    buttons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.scenario === scenario)));
    exportButton.disabled = !valid;
    results.hidden = !valid;
    figure.hidden = !valid;
    message.hidden = valid;
    const parameters = Object.fromEntries(fields.map(field => [field.name, field.valueAsNumber]));
    if (!valid) {
      message.textContent = "修正标出的参数后即可查看测算结果。";
      if (notify) announce(errors[0]);
      return {parameters, result: {}};
    }

    const result = calculate(parameters);
    outputs.forEach(output => {
      const key = output.dataset.result;
      output.value = resultText(key, result[key]);
    });
    renderSensitivity(chart, model, parameters, calculate);
    const assumption = model === "software" ? `新增 ${parameters.clients} 家客户` : `年度调用 ${parameters.calls} 次`;
    const payoff = model === "software"
      ? `盈亏平衡客户数 ${resultText("breakEven", result.breakEven)}`
      : `静态回收期 ${resultText("payback", result.payback)}`;
    chartNote.textContent = `当前假设 ${assumption}，年度收益 ${resultText("profit", result.profit)}，${payoff}。`;
    if (notify) announce(chartNote.textContent);
    return {parameters, result};
  };

  buttons.forEach(button => button.addEventListener("click", () => {
    const scenario = button.dataset.scenario;
    fields.forEach(field => { field.value = presets[model][scenario]?.[field.name] ?? field.defaultValue; });
    update(scenario);
  }));
  fields.forEach(field => field.addEventListener("input", () => update("")));
  form.addEventListener("submit", event => event.preventDefault());
  exportButton.addEventListener("click", () => {
    const {parameters, result} = update(buttons.find(button => button.getAttribute("aria-pressed") === "true")?.dataset.scenario, false);
    const rows = ["category,key,value", ...Object.entries(parameters).map(([key, value]) => `input,${key},${value}`),
      ...Object.entries(result).map(([key, value]) => `result,${key},${value ?? ""}`)];
    const url = URL.createObjectURL(new Blob(["\ufeff", rows.join("\n")], {type: "text/csv;charset=utf-8"}));
    const link = Object.assign(document.createElement("a"), {href: url, download: `scenario-${model}.csv`});
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  update("base", false);
}

if (typeof document !== "undefined") {
  const models = [...document.querySelectorAll("form[data-model]")];
  const switches = [...document.querySelectorAll("[data-simulator]")];
  models.forEach(wireSimulator);
  switches.forEach(button => button.addEventListener("click", () => {
    models.forEach(model => { model.hidden = model.dataset.model !== button.dataset.simulator; });
    switches.forEach(item => item.setAttribute("aria-pressed", String(item === button)));
  }));
}
if (typeof module !== "undefined") module.exports = {softwareResult, vppResult};
