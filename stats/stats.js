// Reads stats.json (written by the GitHub Action) and fills in the dashboard.

const formatDay = (iso) =>
  new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

function renderList(id, items) {
  const list = document.getElementById(id);
  list.innerHTML = "";
  if (!items || items.length === 0) {
    list.innerHTML = '<li class="none">No data yet</li>';
    return;
  }
  const max = Math.max(...items.map((i) => i.count), 1);
  for (const item of items) {
    const li = document.createElement("li");
    const fill = document.createElement("span");
    fill.className = "fill";
    fill.style.width = `${(item.count / max) * 100}%`;
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = item.name;
    name.title = item.title || item.name;
    const count = document.createElement("span");
    count.className = "count";
    count.textContent = item.count;
    li.append(fill, name, count);
    list.append(li);
  }
}

function renderChart(daily) {
  const chart = document.getElementById("chart");
  chart.innerHTML = "";
  const max = Math.max(...daily.map((d) => d.count), 1);
  for (const d of daily) {
    const col = document.createElement("div");
    col.className = d.count === 0 ? "col empty" : "col";
    col.style.height = `${(d.count / max) * 100}%`;
    col.title = `${formatDay(d.day)}: ${d.count} visitor${d.count === 1 ? "" : "s"}`;
    chart.append(col);
  }
  if (daily.length) {
    document.getElementById("axis-start").textContent = formatDay(daily[0].day);
    document.getElementById("axis-end").textContent = formatDay(daily[daily.length - 1].day);
  }
}

async function load() {
  try {
    const res = await fetch("stats.json", { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    const s = await res.json();

    document.getElementById("range").textContent = s.range_days;
    document.getElementById("updated").textContent = new Date(s.generated_at).toLocaleString("en-GB", {
      day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
    });
    document.getElementById("visitors").textContent = s.visitors;

    const busiest = s.daily.reduce((a, b) => (b.count > a.count ? b : a), { count: 0 });
    document.getElementById("busiest").textContent =
      busiest.count > 0 ? `${formatDay(busiest.day)} (${busiest.count})` : "–";
    // "(unknown)" is GoatCounter's label for direct visits; prefer a named source if there is one
    const topSource = s.referrers.find((r) => r.name !== "(unknown)") ?? s.referrers[0];
    document.getElementById("top-source").textContent = topSource?.name ?? "–";

    renderChart(s.daily);
    renderList("referrers", s.referrers);
    renderList("pages", s.pages);
    renderList("locations", s.locations);
    renderList("browsers", s.browsers);
    renderList("systems", s.systems);
  } catch (err) {
    document.getElementById("updated").textContent = "never (no stats.json yet – run the Action once)";
  }
}

load();
