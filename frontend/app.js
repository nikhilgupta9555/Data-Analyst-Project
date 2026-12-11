"use strict";

const TIER_ORDER = [
  "No Discount (0%)",
  "Low (1-10%)",
  "Medium (15%)",
  "High (20%+)",
];

const CATEGORY_COLORS = {
  Electronics: "#1f4e78",
  Furniture: "#2e8b57",
  "Office Supplies": "#d97706",
  Accessories: "#7c3aed",
  General: "#2e75b6",
};

const FALLBACK_PALETTE = [
  "#1f4e78",
  "#2e8b57",
  "#d97706",
  "#7c3aed",
  "#0284c7",
  "#be123c",
];

const state = {
  sourceMode: "warehouse",
  uploadedFileName: "",
  rawData: [],
  filteredData: [],
  qualityLog: [],
  activeTab: "overview",
  filters: {
    startDate: "",
    endDate: "",
    regions: new Set(),
    categories: new Set(),
    segments: new Set(),
    discountTiers: new Set(),
    returnStatus: "all",
  },
  availableOptions: {
    minDate: "",
    maxDate: "",
    regions: [],
    categories: [],
    segments: [],
    discountTiers: [],
  },
};

const els = {};

document.addEventListener("DOMContentLoaded", () => {
  cacheElements();
  bindEvents();
  loadWarehouseData();
});

function cacheElements() {
  els.sidebar = document.getElementById("sidebar");
  els.sidebarBackdrop = document.getElementById("sidebarBackdrop");
  els.openSidebarBtn = document.getElementById("openSidebarBtn");
  els.closeSidebarBtn = document.getElementById("closeSidebarBtn");

  els.sourceRadios = document.querySelectorAll('input[name="sourceMode"]');
  els.uploadControls = document.getElementById("uploadControls");
  els.syntheticControls = document.getElementById("syntheticControls");
  els.csvFileInput = document.getElementById("csvFileInput");
  els.seedInput = document.getElementById("seedInput");
  els.ordersSlider = document.getElementById("ordersSlider");
  els.ordersValue = document.getElementById("ordersValue");
  els.regenerateBtn = document.getElementById("regenerateBtn");

  els.resetFiltersBtn = document.getElementById("resetFiltersBtn");
  els.startDateInput = document.getElementById("startDateInput");
  els.endDateInput = document.getElementById("endDateInput");
  els.regionFilters = document.getElementById("regionFilters");
  els.categoryFilters = document.getElementById("categoryFilters");
  els.segmentFilters = document.getElementById("segmentFilters");
  els.discountTierFilters = document.getElementById("discountTierFilters");
  els.returnStatusRadios = document.querySelectorAll('input[name="returnStatus"]');

  els.dataCaption = document.getElementById("dataCaption");
  els.statusBanner = document.getElementById("statusBanner");
  els.dashboardBody = document.getElementById("dashboardBody");

  els.kpiGrossSales = document.getElementById("kpiGrossSales");
  els.kpiGrossDelta = document.getElementById("kpiGrossDelta");
  els.kpiNetSales = document.getElementById("kpiNetSales");
  els.kpiNetDelta = document.getElementById("kpiNetDelta");
  els.kpiAov = document.getElementById("kpiAov");
  els.kpiAovDelta = document.getElementById("kpiAovDelta");
  els.kpiReturnRate = document.getElementById("kpiReturnRate");
  els.kpiReturnDelta = document.getElementById("kpiReturnDelta");

  els.tabButtons = document.querySelectorAll(".tab-btn");
  els.tabPanels = document.querySelectorAll(".tab-panel");

  els.monthlyTrendChart = document.getElementById("monthlyTrendChart");
  els.groupBySelect = document.getElementById("groupBySelect");
  els.metricSelect = document.getElementById("metricSelect");
  els.dimensionExplorerChart = document.getElementById("dimensionExplorerChart");

  els.topNSlider = document.getElementById("topNSlider");
  els.topNValue = document.getElementById("topNValue");
  els.productCategoryLegend = document.getElementById("productCategoryLegend");
  els.topProductsChart = document.getElementById("topProductsChart");

  els.discountTierChart = document.getElementById("discountTierChart");
  els.discountCapSlider = document.getElementById("discountCapSlider");
  els.discountCapValue = document.getElementById("discountCapValue");
  els.targetReturnSlider = document.getElementById("targetReturnSlider");
  els.targetReturnValue = document.getElementById("targetReturnValue");
  els.simAffectedOrders = document.getElementById("simAffectedOrders");
  els.simActualLost = document.getElementById("simActualLost");
  els.simRecoveredRev = document.getElementById("simRecoveredRev");
  els.simRecoveredDelta = document.getElementById("simRecoveredDelta");

  els.qualityLogTableBody = document.querySelector("#qualityLogTable tbody");
  els.transactionsTableBody = document.querySelector("#transactionsTable tbody");
  els.searchInput = document.getElementById("searchInput");
  els.explorerCount = document.getElementById("explorerCount");
  els.downloadFilteredBtn = document.getElementById("downloadFilteredBtn");
  els.downloadLogBtn = document.getElementById("downloadLogBtn");

  els.chartTooltip = document.getElementById("chartTooltip");
}

function bindEvents() {
  els.openSidebarBtn.addEventListener("click", () => toggleSidebar(true));
  els.closeSidebarBtn.addEventListener("click", () => toggleSidebar(false));
  els.sidebarBackdrop.addEventListener("click", () => toggleSidebar(false));

  els.sourceRadios.forEach((radio) => {
    radio.addEventListener("change", (e) => {
      state.sourceMode = e.target.value;
      updateSourceModeUI();
      if (state.sourceMode === "warehouse") {
        loadWarehouseData();
      } else if (state.sourceMode === "synthetic") {
        runSyntheticGenerator();
      } else {
        if (!els.csvFileInput.files || els.csvFileInput.files.length === 0) {
          showStatusBanner(
            "Upload any retail sales CSV in the sidebar (or switch back to Default Warehouse) to clean and analyze it live.",
            "info",
            true
          );
        }
      }
    });
  });

  els.csvFileInput.addEventListener("change", handleCsvUpload);

  els.ordersSlider.addEventListener("input", () => {
    els.ordersValue.textContent = formatInt(Number(els.ordersSlider.value));
  });
  els.ordersSlider.addEventListener("change", () => {
    if (state.sourceMode === "synthetic") runSyntheticGenerator();
  });
  els.seedInput.addEventListener("change", () => {
    if (state.sourceMode === "synthetic") runSyntheticGenerator();
  });
  els.regenerateBtn.addEventListener("click", runSyntheticGenerator);

  els.resetFiltersBtn.addEventListener("click", resetAllFilters);
  els.startDateInput.addEventListener("change", () => {
    state.filters.startDate = els.startDateInput.value;
    applyFiltersAndRender();
  });
  els.endDateInput.addEventListener("change", () => {
    state.filters.endDate = els.endDateInput.value;
    applyFiltersAndRender();
  });

  document.querySelectorAll("[data-select-all]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const group = btn.getAttribute("data-select-all");
      selectAllInGroup(group);
    });
  });

  els.returnStatusRadios.forEach((radio) => {
    radio.addEventListener("change", (e) => {
      state.filters.returnStatus = e.target.value;
      applyFiltersAndRender();
    });
  });

  els.tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetTab = btn.getAttribute("data-tab");
      switchTab(targetTab);
    });
  });

  els.groupBySelect.addEventListener("change", renderDimensionExplorerChart);
  els.metricSelect.addEventListener("change", renderDimensionExplorerChart);

  els.topNSlider.addEventListener("input", () => {
    els.topNValue.textContent = els.topNSlider.value;
    renderTopProductsChart();
  });

  els.discountCapSlider.addEventListener("input", () => {
    els.discountCapValue.textContent = `${els.discountCapSlider.value}%`;
    updateSimulator();
  });

  els.targetReturnSlider.addEventListener("input", () => {
    els.targetReturnValue.textContent = `${Number(els.targetReturnSlider.value).toFixed(1)}%`;
    updateSimulator();
  });

  els.searchInput.addEventListener("input", renderExplorerTable);

  els.downloadFilteredBtn.addEventListener("click", () => {
    const viewRows = getSearchedTransactions();
    const csv = toCsv(viewRows, [
      "sale_id",
      "order_date",
      "product_id",
      "product_name",
      "category",
      "subcategory",
      "brand",
      "customer_id",
      "customer_name",
      "region",
      "city",
      "segment",
      "quantity",
      "unit_price",
      "unit_cost",
      "discount_pct",
      "total_amount",
      "total_cost",
      "gross_profit",
      "is_returned",
      "return_reason",
      "discount_tier",
    ]);
    downloadCsv("filtered_sales_clean.csv", csv);
  });

  els.downloadLogBtn.addEventListener("click", () => {
    const csv = toCsv(state.qualityLog, ["issue", "rule_applied", "rows_affected"]);
    downloadCsv("data_quality_log.csv", csv);
  });

  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      if (state.filteredData.length > 0) {
        renderActiveCharts();
      }
    }, 120);
  });
}

