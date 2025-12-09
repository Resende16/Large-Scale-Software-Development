// Review structure
// [
//     {
//         "review": {
//             "id": 0,                  
//             "status": "unread",        
//             "rating": 1,
//             "review": "string",
//             "date": "string",
//             "product_id": 0,
//             "product_name": "string",
//             "order_id": 0,
//             "customer_email": "user@example.com"
//             }
//     }   
// ]


// const sampleReviews =
//
//
// async function fetchSampleReviews() {
//     return new Promise(resolve => {
//         setTimeout(() => resolve(sampleReviews), 500);
//     });
// }

const sampleReviews = [
  {
    id: 101,
    customer_name: 'Alice',
    comment: 'Great product! Arrived on time and works perfectly.',
    created_at: '2025-12-01T10:20:00Z'
  },
  {
    id: 102,
    customer_name: 'Bob',
    comment: 'Click here for amazing promo: http://spam.example.com buy now!',
    created_at: '2025-12-02T09:00:00Z'
  },
  {
    id: 103,
    customer_name: 'Carla',
    comment: 'Not bad, but shipping took a while.',
    created_at: '2025-12-03T12:45:00Z'
  },
  {
    id: 104,
    customer_name: 'Dan',
    comment: 'free free free free https://example.com',
    created_at: '2025-12-04T08:15:00Z'
  }
];

async function fetchSampleReviews() {
  return new Promise(resolve => {
    setTimeout(() => resolve(sampleReviews), 300);
  });
}

// get reviews from  API
let reviewsData = [];
let usingSampleData = false;

async function fetchReviews() {
    try {
        const res = await fetch("reviews", {
            headers: {
                "Accept": "application/json"
            }
        });

        const payload = await res.json();

        // O endpoint pode devolver uma lista direta ou um object com chave; normaliza para array
        let list = Array.isArray(payload) ? payload : (payload.reviews || []);

        // Fallback to local samples when API returns empty
        if (!list || list.length === 0) {
            console.warn('No reviews from API. Using local sampleReviews.');
            usingSampleData = true;
            list = await fetchSampleReviews();
        }
        else {
            usingSampleData = false;
        }

        reviewsData = list.map(r => ({
            id: r.id || r.review_id || Math.floor(Math.random() * 1e9),
            user: r.customer_name || r.user || r.author || 'Anónimo',
            text: r.comment || r.body || r.text || '',
            date: (r.created_at || r.date || '').slice(0, 10) || new Date().toISOString().slice(0, 10)
        }));

    } catch (err) {
        console.error('Erro ao obter reviews, using local samples', err);
        const list = await fetchSampleReviews();
        usingSampleData = true;
        reviewsData = list.map(r => ({
        id: r.id || r.review_id || Math.floor(Math.random() * 1e9),
        user: r.customer_name || r.user || r.author || 'Anónimo',
        text: r.comment || r.body || r.text || '',
        date: (r.created_at || r.date || '').slice(0, 10) || new Date().toISOString().slice(0, 10)
        }));
  }
    return reviewsData;
}

// Render Functions:

const container = document.getElementById('reviewsContainer');

function renderReviews(reviews) {
    container.innerHTML = '';

    // Show placeholder when using local samples
    if (usingSampleData) {
        const info = document.createElement('div');
        info.className = 'sample-placeholder';
        info.innerHTML = `
          <strong>No reviews to moderate.</strong>
          <span>The following are sample reviews for testing.</span>
        `;
        container.appendChild(info);
    }
    
    reviews.forEach(r => {
        const el = document.createElement('div');
        el.className = 'review';
        el.dataset.id = r.id;
        el.innerHTML = `
      <div class="avatar">${(r.user || '?').charAt(0).toUpperCase()}</div>
      <div class="content">
        <div class="meta"><strong>${escapeHtml(r.user)}</strong><span>•</span><span>${r.date}</span></div>
        <div class="text">${escapeHtml(r.text)}</div>
        <div class="flags" id="flags-${r.id}"></div>
      </div>
      <div class="admin-actions">
        <button class="danger" data-action="remove" data-id="${r.id}">Remove</button>
        <button class="btn secondary" data-action="review" data-id="${r.id}">Verify</button>
      </div>
    `;
        container.appendChild(el);
    });
}

