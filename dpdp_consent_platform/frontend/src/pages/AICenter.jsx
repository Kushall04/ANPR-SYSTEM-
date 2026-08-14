import { useEffect, useState } from 'react';
import { api } from '../api/client';

export default function AICenter() {
  const [customers, setCustomers] = useState([]);
  const [customerId, setCustomerId] = useState('');
  const [legalText, setLegalText] = useState('');
  const [language, setLanguage] = useState('English');
  const [noticeOut, setNoticeOut] = useState('');
  const [question, setQuestion] = useState('');
  const [assistantOut, setAssistantOut] = useState('');
  const [twin, setTwin] = useState(null);
  const [risks, setRisks] = useState([]);
  const [discovery, setDiscovery] = useState('');

  useEffect(() => {
    api('/api/customers').then((c) => {
      setCustomers(c);
      setCustomerId(String(c[0]?.id || ''));
    });
  }, []);

  return (
    <>
      <div className="grid-2">
        <section className="panel">
          <h3>AI Privacy Notice Generator</h3>
          <textarea rows={5} value={legalText} onChange={(e) => setLegalText(e.target.value)} placeholder="Paste legal text..." />
          <div className="toolbar">
            <select value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option>English</option><option>Hindi</option><option>Marathi</option>
            </select>
            <button className="btn primary" onClick={async () => {
              const out = await api('/api/ai/privacy-notice', { method: 'POST', body: JSON.stringify({ legal_text: legalText, language }) });
              setNoticeOut(`${out.simplified}\nEngine: ${out.engine}`);
            }}>Simplify Notice</button>
          </div>
          <div className="result-box">{noticeOut || 'Simplified notice appears here.'}</div>
        </section>

        <section className="panel">
          <h3>AI Compliance Assistant</h3>
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder='Try: "Which applications store customer PAN?"' />
          <button className="btn primary mt" onClick={async () => {
            const out = await api('/api/ai/compliance-assistant', { method: 'POST', body: JSON.stringify({ question }) });
            setAssistantOut(`${out.answer}\nSources: ${out.sources.join(', ')}`);
          }}>Ask Assistant</button>
          <div className="result-box">{assistantOut || 'Assistant answer appears here.'}</div>
        </section>
      </div>

      <section className="panel">
        <div className="toolbar">
          <h3>Consent Digital Twin</h3>
          <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
            {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button className="btn secondary" onClick={async () => setTwin(await api(`/api/ai/digital-twin/${customerId}`))}>Generate Twin</button>
          <button className="btn secondary" onClick={async () => setRisks(await api(`/api/ai/risk-engine?customer_id=${customerId}`))}>Run Risk Engine</button>
          <button className="btn secondary" onClick={async () => {
            const out = await api('/api/ai/data-discovery');
            setDiscovery(JSON.stringify(out, null, 2));
          }}>Data Discovery Scan</button>
        </div>

        {twin && (
          <div className="twin-grid">
            <div className="twin-card"><span>Privacy Score</span><strong className="score-ring">{twin.privacy_score}/100</strong></div>
            <div className="twin-card"><span>Active Consents</span><strong>{twin.active_consents}</strong></div>
            <div className="twin-card"><span>Withdrawn</span><strong>{twin.withdrawn_consents}</strong></div>
            <div className="twin-card"><span>Vendors</span><strong>{twin.vendors_with_access}</strong></div>
          </div>
        )}

        <div className="cards mt">
          {risks.map((r, i) => (
            <div className="card" key={i}>
              <h4>{r.title} <span className={`badge ${r.severity.toLowerCase()}`}>{r.severity}</span></h4>
              <p>{r.description}</p>
            </div>
          ))}
        </div>

        {discovery && <pre className="result-box mt">{discovery}</pre>}
      </section>
    </>
  );
}