function toggleSidebar(open) {
  els.sidebar.classList.toggle("open", open);
  els.sidebarBackdrop.classList.toggle("visible", open);
}

function updateSourceModeUI() {
  els.uploadControls.classList.toggle("hidden", state.sourceMode !== "upload");
  els.syntheticControls.classList.toggle("hidden", state.sourceMode !== "synthetic");
}

function showStatusBanner(message, type = "info", hideDashboard = false) {
  els.statusBanner.textContent = message;
  els.statusBanner.classList.remove("hidden", "warning");
  if (type === "warning") {
    els.statusBanner.classList.add("warning");
  }
  els.dashboardBody.classList.toggle("hidden", hideDashboard);
}

function hideStatusBanner() {
  els.statusBanner.classList.add("hidden");
  els.dashboardBody.classList.remove("hidden");
}

function switchTab(tabId) {
  state.activeTab = tabId;
  els.tabButtons.forEach((btn) => {
    const isActive = btn.getAttribute("data-tab") === tabId;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", String(isActive));
  });
  els.tabPanels.forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabId}`);
  });
  renderActiveCharts();
}

/* ===========================
 * Data Loading & Enrichment
 * =========================== */

async function loadWarehouseData() {
  hideStatusBanner();
  els.dataCaption.textContent = "Loading audited warehouse CSVs (data/clean/)...";
  try {
    const [salesRes, prodRes, custRes, logRes] = await Promise.all([
      fetch("./data/sales.csv"),
      fetch("./data/products.csv"),
      fetch("./data/customers.csv"),
      fetch("./data/data_quality_log.csv"),
    ]);

    if (!salesRes.ok || !prodRes.ok || !custRes.ok) {
      throw new Error("Warehouse CSV files could not be fetched.");
    }

    const [salesTxt, prodTxt, custTxt, logTxt] = await Promise.all([
      salesRes.text(),
      prodRes.text(),
      custRes.text(),
      logRes.ok ? logRes.text() : Promise.resolve(""),
    ]);

    const sales = parseCsv(salesTxt);
    const products = parseCsv(prodTxt);
    const customers = parseCsv(custTxt);
    const qualityLog = logTxt
      ? parseCsv(logTxt).map((r) => ({
          issue: r.issue || "",
          rule_applied: r.rule_applied || "",
          rows_affected: Number(r.rows_affected) || 0,
        }))
      : [];

    const merged = mergeWarehouseTables(sales, products, customers);
    setActiveDataset(
      merged,
      qualityLog,
      "Data Source: Cleaned synthetic retail dataset (data/clean/sales.csv, joined with data/clean/products.csv and data/clean/customers.csv; seed=42, FY 2025)."
    );
  } catch (err) {
    // Fallback when opened directly via file:// where fetch() is blocked by CORS
    const seed = 42;
    const nOrders = 2000;
    const { merged, qualityLog } = generateAndCleanSynthetic(seed, nOrders);
    setActiveDataset(
      merged,
      qualityLog,
      "Data Source: In-browser synthetic dataset fallback (file:// detected; deploy via Vercel or HTTP server to load warehouse CSVs)."
    );
  }
}

async function handleCsvUpload(e) {
  const file = e.target.files && e.target.files[0];
  if (!file) return;

  try {
    const text = await file.text();
    const rawRows = parseCsv(text);
    if (rawRows.length === 0) {
      showStatusBanner("The uploaded CSV has no data rows.", "warning", true);
      return;
    }
    const { cleanedRows, qualityLog } = cleanFlatUploadedCsv(rawRows);
    setActiveDataset(
      cleanedRows,
      qualityLog,
      `Data Source: Uploaded CSV "${file.name}" (${formatInt(rawRows.length)} raw rows -> ${formatInt(cleanedRows.length)} cleaned rows).`
    );
  } catch (err) {
    showStatusBanner(`Failed to parse CSV: ${err.message}`, "warning", true);
  }
}

function runSyntheticGenerator() {
  const seed = Math.max(1, Math.min(99999, parseInt(els.seedInput.value, 10) || 42));
  const nOrders = Math.max(200, Math.min(5000, parseInt(els.ordersSlider.value, 10) || 2000));
  els.seedInput.value = String(seed);
  els.ordersValue.textContent = formatInt(nOrders);

  const { merged, qualityLog } = generateAndCleanSynthetic(seed, nOrders);
  setActiveDataset(
    merged,
    qualityLog,
    `Data Source: Live in-memory synthetic dataset (seed=${seed}, ${formatInt(nOrders)} unique orders).`
  );
}

function mergeWarehouseTables(sales, products, customers) {
  const prodMap = new Map();
  products.forEach((p) => prodMap.set(String(p.product_id).trim(), p));

  const custMap = new Map();
  customers.forEach((c) => custMap.set(String(c.customer_id).trim(), c));

  return sales.map((s) => {
    const p = prodMap.get(String(s.product_id).trim()) || {};
    const c = custMap.get(String(s.customer_id).trim()) || {};
    return enrichRow({
      sale_id: Number(s.sale_id) || 0,
      order_date: String(s.order_date || "").trim(),
      product_id: Number(s.product_id) || 0,
      product_name: p.product_name || "Unknown Product",
      category: p.category || "General",
      subcategory: p.subcategory || "General",
      brand: p.brand || "General",
      unit_cost: Number(p.unit_cost) || 0,
      list_price: Number(p.list_price) || Number(s.unit_price) || 0,
      customer_id: Number(s.customer_id) || 0,
      customer_name: c.customer_name || "Unknown Customer",
      region: c.region || "General",
      city: c.city || "Unknown",
      segment: c.segment || "Consumer",
      quantity: Number(s.quantity) || 1,
      unit_price: Number(s.unit_price) || 0,
      discount_pct: Number(s.discount_pct) || 0,
      total_amount: Number(s.total_amount) || 0,
      is_returned: Number(s.is_returned) === 1 ? 1 : 0,
      return_reason: String(s.return_reason || "").trim(),
    });
  });
}

function enrichRow(row) {
  const qty = Number(row.quantity) || 0;
  const unitCost = Number(row.unit_cost) || 0;
  const totalAmount = Number(row.total_amount) || 0;
  const discountPct = Number(row.discount_pct) || 0;
  const isReturned = Number(row.is_returned) === 1 ? 1 : 0;

  const totalCost = round2(qty * unitCost);
  const grossProfit = round2(totalAmount - totalCost);
  const netSalesContrib = isReturned === 0 ? totalAmount : 0;
  const yearMonth = row.order_date ? row.order_date.slice(0, 7) : "2025-01";

  let discountTier = "High (20%+)";
  if (discountPct === 0) discountTier = "No Discount (0%)";
  else if (discountPct <= 0.10) discountTier = "Low (1-10%)";
  else if (discountPct <= 0.15) discountTier = "Medium (15%)";

  return {
    ...row,
    year_month: yearMonth,
    total_cost: totalCost,
    gross_profit: grossProfit,
    net_sales_contrib: netSalesContrib,
    discount_tier: discountTier,
  };
}

function setActiveDataset(rows, qualityLog, caption) {
  state.rawData = rows;
  state.qualityLog = qualityLog;
  els.dataCaption.textContent = caption;
  populateFiltersFromData(rows);
  renderQualityLog();
  applyFiltersAndRender();
}

/* ===========================
 * Dynamic Filter Controls
 * =========================== */

function populateFiltersFromData(rows) {
  const dates = rows.map((r) => r.order_date).filter(Boolean).sort();
  const minDate = dates[0] || "2025-01-01";
  const maxDate = dates[dates.length - 1] || "2025-12-31";

  const regions = uniqueSorted(rows.map((r) => r.region));
  const categories = uniqueSorted(rows.map((r) => r.category));
  const segments = uniqueSorted(rows.map((r) => r.segment));
  const presentTiers = new Set(rows.map((r) => r.discount_tier));
  const discountTiers = TIER_ORDER.filter((t) => presentTiers.has(t));

  state.availableOptions = {
    minDate,
    maxDate,
    regions,
    categories,
    segments,
    discountTiers,
  };

  resetFilterStateToDefaults();
  renderFilterControls();
}

function resetFilterStateToDefaults() {
  const opts = state.availableOptions;
  state.filters.startDate = opts.minDate;
  state.filters.endDate = opts.maxDate;
  state.filters.regions = new Set(opts.regions);
  state.filters.categories = new Set(opts.categories);
  state.filters.segments = new Set(opts.segments);
  state.filters.discountTiers = new Set(opts.discountTiers);
  state.filters.returnStatus = "all";
}

function renderFilterControls() {
  const opts = state.availableOptions;
  els.startDateInput.min = opts.minDate;
  els.startDateInput.max = opts.maxDate;
  els.startDateInput.value = state.filters.startDate;

  els.endDateInput.min = opts.minDate;
  els.endDateInput.max = opts.maxDate;
  els.endDateInput.value = state.filters.endDate;

  renderCheckboxGroup(els.regionFilters, opts.regions, state.filters.regions);
  renderCheckboxGroup(els.categoryFilters, opts.categories, state.filters.categories);
  renderCheckboxGroup(els.segmentFilters, opts.segments, state.filters.segments);
  renderCheckboxGroup(els.discountTierFilters, opts.discountTiers, state.filters.discountTiers);

  els.returnStatusRadios.forEach((r) => {
    r.checked = r.value === state.filters.returnStatus;
  });
}

function renderCheckboxGroup(container, options, selectedSet) {
  container.innerHTML = "";
  options.forEach((opt) => {
    const label = document.createElement("label");
    label.className = "chip-checkbox";

    const input = document.createElement("input");
    input.type = "checkbox";
    input.value = opt;
    input.checked = selectedSet.has(opt);
    input.addEventListener("change", () => {
      if (input.checked) selectedSet.add(opt);
      else selectedSet.delete(opt);
      applyFiltersAndRender();
    });

    const span = document.createElement("span");
    span.textContent = opt;

    label.appendChild(input);
    label.appendChild(span);
    container.appendChild(label);
  });
}

function selectAllInGroup(group) {
  const map = {
    region: ["regions", els.regionFilters],
    category: ["categories", els.categoryFilters],
    segment: ["segments", els.segmentFilters],
    discountTier: ["discountTiers", els.discountTierFilters],
  };
  const entry = map[group];
  if (!entry) return;
  const [key, container] = entry;
  state.filters[key] = new Set(state.availableOptions[key]);
  renderCheckboxGroup(container, state.availableOptions[key], state.filters[key]);
  applyFiltersAndRender();
}

function resetAllFilters() {
  resetFilterStateToDefaults();
  renderFilterControls();
  applyFiltersAndRender();
}

function applyFiltersAndRender() {
  const f = state.filters;
  state.filteredData = state.rawData.filter((r) => {
    if (f.startDate && r.order_date < f.startDate) return false;
    if (f.endDate && r.order_date > f.endDate) return false;
    if (!f.regions.has(r.region)) return false;
    if (!f.categories.has(r.category)) return false;
    if (!f.segments.has(r.segment)) return false;
    if (!f.discountTiers.has(r.discount_tier)) return false;
    if (f.returnStatus === "kept" && r.is_returned !== 0) return false;
    if (f.returnStatus === "returned" && r.is_returned !== 1) return false;
    return true;
  });

  if (state.filteredData.length === 0) {
    showStatusBanner(
      "No transactions match the selected filters. Please broaden your selection.",
      "warning",
      true
    );
    return;
  }

  hideStatusBanner();
  updateKpiCards();
  renderActiveCharts();
  updateSimulator();
  renderExplorerTable();
}

/* ===========================
 * KPI Cards & What-If Simulator
 * =========================== */

function updateKpiCards() {
  const rows = state.filteredData;
  const orderCount = rows.length;
  let units = 0;
  let grossSales = 0;
  let netSales = 0;
  let grossProfit = 0;
  let returnedOrders = 0;

  for (const r of rows) {
    units += r.quantity;
    grossSales += r.total_amount;
    netSales += r.net_sales_contrib;
    grossProfit += r.gross_profit;
    returnedOrders += r.is_returned;
  }

  const profitMargin = grossSales > 0 ? (100 * grossProfit) / grossSales : 0;
  const aov = orderCount > 0 ? grossSales / orderCount : 0;
  const returnRate = orderCount > 0 ? (100 * returnedOrders) / orderCount : 0;

  els.kpiGrossSales.textContent = formatCurrency(grossSales);
  els.kpiGrossDelta.textContent = `${formatInt(orderCount)} orders | ${formatInt(units)} units`;

  els.kpiNetSales.textContent = formatCurrency(netSales);
  els.kpiNetDelta.textContent = `Profit Margin: ${profitMargin.toFixed(2)}%`;

  els.kpiAov.textContent = formatCurrency(aov);
  els.kpiAovDelta.textContent = `Gross Profit: ${formatCurrency(grossProfit)}`;

  els.kpiReturnRate.textContent = `${returnRate.toFixed(2)}%`;
  els.kpiReturnDelta.textContent = `${formatInt(returnedOrders)} returned orders`;
}

function updateSimulator() {
  const capPct = Number(els.discountCapSlider.value);
  const targetRetPct = Number(els.targetReturnSlider.value);

  const rows = state.filteredData;
  let netSales = 0;
  let affectedCount = 0;
  let affectedTotalAmount = 0;
  let actualLost = 0;

  for (const r of rows) {
    netSales += r.net_sales_contrib;
    if (r.discount_pct > capPct / 100) {
      affectedCount += 1;
      affectedTotalAmount += r.total_amount;
      if (r.is_returned === 1) {
        actualLost += r.total_amount;
      }
    }
  }

  const projectedLost = affectedTotalAmount * (targetRetPct / 100);
  const recoveredRev = Math.max(0, actualLost - projectedLost);
  const netSalesLiftPct = netSales > 0 ? (100 * recoveredRev) / netSales : 0;

  els.simAffectedOrders.textContent = formatInt(affectedCount);
  els.simActualLost.textContent = formatCurrency(actualLost);
  els.simRecoveredRev.textContent = formatCurrency(recoveredRev);
  els.simRecoveredDelta.textContent = netSales > 0 ? `+${netSalesLiftPct.toFixed(2)}% Net Sales` : "N/A";
}

/* ===========================
 * Interactive SVG Charts
 * =========================== */

function renderActiveCharts() {
  if (state.activeTab === "overview") {
    renderMonthlyTrendChart();
    renderDimensionExplorerChart();
  } else if (state.activeTab === "products") {
    renderTopProductsChart();
  } else if (state.activeTab === "returns") {
    renderDiscountTierChart();
  }
}

function renderMonthlyTrendChart() {
  const container = els.monthlyTrendChart;
  const map = new Map();

  for (const r of state.filteredData) {
    let entry = map.get(r.year_month);
    if (!entry) {
      entry = { year_month: r.year_month, orders: 0, gross_sales: 0, net_sales: 0 };
      map.set(r.year_month, entry);
    }
    entry.orders += 1;
    entry.gross_sales += r.total_amount;
    entry.net_sales += r.net_sales_contrib;
  }

  const data = Array.from(map.values()).sort((a, b) => a.year_month.localeCompare(b.year_month));
  if (data.length === 0) {
    container.innerHTML = "";
    return;
  }

  const width = Math.max(container.clientWidth || 560, 420);
  const height = 320;
  const margin = { top: 18, right: 20, bottom: 50, left: 66 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;

  const maxY = Math.max(...data.map((d) => Math.max(d.gross_sales, d.net_sales)), 10);
  const yScale = (v) => plotH - (v / (maxY * 1.08)) * plotH;
  const xPos = (i) => (data.length === 1 ? plotW / 2 : (i / (data.length - 1)) * plotW);

  const svg = createSvg(width, height);
  const g = createSvgEl("g", { transform: `translate(${margin.left},${margin.top})` });
  svg.appendChild(g);

  drawYGridAndLabels(g, plotW, plotH, maxY * 1.08, (v) => formatCompactCurrency(v));

  const grossPathD = data
    .map((d, i) => `${i === 0 ? "M" : "L"}${xPos(i).toFixed(1)},${yScale(d.gross_sales).toFixed(1)}`)
    .join(" ");
  const netPathD = data
    .map((d, i) => `${i === 0 ? "M" : "L"}${xPos(i).toFixed(1)},${yScale(d.net_sales).toFixed(1)}`)
    .join(" ");

  g.appendChild(
    createSvgEl("path", {
      d: grossPathD,
      fill: "none",
      stroke: "#1f4e78",
      "stroke-width": 2.6,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    })
  );
  g.appendChild(
    createSvgEl("path", {
      d: netPathD,
      fill: "none",
      stroke: "#2e8b57",
      "stroke-width": 2.6,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    })
  );

  data.forEach((d, i) => {
    const cx = xPos(i);
    if (data.length <= 14 || i % Math.ceil(data.length / 10) === 0) {
      const label = createSvgEl("text", {
        x: cx,
        y: plotH + 18,
        "text-anchor": "middle",
        class: "axis-label",
      });
      label.textContent = d.year_month;
      g.appendChild(label);
    }

    const grossDot = createSvgEl("circle", {
      cx,
      cy: yScale(d.gross_sales),
      r: 4.5,
      fill: "#1f4e78",
      stroke: "#ffffff",
      "stroke-width": 1.5,
      class: "chart-point",
    });
    attachTooltip(grossDot, () => `
      <strong>${escapeHtml(d.year_month)} — Gross Sales</strong>
      Amount: ${formatCurrency(d.gross_sales)}<br>
      Net Sales: ${formatCurrency(d.net_sales)}<br>
      Orders: ${formatInt(d.orders)}
    `);
    g.appendChild(grossDot);

    const netDot = createSvgEl("circle", {
      cx,
      cy: yScale(d.net_sales),
      r: 4.5,
      fill: "#2e8b57",
      stroke: "#ffffff",
      "stroke-width": 1.5,
      class: "chart-point",
    });
    attachTooltip(netDot, () => `
      <strong>${escapeHtml(d.year_month)} — Net Sales</strong>
      Net Sales: ${formatCurrency(d.net_sales)}<br>
      Gross Sales: ${formatCurrency(d.gross_sales)}<br>
      Orders: ${formatInt(d.orders)}
    `);
    g.appendChild(netDot);
  });

  const xTitle = createSvgEl("text", {
    x: plotW / 2,
    y: plotH + 40,
    "text-anchor": "middle",
    class: "axis-title",
  });
  xTitle.textContent = "Month (YYYY-MM)";
  g.appendChild(xTitle);

  container.innerHTML = "";
  container.appendChild(svg);
}

function renderDimensionExplorerChart() {
  const container = els.dimensionExplorerChart;
  const dim = els.groupBySelect.value;
  const metric = els.metricSelect.value;

  const map = new Map();
  for (const r of state.filteredData) {
    const key = String(r[dim] || "Unknown");
    let entry = map.get(key);
    if (!entry) {
      entry = { label: key, gross_sales: 0, net_sales: 0, gross_profit: 0, orders: 0, returned: 0 };
      map.set(key, entry);
    }
    entry.gross_sales += r.total_amount;
    entry.net_sales += r.net_sales_contrib;
    entry.gross_profit += r.gross_profit;
    entry.orders += 1;
    entry.returned += r.is_returned;
  }

  const data = Array.from(map.values())
    .map((d) => ({
      ...d,
      return_rate_pct: d.orders > 0 ? (100 * d.returned) / d.orders : 0,
    }))
    .sort((a, b) => b[metric] - a[metric]);

  const width = Math.max(container.clientWidth || 560, 420);
  const height = 285;
  const margin = { top: 16, right: 16, bottom: 64, left: 66 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;

  const maxVal = Math.max(...data.map((d) => d[metric]), 1);
  const yMax = maxVal * 1.1;

  const svg = createSvg(width, height);
  const g = createSvgEl("g", { transform: `translate(${margin.left},${margin.top})` });
  svg.appendChild(g);

  const tickFormatter = (v) => {
    if (metric === "orders") return formatInt(Math.round(v));
    if (metric === "return_rate_pct") return `${v.toFixed(1)}%`;
    return formatCompactCurrency(v);
  };
  drawYGridAndLabels(g, plotW, plotH, yMax, tickFormatter);

  const slotW = plotW / Math.max(data.length, 1);
  const barW = Math.min(48, Math.max(12, slotW * 0.62));

  data.forEach((d, i) => {
    const val = d[metric];
    const barH = Math.max(2, (val / yMax) * plotH);
    const x = i * slotW + (slotW - barW) / 2;
    const y = plotH - barH;

    const rect = createSvgEl("rect", {
      x,
      y,
      width: barW,
      height: barH,
      rx: 4,
      fill: "#2e75b6",
      class: "chart-bar",
    });
    attachTooltip(rect, () => `
      <strong>${escapeHtml(d.label)}</strong>
      Gross Sales: ${formatCurrency(d.gross_sales)}<br>
      Net Sales: ${formatCurrency(d.net_sales)}<br>
      Gross Profit: ${formatCurrency(d.gross_profit)}<br>
      Orders: ${formatInt(d.orders)}<br>
      Return Rate: ${d.return_rate_pct.toFixed(2)}%
    `);
    g.appendChild(rect);

    const lbl = createSvgEl("text", {
      x: i * slotW + slotW / 2,
      y: plotH + 16,
      "text-anchor": data.length > 6 ? "end" : "middle",
      transform: data.length > 6 ? `rotate(-28 ${i * slotW + slotW / 2} ${plotH + 16})` : "",
      class: "axis-label",
    });
    lbl.textContent = truncateText(d.label, 14);
    g.appendChild(lbl);
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

function renderTopProductsChart() {
  const container = els.topProductsChart;
  const topN = parseInt(els.topNSlider.value, 10) || 10;

  const map = new Map();
  for (const r of state.filteredData) {
    const key = `${r.product_name}|||${r.category}`;
    let entry = map.get(key);
    if (!entry) {
      entry = {
        product_name: r.product_name,
        category: r.category,
        orders: 0,
        units: 0,
        gross_sales: 0,
        gross_profit: 0,
        returned: 0,
      };
      map.set(key, entry);
    }
    entry.orders += 1;
    entry.units += r.quantity;
    entry.gross_sales += r.total_amount;
    entry.gross_profit += r.gross_profit;
    entry.returned += r.is_returned;
  }

  const data = Array.from(map.values())
    .map((d) => ({
      ...d,
      return_rate_pct: d.orders > 0 ? (100 * d.returned) / d.orders : 0,
    }))
    .sort((a, b) => b.gross_sales - a.gross_sales)
    .slice(0, topN);

  renderCategoryLegend(data);

  const width = Math.max(container.clientWidth || 860, 480);
  const rowH = 28;
  const margin = { top: 12, right: 76, bottom: 42, left: 215 };
  const plotH = Math.max(240, data.length * rowH);
  const height = plotH + margin.top + margin.bottom;
  const plotW = width - margin.left - margin.right;

  const maxVal = Math.max(...data.map((d) => d.gross_sales), 10) * 1.08;
  const svg = createSvg(width, height);
  const g = createSvgEl("g", { transform: `translate(${margin.left},${margin.top})` });
  svg.appendChild(g);

  // Vertical gridlines
  const ticks = 5;
  for (let t = 0; t <= ticks; t += 1) {
    const val = (maxVal * t) / ticks;
    const x = (val / maxVal) * plotW;
    g.appendChild(createSvgEl("line", { x1: x, y1: 0, x2: x, y2: plotH, class: "grid-line" }));
    const lbl = createSvgEl("text", { x, y: plotH + 18, "text-anchor": "middle", class: "axis-label" });
    lbl.textContent = formatCompactCurrency(val);
    g.appendChild(lbl);
  }

  const barH = Math.max(14, rowH * 0.68);
  data.forEach((d, i) => {
    const y = i * rowH + (rowH - barH) / 2;
    const barW = Math.max(2, (d.gross_sales / maxVal) * plotW);
    const color = getCategoryColor(d.category);

    const yLbl = createSvgEl("text", {
      x: -10,
      y: y + barH / 2 + 4,
      "text-anchor": "end",
      class: "axis-label",
    });
    yLbl.textContent = truncateText(d.product_name, 28);
    g.appendChild(yLbl);

    const rect = createSvgEl("rect", {
      x: 0,
      y,
      width: barW,
      height: barH,
      rx: 3,
      fill: color,
      class: "chart-bar",
    });
    attachTooltip(rect, () => `
      <strong>${escapeHtml(d.product_name)}</strong>
      Category: ${escapeHtml(d.category)}<br>
      Gross Sales: ${formatCurrency(d.gross_sales)}<br>
      Gross Profit: ${formatCurrency(d.gross_profit)}<br>
      Units Sold: ${formatInt(d.units)}<br>
      Return Rate: ${d.return_rate_pct.toFixed(2)}%
    `);
    g.appendChild(rect);

    const valLbl = createSvgEl("text", {
      x: barW + 6,
      y: y + barH / 2 + 4,
      class: "axis-label",
    });
    valLbl.textContent = formatCompactCurrency(d.gross_sales);
    g.appendChild(valLbl);
  });

  const xTitle = createSvgEl("text", {
    x: plotW / 2,
    y: plotH + 36,
    "text-anchor": "middle",
    class: "axis-title",
  });
  xTitle.textContent = "Gross Sales ($)";
  g.appendChild(xTitle);

  container.innerHTML = "";
  container.appendChild(svg);
}

function renderCategoryLegend(data) {
  const categories = uniqueSorted(data.map((d) => d.category));
  els.productCategoryLegend.innerHTML = categories
    .map(
      (cat) =>
        `<span class="legend-item"><i class="swatch" style="background:${getCategoryColor(cat)}"></i>${escapeHtml(cat)}</span>`
    )
    .join("");
}

function renderDiscountTierChart() {
  const container = els.discountTierChart;
  const map = new Map();

  for (const tier of TIER_ORDER) {
    map.set(tier, {
      discount_tier: tier,
      orders: 0,
      returned_orders: 0,
      gross_sales: 0,
      lost_revenue: 0,
    });
  }

  for (const r of state.filteredData) {
    const entry = map.get(r.discount_tier);
    if (!entry) continue;
    entry.orders += 1;
    entry.gross_sales += r.total_amount;
    if (r.is_returned === 1) {
      entry.returned_orders += 1;
      entry.lost_revenue += r.total_amount;
    }
  }

  const data = TIER_ORDER.map((t) => map.get(t))
    .filter((d) => d.orders > 0)
    .map((d) => ({
      ...d,
      return_rate_pct: d.orders > 0 ? (100 * d.returned_orders) / d.orders : 0,
    }));

  const width = Math.max(container.clientWidth || 720, 420);
  const height = 300;
  const margin = { top: 18, right: 24, bottom: 52, left: 60 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;

  const yMax = Math.max(...data.map((d) => d.return_rate_pct), 5) * 1.15;
  const svg = createSvg(width, height);
  const g = createSvgEl("g", { transform: `translate(${margin.left},${margin.top})` });
  svg.appendChild(g);

  drawYGridAndLabels(g, plotW, plotH, yMax, (v) => `${v.toFixed(1)}%`);

  const slotW = plotW / Math.max(data.length, 1);
  const barW = Math.min(64, Math.max(20, slotW * 0.5));

  data.forEach((d, i) => {
    const barH = Math.max(2, (d.return_rate_pct / yMax) * plotH);
    const x = i * slotW + (slotW - barW) / 2;
    const y = plotH - barH;

    const rect = createSvgEl("rect", {
      x,
      y,
      width: barW,
      height: barH,
      rx: 4,
      fill: "#c0392b",
      class: "chart-bar",
    });
    attachTooltip(rect, () => `
      <strong>${escapeHtml(d.discount_tier)}</strong>
      Return Rate: ${d.return_rate_pct.toFixed(2)}%<br>
      Returned Orders: ${formatInt(d.returned_orders)} / ${formatInt(d.orders)}<br>
      Lost Revenue: ${formatCurrency(d.lost_revenue)}
    `);
    g.appendChild(rect);

    const valLbl = createSvgEl("text", {
      x: i * slotW + slotW / 2,
      y: y - 6,
      "text-anchor": "middle",
      class: "axis-label",
    });
    valLbl.textContent = `${d.return_rate_pct.toFixed(2)}%`;
    g.appendChild(valLbl);

    const xLbl = createSvgEl("text", {
      x: i * slotW + slotW / 2,
      y: plotH + 20,
      "text-anchor": "middle",
      class: "axis-label",
    });
    xLbl.textContent = d.discount_tier;
    g.appendChild(xLbl);
  });

  const xTitle = createSvgEl("text", {
    x: plotW / 2,
    y: plotH + 42,
    "text-anchor": "middle",
    class: "axis-title",
  });
  xTitle.textContent = "Discount Tier";
  g.appendChild(xTitle);

  container.innerHTML = "";
  container.appendChild(svg);
}

function drawYGridAndLabels(g, plotW, plotH, yMax, formatter) {
  const ticks = 5;
  for (let t = 0; t <= ticks; t += 1) {
    const val = (yMax * t) / ticks;
    const y = plotH - (t / ticks) * plotH;
    g.appendChild(createSvgEl("line", { x1: 0, y1: y, x2: plotW, y2: y, class: "grid-line" }));
    const lbl = createSvgEl("text", { x: -8, y: y + 4, "text-anchor": "end", class: "axis-label" });
    lbl.textContent = formatter(val);
    g.appendChild(lbl);
  }
}

function createSvg(width, height) {
  return createSvgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    class: "chart-svg",
    role: "img",
  });
}

function createSvgEl(tag, attrs = {}) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function attachTooltip(el, htmlBuilder) {
  el.addEventListener("mouseenter", (e) => {
    els.chartTooltip.innerHTML = htmlBuilder();
    els.chartTooltip.classList.remove("hidden");
    positionTooltip(e);
  });
  el.addEventListener("mousemove", positionTooltip);
  el.addEventListener("mouseleave", () => {
    els.chartTooltip.classList.add("hidden");
  });
}

function positionTooltip(e) {
  const pad = 14;
  let left = e.clientX + pad;
  let top = e.clientY + pad;
  const rect = els.chartTooltip.getBoundingClientRect();
  if (left + rect.width > window.innerWidth - 10) {
    left = e.clientX - rect.width - pad;
  }
  if (top + rect.height > window.innerHeight - 10) {
    top = e.clientY - rect.height - pad;
  }
  els.chartTooltip.style.left = `${left}px`;
  els.chartTooltip.style.top = `${top}px`;
}

/* ===========================
 * Data Quality & Explorer
 * =========================== */

function renderQualityLog() {
  if (state.qualityLog.length === 0) {
    els.qualityLogTableBody.innerHTML = `<tr><td colspan="3">No audit log entries recorded.</td></tr>`;
    return;
  }
  els.qualityLogTableBody.innerHTML = state.qualityLog
    .map(
      (row) => `
      <tr>
        <td>${escapeHtml(row.issue)}</td>
        <td>${escapeHtml(row.rule_applied)}</td>
        <td class="num-col">${formatInt(row.rows_affected)}</td>
      </tr>
    `
    )
    .join("");
}

function getSearchedTransactions() {
  const q = els.searchInput.value.trim().toLowerCase();
  if (!q) return state.filteredData;
  return state.filteredData.filter(
    (r) =>
      String(r.product_name).toLowerCase().includes(q) ||
      String(r.customer_name).toLowerCase().includes(q) ||
      String(r.city).toLowerCase().includes(q) ||
      String(r.return_reason).toLowerCase().includes(q)
  );
}

function renderExplorerTable() {
  const matched = getSearchedTransactions();
  const preview = matched.slice(0, 500);
  els.explorerCount.textContent =
    matched.length > 500
      ? `Showing first 500 of ${formatInt(matched.length)} matching transactions`
      : `Showing ${formatInt(matched.length)} matching transactions`;

  els.transactionsTableBody.innerHTML = preview
    .map(
      (r) => `
      <tr>
        <td>${escapeHtml(r.sale_id)}</td>
        <td>${escapeHtml(r.order_date)}</td>
        <td>${escapeHtml(r.product_name)}</td>
        <td>${escapeHtml(r.category)}</td>
        <td>${escapeHtml(r.customer_name)}</td>
        <td>${escapeHtml(r.region)}</td>
        <td>${escapeHtml(r.city)}</td>
        <td>${escapeHtml(r.segment)}</td>
        <td class="num-col">${formatInt(r.quantity)}</td>
        <td class="num-col">${formatCurrency(r.unit_price)}</td>
        <td class="num-col">${(r.discount_pct * 100).toFixed(0)}%</td>
        <td class="num-col">${formatCurrency(r.total_amount)}</td>
        <td class="num-col">${formatCurrency(r.gross_profit)}</td>
        <td><span class="badge ${r.is_returned === 1 ? "badge-returned" : "badge-kept"}">${r.is_returned === 1 ? "Returned" : "Kept"}</span></td>
        <td>${escapeHtml(r.return_reason || "—")}</td>
      </tr>
    `
    )
    .join("");
}

/* ===========================
 * CSV Parser & Serializer
 * =========================== */

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let inQuotes = false;

  const cleanText = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < cleanText.length; i += 1) {
    const ch = cleanText[i];
    if (inQuotes) {
      if (ch === '"') {
        if (cleanText[i + 1] === '"') {
          cell += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(cell);
      cell = "";
    } else if (ch === "\r" || ch === "\n") {
      if (ch === "\r" && cleanText[i + 1] === "\n") i += 1;
      row.push(cell);
      if (row.some((v) => v !== "")) rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += ch;
    }
  }
  if (cell !== "" || row.length > 0) {
    row.push(cell);
    if (row.some((v) => v !== "")) rows.push(row);
  }

  if (rows.length < 2) return [];
  const headers = rows[0].map((h) => h.trim());
  return rows.slice(1).map((vals) => {
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = vals[idx] !== undefined ? vals[idx] : "";
    });
    return obj;
  });
}

function toCsv(rows, columns) {
  const headerLine = columns.map(escapeCsvCell).join(",");
  const lines = rows.map((r) => columns.map((c) => escapeCsvCell(r[c])).join(","));
  return [headerLine, ...lines].join("\r\n");
}

function escapeCsvCell(val) {
  if (val === null || val === undefined) return "";
  const str = String(val);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function downloadCsv(filename, content) {
  const blob = new Blob([content], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

/* ===========================
 * In-Browser CSV Cleaner
 * (Ported from src/02_clean_data.py)
 * =========================== */

function cleanFlatUploadedCsv(rawRows) {
  const logRows = [];
  const addLog = (issue, ruleApplied, rowsAffected) => {
    logRows.push({ issue, rule_applied: ruleApplied, rows_affected: rowsAffected });
  };

  let normalized = rawRows.map((row) => {
    const out = {};
    for (const [k, v] of Object.entries(row)) {
      const nk = String(k).trim().toLowerCase().replace(/\s+/g, "_");
      out[nk] = v;
    }
    if ("date" in out && !("order_date" in out)) out.order_date = out.date;
    if ("price" in out && !("unit_price" in out)) out.unit_price = out.price;
    return out;
  });

  const firstRow = normalized[0] || {};
  const pk = ["sale_id", "order_id", "transaction_id"].find((c) => c in firstRow);
  if (pk) {
    const seen = new Set();
    const deduped = [];
    let dups = 0;
    for (const r of normalized) {
      const key = String(r[pk] ?? "").trim();
      if (seen.has(key)) dups += 1;
      else {
        seen.add(key);
        deduped.push(r);
      }
    }
    normalized = deduped;
    addLog(`Uploaded CSV: Duplicate ${pk} rows`, `Removed duplicate ${pk} keeping first row.`, dups);
  } else {
    normalized.forEach((r, idx) => {
      r.sale_id = 10001 + idx;
    });
  }

  let badDates = 0;
  const parsedDates = normalized.map((r) => {
    const iso = parseFlexibleDate(r.order_date);
    if (!iso) badDates += 1;
    return iso;
  });
  let lastValid = parsedDates.find((d) => d !== null) || "2025-01-01";
  for (let i = 0; i < parsedDates.length; i += 1) {
    if (parsedDates[i]) lastValid = parsedDates[i];
    else parsedDates[i] = lastValid;
  }
  addLog(
    "Uploaded CSV: Missing or unparsed order_date",
    "Parsed dates flexibly and imputed missing dates via forward/back-fill.",
    badDates
  );

  let badQty = 0;
  normalized.forEach((r) => {
    let q = parseFloat(r.quantity);
    if (Number.isNaN(q)) q = 1;
    if (q <= 0) {
      badQty += 1;
      q = q < 0 ? Math.abs(q) : 1;
    }
    r.quantity = Math.max(1, Math.round(q));
  });
  addLog("Uploaded CSV: Non-positive quantity", "Converted negative quantities via abs() and zeros to 1.", badQty);

  const positivePrices = normalized
    .map((r) => parseFloat(r.unit_price))
    .filter((v) => !Number.isNaN(v) && v > 0)
    .sort((a, b) => a - b);
  const medianPrice =
    positivePrices.length > 0 ? positivePrices[Math.floor(positivePrices.length / 2)] : 100.0;

  let badPrice = 0;
  normalized.forEach((r) => {
    let p = parseFloat(r.unit_price);
    if (Number.isNaN(p) || p <= 0) {
      badPrice += 1;
      p = medianPrice;
    }
    r.unit_price = round2(p);
  });
  addLog(
    "Uploaded CSV: Missing or non-positive unit_price",
    "Replaced missing/non-positive prices with positive median unit_price.",
    badPrice
  );

  let badDisc = 0;
  normalized.forEach((r) => {
    let d = parseFloat(r.discount_pct);
    if (Number.isNaN(d)) d = 0.0;
    if (d < 0 || d > 0.8) {
      badDisc += 1;
      d = d < 0 ? 0.0 : Math.min(0.8, d / 100.0);
    }
    r.discount_pct = round2(d);
  });
  addLog("Uploaded CSV: Out-of-range discount_pct", "Clamped/rescaled discount_pct within [0.00, 0.80].", badDisc);

  const hadTotalCol = "total_amount" in firstRow;
  let mismatchTotal = 0;
  normalized.forEach((r) => {
    const expected = round2(r.quantity * r.unit_price * (1 - r.discount_pct));
    if (!hadTotalCol) {
      r.total_amount = expected;
    } else {
      const rawTotal = parseFloat(r.total_amount);
      if (Number.isNaN(rawTotal) || Math.abs(rawTotal - expected) > 0.02) {
        mismatchTotal += 1;
      }
      r.total_amount = expected;
    }
  });
  addLog(
    hadTotalCol ? "Uploaded CSV: Missing or mismatched total_amount" : "Uploaded CSV: Missing total_amount",
    "Computed total_amount cleanly from quantity * unit_price * (1 - discount_pct).",
    hadTotalCol ? mismatchTotal : normalized.length
  );

  const cleanedRows = normalized.map((r, idx) => {
    const unitCostRaw = parseFloat(r.unit_cost);
    const unitCost = Number.isNaN(unitCostRaw) ? round2(r.unit_price * 0.65) : round2(Math.abs(unitCostRaw));
    const isRet = Math.max(0, Math.min(1, parseInt(r.is_returned, 10) || 0));
    const reason = isRet === 1 ? toTitleCase(String(r.return_reason || "").trim()) : "";

    return enrichRow({
      sale_id: Number(r.sale_id || r.order_id || r.transaction_id || 10001 + idx),
      order_date: parsedDates[idx],
      product_id: Number(r.product_id) || idx + 101,
      product_name: toTitleCase(String(r.product_name || "Item").trim() || "Item"),
      category: toTitleCase(String(r.category || "General").trim() || "General"),
      subcategory: toTitleCase(String(r.subcategory || "General").trim() || "General"),
      brand: toTitleCase(String(r.brand || "General").trim() || "General"),
      customer_id: Number(r.customer_id) || idx + 1001,
      customer_name: toTitleCase(String(r.customer_name || "Customer").trim() || "Customer"),
      region: toTitleCase(String(r.region || "General").trim() || "General"),
      city: toTitleCase(String(r.city || "Unknown").trim() || "Unknown"),
      segment: toTitleCase(String(r.segment || "Consumer").trim() || "Consumer"),
      quantity: r.quantity,
      unit_price: r.unit_price,
      unit_cost: unitCost,
      discount_pct: r.discount_pct,
      total_amount: r.total_amount,
      is_returned: isRet,
      return_reason: reason,
    });
  });

  return { cleanedRows, qualityLog: logRows };
}

/* ===========================
 * Synthetic Dataset Generator
 * (Ported from src/01_generate_data.py & 02_clean_data.py)
 * =========================== */

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function generateAndCleanSynthetic(seed, nOrders) {
  const rng = mulberry32(seed);
  const randUniform = (min, max) => min + rng() * (max - min);
  const randInt = (min, maxInclusive) => Math.floor(rng() * (maxInclusive - min + 1)) + min;
  const weightedChoice = (items, weights) => {
    const total = weights.reduce((a, b) => a + b, 0);
    let r = rng() * total;
    for (let i = 0; i < items.length; i += 1) {
      r -= weights[i];
      if (r <= 0) return items[i];
    }
    return items[items.length - 1];
  };

  const catalog = [
    ["ProBook 14 Laptop", "Electronics", "Laptops", "ApexTech", 520.0, 749.0],
    ["UltraView 27 Monitor", "Electronics", "Monitors", "ApexTech", 190.0, 299.0],
    ["NoiseFree ANC Headphones", "Electronics", "Audio", "ByteGear", 78.0, 149.0],
    ["SoundPulse Bluetooth Speaker", "Electronics", "Audio", "ByteGear", 42.0, 89.0],
    ["TabMate 11 Tablet", "Electronics", "Tablets", "ApexTech", 240.0, 379.0],
    ["MechKey Pro Keyboard", "Electronics", "Peripherals", "ByteGear", 45.0, 95.0],
    ["Precision Wireless Mouse", "Electronics", "Peripherals", "ByteGear", 18.0, 42.0],
    ["SmartDock USB-C Hub", "Electronics", "Peripherals", "ApexTech", 30.0, 69.0],
    ["StreamCam 4K Webcam", "Electronics", "Peripherals", "ByteGear", 55.0, 119.0],
    ["ErgoMesh Office Chair", "Furniture", "Chairs", "NovaHome", 135.0, 249.0],
    ["Executive Leather Chair", "Furniture", "Chairs", "NovaHome", 195.0, 349.0],
    ["Standing Desk Dual Motor", "Furniture", "Desks", "NovaHome", 260.0, 449.0],
    ["Compact Writing Desk", "Furniture", "Desks", "WorkSmart", 110.0, 189.0],
    ["5-Tier Modular Bookshelf", "Furniture", "Storage", "NovaHome", 85.0, 159.0],
    ["Mobile File Pedestal", "Furniture", "Storage", "WorkSmart", 72.0, 139.0],
    ["Conference Table 6-Seat", "Furniture", "Tables", "NovaHome", 310.0, 529.0],
    ["Acoustic Desk Divider", "Furniture", "Partitions", "WorkSmart", 48.0, 92.0],
    ["Premium A4 Paper Box (5 Reams)", "Office Supplies", "Paper", "EcoCraft", 16.0, 32.0],
    ["Recycled Legal Pads (12-Pack)", "Office Supplies", "Paper", "EcoCraft", 11.0, 24.0],
    ["Heavy-Duty 3-Ring Binders (6pk)", "Office Supplies", "Binders", "WorkSmart", 14.0, 29.0],
    ["Gel Ink Pens Box (24ct)", "Office Supplies", "Writing", "EcoCraft", 8.0, 19.0],
    ["Dry-Erase Whiteboard Markers", "Office Supplies", "Writing", "WorkSmart", 7.0, 16.0],
    ["Magnetic Glass Whiteboard 48x36", "Office Supplies", "Boards", "WorkSmart", 68.0, 129.0],
    ["Cross-Cut Paper Shredder", "Office Supplies", "Machines", "ApexTech", 58.0, 115.0],
    ["Thermal Label Printer", "Office Supplies", "Machines", "ByteGear", 64.0, 125.0],
    ["Desk Organizer Mesh Tray", "Office Supplies", "Storage", "EcoCraft", 12.0, 26.0],
    ["Laptop Sleeve 14-inch", "Accessories", "Bags", "EcoCraft", 14.0, 34.0],
    ["Commuter Tech Backpack", "Accessories", "Bags", "ByteGear", 34.0, 74.0],
    ["Braided USB-C Cable 2m (3pk)", "Accessories", "Cables", "ByteGear", 9.0, 22.0],
    ["65W GaN Fast Charger", "Accessories", "Power", "ApexTech", 19.0, 44.0],
    ["Surge Protector 8-Outlet", "Accessories", "Power", "ApexTech", 15.0, 36.0],
    ["Aluminum Laptop Riser", "Accessories", "Stands", "NovaHome", 21.0, 48.0],
    ["Anti-Glare Screen Filter 27", "Accessories", "Filters", "WorkSmart", 22.0, 49.0],
    ["Microfiber Cleaning Kit", "Accessories", "Care", "EcoCraft", 6.0, 15.0],
    ["Cable Management Tray Set", "Accessories", "Stands", "NovaHome", 13.0, 29.0],
  ];

  const rawProducts = catalog.map(([name, cat, subcat, brand, cost, price], idx) => {
    const jitter = round2(randUniform(-0.5, 0.5));
    return {
      product_id: 101 + idx,
      product_name: name,
      category: cat,
      subcategory: subcat,
      brand,
      unit_cost: round2(cost + jitter),
      list_price: round2(price + jitter),
    };
  });
  rawProducts[1].category = " electronics ";
  rawProducts[18].brand = "ecocraft";
  rawProducts[4].unit_cost = -Math.abs(rawProducts[4].unit_cost);
  rawProducts[20].unit_cost = -Math.abs(rawProducts[20].unit_cost);
  rawProducts.push({ ...rawProducts[0] }, { ...rawProducts[10] });

  const firstNames = [
    "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Karan", "Meera",
    "Arjun", "Divya", "Siddharth", "Neha", "Rahul", "Pooja", "Aditya", "Kavya",
    "Nikhil", "Ishita", "Varun", "Ritu",
  ];
  const lastNames = [
    "Sharma", "Patel", "Verma", "Nair", "Iyer", "Mehta", "Gupta", "Reddy",
    "Kulkarni", "Joshi", "Rao", "Das",
  ];
  const regionCities = {
    North: ["Delhi", "Jaipur", "Chandigarh", "Lucknow"],
    South: ["Bengaluru", "Chennai", "Hyderabad", "Kochi"],
    East: ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    West: ["Mumbai", "Pune", "Ahmedabad", "Surat"],
  };
  const regions = ["North", "South", "East", "West"];
  const regionProbs = [0.24, 0.30, 0.16, 0.30];
  const segments = ["Consumer", "Corporate", "Home Office"];
  const segmentProbs = [0.50, 0.32, 0.18];

  const rawCustomers = [];
  for (let idx = 1001; idx < 1121; idx += 1) {
    const reg = weightedChoice(regions, regionProbs);
    const cities = regionCities[reg];
    const city = cities[randInt(0, cities.length - 1)];
    const seg = weightedChoice(segments, segmentProbs);
    const name = `${firstNames[(idx - 1001) % firstNames.length]} ${lastNames[Math.floor((idx - 1001) / 3) % lastNames.length]}`;
    rawCustomers.push({ customer_id: idx, customer_name: name, region: reg, city, segment: seg });
  }
  [5, 29, 77].forEach((i) => { rawCustomers[i].city = ""; });
  rawCustomers[12].region = " north ";
  rawCustomers[44].region = "WEST";
  rawCustomers[88].segment = "corporate ";
  rawCustomers.push({ ...rawCustomers[3] }, { ...rawCustomers[40] }, { ...rawCustomers[95] });

  const monthWeights = [0.065, 0.062, 0.075, 0.072, 0.078, 0.082, 0.079, 0.083, 0.088, 0.095, 0.112, 0.109];
  const months = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
  const discountChoices = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30];
  const discountProbs = [0.35, 0.18, 0.20, 0.12, 0.09, 0.06];
  const returnReasons = ["Defective", "Late Delivery", "Wrong Item", "Customer Changed Mind"];

  const uniqueProds = rawProducts.slice(0, 35);
  const rawSales = [];
  for (let i = 0; i < nOrders; i += 1) {
    const month = weightedChoice(months, monthWeights);
    const maxDay = month === 2 ? 28 : ([4, 6, 9, 11].includes(month) ? 30 : 31);
    const day = randInt(1, maxDay);
    const orderDate = `2025-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;

    const prod = uniqueProds[randInt(0, uniqueProds.length - 1)];
    const cust = rawCustomers[randInt(0, 119)];
    const qty = randInt(1, 5);
    const unitPrice = prod.list_price;
    const disc = weightedChoice(discountChoices, discountProbs);
    const totalAmount = round2(qty * unitPrice * (1 - disc));
    const catClean = toTitleCase(prod.category.trim());

    let baseRet = 0.03;
    if (disc >= 0.2) baseRet += 0.16;
    else if (disc >= 0.15) baseRet += 0.05;
    if (catClean === "Furniture") baseRet += 0.04;
    else if (catClean === "Electronics") baseRet += 0.03;

    const isRet = rng() < baseRet ? 1 : 0;
    const reason = isRet === 1 ? returnReasons[randInt(0, returnReasons.length - 1)] : "";

    rawSales.push({
      sale_id: 10001 + i,
      order_date: orderDate,
      product_id: prod.product_id,
      customer_id: cust.customer_id,
      quantity: qty,
      unit_price: unitPrice,
      discount_pct: disc,
      total_amount: totalAmount,
      is_returned: isRet,
      return_reason: reason,
    });
  }

  // Inject data quality defects matching 01_generate_data.py
  const validIdx = (arr) => arr.filter((i) => i < rawSales.length);
  validIdx([15, 110, 245, 412, 590, 733, 910, 1120, 1345, 1520, 1740, 1905]).forEach((i) => {
    rawSales[i].order_date = "";
  });
  validIdx([25, 140, 310, 480, 650, 820, 1040, 1260, 1490, 1810]).forEach((i) => {
    const parts = String(rawSales[i].order_date).split("-");
    if (parts.length === 3) rawSales[i].order_date = `${parts[2]}/${parts[1]}/${parts[0]}`;
  });
  validIdx([40, 185, 355, 525, 705, 885, 1065, 1285, 1565, 1845]).forEach((i) => {
    rawSales[i].discount_pct = null;
  });
  validIdx([55, 220, 460, 890, 1320]).forEach((i) => { rawSales[i].quantity = -rawSales[i].quantity; });
  validIdx([610, 1150, 1680]).forEach((i) => { rawSales[i].quantity = 0; });
  validIdx([75, 390, 940, 1420]).forEach((i) => { rawSales[i].unit_price = -rawSales[i].unit_price; });
  validIdx([710, 1590]).forEach((i) => { rawSales[i].unit_price = 0; });
  validIdx([95, 430, 1020, 1610]).forEach((i) => { rawSales[i].discount_pct = -0.10; });
  validIdx([160, 570, 1180, 1770]).forEach((i) => { rawSales[i].discount_pct = 1.50; });
  validIdx([125, 510, 980, 1390, 1640, 1950]).forEach((i) => { rawSales[i].total_amount = null; });
  validIdx([205, 675, 1105, 1475, 1715, 1985]).forEach((i) => { rawSales[i].total_amount = 9999.99; });

  let retSeen = 0;
  for (let i = 0; i < rawSales.length && retSeen < 5; i += 1) {
    if (rawSales[i].is_returned === 1) {
      const val = rawSales[i].return_reason;
      rawSales[i].return_reason = retSeen % 2 === 0 ? `  ${val.toLowerCase()} ` : val.toUpperCase();
      retSeen += 1;
    }
  }
  validIdx(Array.from({ length: 15 }, (_, k) => (k + 1) * 10)).forEach((i) => {
    rawSales.push({ ...rawSales[i] });
  });

  return cleanAllTables(rawProducts, rawCustomers, rawSales);
}

