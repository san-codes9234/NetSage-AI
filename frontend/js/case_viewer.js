/**
 * NetSage AI — Case Catalog & Diagnostic Console Controller
 */

window.initCaseViewer = function () {
  const caseGrid = document.getElementById('case-grid');
  const filterSearch = document.getElementById('filter-search');
  const filterCategory = document.getElementById('filter-category');
  const filterSeverity = document.getElementById('filter-severity');
  const filterStatus = document.getElementById('filter-status');
  const btnReset = document.getElementById('btn-reset-filters');
  const btnRunDiag = document.getElementById('btn-run-diagnosis');
  const btnValidateEv = document.getElementById('btn-validate-evidence');
  const btnResetCli = document.getElementById('btn-reset-cli');
  const btnClearCli = document.getElementById('btn-clear-cli');
  const btnCopyTerminal = document.getElementById('btn-copy-terminal');

  const inputSymptom = document.getElementById('diag-input-symptom');
  const inputTopology = document.getElementById('diag-input-topology');
  const inputCli = document.getElementById('diag-input-cli');

  // Load cases from backend
  async function loadCases() {
    try {
      caseGrid.innerHTML = '<div class="loading-spinner">Loading cases...</div>';
      const data = await NetSageAPI.getCases();
      window.NetSageState.cases = data.cases || [];
      renderCaseGrid(window.NetSageState.cases);
    } catch (err) {
      caseGrid.innerHTML = `<div class="error-box">Failed to load cases: ${window.escapeHTML(err.message)}</div>`;
    }
  }

  // Filter cases
  function applyFilters() {
    const q = (filterSearch.value || '').toLowerCase().trim();
    const cat = filterCategory.value;
    const sev = filterSeverity.value;
    const stat = filterStatus.value;

    const filtered = window.NetSageState.cases.filter(c => {
      const matchQ = !q || c.case_id.toLowerCase().includes(q) ||
        c.title.toLowerCase().includes(q) ||
        c.symptom.toLowerCase().includes(q) ||
        c.concept.toLowerCase().includes(q);
      const matchCat = !cat || c.category === cat;
      const matchSev = !sev || c.severity === sev;
      const matchStat = !stat || c.data_status === stat;
      return matchQ && matchCat && matchSev && matchStat;
    });

    renderCaseGrid(filtered);
  }

  // Render Grid
  function renderCaseGrid(cases) {
    if (!cases || cases.length === 0) {
      caseGrid.innerHTML = '<div class="placeholder-text">No cases match the selected filters.</div>';
      return;
    }

    caseGrid.innerHTML = '';
    cases.forEach(c => {
      const card = document.createElement('div');
      card.className = 'case-card';
      card.setAttribute('data-id', c.case_id);

      const sevClass = (c.severity || 'medium').toLowerCase();
      const isVerified = c.data_status === 'LAB_VERIFIED';
      const statusClass = isVerified ? 'lab_verified' : 'development';
      const statusLabel = isVerified ? 'REAL LAB VERIFIED' : 'DEVELOPMENT / UNVERIFIED';

      card.innerHTML = `
        <div>
          <div class="case-card-header">
            <span class="case-card-id">${window.escapeHTML(c.case_id)}</span>
            <span class="severity-badge ${sevClass}">${window.escapeHTML(c.severity)}</span>
          </div>
          <h3 class="case-card-title">${window.escapeHTML(c.title)}</h3>
          <p class="case-card-symptom">${window.escapeHTML(c.symptom)}</p>
        </div>
        <div class="case-card-footer">
          <span class="tag-domain">${window.escapeHTML(c.category)} · Layer ${window.escapeHTML(c.expected_osi_layer)}</span>
          <span class="status-badge ${statusClass}">${statusLabel}</span>
        </div>
      `;

      card.addEventListener('click', () => selectCase(c.case_id));
      caseGrid.appendChild(card);
    });
  }

  // Select a Case and Switch to Diagnostic Console
  window.selectCase = async function (caseId) {
    try {
      const data = await NetSageAPI.getCase(caseId);
      const c = data.case;
      window.NetSageState.selectedCaseId = caseId;
      window.NetSageState.selectedCase = c;
      window.NetSageState.currentDiagnosis = null;
      window.NetSageState.currentRuleFindings = null;
      window.NetSageState.currentCoverage = null;

      // Populate Diagnostic Panel Header
      document.getElementById('diag-case-id').textContent = c.case_id;
      document.getElementById('diag-case-title').textContent = c.title;

      // Populate Editable Lab Input Fields
      if (inputSymptom) inputSymptom.value = c.symptom || '';
      if (inputTopology) inputTopology.value = c.topology_notes || '';
      if (inputCli) inputCli.value = c.show_outputs || '';

      const sevBadge = document.getElementById('diag-case-sev');
      sevBadge.className = `severity-badge ${(c.severity || 'medium').toLowerCase()}`;
      sevBadge.textContent = c.severity;

      const isVerified = c.data_status === 'LAB_VERIFIED';
      const statusBadge = document.getElementById('diag-case-status');
      statusBadge.className = `status-badge ${isVerified ? 'lab_verified' : 'development'}`;
      statusBadge.textContent = isVerified ? 'REAL LAB VERIFIED' : 'DEVELOPMENT / UNVERIFIED';

      // Reset Results & Actions
      document.getElementById('coverage-summary-badge').textContent = 'Not Evaluated';
      document.getElementById('coverage-summary-badge').className = 'badge-tag';
      document.getElementById('coverage-body').innerHTML = '<p class="placeholder-text">Click "Validate Evidence Coverage" to inspect command presence and diagnostic gaps.</p>';

      document.getElementById('rule-findings-badge').textContent = '0 Findings';
      document.getElementById('rule-findings-badge').className = 'badge-tag';
      document.getElementById('rule-findings-body').innerHTML = '<p class="placeholder-text">Run diagnostics to evaluate deterministic checks.</p>';

      document.getElementById('ai-grounding-badge').textContent = 'Waiting';
      document.getElementById('ai-grounding-badge').className = 'badge-tag';
      document.getElementById('ai-diagnosis-body').innerHTML = '<p class="placeholder-text">AI diagnosis output will appear here after evidence analysis.</p>';

      document.getElementById('review-status-badge').textContent = 'PENDING REVIEW';
      document.getElementById('review-status-badge').className = 'badge-tag';

      document.getElementById('verification-status-badge').textContent = isVerified ? 'LAB VERIFIED' : 'UNVERIFIED';
      document.getElementById('verification-status-badge').className = `badge-tag status-badge ${isVerified ? 'lab_verified' : 'unverified'}`;

      // Reset verification fields
      const vEvidence = document.getElementById('verify-input-evidence');
      const vObserved = document.getElementById('verify-input-observed');
      const vFix = document.getElementById('verify-input-fix');
      if (vEvidence) vEvidence.value = '';
      if (vObserved) vObserved.value = '';
      if (vFix) vFix.value = c.expected_fix || '';

      document.getElementById('btn-run-diagnosis').disabled = false;
      document.getElementById('btn-review-accept').disabled = true;
      document.getElementById('btn-review-edit').disabled = true;
      document.getElementById('btn-review-reject').disabled = true;

      // Update Pipeline Bar
      setPipelineStep('step-evidence');

      // Switch to tab-diagnostics
      document.querySelectorAll('.nav-tabs .tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.app-main .tab-pane').forEach(p => p.classList.remove('active'));
      const diagTabBtn = document.querySelector('[data-tab="tab-diagnostics"]');
      if (diagTabBtn) diagTabBtn.classList.add('active');
      document.getElementById('tab-diagnostics').classList.add('active');

      window.showToast(`Loaded case ${c.case_id}`, 'info');

      // Run automatic coverage check
      if (c.show_outputs) {
        validateEvidence(false);
      }
    } catch (err) {
      window.showToast(`Failed to load case: ${err.message}`, 'error');
    }
  };

  // Helper: Update pipeline step
  function setPipelineStep(stepId) {
    const steps = ['step-evidence', 'step-coverage', 'step-rules', 'step-ai', 'step-review', 'step-verify'];
    const idx = steps.indexOf(stepId);
    steps.forEach((s, i) => {
      const el = document.getElementById(s);
      if (!el) return;
      if (i < idx) {
        el.className = 'pipeline-step completed';
      } else if (i === idx) {
        el.className = 'pipeline-step active';
      } else {
        el.className = 'pipeline-step';
      }
    });
  }

  // Validate Evidence Coverage
  async function validateEvidence(showFeedback = true) {
    const showOutputs = (inputCli ? inputCli.value : '').trim();
    const symptom = inputSymptom ? inputSymptom.value : '';
    const selectedCase = window.NetSageState.selectedCase || {};

    if (!showOutputs) {
      if (showFeedback) window.showToast('Please provide Cisco IOS CLI evidence in the textarea.', 'warning');
      return;
    }

    if (btnValidateEv) btnValidateEv.disabled = true;

    try {
      const res = await NetSageAPI.validateEvidence({
        show_outputs: showOutputs,
        symptom: symptom,
        category: selectedCase.category || ''
      });

      const report = res.report;
      window.NetSageState.currentCoverage = report;
      renderEvidenceCoverage(report);
      setPipelineStep('step-coverage');

      if (showFeedback) {
        window.showToast(`Evidence validated: ${report.present_count} commands detected.`, 'success');
      }
    } catch (err) {
      if (showFeedback) window.showToast(`Validation error: ${err.message}`, 'error');
    } finally {
      if (btnValidateEv) btnValidateEv.disabled = false;
    }
  }

  // Render Evidence Coverage Table & Gap Analysis
  function renderEvidenceCoverage(report) {
    const badge = document.getElementById('coverage-summary-badge');
    const container = document.getElementById('coverage-body');
    if (!badge || !container) return;

    container.innerHTML = '';
    badge.textContent = `${report.present_count} / ${report.total_supported} Commands Present`;
    badge.className = `badge-tag ${report.present_count >= 2 ? 'status-badge lab_verified' : 'status-badge synthetic'}`;

    // Coverage Table
    const table = document.createElement('table');
    table.className = 'coverage-table';
    table.innerHTML = `
      <thead>
        <tr>
          <th>Command</th>
          <th>Domain / Purpose</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody></tbody>
    `;
    const tbody = table.querySelector('tbody');

    (report.coverages || []).forEach(c => {
      const tr = document.createElement('tr');
      const isPresent = c.status === 'PRESENT';
      tr.innerHTML = `
        <td class="coverage-cmd-name">${window.escapeHTML(c.command)}</td>
        <td style="color: var(--text-secondary); font-size: 11px;">${window.escapeHTML(c.description)}</td>
        <td>
          <span class="coverage-badge ${isPresent ? 'present' : 'missing'}">
            ${isPresent ? 'PRESENT' : 'MISSING'}
          </span>
        </td>
      `;
      tbody.appendChild(tr);
    });

    container.appendChild(table);

    // Gap Analysis Box
    if (report.gap_analysis && report.gap_analysis.length > 0) {
      const gapBox = document.createElement('div');
      gapBox.className = 'coverage-gap-box';
      gapBox.innerHTML = `
        <div class="coverage-gap-title">Diagnostic Information Gaps & Missing Evidence</div>
        <ul class="coverage-gap-list">
          ${report.gap_analysis.map(g => `<li>${window.escapeHTML(g)}</li>`).join('')}
        </ul>
      `;
      container.appendChild(gapBox);
    }
  }

  // Run Diagnostics (Analyzes user-supplied evidence in the textarea)
  btnRunDiag.addEventListener('click', async () => {
    const caseId = window.NetSageState.selectedCaseId || 'CUSTOM-LAB';
    const userSymptom = (inputSymptom ? inputSymptom.value : '').trim();
    const userTopology = (inputTopology ? inputTopology.value : '').trim();
    const userCli = (inputCli ? inputCli.value : '').trim();
    const selectedCase = window.NetSageState.selectedCase || {};

    btnRunDiag.disabled = true;
    btnRunDiag.textContent = 'Analyzing Network Evidence...';

    try {
      const payload = {
        case_id: caseId,
        title: selectedCase.title || 'Live Packet Tracer Lab Diagnosis',
        category: selectedCase.category || 'VLAN',
        concept: selectedCase.concept || 'Diagnostic Analysis',
        severity: selectedCase.severity || 'HIGH',
        symptom: userSymptom,
        topology_notes: userTopology,
        show_outputs: userCli,
        device_context: selectedCase.device_context || {}
      };

      const res = await NetSageAPI.diagnoseCustom(payload);
      const ruleEngine = res.rule_engine;
      const aiDiag = res.ai_diagnosis;
      const evCoverage = res.evidence_coverage;

      window.NetSageState.currentRuleFindings = ruleEngine;
      window.NetSageState.currentDiagnosis = aiDiag;
      window.NetSageState.currentCoverage = evCoverage;

      // 1. Render Evidence Coverage
      if (evCoverage) {
        renderEvidenceCoverage(evCoverage);
      }

      // 2. Render Rule Checker Findings (10 rules)
      renderRuleFindings(ruleEngine);

      // 3. Render AI Diagnosis
      renderAIDiagnosis(aiDiag);

      // 4. Update Pipeline Bar
      setPipelineStep('step-ai');

      // 5. Enable Human Review Console
      document.getElementById('btn-review-accept').disabled = false;
      document.getElementById('btn-review-edit').disabled = false;
      document.getElementById('btn-review-reject').disabled = false;

      // 6. Pre-populate Verification fix if available
      const vFix = document.getElementById('verify-input-fix');
      if (vFix && aiDiag.fix_steps && aiDiag.fix_steps.length > 0) {
        vFix.value = aiDiag.fix_steps.join('\n');
      }

      window.showToast('Diagnostic analysis complete. Ready for human review.', 'success');
    } catch (err) {
      window.showToast(`Diagnostic failed: ${err.message}`, 'error');
    } finally {
      btnRunDiag.disabled = false;
      btnRunDiag.textContent = 'Run Diagnostics';
    }
  });

  // Render Deterministic Rule Findings
  function renderRuleFindings(ruleEngine) {
    const badge = document.getElementById('rule-findings-badge');
    const container = document.getElementById('rule-findings-body');
    container.innerHTML = '';

    if (!ruleEngine || !ruleEngine.findings || ruleEngine.findings.length === 0) {
      badge.textContent = '0 Flags';
      badge.className = 'badge-tag';
      container.innerHTML = '<p class="placeholder-text">Clean evaluation: No deterministic rule violations detected across all 10 checks (Duplicate IP, Subnet Boundary, Gateway Mismatch, Interface Down, Missing VLAN, Missing Route, Trunk/Native VLAN, ACL Drops, DHCP Failures, NAT Mismatches).</p>';
      return;
    }

    badge.textContent = `${ruleEngine.findings.length} Violation(s) Flagged`;
    badge.className = 'badge-tag severity-badge critical';

    ruleEngine.findings.forEach(f => {
      const item = document.createElement('div');
      item.className = 'finding-item';
      item.innerHTML = `
        <div class="finding-title">
          <span>[${window.escapeHTML(f.rule_id)}] ${window.escapeHTML(f.rule_name)}</span>
          <span class="severity-badge ${(f.severity || 'high').toLowerCase()}">${window.escapeHTML(f.severity)}</span>
        </div>
        <div class="finding-evidence">Evidence: ${window.escapeHTML(f.evidence)}</div>
        <div class="finding-action">Recommended Action: ${window.escapeHTML(f.recommended_action)}</div>
      `;
      container.appendChild(item);
    });
  }

  // Render AI Diagnosis
  function renderAIDiagnosis(diag) {
    const badge = document.getElementById('ai-grounding-badge');
    const container = document.getElementById('ai-diagnosis-body');
    container.innerHTML = '';

    const grounding = diag.evidence_grounding_status || 'UNVERIFIED';
    badge.textContent = `Grounding: ${grounding}`;
    badge.className = `badge-tag ${grounding === 'VERIFIED' ? 'status-badge lab_verified' : (grounding === 'PARTIALLY_VERIFIED' ? 'status-badge synthetic' : 'severity-badge critical')}`;

    const metricRow = document.createElement('div');
    metricRow.className = 'diag-metric-row';
    metricRow.innerHTML = `
      <div class="diag-metric">
        <div class="label">OSI Layer</div>
        <div class="value">Layer ${window.escapeHTML(diag.osi_layer)}</div>
      </div>
      <div class="diag-metric">
        <div class="label">AI Confidence</div>
        <div class="value">${Math.round(diag.confidence * 100)}%</div>
      </div>
      <div class="diag-metric">
        <div class="label">Engine Mode</div>
        <div class="value" style="font-size: 13px;">${window.escapeHTML(diag.ai_provider)}</div>
      </div>
    `;
    container.appendChild(metricRow);

    const rootCauseBlock = document.createElement('div');
    rootCauseBlock.className = 'case-detail-block';
    rootCauseBlock.innerHTML = `
      <label>Diagnosed Root Cause</label>
      <p class="symptom-text" style="color: var(--text-primary); font-weight: 500;">${window.escapeHTML(diag.root_cause)}</p>
    `;
    container.appendChild(rootCauseBlock);

    // Evidence Citations
    if (diag.evidence && diag.evidence.length > 0) {
      const evBlock = document.createElement('div');
      evBlock.className = 'case-detail-block';
      evBlock.innerHTML = '<label>Evidence Citations</label>';

      const evList = document.createElement('ul');
      evList.style.paddingLeft = '18px';
      evList.style.fontSize = '12px';
      evList.style.color = 'var(--text-secondary)';

      diag.evidence.forEach(e => {
        const li = document.createElement('li');
        const evText = typeof e === 'string' ? e : e.text;
        const evVer = typeof e === 'object' ? (e.verification || 'VERIFIED') : 'VERIFIED';
        const tagClass = evVer === 'VERIFIED' ? 'evidence-tag-verified' : 'evidence-tag-partial';

        li.innerHTML = `<span>${window.escapeHTML(evText)}</span> <span class="${tagClass}">[${window.escapeHTML(evVer)}]</span>`;
        evList.appendChild(li);
      });

      evBlock.appendChild(evList);
      container.appendChild(evBlock);
    }

    // Recommended Next Command
    if (diag.next_command) {
      const nextBlock = document.createElement('div');
      nextBlock.className = 'case-detail-block';
      nextBlock.innerHTML = `
        <label>Next Diagnostic Verification Command</label>
        <div class="fix-box">${window.escapeHTML(diag.next_command)}</div>
      `;
      container.appendChild(nextBlock);
    }

    // Recommended Cisco IOS Fix Steps
    if (diag.fix_steps && diag.fix_steps.length > 0) {
      const fixBlock = document.createElement('div');
      fixBlock.className = 'case-detail-block';
      fixBlock.innerHTML = `
        <label>Recommended Cisco IOS Fix (Requires Human Review)</label>
        <div class="fix-box">${diag.fix_steps.map(s => window.escapeHTML(s)).join('<br>')}</div>
      `;
      container.appendChild(fixBlock);
    }
  }

  // Event Listeners for Evidence Actions
  if (btnValidateEv) {
    btnValidateEv.addEventListener('click', () => validateEvidence(true));
  }

  if (btnResetCli) {
    btnResetCli.addEventListener('click', () => {
      const c = window.NetSageState.selectedCase;
      if (c && inputCli) {
        inputCli.value = c.show_outputs || '';
        if (inputSymptom) inputSymptom.value = c.symptom || '';
        if (inputTopology) inputTopology.value = c.topology_notes || '';
        window.showToast('Reset evidence to original case default.', 'info');
      }
    });
  }

  if (btnClearCli) {
    btnClearCli.addEventListener('click', () => {
      if (inputCli) {
        inputCli.value = '';
        window.showToast('Cleared CLI evidence textarea.', 'info');
      }
    });
  }

  if (btnCopyTerminal) {
    btnCopyTerminal.addEventListener('click', () => {
      if (inputCli && inputCli.value) {
        navigator.clipboard.writeText(inputCli.value).then(() => {
          window.showToast('CLI evidence copied to clipboard.', 'info');
        }).catch(() => {
          window.showToast('Failed to copy CLI text.', 'error');
        });
      }
    });
  }

  // Filter Listeners
  if (filterSearch) filterSearch.addEventListener('input', applyFilters);
  if (filterCategory) filterCategory.addEventListener('change', applyFilters);
  if (filterSeverity) filterSeverity.addEventListener('change', applyFilters);
  if (filterStatus) filterStatus.addEventListener('change', applyFilters);
  if (btnReset) {
    btnReset.addEventListener('click', () => {
      if (filterSearch) filterSearch.value = '';
      if (filterCategory) filterCategory.value = '';
      if (filterSeverity) filterSeverity.value = '';
      if (filterStatus) filterStatus.value = '';
      applyFilters();
    });
  }

  // Initial Load
  loadCases();
};
