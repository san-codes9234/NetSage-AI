/**
 * NetSage AI — Executive Dashboard & Responsible AI Log Controller
 */

let chartCategories = null;
let chartSeverities = null;
let chartOSI = null;
let chartReviews = null;
let lastStatsData = null;
let currentAuditFilter = 'ALL';

window.initDashboard = function () {
  window.refreshDashboard();
  window.refreshResponsibleAILog();

  // Audit Log Filter Button Handlers
  const btnAll = document.getElementById('filter-audit-all');
  const btnOp = document.getElementById('filter-audit-operator');
  const btnSeed = document.getElementById('filter-audit-seed');

  function setAuditFilter(filterMode, activeBtn) {
    currentAuditFilter = filterMode;
    [btnAll, btnOp, btnSeed].forEach(b => { if (b) b.classList.remove('active'); });
    if (activeBtn) activeBtn.classList.add('active');
    window.refreshResponsibleAILog();
  }

  if (btnAll) btnAll.addEventListener('click', () => setAuditFilter('ALL', btnAll));
  if (btnOp) btnOp.addEventListener('click', () => setAuditFilter('OPERATOR', btnOp));
  if (btnSeed) btnSeed.addEventListener('click', () => setAuditFilter('SEED', btnSeed));
};

// Theme Change Handler for Charts
window.onThemeChange = function (theme) {
  if (lastStatsData) {
    renderCategoryChart(lastStatsData.category_counts || {}, theme);
    renderSeverityChart(lastStatsData.severity_counts || {}, theme);
    renderOSIChart(lastStatsData.osi_layer_counts || {}, theme);
    renderReviewChart(lastStatsData.review_counts || {}, theme);
  }
};

// Refresh Dashboard Analytics & KPIs
window.refreshDashboard = async function () {
  try {
    const res = await NetSageAPI.getDashboardStats();
    const stats = res.stats;
    lastStatsData = stats;

    const theme = window.NetSageState.currentTheme || 'dark';

    // 1. Update KPI Cards
    const elTotal = document.getElementById('kpi-total-cases');
    const elStatus = document.getElementById('kpi-status-breakdown');
    const elVerified = document.getElementById('kpi-lab-verified');
    const elVerifiedSub = document.getElementById('kpi-verified-sub');
    const elAgreement = document.getElementById('kpi-agreement-rate');
    const elReviewed = document.getElementById('kpi-total-reviewed');
    const elReviewedSub = document.getElementById('kpi-reviewed-sub');
    const elResp = document.getElementById('kpi-responsible-count');
    const elRespSub = document.getElementById('kpi-responsible-sub');

    if (elTotal) elTotal.textContent = stats.total_cases;
    if (elStatus) elStatus.textContent = `Development: ${stats.synthetic_cases} | Verified: ${stats.lab_verified_cases}`;
    if (elVerified) elVerified.textContent = stats.lab_verified_cases || 0;
    if (elVerifiedSub) elVerifiedSub.textContent = `${stats.lab_verified_cases || 0} Distinct Lab Verified`;

    const agreementVal = stats.agreement_rate_percent !== null ? `${stats.agreement_rate_percent}%` : 'N/A';
    if (elAgreement) elAgreement.textContent = agreementVal;

    if (elReviewed) elReviewed.textContent = stats.total_genuine_reviewed || 0;
    const rCounts = stats.review_counts || {};
    if (elReviewedSub) elReviewedSub.textContent = `${rCounts.accepted || 0} Accepted | ${rCounts.edited || 0} Edited | ${rCounts.rejected || 0} Rejected`;

    if (elResp) elResp.textContent = stats.genuine_corrections_count || 0;
    if (elRespSub) elRespSub.textContent = `${stats.genuine_corrections_count || 0} Operator (${stats.seed_corrections_count || 0} Demo Case Studies)`;

    // 2. Render Charts
    renderCategoryChart(stats.category_counts || {}, theme);
    renderSeverityChart(stats.severity_counts || {}, theme);
    renderOSIChart(stats.osi_layer_counts || {}, theme);
    renderReviewChart(stats.review_counts || {}, theme);
  } catch (err) {
    console.error('Failed to load dashboard stats:', err);
  }
};

