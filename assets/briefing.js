const theme = document.querySelector("[data-theme-toggle]");
if (theme) {
  const apply = dark => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    theme.setAttribute("aria-pressed", String(dark));
  };
  let saved;
  try { saved = localStorage.getItem("briefing-theme"); } catch {}
  const systemTheme = matchMedia("(prefers-color-scheme: dark)");
  apply(saved ? saved === "dark" : systemTheme.matches);
  systemTheme.addEventListener("change", event => {
    if (!saved) apply(event.matches);
  });
  theme.addEventListener("click", () => {
    const dark = theme.getAttribute("aria-pressed") !== "true";
    apply(dark);
    saved = dark ? "dark" : "light";
    try { localStorage.setItem("briefing-theme", saved); } catch {}
  });
}

function bindFilter(selector, onChange) {
  const buttons = [...document.querySelectorAll(selector)];
  buttons.forEach(button => button.addEventListener("click", () => {
    buttons.forEach(item => item.setAttribute("aria-pressed", String(item === button)));
    onChange(button);
  }));
}

const contents = document.querySelector(".contents");
if (contents) {
  const wide = matchMedia("(min-width: 691px)");
  const modeButtons = [...document.querySelectorAll("[data-mode]")];
  const sections = [...document.querySelectorAll("[data-level]")];
  const tocLinks = [...contents.querySelectorAll("nav a")];
  const actionLinks = [...document.querySelectorAll("[data-summary-label]")];
  const defaultLabels = actionLinks.map(link => link.textContent);
  const status = document.getElementById("reading-status");
  const setContentsLayout = () => { contents.open = wide.matches; };
  setContentsLayout();
  wide.addEventListener("change", setContentsLayout);

  function destination(hash) {
    return document.getElementById(hash.slice(1));
  }

  function updateMode(level, announcement) {
    modeButtons.forEach(button => button.setAttribute("aria-pressed", String(Number(button.dataset.mode) === level)));
    sections.forEach(section => { section.hidden = Number(section.dataset.level) > level; });
    tocLinks.forEach(link => { link.hidden = Boolean(destination(link.hash)?.hidden); });
    actionLinks.forEach((link, index) => {
      link.textContent = destination(link.hash)?.hidden ? link.dataset.summaryLabel : defaultLabels[index];
    });
    status.textContent = announcement;
  }

  function focusDestination(target) {
    const section = target.closest("[data-level]");
    if (!section) return;
    if (section.hidden) updateMode(3, "已切换到全文");
    tocLinks.forEach(link => {
      if (link.hash === "#" + section.id) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
    target.querySelector("h2[tabindex], h3[tabindex]")?.focus({preventScroll: true});
  }

  modeButtons.forEach(button => button.addEventListener("click", () => {
    const level = Number(button.dataset.mode);
    updateMode(level, level === 1 ? "已切换到摘要" : "已切换到全文");
  }));
  [...tocLinks, ...actionLinks].forEach(link => link.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const target = destination(link.hash);
    if (!target) return;
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(history.state, "", link.hash);
    if (!wide.matches && contents.contains(link)) contents.open = false;
    focusDestination(target);
    target.scrollIntoView();
  }));
  const followLocation = () => {
    const target = destination(location.hash);
    if (target) {
      const wasHidden = target.closest("[data-level]")?.hidden;
      focusDestination(target);
      if (wasHidden) target.scrollIntoView();
    } else {
      tocLinks.forEach(link => link.removeAttribute("aria-current"));
    }
  };
  window.addEventListener("hashchange", followLocation);
  followLocation();
}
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
  const reset = document.querySelector("[data-archive-reset]");
  const cards = document.querySelectorAll("[data-search]");
  const status = document.getElementById("archive-results");

  const search = (saveLocation = true) => {
    const query = archive.value.trim();
    const terms = query.toLowerCase().split(/\s+/);
    let visible = 0;
    cards.forEach(card => {
      card.hidden = !terms.every(term => card.dataset.search.includes(term)) ||
        Boolean(tags.value && !card.dataset.domains.split(" ").includes(tags.value));
      if (!card.hidden) visible += 1;
    });
    const message = visible ? `显示 ${visible} 期` : "未找到匹配简报。试试更短的关键词，或清除筛选。";
    if (status.textContent !== message) status.textContent = message;
    reset.disabled = !(archive.value || tags.value);
    if (saveLocation) {
      const url = new URL(location.href);
      for (const [key, value] of [["q", query], ["domain", tags.value]]) {
        if (value) url.searchParams.set(key, value);
        else url.searchParams.delete(key);
      }
      if (url.href !== location.href) history.replaceState(history.state, "", url);
    }
  };
  const readLocation = () => {
    const params = new URLSearchParams(location.search);
    archive.value = params.get("q") || "";
    tags.value = params.get("domain") || "";
    if (tags.selectedIndex < 0) tags.value = "";
    search(false);
  };
  archive.addEventListener("input", () => search());
  tags.addEventListener("change", () => search());
  archive.form.addEventListener("submit", event => {
    event.preventDefault();
    search();
  });
  reset.addEventListener("click", () => {
    archive.value = "";
    tags.value = "";
    archive.focus();
    search();
  });
  window.addEventListener("popstate", readLocation);
  readLocation();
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

// Apply the common navigation to older reports without rewriting their archives.
document.addEventListener('DOMContentLoaded', () => {
  const nav = document.querySelector('.masthead .topline > nav');
  const brand = document.querySelector('.masthead .brand');
  if (!nav || !brand) return;
  const root = new URL('.', brand.href);
  const themeButton = nav.querySelector('[data-theme-toggle]');
  const links = [
    ['index.html', '每日情报'], ['workbench.html', '产业情报工作台'],
    ['reports/index.html', '历史归档']
  ].map(([path,label]) => {
    const a = document.createElement('a');
    a.href = new URL(path, root).href;
    a.textContent = label;
    const here = location.pathname.endsWith('/') ? location.pathname + 'index.html' : location.pathname;
    if (new URL(a.href).pathname === here) a.setAttribute('aria-current', 'page');
    return a;
  });
  brand.textContent = 'Daily Intelligence';
  nav.replaceChildren(...links, ...(themeButton ? [themeButton] : []));
  const footer = document.querySelector('footer.footer');
  const costUrl = new URL('costs.html', root).href;
  if (footer && !Array.from(footer.querySelectorAll('a')).some(link => link.href === costUrl)) {
    const link = document.createElement('a');
    link.href = costUrl;
    link.textContent = '系统与成本中心';
    footer.append(' · ', link);
  }
});