function cleanAllTables(rawProducts, rawCustomers, rawSales) {
  const qualityLog = [];
  const addLog = (issue, ruleApplied, rowsAffected) => {
    qualityLog.push({ issue, rule_applied: ruleApplied, rows_affected: rowsAffected });
  };

  // Clean products
  const seenProd = new Set();
  const prodClean = [];
  let prodDups = 0;
  for (const p of rawProducts) {
    if (seenProd.has(p.product_id)) prodDups += 1;
    else {
      seenProd.add(p.product_id);
      prodClean.push({ ...p });
    }
  }
  addLog(
    "products.csv: Duplicate product_id rows",
    "Removed duplicate product_id rows keeping the first occurrence (no silent drops).",
    prodDups
  );

  const brandMap = {
    ecocraft: "EcoCraft",
    apextech: "ApexTech",
    bytegear: "ByteGear",
    novahome: "NovaHome",
    worksmart: "WorkSmart",
  };
  let prodTextChanged = 0;
  let prodBadCost = 0;
  prodClean.forEach((p) => {
    const fixedCat = toTitleCase(String(p.category).trim());
    const trimmedBrand = String(p.brand).trim();
    const fixedBrand = brandMap[trimmedBrand.toLowerCase()] || trimmedBrand;
    if (p.category !== fixedCat || p.brand !== fixedBrand) prodTextChanged += 1;
    p.category = fixedCat;
    p.brand = fixedBrand;
    p.product_name = String(p.product_name).trim();
    p.subcategory = toTitleCase(String(p.subcategory).trim());
    if (p.unit_cost <= 0) {
      prodBadCost += 1;
      p.unit_cost = round2(Math.abs(p.unit_cost));
    }
  });
  addLog(
    "products.csv: Inconsistent text whitespace/casing in category or brand",
    "Trimmed surrounding whitespace and normalized canonical title/brand casing.",
    prodTextChanged
  );
  addLog(
    "products.csv: Negative or non-positive unit_cost",
    "Converted negative unit_cost sign errors to positive absolute values.",
    prodBadCost
  );

  // Clean customers
  const seenCust = new Set();
  const custClean = [];
  let custDups = 0;
  for (const c of rawCustomers) {
    if (seenCust.has(c.customer_id)) custDups += 1;
    else {
      seenCust.add(c.customer_id);
      custClean.push({ ...c });
    }
  }
  addLog(
    "customers.csv: Duplicate customer_id rows",
    "Removed duplicate customer_id rows keeping the first occurrence.",
    custDups
  );

  let custTextChanged = 0;
  const cityFreqByRegion = {};
  custClean.forEach((c) => {
    const regNorm = toTitleCase(String(c.region).trim());
    const segNorm = toTitleCase(String(c.segment).trim());
    if (c.region !== regNorm || c.segment !== segNorm) custTextChanged += 1;
    c.region = regNorm;
    c.segment = segNorm;
    c.customer_name = String(c.customer_name).trim();
    const city = String(c.city || "").trim();
    if (city) {
      cityFreqByRegion[regNorm] = cityFreqByRegion[regNorm] || {};
      cityFreqByRegion[regNorm][city] = (cityFreqByRegion[regNorm][city] || 0) + 1;
    }
  });
  addLog(
    "customers.csv: Inconsistent text casing/whitespace in region or segment",
    "Stripped whitespace and standardized region and segment to Title Case.",
    custTextChanged
  );

  let missingCities = 0;
  custClean.forEach((c) => {
    if (!String(c.city || "").trim()) {
      missingCities += 1;
      const counts = cityFreqByRegion[c.region] || {};
      const modalCity = Object.keys(counts).sort((a, b) => counts[b] - counts[a])[0] || "Unknown";
      c.city = modalCity;
    }
  });
  addLog(
    "customers.csv: Missing city values",
    "Imputed missing customer city using the modal city of the customer's region.",
    missingCities
  );

  // Clean sales
  const seenSale = new Set();
  let salesClean = [];
  let saleDups = 0;
  for (const s of rawSales) {
    if (seenSale.has(s.sale_id)) saleDups += 1;
    else {
      seenSale.add(s.sale_id);
      salesClean.push({ ...s });
    }
  }
  addLog(
    "sales.csv: Duplicate sale_id rows",
    "Removed duplicate sale_id rows keeping the first occurrence.",
    saleDups
  );

  salesClean.sort((a, b) => a.sale_id - b.sale_id);

  let slashDates = 0;
  let missingDates = 0;
  salesClean.forEach((s) => {
    const raw = String(s.order_date || "").trim();
    if (!raw) {
      missingDates += 1;
      s.order_date = "";
    } else if (raw.includes("/")) {
      slashDates += 1;
      s.order_date = parseFlexibleDate(raw) || "";
    }
  });
  let prevDate = salesClean.find((s) => s.order_date)?.order_date || "2025-01-01";
  salesClean.forEach((s) => {
    if (s.order_date) prevDate = s.order_date;
    else s.order_date = prevDate;
  });
  addLog(
    "sales.csv: Non-ISO DD/MM/YYYY order_date format",
    "Parsed slash-delimited DD/MM/YYYY strings into standard ISO YYYY-MM-DD dates.",
    slashDates
  );
  addLog(
    "sales.csv: Missing order_date values",
    "Imputed missing order_date values by forward-filling chronologically by sale_id.",
    missingDates
  );

  const priceLookup = new Map(prodClean.map((p) => [p.product_id, p.list_price]));
  let badQty = 0;
  let badPrice = 0;
  let missingDisc = 0;
  let badDisc = 0;
  let mismatchTotal = 0;
  let reasonChanged = 0;

  salesClean.forEach((s) => {
    if (s.quantity <= 0) {
      badQty += 1;
      s.quantity = s.quantity < 0 ? Math.abs(s.quantity) : 1;
    }
    if (s.unit_price === null || s.unit_price <= 0) {
      badPrice += 1;
      s.unit_price = round2(priceLookup.get(s.product_id) || 100);
    }
    if (s.discount_pct === null || Number.isNaN(s.discount_pct)) {
      missingDisc += 1;
      s.discount_pct = 0.0;
    }
    if (s.discount_pct < 0 || s.discount_pct > 0.8) {
      badDisc += 1;
      s.discount_pct = s.discount_pct < 0 ? 0.0 : round2(Math.min(0.5, s.discount_pct / 10.0));
    }
    const expected = round2(s.quantity * s.unit_price * (1 - s.discount_pct));
    if (s.total_amount === null || Math.abs(s.total_amount - expected) > 0.02) {
      mismatchTotal += 1;
    }
    s.total_amount = expected;

    if (s.is_returned === 1) {
      const orig = String(s.return_reason || "");
      const fixed = toTitleCase(orig.trim());
      if (orig !== fixed) reasonChanged += 1;
      s.return_reason = fixed;
    } else {
      s.return_reason = "";
    }
  });

  addLog("sales.csv: Non-positive quantity (<= 0)", "Converted negative quantities via abs() and replaced zero quantities with 1.", badQty);
  addLog("sales.csv: Non-positive or missing unit_price", "Replaced non-positive unit_price values with the product's catalog list_price.", badPrice);
  addLog("sales.csv: Missing discount_pct values", "Filled missing discount_pct entries with 0.0 (no discount).", missingDisc);
  addLog("sales.csv: Out-of-range discount_pct (< 0 or > 0.80)", "Reset negative discounts to 0.0 and rescaled/capped out-of-bounds discounts within [0, 0.50].", badDisc);
  addLog("sales.csv: Missing or mismatched total_amount", "Recomputed total_amount as round(quantity * unit_price * (1 - discount_pct), 2).", mismatchTotal);
  addLog("sales.csv: Inconsistent whitespace/casing in return_reason", "Trimmed whitespace and applied Title Case to return_reason for returned orders.", reasonChanged);

  const merged = mergeWarehouseTables(salesClean, prodClean, custClean);
  return { merged, qualityLog };
}