// Render Responsible AI Audit Table
window.refreshResponsibleAILog = async function () {
  const tbody = document.getElementById('audit-table-body');
  if (!tbody) return;

  try {
    tbody.innerHTML = '<tr><td colspan="8" class="loading-cell">Loading audit records...</td></tr>';
    const res = await NetSageAPI.getResponsibleAILog();
    const allLogs = res.logs || [];

    let filteredLogs = allLogs;
    if (currentAuditFilter === 'OPERATOR') {
      filteredLogs = allLogs.filter(l => !l.is_seed);
    } else if (currentAuditFilter === 'SEED') {
      filteredLogs = allLogs.filter(l => Boolean(l.is_seed));
    }

    if (filteredLogs.length === 0) {
      const msg = currentAuditFilter === 'OPERATOR' 
        ? 'No genuine operator corrections recorded yet. Reviews will appear after live AI diagnoses are edited or rejected.'
        : 'No audit records match the selected filter.';

      tbody.innerHTML = `
        <tr>
          <td colspan="8" class="empty-state-cell" style="padding: 0;">
            <div class="empty-state-box">
              <div class="empty-state-title">No audit records found.</div>
              <div class="empty-state-desc">${window.escapeHTML(msg)}</div>
            </div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = '';
    filteredLogs.forEach(log => {
      const tr = document.createElement('tr');
      let humanCorrectionText = log.human_correction;
      try {
        const parsed = JSON.parse(log.human_correction);
        if (parsed.root_cause) humanCorrectionText = parsed.root_cause;
      } catch (e) {}

      const isSeed = Boolean(log.is_seed);
      const typeBadge = isSeed
        ? '<span class="badge-tag status-badge synthetic" style="font-size: 10px;">DEMO SEED</span>'
        : '<span class="badge-tag status-badge lab_verified" style="font-size: 10px;">OPERATOR</span>';

      const vStatus = log.verification_status || log.review_verification_status || 'UNVERIFIED';
      const vBadge = vStatus === 'LAB_VERIFIED'
        ? '<span class="status-badge lab_verified" style="font-size: 10px;">LAB VERIFIED</span>'
        : (vStatus === 'VERIFICATION_FAILED' ? '<span class="status-badge verification_failed" style="font-size: 10px;">FAILED</span>' : '<span class="status-badge unverified" style="font-size: 10px;">UNVERIFIED</span>');

      tr.innerHTML = `
        <td>${typeBadge}</td>
        <td><strong style="font-family: 'JetBrains Mono', monospace;">${window.escapeHTML(log.case_id)}</strong></td>
        <td>${window.escapeHTML(log.reviewer_name || 'Network Operator')}</td>
        <td><div style="max-width: 220px; font-size: 12px; color: var(--text-secondary);">${window.escapeHTML(log.ai_fault_summary)}</div></td>
        <td>
          <div style="font-weight: 500; font-size: 12px; color: var(--accent-cyan); margin-bottom: 2px;">
            ${window.escapeHTML(humanCorrectionText)}
          </div>
          <div style="font-size: 11px; color: var(--text-muted);">
            Cause: ${window.escapeHTML(log.root_cause_of_ai_error)}
          </div>
        </td>
        <td><div style="max-width: 200px; font-size: 12px; color: var(--text-secondary);">${window.escapeHTML(log.learning_note)}</div></td>
        <td>${vBadge}</td>
        <td style="font-size: 11px; color: var(--text-muted); white-space: nowrap;">${window.escapeHTML(log.timestamp || '')}</td>
      `;

      tbody.appendChild(tr);
    });
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="8" class="error-box">Failed to load audit records: ${window.escapeHTML(err.message)}</td></tr>`;
  }
};

// Category Chart
function renderCategoryChart(data, theme) {
  const ctx = document.getElementById('chart-categories');
  if (!ctx) return;
  if (chartCategories) chartCategories.destroy();

  const labels = Object.keys(data);
  const values = Object.values(data);
  const isDark = theme === 'dark';

  chartCategories = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Cases',
        data: values,
        backgroundColor: '#3d5afe',
        borderColor: '#2e46d8',
        borderWidth: 1,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          grid: { color: isDark ? '#1a2238' : '#edf2f7' },
          ticks: { color: isDark ? '#94a3b8' : '#475569', font: { family: 'JetBrains Mono', size: 10 } }
        },
        y: {
          grid: { color: isDark ? '#1a2238' : '#edf2f7' },
          ticks: { color: isDark ? '#94a3b8' : '#475569', precision: 0, font: { family: 'JetBrains Mono', size: 10 } }
        }
      }
    }
  });
}

// Severity Chart
function renderSeverityChart(data, theme) {
  const ctx = document.getElementById('chart-severities');
  if (!ctx) return;
  if (chartSeverities) chartSeverities.destroy();

  const labels = Object.keys(data);
  const values = Object.values(data);

  const colors = labels.map(l => {
    switch (l.toUpperCase()) {
      case 'CRITICAL': return '#ff3d00';
      case 'HIGH': return '#ff9100';
      case 'MEDIUM': return '#3d5afe';
      case 'LOW': return '#00e676';
      default: return '#94a3b8';
    }
  });

  chartSeverities = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: values,
        backgroundColor: colors,
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: { color: theme === 'dark' ? '#94a3b8' : '#475569', font: { family: 'Inter', size: 11 } }
        }
      }
    }
  });
}

// OSI Layer Chart
function renderOSIChart(data, theme) {
  const ctx = document.getElementById('chart-osi');
  if (!ctx) return;
  if (chartOSI) chartOSI.destroy();

  const labels = Object.keys(data).map(k => `Layer ${k}`);
  const values = Object.values(data);
  const isDark = theme === 'dark';

  chartOSI = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Cases',
        data: values,
        backgroundColor: '#00e5ff',
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          grid: { color: isDark ? '#1a2238' : '#edf2f7' },
          ticks: { color: isDark ? '#94a3b8' : '#475569', font: { family: 'JetBrains Mono', size: 10 } }
        },
        y: {
          grid: { color: isDark ? '#1a2238' : '#edf2f7' },
          ticks: { color: isDark ? '#94a3b8' : '#475569', precision: 0, font: { family: 'JetBrains Mono', size: 10 } }
        }
      }
    }
  });
}

// Review Outcomes Chart
function renderReviewChart(data, theme) {
  const ctx = document.getElementById('chart-reviews');
  if (!ctx) return;
  if (chartReviews) chartReviews.destroy();

  const accepted = data.accepted || 0;
  const edited = data.edited || 0;
  const rejected = data.rejected || 0;
  const total = accepted + edited + rejected;

  const labels = total === 0 ? ['No Reviews Recorded'] : ['Accepted', 'Edited', 'Rejected'];
  const values = total === 0 ? [1] : [accepted, edited, rejected];
  const bgColors = total === 0 ? ['#232d4b'] : ['#00e676', '#ff9100', '#ff3d00'];

  chartReviews = new Chart(ctx, {
    type: 'pie',
    data: {
      labels: labels,
      datasets: [{
        data: values,
        backgroundColor: bgColors,
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: { color: theme === 'dark' ? '#94a3b8' : '#475569', font: { family: 'Inter', size: 11 } }
        }
      }
    }
  });
}
