import {useEffect, useRef, useState} from 'react';
import "../css/style.css";

const API_HOST = (await import('../vars')).default;
const BASE_URL = API_HOST.endsWith('/') ? API_HOST.slice(0, -1) : API_HOST;

type RawReview = Record<string, any>;

type Flag = { type: 'spam' | 'malicious' | 'safe'; label: string };
type Review = {
    id: number;
    user: string;
    text: string;
    date: string;
    flags: Flag[];
    flagsTitle: string;
};

const sampleReviews: RawReview[] = [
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

function escapeHtml(s = '') {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function mapRawToReview(r: RawReview): Review {
    return {
        id: r.id ?? r.review_id ?? Math.floor(Math.random() * 1e9),
        user: r.customer_name ?? r.user ?? r.author ?? 'Anónimo',
        text: r.comment ?? r.body ?? r.text ?? '',
        date: (r.created_at ?? r.date ?? '').slice(0, 10) || new Date().toISOString().slice(0, 10),
        flags: [],
        flagsTitle: ''
    };
}

async function fetchReviewsFromApi(): Promise<{ data: Review[]; usingSample: boolean }> {
    try {
        const res = await fetch(BASE_URL + '/reviews', {headers: {Accept: 'application/json'}});
        const payload = await res.json();
        const list: RawReview[] = Array.isArray(payload) ? payload : payload?.reviews ?? [];
        if (!list || list.length === 0) {
            const sample = await new Promise<RawReview[]>(res => setTimeout(() => res(sampleReviews), 200));
            return {data: sample.map(mapRawToReview), usingSample: true};
        }
        return {data: list.map(mapRawToReview), usingSample: false};
    } catch {
        const sample = await new Promise<RawReview[]>(res => setTimeout(() => res(sampleReviews), 200));
        return {data: sample.map(mapRawToReview), usingSample: true};
    }
}

function detectLocalFlags(reviewText = '', forbiddenList: string[] = []) {
    const text = (reviewText || '').toLowerCase();
    const flags = {spam: false, malicious: false, reasons: [] as string[]};

    // stop words
    for (const w of forbiddenList) {
        const token = w.trim().toLowerCase();
        if (token && text.includes(token)) {
            flags.malicious = true;
            flags.reasons.push(`Stop Word: "${token}"`);
        }
    }

    // links count heuristic
    const links = (text.match(/https?:\/\//g) || []).length;
    if (links >= 2) {
        flags.spam = true;
        flags.reasons.push('Multiple links');
    }

    // repetition heuristic
    const tokens = text.split(/\s+/).filter(Boolean);
    const counts: Record<string, number> = {};
    for (const t of tokens) counts[t] = (counts[t] || 0) + 1;
    for (const [t, c] of Object.entries(counts)) {
        if (c >= 4 && t.length > 1) {
            flags.spam = true;
            flags.reasons.push(`Excessive Repetition: "${t}"`);
            break;
        }
    }

    // CTA words
    const ctaList = ['buy now', 'click here', 'compre', 'clique', 'clique aqui', 'free', 'promo'];
    for (const cta of ctaList) if (text.includes(cta)) {
        flags.spam = true;
        flags.reasons.push(`Suspicious Content: ${cta}`);
    }

    if (text.length < 40 && links >= 1) {
        flags.spam = true;
        flags.reasons.push('Very short + link');
    }

    return flags;
}

async function backendAnalyze(review: Review, local: ReturnType<typeof detectLocalFlags>) {
    let ai = {label: 'unknown', score: 0};
    try {
        const resp = await fetch(BASE_URL + '/ai/moderate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({id: review.id, text: review.text, local})
        });
        const data = await resp.json();
        ai = data.ai ?? ai;
        const decision = data.decision?.final ?? 'safe';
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
    } catch {
        return {
            id: review.id,
            local,
            ai,
            final: {spam: local.spam, malicious: local.malicious},
            reasons: local.reasons
        };
    }
}

function Badge({flag}: { flag: Flag }) {
    const cls = flag.type === 'spam' ? 'flag spam' : flag.type === 'malicious' ? 'flag malicious' : 'flag safe';
    return <div className={cls}>{flag.label}</div>;
}

function ReviewCard({review, onRemove, onVerify}: {
    review: Review;
    onRemove: (id: number) => void;
    onVerify: (id: number) => void;
}) {
    return (
        <div className="review" data-id={review.id}>
            <div className="avatar">{(review.user || '?').charAt(0).toUpperCase()}</div>
            <div className="content">
                <div className="meta">
                    <strong dangerouslySetInnerHTML={{__html: escapeHtml(review.user)}}/>
                    <span> • </span>
                    <span>{review.date}</span>
                </div>
                <div className="text" dangerouslySetInnerHTML={{__html: escapeHtml(review.text)}}/>
                <div className="flags" title={review.flagsTitle}>
                    {review.flags.map((f, i) => <Badge key={i} flag={f}/>)}
                </div>
            </div>
            <div className="admin-actions">
                <button className="danger" onClick={() => onRemove(review.id)}>Remove</button>
                <button className="btn secondary" onClick={() => onVerify(review.id)}>Verify</button>
            </div>
        </div>
    );
}

function CustomAlertComponent({ message, type, isVisible, onTransitionEnd }: {
    message: string;
    type: 'success' | 'error' | 'warning' | 'info';
    isVisible: boolean;
    onTransitionEnd: () => void;
}) {
    const className = `custom-alert custom-alert-${type} ${isVisible ? 'alert-visible' : ''}`;
    
    // Split the message by newlines to render formatted text
    const lines = message.split('\n');

    return (
        <div className="alert-container">
            <div className={className} onTransitionEnd={onTransitionEnd}>
                {lines.map((line, index) => (
                    // Apply 'alert-title' style to the first line
                    <p key={index} className={index === 0 ? 'alert-title' : ''}>
                        {line}
                    </p>
                ))}
            </div>
        </div>
    );
}

export default function ReviewsContainer() {
    const [reviews, setReviews] = useState<Review[]>([]);
    const [orig, setOrig] = useState<Review[]>([]);
    const [usingSample, setUsingSample] = useState(false);
    const [loading, setLoading] = useState(false);
    const [forbidden, setForbidden] = useState('scam,fraude,malware,phishing,password,senha,crédito');
    const forbiddenRef = useRef<HTMLTextAreaElement | null>(null);

    useEffect(() => {
        (async () => {
            const {data, usingSample: us} = await fetchReviewsFromApi();
            setReviews(data);
            setOrig(JSON.parse(JSON.stringify(data)));
            setUsingSample(us);
        })();
    }, []);

    type AlertState = {
        message: string;
        type: 'success' | 'error' | 'warning' | 'info';
        isVisible: boolean;
    };

    const [alert, setAlert] = useState<AlertState>({
        message: '',
        type: 'info',
        isVisible: false,
    });

    function customAlert(message: string, type: AlertState['type']) {
        setAlert({ message, type, isVisible: true });
        setTimeout(() => {
            setAlert(prev => ({ ...prev, isVisible: false }));
        }, 3000);
    }

    const handleAlertTransitionEnd = () => {
        if (!alert.isVisible) {
            setAlert({ message: '', type: 'info', isVisible: false });
        }
    };

    async function analyzeSingleReviewById(id: number) {
        const review = reviews.find(r => r.id === id);
        if (!review) return null;
        const forbiddenList = (forbidden || '').split(',').map(s => s.trim()).filter(Boolean);
        const local = detectLocalFlags(review.text, forbiddenList);
        const out = await backendAnalyze(review, local);

        const newFlags: Flag[] = [];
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

    async function analyzeAllSequential(delayMs = 250) {
        setLoading(true);
        const forbiddenList = (forbidden || '').split(',').map(s => s.trim()).filter(Boolean);
        for (const r of [...reviews]) {
            const local = detectLocalFlags(r.text, forbiddenList);
            const out = await backendAnalyze(r, local);
            const newFlags: Flag[] = [];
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
        customAlert('Analysis completed', 'success');
    }

    async function handleRemove(id: number) {
        if (!window.confirm('Remove review ID ' + id + '? (simula ação de admin)')) return;
        
        if (usingSample) {
            setReviews(prev => prev.filter(r => r.id !== id));
            customAlert(`Review ${id} removed (sample data)`, 'success');
            return;
        }
        
        try {
            const resp = await fetch(BASE_URL + `/reviews/${id}`, {method: 'DELETE'});
            if (resp && !resp.ok) {
                customAlert('Falha ao remover review no servidor.', 'error');
                return;
            }
        } catch {
            // Network or server error — remove locally
            setReviews(prev => prev.filter(r => r.id !== id));
            customAlert('Removed locally (server unreachable).', 'warning');
            return;
        }
        setReviews(prev => prev.filter(r => r.id !== id));
        customAlert(`Review ${id} removed`, 'success');
    }

    async function handleVerify(id: number) {
        const out = await analyzeSingleReviewById(id);
        if (!out) return;
        let status = 'Safe';
        if (out.final.spam && out.final.malicious) status = 'Spam & Malicious';
        else if (out.final.spam) status = 'Spam';
        else if (out.final.malicious) status = 'Malicious';
        let message = `Status: ${status}`;
        if (out.reasons.length > 0) message += `\n\nReasons:\n- ${out.reasons.join('\n- ')}`;
        else if (status === 'Safe') message += '\n\nNo issues were found.';
        let alertType: AlertState['type'] = 'info';
        if (status === 'Safe') alertType = 'success';
        else if (status.includes('Spam') || status.includes('Malicious')) alertType = 'warning';
        
        customAlert(message, alertType);
    }

    function resetFlags() {
        setReviews(JSON.parse(JSON.stringify(orig || [])));
        customAlert('Flags reset', 'info');
    }

    return (
        <div className="wrap">
            <header>
                <div>
                    <div className="logo">Made in Portugal Store Moderation</div>
                    <h1>Spam and Malicious Reviews Detection</h1>
                </div>
                <div className="controls">
                    <button id="analyzeAll" onClick={() => analyzeAllSequential()} disabled={loading}>
                        {loading ? 'Analyzing...' : 'Check All'}
                    </button>
                    <button className="btn secondary" id="resetFlags" onClick={resetFlags}>Reset Flags</button>
                </div>
            </header>

            <div className="panel">
                <div className="config">
                    <div style={{flex: 1}}>
                        <label className="small">Malicious Key Words (You can Edit)</label>
                        <textarea
                            id="forbiddenWords"
                            ref={forbiddenRef}
                            value={forbidden}
                            onChange={(e) => setForbidden(e.target.value)}
                            rows={3}
                        />
                    </div>
                </div>

                {usingSample && (
                    <div className="sample-placeholder">
                        <strong>No reviews to moderate.</strong>
                        <span>The following are sample reviews for testing.</span>
                    </div>
                )}

                <div className="reviews" id="reviewsContainer">
                    {reviews.map(r => (
                        <ReviewCard key={r.id} review={r} onRemove={handleRemove} onVerify={handleVerify}/>
                    ))}
                </div>
            </div>
            <CustomAlertComponent
                message={alert.message}
                type={alert.type}
                isVisible={alert.isVisible}
                onTransitionEnd={handleAlertTransitionEnd}
            />
        </div>
    );
}