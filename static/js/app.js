// IA News - Client JS

async function rateArticle(articleId, rating, btn) {
  try {
    const res = await fetch(`/api/articles/${articleId}/rate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rating }),
    });

    if (!res.ok) return;

    // Feedback visuel
    if (rating > 0) {
      btn.classList.add('text-green-400', 'border-green-700');
    } else {
      btn.classList.add('text-red-400', 'border-red-800');
    }
    btn.disabled = true;
  } catch (e) {
    console.error('Rate error:', e);
  }
}

async function deleteArticle(articleId, btn) {
  const card = btn.closest('article');
  if (!card) return;

  try {
    const res = await fetch(`/api/articles/${articleId}`, { method: 'DELETE' });
    if (!res.ok) return;

    card.style.transition = 'opacity 0.3s, transform 0.3s';
    card.style.opacity = '0';
    card.style.transform = 'translateX(20px)';
    setTimeout(() => card.remove(), 300);
  } catch (e) {
    console.error('Delete error:', e);
  }
}

// Profil : preview du slider avant sauvegarde
function updateWeightPreview(themeKey, value) {
  const bar = document.getElementById(`weight-bar-${themeKey}`);
  const display = document.getElementById(`weight-display-${themeKey}`);
  if (bar) bar.style.width = `${value}%`;
  if (display) display.textContent = `${value}%`;
}

async function saveWeight(themeKey, value) {
  try {
    await fetch(`/api/profile/${themeKey}/weight`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ weight: value / 100 }),
    });
  } catch (e) {
    console.error('Save weight error:', e);
  }
}

// HTMX : après génération d'un article, scroll vers le haut de la liste
document.addEventListener('htmx:afterSettle', (e) => {
  const target = e.detail.target;
  if (target && target.id === 'articles-list') {
    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
});

// sendBeacon nécessite Content-Type text/plain pour les beacons cross-origin
// On override pour que ça fonctionne avec notre API JSON
const _sendBeacon = navigator.sendBeacon.bind(navigator);
navigator.sendBeacon = function(url, data) {
  if (typeof data === 'string') {
    const blob = new Blob([data], { type: 'application/json' });
    return _sendBeacon(url, blob);
  }
  return _sendBeacon(url, data);
};