/* ===========================
 * Formatting & Utility Helpers
 * =========================== */

function parseFlexibleDate(val) {
  const s = String(val || "").trim();
  if (!s) return null;
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s;
  const slashMatch = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (slashMatch) {
    const [, dd, mm, yyyy] = slashMatch;
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  const dt = new Date(s);
  if (!Number.isNaN(dt.getTime())) {
    return dt.toISOString().slice(0, 10);
  }
  return null;
}

function toTitleCase(str) {
  return str
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function round2(n) {
  return Math.round((Number(n) + Number.EPSILON) * 100) / 100;
}

function uniqueSorted(arr) {
  return Array.from(new Set(arr.filter((v) => v !== "" && v !== null && v !== undefined))).sort();
}

function formatCurrency(n) {
  return `$${Number(n || 0).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function formatCompactCurrency(n) {
  const val = Number(n || 0);
  if (Math.abs(val) >= 1000000) return `$${(val / 1000000).toFixed(1)}M`;
  if (Math.abs(val) >= 1000) return `$${(val / 1000).toFixed(1)}k`;
  return `$${val.toFixed(0)}`;
}

function formatInt(n) {
  return Math.round(Number(n || 0)).toLocaleString("en-US");
}

function truncateText(str, maxLen) {
  return str.length > maxLen ? `${str.slice(0, maxLen - 1)}…` : str;
}

function getCategoryColor(cat) {
  if (CATEGORY_COLORS[cat]) return CATEGORY_COLORS[cat];
  let hash = 0;
  for (let i = 0; i < cat.length; i += 1) {
    hash = (hash * 31 + cat.charCodeAt(i)) >>> 0;
  }
  return FALLBACK_PALETTE[hash % FALLBACK_PALETTE.length];
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
