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
        } else {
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

// Helpers (reaproveitados)
function escapeHtml(s = '') {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function detectLocalFlags(reviewText = '', forbiddenList = []) {
    const text = (reviewText || '').toLowerCase();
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
    requestAnimationFrame(() => alertEl.classList.add('visible'));
    setTimeout(() => {
        alertEl.classList.remove('visible');
        alertEl.addEventListener('transitionend', () => alertEl.remove(), {once: true});
    }, duration);
}

// API fetch que normaliza resposta (reaproveita lógica existente)
async function fetchReviewsFromApi() {
    try {
        const res = await fetch("reviews", {headers: {"Accept": "application/json"}});
        const payload = await res.json();
        let list = Array.isArray(payload) ? payload : (payload.reviews || []);
        if (!list || list.length === 0) {
            console.warn('No reviews from API. Using local sampleReviews.');
            const sample = await fetchSampleReviews();
            return {data: sample.map(r => mapRawToReview(r)), usingSample: true};
        }
        return {data: list.map(r => mapRawToReview(r)), usingSample: false};
    } catch (err) {
        console.error('Erro ao obter reviews, using local samples', err);
        const sample = await fetchSampleReviews();
        return {data: sample.map(r => mapRawToReview(r)), usingSample: true};
    }
}

function mapRawToReview(r) {
    return {
        id: r.id || r.review_id || Math.floor(Math.random() * 1e9),
        user: r.customer_name || r.user || r.author || 'Anónimo',
        text: r.comment || r.body || r.text || '',
        date: (r.created_at || r.date || '').slice(0, 10) || new Date().toISOString().slice(0, 10),
        flags: [], // will hold badges
        flagsTitle: ''
    };
}

// backend analyze wrapper (reaproveita comportamento original)
async function backendAnalyze(review, local) {
    let ai = {label: 'unknown', score: 0};
    try {
        const resp = await fetch('/ai/moderate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({id: review.id, text: review.text, local})
        });
        const data = await resp.json();
        ai = data.ai || ai;
        const decision = data.decision?.final || 'safe';
        const final = {spam: local.spam, malicious: local.malicious};
        const reasons = [...local.reasons];

        if (decision === 'flag') {
            if (!final.spam && !final.malicious) final.spam = true;
            reasons.push(`AI: flagged (score=${(ai.score || 0).toFixed(2)})`);
        } else if (decision === 'auto_delete') {
            reasons.push(`AI: auto_delete (score=${(ai.score || 0).toFixed(2)})`);
            final.spam = true;
            final.malicious = true;
        } else {
            reasons.push(`AI: safe (score=${(ai.score || 0).toFixed(2)})`);
        }

        return {id: review.id, local, ai, final, reasons};
    } catch (e) {
        return {
            id: review.id,
            local,
            ai,
            final: {spam: local.spam, malicious: local.malicious},
            reasons: local.reasons
        };
    }
}

// React App (usa React/ReactDOM globais; não requer build)
const {useState, useEffect, useRef} = React;

function Badge({type, label}) {
    const cls = type === 'spam' ? 'flag spam' : type === 'malicious' ? 'flag malicious' : 'flag safe';
    return React.createElement('div', {className: cls}, label);
}

function ReviewCard({review, onRemove, onVerify}) {
    return React.createElement('div', {className: 'review', 'data-id': review.id, key: review.id},
        React.createElement('div', {className: 'avatar'}, (review.user || '?').charAt(0).toUpperCase()),
        React.createElement('div', {className: 'content'},
            React.createElement('div', {className: 'meta'},
                React.createElement('strong', null, escapeHtml(review.user)),
                React.createElement('span', null, '•'),
                React.createElement('span', null, review.date)
            ),
            React.createElement('div', {className: 'text'}, escapeHtml(review.text)),
            React.createElement('div', {
                className: 'flags',
                title: review.flagsTitle
            }, (review.flags || []).map((f, i) => React.createElement(Badge, {key: i, type: f.type, label: f.label})))
        ),
        React.createElement('div', {className: 'admin-actions'},
            React.createElement('button', {className: 'danger', onClick: () => onRemove(review.id)}, 'Remove'),
            React.createElement('button', {className: 'btn secondary', onClick: () => onVerify(review.id)}, 'Verify')
        )
    );
}

function App() {
    const [reviews, setReviews] = useState([]);
    const [orig, setOrig] = useState([]);
    const [usingSample, setUsingSample] = useState(false);
    const [loading, setLoading] = useState(false);
    const [forbidden, setForbidden] = useState('scam,fraude,malware,phishing,password,senha,crédito,credit card,número do cartão,mbway');
    const forbiddenRef = useRef(null);

    useEffect(() => {
        (async () => {
            const {data, usingSample: us} = await fetchReviewsFromApi();
            setReviews(data);
            setOrig(JSON.parse(JSON.stringify(data)));
            setUsingSample(us);
        })();
    }, []);

    async function analyzeSingleReviewById(id) {
        const review = reviews.find(r => r.id === id);
        if (!review) return;
        const forbiddenList = (forbidden || '').split(',').map(s => s.trim()).filter(Boolean);
        const local = detectLocalFlags(review.text, forbiddenList);
        const out = await backendAnalyze(review, local);

        const newFlags = [];
        if (out.final.spam) newFlags.push({type: 'spam', label: 'Spam'});
        if (out.final.malicious) newFlags.push({type: 'malicious', label: 'Malicious'});
        if (!out.final.spam && !out.final.malicious) newFlags.push({type: 'safe', label: 'Safe'});

        setReviews(prev => prev.map(r => r.id === id ? {
            ...r,
            flags: newFlags,
            flagsTitle: out.reasons.join(' • ')
        } : r));
        return out;
    }

    async function handleRemove(id) {
        if (!confirm('Remove review ID ' + id + '? (simula ação de admin)')) return;
        try {
            const resp = await fetch(`/reviews/${id}`, {method: 'DELETE'});
            if (resp && !resp.ok) {
                showAlert('Falha ao remover review no servidor.', 'error', 3000);
                return;
            }
        } catch (e) {
            console.warn('Simulated DELETE request failed (no backend)', e);
        }
        setReviews(prev => prev.filter(r => r.id !== id));
        showAlert(`Review ${id} removed`, 'success', 1800);
        console.log('Seller was notified that review ' + id + ' was flagged as spam and removed.');
    }

    async function handleVerify(id) {
        const out = await analyzeSingleReviewById(id);
        if (!out) return;
        let status = 'Safe';
        if (out.final.spam && out.final.malicious) status = 'Spam & Malicious';
        else if (out.final.spam) status = 'Spam';
        else if (out.final.malicious) status = 'Malicious';
        let message = `Status: ${status}`;
        if (out.reasons.length > 0) {
            message += `\n\nReasons:\n- ${out.reasons.join('\n- ')}`;
        } else if (status === 'Safe') {
            message += '\n\nNo issues were found.';
        }
        alert(message);
    }

    async function analyzeAllSequential(delayMs = 250) {
        setLoading(true);
        const forbiddenList = (forbidden || '').split(',').map(s => s.trim()).filter(Boolean);
        for (const r of [...reviews]) {
            const local = detectLocalFlags(r.text, forbiddenList);
            const out = await backendAnalyze(r, local);
            const newFlags = [];
            if (out.final.spam) newFlags.push({type: 'spam', label: 'Spam'});
            if (out.final.malicious) newFlags.push({type: 'malicious', label: 'Malicious'});
            if (!out.final.spam && !out.final.malicious) newFlags.push({type: 'safe', label: 'Safe'});
            setReviews(prev => prev.map(rr => rr.id === r.id ? {
                ...rr,
                flags: newFlags,
                flagsTitle: out.reasons.join(' • ')
            } : rr));
            await new Promise(res => setTimeout(res, delayMs));
        }
        setLoading(false);
        showAlert('Analysis completed', 'success', 1800);
    }

    function resetFlags() {
        setReviews(JSON.parse(JSON.stringify(orig || [])));
        showAlert('Flags reset', 'info', 1200);
    }

    return React.createElement('div', {className: 'wrap'},
        React.createElement('header', null,
            React.createElement('div', null,
                React.createElement('div', {className: 'logo'}, 'Made in Portugal Store Moderation'),
                React.createElement('h1', null, 'Spam and Malicious Reviews Detection')
            ),
            React.createElement('div', {className: 'controls'},
                React.createElement('button', {
                    id: 'analyzeAll',
                    onClick: () => analyzeAllSequential(),
                    disabled: loading
                }, loading ? 'Analyzing...' : 'Check All'),
                React.createElement('button', {
                    className: 'btn secondary',
                    id: 'resetFlags',
                    onClick: resetFlags
                }, 'Reset Flags')
            )
        ),

        React.createElement('div', {className: 'panel'},
            React.createElement('div', {className: 'config'},
                React.createElement('div', {style: {flex: 1}},
                    React.createElement('label', {className: 'small'}, 'Malicious Key Words (You can Edit)'),
                    React.createElement('textarea', {
                        id: 'forbiddenWords',
                        ref: forbiddenRef,
                        value: forbidden,
                        onChange: (e) => setForbidden(e.target.value)
                    })
                )
            ),

            React.createElement(
                usingSample ? 'div' : React.Fragment,
                usingSample ? {className: 'sample-placeholder'} : null,
                usingSample ? React.createElement('strong', null, 'No reviews to moderate.') : null,
                usingSample ? React.createElement('span', null, 'The following are sample reviews for testing.') : null
            ),

            React.createElement('div', {className: 'reviews', id: 'reviewsContainer'},
                reviews.map(r => React.createElement(ReviewCard, {
                    key: r.id,
                    review: r,
                    onRemove: handleRemove,
                    onVerify: handleVerify
                }))
            )
        )
    )
        ;
}

const mount = document.getElementById('reviewsContainer') || document.getElementById('root') || document.body;
ReactDOM.render(React.createElement(App, null), mount);

