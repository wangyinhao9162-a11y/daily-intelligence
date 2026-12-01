/**
 * 每日产业情报系统 V4.1 - 可复用专业可视化组件库
 * 支持：ECharts 响应式管理、SVG 放大与导出、生命周期进度条渲染
 */
window.VizLib = (function () {
  const instances = new Map();

  function registerChart(domId, optionBuilder) {
    const el = document.getElementById(domId);
    if (!el || typeof echarts === 'undefined') return null;
    if (el.clientWidth === 0) el.style.width = '100%';
    let chart = instances.get(domId);
    if (!chart) {
      chart = echarts.init(el);
      instances.set(domId, chart);
      if (typeof ResizeObserver !== 'undefined') {
        new ResizeObserver(() => chart.resize()).observe(el);
      }
    }
    chart.setOption(optionBuilder(), true);
    return chart;
  }

  function resizeAll() {
    instances.forEach((chart) => chart.resize());
  }

  function renderLifecycleBar(currentStepIndex) {
    const steps = ['线索发现', '建设规划', '项目立项', '招标采购', '中标公示', '项目实施', '投运验收'];
    return `<div class="lc-bar">${steps.map((s, i) => {
      const cls = i < currentStepIndex ? 'lc-done' : (i === currentStepIndex ? 'lc-curr' : 'lc-todo');
      return `<div class="lc-step ${cls}"><span class="lc-dot"></span><span class="lc-lbl">${s}</span></div>`;
    }).join('')}</div>`;
  }

  return { registerChart, resizeAll, renderLifecycleBar };
})();
