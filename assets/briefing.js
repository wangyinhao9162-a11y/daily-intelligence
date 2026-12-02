const theme = document.querySelector("[data-theme-toggle]");
if (theme) {
  const apply = dark => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    theme.textContent = dark ? "浅色" : "深色";
    theme.setAttribute("aria-pressed", String(dark));
  };
  let saved;
  try { saved = localStorage.getItem("briefing-theme"); } catch {}
  apply(saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  theme.addEventListener("click", () => {
    const dark = theme.getAttribute("aria-pressed") !== "true";
    apply(dark);
    try { localStorage.setItem("briefing-theme", dark ? "dark" : "light"); } catch {}
  });
}

function bindFilter(selector, onChange) {
  const buttons = [...document.querySelectorAll(selector)];
  buttons.forEach(button => button.addEventListener("click", () => {
    buttons.forEach(item => item.setAttribute("aria-pressed", String(item === button)));
    onChange(button);
  }));
}

bindFilter("[data-mode]", button => {
  const level = Number(button.dataset.mode);
  document.querySelectorAll("[data-level]").forEach(section => {
    section.hidden = Number(section.dataset.level) > level;
  });
});
document.querySelectorAll(".jumps a, .hero a[href^='#']").forEach(link => link.addEventListener("click", () => {
  const target = document.getElementById(link.hash.slice(1));
  if (target?.closest("[data-level]")?.hidden) document.querySelector("[data-mode='3']").click();
}));
bindFilter("[data-opportunity]", button => {
  const filter = button.dataset.opportunity;
  let visible = 0;
  document.querySelectorAll("[data-tier]").forEach(card => {
    card.hidden = filter !== "all" && filter !== card.dataset.tier;
    if (!card.hidden) visible += 1;
  });
  document.getElementById("opportunity-empty").hidden = visible > 0;
});

const archive = document.getElementById("archive-search");
if (archive) {
  const tags = document.getElementById("archive-domain");
  const cards = document.querySelectorAll("[data-search]");
  const search = () => {
    const terms = archive.value.trim().toLowerCase().split(/\s+/);
    let visible = 0;
    cards.forEach(card => {
      card.hidden = !terms.every(term => card.dataset.search.includes(term)) ||
        Boolean(tags.value && !card.dataset.domains.split(" ").includes(tags.value));
      if (!card.hidden) visible += 1;
    });
    document.getElementById("archive-results").textContent = visible ? `显示 ${visible} 期` : "未找到匹配简报";
  };
  archive.addEventListener("input", search);
  tags.addEventListener("change", search);
}

const publication = document.querySelector("[data-edition]");
if (publication) {
  const shanghai = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23"
  }).format(new Date());
  const [date, time] = shanghai.split(" ");
  if (date > publication.dataset.edition) {
    publication.textContent = time < publication.dataset.schedule
      ? "今日尚未到计划触发时间，当前显示最近一期。"
      : time < publication.dataset.recovery
        ? "今日简报尚未上线，可能正在排队、生成或部署。"
        : "今日简报尚未上线，当前显示最近一期。";
  }
}
document.querySelector("[data-print]")?.addEventListener("click", () => window.print());
