/**
 * NetSage AI — Human-in-the-Loop Review & Packet Tracer Verification Controller
 */

window.initReviewConsole = function () {
  const btnAccept = document.getElementById('btn-review-accept');
  const btnEdit = document.getElementById('btn-review-edit');
  const btnReject = document.getElementById('btn-review-reject');

  const modalEdit = document.getElementById('modal-edit');
  const modalReject = document.getElementById('modal-reject');
  const btnSubmitEdit = document.getElementById('btn-submit-edit');
  const btnSubmitReject = document.getElementById('btn-submit-reject');

  const btnRecordVerification = document.getElementById('btn-record-verification');

  // Modal Close Handlers
  document.querySelectorAll('[data-close]').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-close');
      const el = document.getElementById(target);
      if (el) el.classList.remove('open');
    });
  });

  // 1. ACCEPT AI DIAGNOSIS
  if (btnAccept) {
    btnAccept.addEventListener('click', async () => {
      const caseId = window.NetSageState.selectedCaseId;
      const diag = window.NetSageState.currentDiagnosis;
      if (!caseId || !diag) return;

      btnAccept.disabled = true;

      try {
        const payload = {
          review_status: 'ACCEPTED',
          reviewer_name: 'Lead Network Engineer',
          original_ai_diagnosis: diag,
          final_diagnosis: diag,
          reviewer_reason: 'AI diagnosis and remediation steps verified technically accurate against Cisco IOS evidence.',
          applied_fix_verified: false,
          verification_status: 'UNVERIFIED'
        };

        const res = await NetSageAPI.submitReview(caseId, payload);
        window.NetSageState.lastReviewId = res.result ? res.result.review_id : null;

        const badge = document.getElementById('review-status-badge');
        if (badge) {
          badge.textContent = 'ACCEPTED';
          badge.className = 'badge-tag status-badge lab_verified';
        }

        window.showToast(`Case ${caseId} diagnosis ACCEPTED. Proceed to Packet Tracer verification.`, 'success');

        if (window.refreshDashboard) window.refreshDashboard();
        if (window.refreshResponsibleAILog) window.refreshResponsibleAILog();
      } catch (err) {
        window.showToast(`Failed to record review: ${err.message}`, 'error');
      } finally {
        btnAccept.disabled = false;
      }
    });
  }

  // 2. OPEN EDIT & CORRECTION MODAL
  if (btnEdit) {
    btnEdit.addEventListener('click', () => {
      const diag = window.NetSageState.currentDiagnosis;
      if (!diag) return;

      // Pre-populate modal fields with current diagnosis
      const elRoot = document.getElementById('edit-root-cause');
      const elOsi = document.getElementById('edit-osi-layer');
      const elNext = document.getElementById('edit-next-command');
      const elFix = document.getElementById('edit-fix-steps');
      const elReason = document.getElementById('edit-reason');
      const elCheck = document.getElementById('edit-verified-checkbox');

      if (elRoot) elRoot.value = diag.root_cause || '';
      if (elOsi) elOsi.value = diag.osi_layer || 3;
      if (elNext) elNext.value = diag.next_command || '';
      if (elFix) elFix.value = (diag.fix_steps || []).join('\n');
      if (elReason) elReason.value = '';
      if (elCheck) elCheck.checked = false;

      if (modalEdit) modalEdit.classList.add('open');
    });
  }

  // 3. SUBMIT EDIT CORRECTION
  if (btnSubmitEdit) {
    btnSubmitEdit.addEventListener('click', async () => {
      const caseId = window.NetSageState.selectedCaseId;
      const diag = window.NetSageState.currentDiagnosis;
      if (!caseId || !diag) return;

      const reason = (document.getElementById('edit-reason').value || '').trim();
      if (!reason) {
        window.showToast('Correction reason is mandatory under Cisco governance.', 'warning');
        return;
      }

      const reviewerName = (document.getElementById('edit-reviewer-name').value || '').trim() || 'Senior Network Engineer';
      const rootCause = (document.getElementById('edit-root-cause').value || '').trim();
      const osiLayer = parseInt(document.getElementById('edit-osi-layer').value, 10);
      const nextCmd = (document.getElementById('edit-next-command').value || '').trim();
      const fixSteps = (document.getElementById('edit-fix-steps').value || '').split('\n').map(s => s.trim()).filter(Boolean);
      const verifiedInLab = document.getElementById('edit-verified-checkbox').checked;

      btnSubmitEdit.disabled = true;

      try {
        const finalDiagnosis = {
          root_cause: rootCause,
          osi_layer: osiLayer,
          confidence: 1.0,
          next_command: nextCmd,
          fix_steps: fixSteps,
          evidence: diag.evidence || [],
          evidence_grounding_status: 'VERIFIED'
        };

        const payload = {
          review_status: 'EDITED',
          reviewer_name: reviewerName,
          original_ai_diagnosis: diag,
          final_diagnosis: finalDiagnosis,
          reviewer_reason: reason,
          applied_fix_verified: verifiedInLab,
          verification_status: verifiedInLab ? 'LAB_VERIFIED' : 'UNVERIFIED',
          ai_fault_summary: `AI Diagnosed: ${diag.root_cause}`,
          root_cause_of_ai_error: reason,
          learning_note: `Human engineer corrected diagnosis to '${rootCause}' (Layer ${osiLayer}) and verified remediation steps.`
        };

        const res = await NetSageAPI.submitReview(caseId, payload);
        window.NetSageState.lastReviewId = res.result ? res.result.review_id : null;

        if (modalEdit) modalEdit.classList.remove('open');

        const badge = document.getElementById('review-status-badge');
        if (badge) {
          badge.textContent = 'EDITED & CORRECTED';
          badge.className = 'badge-tag status-badge synthetic';
        }

        window.showToast(`Human correction recorded for Case ${caseId}. Audit log updated.`, 'success');

        if (window.refreshDashboard) window.refreshDashboard();
        if (window.refreshResponsibleAILog) window.refreshResponsibleAILog();
      } catch (err) {
        window.showToast(`Failed to record correction: ${err.message}`, 'error');
      } finally {
        btnSubmitEdit.disabled = false;
      }
    });
  }

  // 4. OPEN REJECT MODAL
  if (btnReject) {
    btnReject.addEventListener('click', () => {
      const elReason = document.getElementById('reject-reason');
      if (elReason) elReason.value = '';
      if (modalReject) modalReject.classList.add('open');
    });
  }

  // 5. SUBMIT REJECT
  if (btnSubmitReject) {
    btnSubmitReject.addEventListener('click', async () => {
      const caseId = window.NetSageState.selectedCaseId;
      const diag = window.NetSageState.currentDiagnosis;
      if (!caseId || !diag) return;

      const reason = (document.getElementById('reject-reason').value || '').trim();
      if (!reason) {
        window.showToast('Rejection reason is mandatory under Cisco governance.', 'warning');
        return;
      }

      const reviewerName = (document.getElementById('reject-reviewer-name').value || '').trim() || 'Network Operations Lead';

      btnSubmitReject.disabled = true;

      try {
        const payload = {
          review_status: 'REJECTED',
          reviewer_name: reviewerName,
          original_ai_diagnosis: diag,
          final_diagnosis: {
            root_cause: `REJECTED: ${reason}`,
            osi_layer: diag.osi_layer || 3,
            confidence: 0.0,
            next_command: 'Escalate to Senior Tier-3 Engineering',
            fix_steps: ['Hold remediation pending policy review']
          },
          reviewer_reason: reason,
          applied_fix_verified: false,
          verification_status: 'UNVERIFIED',
          ai_fault_summary: `AI Suggested: ${diag.root_cause}`,
          root_cause_of_ai_error: reason,
          learning_note: `Diagnosis rejected by operator: ${reason}`
        };

        const res = await NetSageAPI.submitReview(caseId, payload);
        window.NetSageState.lastReviewId = res.result ? res.result.review_id : null;

        if (modalReject) modalReject.classList.remove('open');

        const badge = document.getElementById('review-status-badge');
        if (badge) {
          badge.textContent = 'REJECTED';
          badge.className = 'badge-tag severity-badge critical';
        }

        window.showToast(`Diagnosis REJECTED for Case ${caseId}. Audit log updated.`, 'warning');

        if (window.refreshDashboard) window.refreshDashboard();
        if (window.refreshResponsibleAILog) window.refreshResponsibleAILog();
      } catch (err) {
        window.showToast(`Failed to record rejection: ${err.message}`, 'error');
      } finally {
        btnSubmitReject.disabled = false;
      }
    });
  }

  // 6. RECORD PACKET TRACER LAB VERIFICATION
  if (btnRecordVerification) {
    btnRecordVerification.addEventListener('click', async () => {
      const caseId = window.NetSageState.selectedCaseId || 'CUSTOM-LAB';
      const vEvidence = (document.getElementById('verify-input-evidence').value || '').trim();
      const vResult = document.getElementById('verify-select-result').value;
      const vReviewer = (document.getElementById('verify-input-reviewer').value || '').trim() || 'Network Operations Lead';
      const vObserved = (document.getElementById('verify-input-observed').value || '').trim();
      const vFix = (document.getElementById('verify-input-fix').value || '').trim();

      if (!vEvidence) {
        window.showToast('Please paste post-fix Packet Tracer verification output (e.g. ping success).', 'warning');
        return;
      }

      btnRecordVerification.disabled = true;
      btnRecordVerification.textContent = 'Recording Verification...';

      try {
        const payload = {
          verification_result: vResult,
          verification_evidence: vEvidence,
          observed_result: vObserved || (vResult === 'PASS' ? 'Remediation verified in Packet Tracer.' : 'Remediation failed to restore connectivity.'),
          verified_fix: vFix,
          reviewer_name: vReviewer,
          review_id: window.NetSageState.lastReviewId
        };

        const res = await NetSageAPI.submitVerification(caseId, payload);

        const vBadge = document.getElementById('verification-status-badge');
        const caseStatusBadge = document.getElementById('diag-case-status');

        if (vResult === 'PASS') {
          if (vBadge) {
            vBadge.textContent = 'LAB VERIFIED';
            vBadge.className = 'badge-tag status-badge lab_verified';
          }
          if (caseStatusBadge) {
            caseStatusBadge.textContent = 'REAL LAB VERIFIED';
            caseStatusBadge.className = 'status-badge lab_verified';
          }
          window.showToast(`Packet Tracer verification recorded as PASS. Case marked LAB VERIFIED.`, 'success');
        } else {
          if (vBadge) {
            vBadge.textContent = 'VERIFICATION FAILED';
            vBadge.className = 'badge-tag status-badge verification_failed';
          }
          window.showToast(`Packet Tracer verification recorded as FAIL.`, 'warning');
        }

        if (window.refreshDashboard) window.refreshDashboard();
        if (window.refreshResponsibleAILog) window.refreshResponsibleAILog();
      } catch (err) {
        window.showToast(`Failed to record verification: ${err.message}`, 'error');
      } finally {
        btnRecordVerification.disabled = false;
        btnRecordVerification.textContent = 'Record Lab Verification';
      }
    });
  }
};
