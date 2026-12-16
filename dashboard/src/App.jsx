import React, { useEffect, useMemo, useState } from 'react';
import './App.css';

const BASE = 'https://safelink-bar6.onrender.com';
const SAMPLE_SMS = 'SBI KYC update required. Verify now: https://sbi-verify.example.in/kyc';
const STEPS = ['Following redirects', 'Reading the page', 'Checking domain age', 'Checking phishing lists'];
const clickedItems = ['Call your bank', 'Block card / UPI', 'Change UPI PIN', 'Call 1930', 'Save screenshots'];

function safeStorage(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch { return fallback; }
}
function saveStorage(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} }
function cleanDomain(value = '') { return value.replace(/^https?:\/\//, '').split('/')[0].split('?')[0]; }
function shorten(value = '') { const text = value.split('?')[0]; return text.length > 34 ? `${text.slice(0, 16)}…${text.slice(-14)}` : text; }
function verdictClass(verdict = '') { return verdict === 'SCAM' ? 'scam' : verdict === 'SUSPICIOUS' ? 'suspicious' : verdict === 'NO RED FLAGS' ? 'safe' : 'unknown'; }
function formatDate(timestamp) { return timestamp ? new Date(timestamp * 1000).toLocaleString([], { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : 'Just now'; }

export default function App() {
  const [tab, setTab] = useState('check');
  const [input, setInput] = useState('');
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [step, setStep] = useState(0);
  const [feed, setFeed] = useState([]);
  const [feedFilter, setFeedFilter] = useState('all');
  const [feedLoading, setFeedLoading] = useState(false);
  const [offline, setOffline] = useState(false);
  const [family, setFamily] = useState(() => safeStorage('radar-family', ['Me']));
  const [familyChecks, setFamilyChecks] = useState(() => safeStorage('radar-checks', []));
  const [member, setMember] = useState('Me');
  const [familyFilter, setFamilyFilter] = useState('all');
  const [timeFilter, setTimeFilter] = useState('7d');
  const [newMember, setNewMember] = useState('');
  const [stats, setStats] = useState(null);
  const [clicked, setClicked] = useState(() => safeStorage('radar-clicked', {}));
  const [showClicked, setShowClicked] = useState(false);

  async function loadFeed(filter = feedFilter) {
    setFeedLoading(true); setOffline(false);
    try {
      const suffix = filter === 'all' ? '' : `&verdict=${filter}`;
      const response = await fetch(`${BASE}/api/checks?limit=20${suffix}`);
      if (!response.ok) throw new Error('Could not load recent checks');
      const data = await response.json();
      setFeed(data.checks || []); saveStorage('radar-feed', data.checks || []);
    } catch { setFeed(safeStorage('radar-feed', [])); setOffline(true); }
    finally { setFeedLoading(false); }
  }
  async function loadStats() {
    try { const response = await fetch(`${BASE}/api/stats?days=7`); if (response.ok) setStats(await response.json()); } catch {}
  }
  useEffect(() => { loadFeed(); loadStats(); }, []);
  useEffect(() => { if (tab === 'feed') loadFeed(feedFilter); }, [feedFilter]);

  async function runCheck() {
    if (!input.trim()) { setStatus('validating'); setError('Paste a link or SMS message first.'); return; }
    setError(''); setResult(null); setStatus('checking'); setStep(0);
    const interval = setInterval(() => setStep(value => Math.min(value + 1, STEPS.length - 1)), 1300);
    try {
      const response = await fetch(`${BASE}/api/check`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: input.trim() }) });
      if (response.status === 429) throw new Error('too many checks, try later');
      if (response.status === 400) { const data = await response.json().catch(() => ({})); throw new Error(data.error || 'That link could not be checked.'); }
      if (!response.ok) throw new Error('SafeLink is unavailable right now.');
      let data = await response.json();
      const started = Date.now();
      while (data.status === 'checking' && Date.now() - started < 25000) {
        await new Promise(resolve => setTimeout(resolve, 1500));
        const poll = await fetch(`${BASE}/api/checks/${data.id}`); if (!poll.ok) throw new Error('SafeLink is unavailable right now.'); data = await poll.json();
      }
      if (data.status !== 'done') throw new Error('This check took too long. Treat it as unsafe and try again.');
      setResult(data); setStatus('result'); setStep(3);
      const entry = { ...data, checkedBy: member, checkedAt: Date.now() / 1000 };
      const next = [entry, ...familyChecks.filter(item => item.id !== data.id)]; setFamilyChecks(next); saveStorage('radar-checks', next); loadFeed(); loadStats();
    } catch (err) { setError(err.message || 'SafeLink is unavailable right now.'); setStatus('error'); }
    finally { clearInterval(interval); }
  }
  function selectSample(sample) { setInput(sample); setStatus('idle'); setError(''); }
  function toggleClicked(label) { const next = { ...clicked, [result.id]: { ...(clicked[result.id] || {}), [label]: !clicked[result.id]?.[label] } }; setClicked(next); saveStorage('radar-clicked', next); }
  function addFamilyMember(event) { event.preventDefault(); const name = newMember.trim(); if (!name || family.includes(name)) return; const next = [...family, name]; setFamily(next); setNewMember(''); saveStorage('radar-family', next); }
  function removeMember(name) { if (name === 'Me') return; const next = family.filter(item => item !== name); setFamily(next); if (member === name) setMember('Me'); saveStorage('radar-family', next); }
  function openDetail(item) { setResult(item); setStatus('result'); setTab('check'); }
  const shownFamily = useMemo(() => familyChecks.filter(item => (familyFilter === 'all' || item.checkedBy === familyFilter) && (timeFilter === 'all' || (Date.now() / 1000 - (item.checkedAt || item.checked_at || 0)) <= (timeFilter === '24h' ? 86400 : 604800))), [familyChecks, familyFilter, timeFilter]);

  return <div className="app-shell">
    <aside className="sidebar"><div className="brand-mark"><span>✦</span><div><strong>SafeLink</strong><small>Family Scam Radar</small></div></div><nav><button className={tab === 'check' ? 'active' : ''} onClick={() => setTab('check')}>⌕ <span>Check a link</span></button><button className={tab === 'feed' ? 'active' : ''} onClick={() => setTab('feed')}>◒ <span>Family feed</span></button><button className={tab === 'week' ? 'active' : ''} onClick={() => setTab('week')}>▥ <span>This week</span></button></nav><div className="sidebar-note"><span>◉</span><p>Pause before you tap. We check the link safely.</p></div></aside>
    <main className="main"><header className="topbar"><div><p className="eyebrow">GOOD TO SEE YOU, {member.toUpperCase()}</p><h1>{tab === 'check' ? 'Check before you tap' : tab === 'feed' ? 'Your family feed' : 'A clearer picture'}</h1></div><div className="avatar">{member[0]}</div></header>
      {offline && <div className="offline-banner">You are offline. Showing the last saved feed.</div>}
      {tab === 'check' && <section className="content-grid"><div className="primary-column"><div className="hero-copy"><span className="sun">☀</span><div><h2>Is this message safe?</h2><p>Paste a link or the whole SMS. SafeLink will look for warning signs without opening it on your phone.</p></div></div><div className="check-card"><label htmlFor="link-input">Link or message</label><textarea id="link-input" value={input} onChange={event => { setInput(event.target.value); if (status === 'validating') setStatus('idle'); }} placeholder="Paste a suspicious link or message here…" aria-describedby="input-help"/><div className="input-footer"><span id="input-help">Your message stays private to this check.</span><button className="primary-button" onClick={runCheck} disabled={status === 'checking'}>{status === 'checking' ? 'Checking…' : 'Check safely'} <span>→</span></button></div>{error && <div className="inline-error" role="alert">{error}{status === 'error' && <button onClick={runCheck}>Retry</button>}</div>}</div><div className="samples"><span>Try a sample</span><button onClick={() => selectSample('example.com')}>example.com</button><button onClick={() => selectSample(SAMPLE_SMS)}>Fake SBI KYC SMS</button><button onClick={() => selectSample('https://www.amazon.in')}>amazon.in</button></div>{status === 'checking' && <div className="progress-card"><div className="progress-heading"><span className="spinner"/><div><strong>Checking safely</strong><p>This can take a few seconds.</p></div></div>{STEPS.map((label, index) => <div className={`progress-step ${index <= step ? 'done' : ''}`} key={label}><span>{index <= step ? '✓' : index + 1}</span>{label}</div>)}</div>}{status === 'result' && result && <Result result={result} showClicked={showClicked} setShowClicked={setShowClicked} clicked={clicked[result.id] || {}} toggleClicked={toggleClicked}/>}</div><aside className="side-column"><div className="tip-card"><span>🛡</span><div><strong>Small habit, big help</strong><p>Real banks never ask for your PIN or OTP by text.</p></div></div><div className="family-card"><div className="section-heading"><div><p className="eyebrow">CHECKING FOR</p><h3>My family</h3></div><span>♧</span></div><div className="member-list">{family.map(name => <div className="member-row" key={name}><span className="member-avatar">{name[0]}</span><button className={member === name ? 'selected' : ''} onClick={() => setMember(name)}>{name}</button>{name !== 'Me' && <button className="remove" onClick={() => removeMember(name)} aria-label={`Remove ${name}`}>×</button>}</div>)}</div><form className="add-member" onSubmit={addFamilyMember}><input value={newMember} onChange={event => setNewMember(event.target.value)} placeholder="Add family member" aria-label="New family member"/><button aria-label="Add family member">+</button></form></div></aside></section>}
      {tab === 'feed' && <Feed feed={feed} loading={feedLoading} filter={feedFilter} setFilter={setFeedFilter} refresh={() => loadFeed()} openDetail={openDetail} family={family} familyChecks={shownFamily} familyFilter={familyFilter} setFamilyFilter={setFamilyFilter} timeFilter={timeFilter} setTimeFilter={setTimeFilter}/>} {tab === 'week' && <Week stats={stats}/>}</main><footer className="mobile-nav"><button className={tab === 'check' ? 'active' : ''} onClick={() => setTab('check')}>⌕<span>Check</span></button><button className={tab === 'feed' ? 'active' : ''} onClick={() => setTab('feed')}>◒<span>Feed</span></button><button className={tab === 'week' ? 'active' : ''} onClick={() => setTab('week')}>▥<span>Week</span></button></footer></div>;
}

function Result({ result, showClicked, setShowClicked, clicked, toggleClicked }) { const verdict = result.verdict || 'COULDN\'T OPEN'; const domain = result.domain || 'This message'; return <div className={`result-card ${verdictClass(verdict)}`}><div className="result-top"><div><span className="eyebrow">SAFE LINK RESULT</span><h2>{verdict === 'NO RED FLAGS' ? 'No red flags found' : verdict === 'COULDN\'T OPEN' ? 'Could not open safely' : 'Take care with this link'}</h2></div><span className="verdict-badge">{verdict}</span></div><div className="domain-line"><strong>{shorten(domain)}</strong>{result.final_domain && result.final_domain !== domain && <><span>→</span><strong>{shorten(result.final_domain)}</strong></>}</div>{result.screenshot_url ? <img className="screenshot" src={result.screenshot_url} alt="Preview of checked page"/> : <div className="screenshot placeholder"><span>◌</span><p>Page preview not available<br/><small>We did not open it on your device.</small></p></div>}<div className="why"><h3>Why this result?</h3><ul>{(result.reasons?.length ? result.reasons : ['No red flags found']).map(reason => <li key={reason}>{reason}</li>)}</ul></div>{result.real_site && <div className="real-site"><span>✓</span><div><small>Possible real site</small><strong>{result.real_site}</strong></div></div>}{result.chain?.length > 0 && <div className="chain"><h3>Redirect path</h3><div className="chain-row">{result.chain.map((item, index) => <React.Fragment key={`${item.domain}-${index}`}><span>{shorten(item.domain)}<small>{item.status}</small></span>{index < result.chain.length - 1 && <b>→</b>}</React.Fragment>)}</div></div>}{result.note && <p className="note">{result.note}</p>}<p className="result-meta">{result.ref || `SL-${result.id}`} · {result.seconds || '—'} s</p><div className="result-actions"><a className="primary-button" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${encodeURIComponent(`SafeLink says ${verdict}: ${domain}. Check it here: ${result.report_url || ''}`)}`}>Warn my family ↗</a><a className="secondary-button" target="_blank" rel="noreferrer" href="https://cybercrime.gov.in">Report</a><button className="quiet-button" onClick={() => setShowClicked(!showClicked)}>I already clicked it {showClicked ? '⌃' : '⌄'}</button></div>{showClicked && <div className="clicked-panel"><strong>Do these things now</strong>{clickedItems.map(label => <label key={label}><input type="checkbox" checked={!!clicked[label]} onChange={() => toggleClicked(label)}/><span>{label}</span></label>)}</div>}</div> }

function Feed({ feed, loading, filter, setFilter, refresh, openDetail, family, familyChecks, familyFilter, setFamilyFilter, timeFilter, setTimeFilter }) { return <section className="feed-page"><div className="page-actions"><div><p className="eyebrow">LIVE FROM SAFELINK</p><h2>Recent scams people checked</h2></div><button className="refresh-button" onClick={refresh}>↻ Refresh</button></div><div className="filter-row">{[['all','All'],['SCAM','Scam'],['SUSPICIOUS','Suspicious']].map(([value, label]) => <button className={filter === value ? 'selected' : ''} key={value} onClick={() => setFilter(value)}>{label}</button>)}</div>{loading ? <div className="empty-state">Loading recent checks…</div> : feed.length ? <div className="feed-list">{feed.map(item => <button className="feed-row" key={item.id} onClick={() => openDetail(item)}><span className={`feed-icon ${verdictClass(item.verdict)}`}>{item.verdict === 'SCAM' ? '!' : '↗'}</span><span className="feed-info"><strong>{shorten(item.domain || item.title || 'Text message')}</strong><small>{formatDate(item.checked_at)} {item.brand ? `· ${item.brand}` : ''}</small></span><span className={`mini-badge ${verdictClass(item.verdict)}`}>{item.verdict}</span><span>›</span></button>)}</div> : <div className="empty-state">No links checked yet — paste one in Check.</div>}<div className="family-section"><div className="page-actions"><div><p className="eyebrow">SAVED ON THIS DEVICE</p><h2>My family’s checks</h2></div></div><div className="filter-row"><select value={familyFilter} onChange={event => setFamilyFilter(event.target.value)}><option value="all">Everyone</option>{family.map(name => <option key={name} value={name}>{name}</option>)}</select>{[['7d','Last 7 days'],['24h','Last 24 hours'],['all','Any time']].map(([value, label]) => <button className={timeFilter === value ? 'selected' : ''} key={value} onClick={() => setTimeFilter(value)}>{label}</button>)}</div>{familyChecks.length ? <div className="feed-list">{familyChecks.map(item => <button className="feed-row" key={`${item.id}-${item.checkedBy}`} onClick={() => openDetail(item)}><span className={`feed-icon ${verdictClass(item.verdict)}`}>⌕</span><span className="feed-info"><strong>{shorten(item.domain || 'Text message')}</strong><small>{item.checkedBy} · {formatDate(item.checkedAt || item.checked_at)}</small></span><span className={`mini-badge ${verdictClass(item.verdict)}`}>{item.verdict}</span><span>›</span></button>)}</div> : <div className="empty-state">No family checks yet — check a link to see it here.</div>}</div></section> }

function Week({ stats }) { const verdicts = stats?.verdicts || {}; const brands = stats?.top_brands || []; const max = Math.max(...brands.map(item => item.n), 1); return <section className="week-page"><p className="eyebrow">LAST 7 DAYS</p><h2>This week</h2><p className="intro">A simple view of what people are seeing in the wild.</p><div className="stat-grid">{[['SCAM','Scam links','scam'],['SUSPICIOUS','Suspicious','suspicious'],['NO RED FLAGS','No red flags','safe']].map(([key, label, tone]) => <div className={`stat-card ${tone}`} key={key}><span>{label}</span><strong>{verdicts[key] || 0}</strong><small>checks</small></div>)}</div><div className="brands-card"><div className="section-heading"><div><p className="eyebrow">MOST IMPERSONATED</p><h3>Brands people searched</h3></div><span>↗</span></div>{brands.length ? brands.map(item => <div className="brand-bar" key={item.brand}><div><strong>{item.brand}</strong><span>{item.n}</span></div><i style={{ width: `${(item.n / max) * 100}%` }}/></div>) : <div className="empty-state">No brand data yet this week.</div>}</div></section> }
