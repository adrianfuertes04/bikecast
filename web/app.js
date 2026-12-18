"use strict";
const $ = (id) => document.getElementById(id);
function fail(e) {
  $("err").textContent = e.message;
  $("err").hidden = false;
}
window.addEventListener("unhandledrejection", (e) => fail(e.reason));
async function api(url, body) {
  $("err").hidden = true;
  const r = await fetch(
    url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!r.ok) {
    let msg = await r.json().catch(() => ({}));
    throw Error(
      typeof msg.detail === "string"
        ? msg.detail
        : "Request failed (" + r.status + "). Check your input.",
    );
  }
  return r.json();
}

let data, rows, report;
const sum = (arr) => arr.reduce((s, n) => s + n, 0),
  fmt = (n) => (n == null ? "—" : Math.round(n).toLocaleString("en-US")),
  h = (i) => String(i).padStart(2, "0") + ":00";
const radius = () =>
  $("interval").value.startsWith("Fixed")
    ? "fixed"
    : "r" + parseInt($("interval").value);
function metric(title, value, arr = []) {
  const max = Math.max(1, ...arr);
  return (
    "<article><p>" +
    title +
    "</p><b>" +
    value +
    '</b><svg viewBox="0 0 92 32"><polyline stroke="#bffa60" stroke-width="1.7" fill="none" points="' +
    arr.map((v, i) => i * 4 + "," + (30 - (28 * v) / max)).join(" ") +
    '"/></svg></article>'
  );
}
function draw() {
  if (!data) return;
  const day = $("day").value;
  if (!day || !$("day").validity.valid) return;
  rows = data.filter((r) => r.time.startsWith(day));
  const p = rows.map((r) => r.forecast),
    a = rows.map((r) => r.actual),
    ok = rows.filter((r) => r.actual !== null),
    e = ok.map((r) => Math.abs(r.actual - r.forecast));
  const peak = p.indexOf(Math.max(...p));
  $("metrics").innerHTML =
    metric("Forecast trips", fmt(sum(p)), p) +
    metric("Observed · " + ok.length + " h", fmt(sum(a)), a) +
    metric(
      "Peak hour",
      h(peak),
      p.map((_, i) => (i === peak ? 1 : 0)),
    ) +
    metric("Mean absolute error", (sum(e) / e.length).toFixed(1), e);
  $("prev").disabled = day === $("day").min;
  $("next").disabled = day === $("day").max;
  chart();
  plan();
}
function chart() {
  if (!rows) return;
  const k = radius(),
    hour = +$("hour").value,
    limit =
      Math.ceil(
        Math.max(
          ...rows.map((r) => Math.max(r.forecast + r[k], r.actual, r.median)),
        ) / 200,
      ) * 200;
  const x = (i) => 48 + 31 * i,
    y = (v) => 265 - (243 * v) / limit;
  const points = (f) => rows.map((r, i) => [x(i), y(f(r))]);
  const line = (key, color, dash = "") =>
    '<path fill="none" stroke="' +
    color +
    '" stroke-width="2.7" stroke-dasharray="' +
    dash +
    '" d="' +
    rows
      .map((r, i) =>
        r[key] === null
          ? ""
          : (i && rows[i - 1][key] !== null ? "L" : "M") +
            x(i) +
            " " +
            y(r[key]),
      )
      .join("") +
    '"/>';
  let svg = "";
  for (let i = 0; i <= 4; i++) {
    let v = (i * limit) / 4;
    svg +=
      '<path stroke="#313638" d="M48 ' +
      y(v) +
      'H761"/><text x="0" y="' +
      (y(v) + 4) +
      '">' +
      v +
      "</text>";
  }
  for (let i = 0; i < 24; i += 3)
    svg += '<text x="' + (x(i) - 12) + '" y="290">' + h(i) + "</text>";
  svg +=
    '<polygon fill="#bffa60" opacity=".115" points="' +
    points((r) => r.forecast + r[k])
      .concat(points((r) => Math.max(0, r.forecast - r[k])).reverse())
      .join(" ") +
    '"/>';
  svg +=
    line("actual", "#98a8ff") +
    line("forecast", "#bffa60") +
    ($("baseline").checked ? line("median", "#b0b8bd", "6 6") : "");
  const t = rows[hour];
  svg +=
    '<path stroke="#90999c" stroke-dasharray="4 4" d="M' +
    x(hour) +
    ' 12V265"/><circle cx="' +
    x(hour) +
    '" cy="' +
    y(t.forecast) +
    '" r="5" stroke="#171b1d" stroke-width="2" fill="#bffa60"/>';
  $("plot").innerHTML =
    '<g font-family="Inter" fill="#a2adb2" font-size="13">' + svg + "</g>";
  $("readout").innerHTML =
    "<strong>" +
    h(hour) +
    "</strong> Forecast " +
    fmt(t.forecast) +
    "<span>Observed " +
    fmt(t.actual) +
    "</span><span>Band " +
    fmt(Math.max(0, t.forecast - t[k])) +
    " – " +
    fmt(t.forecast + t[k]) +
    "</span>";
}
function plan() {
  if (!rows) return;
  let cap = +$("capacity").value,
    max = Math.max(cap, ...rows.map((r) => r.forecast));
  $("cap").textContent = cap;
  $("bars").innerHTML =
    rows
      .map(
        (r) =>
          '<div style="height:' +
          (100 * r.forecast) / max +
          "%;background:linear-gradient(to top,#bffa60 " +
          (100 * cap) / Math.max(1, r.forecast) +
          '%,#ff986e 0)"></div>',
      )
      .join("") +
    '<hr style="bottom:' +
    (cap * 100) / max +
    '%">';
  $("short").innerHTML =
    "<b>" +
    fmt(sum(rows.map((r) => Math.max(0, r.forecast - cap)))) +
    " trips</b>above capacity across " +
    rows.filter((r) => r.forecast > cap).length +
    " hours";
}
function matrix() {
  const cells = Array.from({ length: 288 }, () => []);
  for (const r of data)
    if (r.actual !== null)
      cells[
        (Number(r.time.slice(5, 7)) - 1) * 24 + Number(r.time.slice(11, 13))
      ].push(
        $("heat").value === "actual"
          ? r.actual
          : Math.abs(r.actual - r.forecast),
      );
  const means = cells.map((a) => sum(a) / a.length),
    max = Math.max(...means);
  $("matrix").innerHTML =
    "<span></span>" +
    Array.from(
      { length: 24 },
      (_, i) => "<span>" + (i % 3 ? "" : i) + "</span>",
    ).join("");
  means.forEach((v, i) => {
    const m = Math.floor(i / 24),
      name = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[m];
    if (i % 24 === 0) $("matrix").append(document.createTextNode(name));
    const b = document.createElement("button");
    b.title = name + " · " + h(i % 24) + " · " + v.toFixed(1) + " trips";
    b.setAttribute("aria-label", b.title);
    b.style.background = "rgba(185,250,96," + (0.055 + (0.945 * v) / max) + ")";
    b.onfocus = b.onmouseenter = () => ($("cell").textContent = b.title);
    b.onclick = () => {
      $("day").value = "2012-" + String(m + 1).padStart(2, "0") + "-01";
      $("hour").value = i % 24;
      draw();
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    $("matrix").append(b);
  });
}
function stats() {
  let r = report.year;
  $("report").innerHTML =
    metric("Model MAE", r.mae.forecast.toFixed(2)) +
    metric("Median MAE", r.mae.median.toFixed(2)) +
    metric("Last week MAE", r.mae.seasonal.toFixed(2)) +
    metric(
      "Band coverage",
      (100 * r.intervals[radius()].coverage).toFixed(1) + "%",
    );
}
async function init() {
  [data, report] = await Promise.all([api("/replay"), api("/performance")]);
  draw();
  matrix();
  stats();
  $("day").onchange = draw;
  $("interval").onchange = () => {
    chart();
    stats();
  };
  $("baseline").onchange = chart;
  $("hour").oninput = chart;
  $("capacity").oninput = plan;
  $("heat").onchange = matrix;
  $("prev").onclick = () => {
    $("day").stepDown();
    draw();
  };
  $("next").onclick = () => {
    $("day").stepUp();
    draw();
  };
  $("plot").onpointermove = (e) => {
    $("hour").value = Math.round(
      (((e.clientX - $("plot").getBoundingClientRect().left) * 780) /
        $("plot").clientWidth -
        48) /
        31,
    );
    chart();
  };
  $("export").onclick = () => {
    const a = document.createElement("a");
    a.download = "bikecast-" + rows[0].time.slice(0, 10) + ".csv";
    a.href = URL.createObjectURL(
      new Blob(
        [
          [
            Object.keys(rows[0]).join(","),
            ...rows.map((r) => Object.values(r).join(",")),
          ].join("\n"),
        ],
        { type: "text/csv" },
      ),
    );
    a.click();
    URL.revokeObjectURL(a.href);
  };
}
init();