function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// Detection Flags:

function detectLocalFlags(reviewText, forbiddenList) {
    const text = reviewText.toLowerCase();
    const flags = {spam: false, malicious: false, reasons: []};

    for (const word of forbiddenList) {
        const w = word.trim().toLowerCase();
        if (!w) continue;
        if (text.includes(w)) {
            flags.malicious = true;
            flags.reasons.push(`Stop Word: "${w}"`);
        }
    }

    const links = (text.match(/https?:\/\//g) || []).length;
    if (links >= 2) {
        flags.spam = true;
        flags.reasons.push('Múltiple links');
    }

    const tokens = text.split(/\s+/);
    const counts = {};
    tokens.forEach(t => counts[t] = (counts[t] || 0) + 1);
    for (const [t, c] of Object.entries(counts))
        if (c >= 4 && t.length > 1) {
            flags.spam = true;
            flags.reasons.push('Excessive Repetition: "' + t + '"');
            break;
        }

    const ctaList = ['buy now', 'click here', 'compre', 'clique', 'clique aqui', 'ganhe prémios', 'free', 'promo'];
    for (const cta of ctaList)
        if (text.includes(cta)) {
            flags.spam = true;
            flags.reasons.push('Suspicious Content: ' + cta);
        }

    if (text.length < 40 && links >= 1) {
        flags.spam = true;
        flags.reasons.push('Very Short + link');
    }

    return flags;
}

// Check Reviews Function

async function analyzeReview(review) {
  const forbidden = document.getElementById('forbiddenWords').value
    .split(',')
    .map(s => s.trim())
    .filter(Boolean);

  const local = detectLocalFlags(review.text, forbidden);

  // Chama AI no backend
  let ai = { label: 'unknown', score: 0 };
  try {
    const resp = await fetch('/ai/moderate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: review.id, text: review.text, local })
    });
    const data = await resp.json();
    ai = data.ai || ai;

    const decision = data.decision?.final || 'safe';
    const flagsEl = document.getElementById('flags-' + review.id);
    flagsEl.innerHTML = '';

    // if (decision === 'auto_delete') {
    //   // Remove imediatamente da UI
    //   const card = document.querySelector(`.review[data-id="${review.id}"]`);
    //   if (card) card.remove();
    //
    //   reviewsData = reviewsData.filter(r => r.id !== review.id);
    //   console.log('[AUTO-DELETE]', review.id, ai);
    //     return { id: review.id, local, ai, final: { spam: true, malicious: true }, reasons: [...local.reasons, 'AI: auto_delete'] };
    // }

    const final = { spam: local.spam, malicious: local.malicious };
    const reasons = [...local.reasons];

    if (decision === 'flag') {
      if (!final.spam && !final.malicious) final.spam = true; 
      reasons.push(`AI: flagged (score=${(ai.score||0).toFixed(2)})`);
    } else {
      reasons.push(`AI: safe (score=${(ai.score||0).toFixed(2)})`);
    }

    if (final.spam) flagsEl.appendChild(badge('spam', 'Spam'));
    if (final.malicious) flagsEl.appendChild(badge('malicious', 'Malicious'));
    if (!final.spam && !final.malicious) flagsEl.appendChild(badge('safe', 'Safe'));

    if (reasons.length) flagsEl.title = reasons.join(' • ');
    return { id: review.id, local, ai, final, reasons };

  } catch (e) {
    console.error('AI moderation error', e);
    const flagsEl = document.getElementById('flags-' + review.id);
    flagsEl.innerHTML = '';
    if (local.spam) flagsEl.appendChild(badge('spam', 'Spam'));
    if (local.malicious) flagsEl.appendChild(badge('malicious', 'Malicious'));
    if (!local.spam && !local.malicious) flagsEl.appendChild(badge('safe', 'Safe'));
    if (local.reasons.length) flagsEl.title = local.reasons.join(' • ');
    return { id: review.id, local, ai, final: { spam: local.spam, malicious: local.malicious }, reasons: local.reasons };
  }
}

function badge(type, label) {
    const b = document.createElement('div');
    b.className = 'flag ' + (type === 'spam' ? 'spam' : type === 'malicious' ? 'malicious' : 'safe');
    b.textContent = label;
    return b;
}

async function checkAllSequential(reviews, delayMs = 250) {
  for (const r of reviews.slice()) {
    try {
      await analyzeReview(r); 
    } catch (e) {
      console.error('analyzeReview error', e);
    }
    await new Promise(res => setTimeout(res, delayMs));
  }
  showAlert('Analysis completed', 'success');
}

async function analyzeAll() {
    const res = [];
    for (const r of reviewsData) {
        const out = await analyzeReview(r);
        res.push(out);
    }
    console.log('Analysis Completed', res);
    showAlert('Analysis Completed', 'success');
}

fetchReviews().then(data => {
    reviewsData = data;
    renderReviews(reviewsData);
});


document.getElementById('analyzeAll').addEventListener('click', async () => {
  const delay = 250; 
  await checkAllSequential(reviewsData, delay);
});
document.getElementById('resetFlags').addEventListener('click', () => {
    renderReviews(reviewsData);
});

container.addEventListener('click', async (ev) => {
    const btn = ev.target.closest('button');
    if (!btn) return;
    const action = btn.dataset.action;
    const id = Number(btn.dataset.id);
    if (action === 'remove') {
        if (!confirm('Remove review ID ' + id + '? (simulates admin action)')) return;
        try {
            response = await fetch(`/reviews/${id}`, { method: 'DELETE' });
        } catch (e) {
            console.warn('Simulated DELETE request failed (no backend)', e);
        }
        if (response && !response.ok) {
            showAlert('Failed to remove review from server.', 'error', 3500);
            return;
        }
        reviewsData = reviewsData.filter(r => r.id !== id);
        const reviewElement = btn.closest('.review'); 
        if (reviewElement) {
            reviewElement.remove();
        }
        console.log('Admin removed review', id);
        notifySeller(id)    
    }
    if (action === 'review') {
        const rev = reviewsData.find(r => r.id === id);
        if (!rev) return;
        const out = await analyzeReview(rev);
        let status = 'Safe';
        if (out.final.spam && out.final.malicious) {
            status = 'Spam & Malicious';
        } else if (out.final.spam) {
            status = 'Spam';
        } else if (out.final.malicious) {
            status = 'Malicious';
        }

        let message = `Status: ${status}`;
        if (out.reasons.length > 0) {
            message += `\n\nReasons:\n- ${out.reasons.join('\n- ')}`;
        } else if (status === 'Safe') {
            message += '\n\nNo issues were found.';
        }
        
        showAlert(message, status === 'Safe' ? 'success' : status === 'Malicious' ? 'malicious' : 'spam', 4000);
    }
});

function ensureAlertContainer() {
  if (!document.getElementById('inlineAlertContainer')) {
    const c = document.createElement('div');
    c.id = 'inlineAlertContainer';
    document.body.appendChild(c);
  }
}
ensureAlertContainer();

function showAlert(message, type = 'info', duration = 2500) {
  const wrap = document.getElementById('inlineAlertContainer');
  const alertEl = document.createElement('div');
  alertEl.className = `simple-alert ${type}`;
  alertEl.textContent = message;
  wrap.appendChild(alertEl);

   // animate in
  requestAnimationFrame(() => alertEl.classList.add('visible'));

  // auto-dismiss
  setTimeout(() => {
    alertEl.classList.remove('visible');
    alertEl.addEventListener('transitionend', () => alertEl.remove(), { once: true });
  }, duration);
}


function notifySeller(reviewId) {
    console.log('Seller was notified that review ' + reviewId + ' was flagged as spam and removed.')
    return
}

