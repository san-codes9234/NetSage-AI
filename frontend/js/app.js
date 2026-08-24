/**
 * NetSage AI — Main Application Orchestrator & Global Utilities
 */

// Global State
window.NetSageState = {
  cases: [],
  selectedCaseId: null,
  selectedCase: null,
  currentDiagnosis: null,
  currentRuleFindings: null,
  health: null,
  currentTheme: 'dark'
};

// HTML Escaping Utility for XSS Prevention
window.escapeHTML = function (str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
};

// Toast Notification System (Zero Emojis)
window.showToast = function (message, type = 'info', duration = 3500) {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${window.escapeHTML(message)}</span>`;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'all 0.25s ease';
    setTimeout(() => toast.remove(), 250);
  }, duration);
};

// Theme Switcher Orchestrator
function initThemeSwitcher() {
  const savedTheme = localStorage.getItem('netsage_theme') || 'dark';
  setTheme(savedTheme);

  const btnDark = document.getElementById('theme-btn-dark');
  const btnLight = document.getElementById('theme-btn-light');

  if (btnDark) {
    btnDark.addEventListener('click', () => setTheme('dark'));
  }
  if (btnLight) {
    btnLight.addEventListener('click', () => setTheme('light'));
  }
}

function setTheme(theme) {
  window.NetSageState.currentTheme = theme;
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('netsage_theme', theme);

  const btnDark = document.getElementById('theme-btn-dark');
  const btnLight = document.getElementById('theme-btn-light');

  if (btnDark && btnLight) {
    if (theme === 'dark') {
      btnDark.classList.add('active');
      btnLight.classList.remove('active');
    } else {
      btnLight.classList.add('active');
      btnDark.classList.remove('active');
    }
  }

  // Notify charts if dashboard is active
  if (window.onThemeChange) {
    window.onThemeChange(theme);
  }
}

// Tab Switching Orchestrator
function initTabNavigation() {
  const tabButtons = document.querySelectorAll('.nav-tabs .tab-btn');
  const tabPanes = document.querySelectorAll('.app-main .tab-pane');

  tabButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetTabId = btn.getAttribute('data-tab');

      tabButtons.forEach(b => b.classList.remove('active'));
      tabPanes.forEach(p => p.classList.remove('active'));

      btn.classList.add('active');
      const targetPane = document.getElementById(targetTabId);
      if (targetPane) {
        targetPane.classList.add('active');
      }

      if (targetTabId === 'tab-dashboard' && window.refreshDashboard) {
        window.refreshDashboard();
      } else if (targetTabId === 'tab-responsible-ai' && window.refreshResponsibleAILog) {
        window.refreshResponsibleAILog();
      }
    });
  });
}

// System Health & Engine Mode Check
async function checkSystemHealth() {
  const statusDot = document.getElementById('system-status-dot');
  const statusText = document.getElementById('system-status-text');
  const providerValue = document.getElementById('ai-provider-value');

  try {
    const health = await NetSageAPI.getHealth();
    window.NetSageState.health = health;

    statusDot.className = 'status-dot online';
    statusText.textContent = 'System Online';

    if (providerValue) {
      providerValue.textContent = health.ai_provider || 'Offline Mock';
      if (health.ai_provider_mode === 'GEMINI') {
        providerValue.style.color = 'var(--accent-green)';
      } else {
        providerValue.style.color = 'var(--accent-orange)';
      }
    }
  } catch (err) {
    statusDot.className = 'status-dot offline';
    statusText.textContent = 'Backend Offline';
    if (providerValue) {
      providerValue.textContent = 'Unavailable';
      providerValue.style.color = 'var(--accent-red)';
    }
  }
}

// Application Initialization
document.addEventListener('DOMContentLoaded', () => {
  initThemeSwitcher();
  initTabNavigation();
  checkSystemHealth();

  if (window.initCaseViewer) window.initCaseViewer();
  if (window.initReviewConsole) window.initReviewConsole();
  if (window.initDashboard) window.initDashboard();
});
