// ── Dark mode (in-memory; persists for the session via document only) ──
(function () {
  const html = document.documentElement;
  const toggle = document.getElementById('themeToggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      const next = html.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
      html.setAttribute('data-bs-theme', next);
      toggle.innerHTML = next === 'dark'
        ? '<i class="bi bi-sun"></i>' : '<i class="bi bi-moon-stars"></i>';
    });
  }

  // ── Sidebar toggle (mobile) ──
  const menu = document.getElementById('menuToggle');
  const sidebar = document.getElementById('sidebar');
  if (menu && sidebar) {
    menu.addEventListener('click', () => sidebar.classList.toggle('open'));
  }

  // ── Auto-hide toasts ──
  document.querySelectorAll('.toast.show').forEach(function (t) {
    setTimeout(() => {
      try { bootstrap.Toast.getOrCreateInstance(t).hide(); } catch (e) {}
    }, 4000);
  });
})();

// ── Client-side signup validation (mirrors server rules) ──
function validateSignup(form) {
  const errors = [];
  const name = form.full_name.value.trim();
  const email = form.email.value.trim();
  const mobile = form.mobile.value.trim();
  const pw = form.password.value;
  const cpw = form.confirm_password.value;
  const emailRe = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/;
  const mobileRe = /^[6-9]\d{9}$/;
  const pwRe = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$/;

  if (name.length < 3) errors.push('Full name must be at least 3 characters.');
  if (!emailRe.test(email)) errors.push('Enter a valid email address.');
  if (!mobileRe.test(mobile)) errors.push('Enter a valid 10-digit mobile number.');
  if (!pwRe.test(pw)) errors.push('Password needs 8+ chars with upper, lower, number, and special character.');
  if (pw !== cpw) errors.push('Passwords do not match.');

  if (errors.length) {
    const box = document.getElementById('clientErrors');
    if (box) {
      box.innerHTML = errors.map(e => `<div>• ${e}</div>`).join('');
      box.classList.remove('d-none');
    }
    return false;
  }
  return true;
}
