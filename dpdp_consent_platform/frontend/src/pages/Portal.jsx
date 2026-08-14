import { useEffect, useState } from 'react';
import { api } from '../api/client';

const PURPOSES = [
  'Account Data Sharing',
  'Policy Underwriting',
  'Order Processing',
  'Marketing Communications',
  'Third-party Advertising',
  'Biometric Attendance',
  'Background Verification',
];

const DATA_OPTIONS = ['Name', 'Email', 'Phone', 'PAN', 'Account Number', 'Health Data', 'Biometric', 'Location'];

export default function Portal() {
  const [customers, setCustomers] = useState([]);
  const [apps, setApps] = useState([]);
  const [form, setForm] = useState({
    customer_id: '',
    app_id: '',
    purpose: PURPOSES[0],
    retention_days: 365,
    legal_notice: '',
    data: ['Name'],
  });
  const [message, setMessage] = useState('');

  useEffect(() => {
    Promise.all([api('/api/customers'), api('/api/apps')]).then(([c, a]) => {
      setCustomers(c);
      setApps(a);
      setForm((f) => ({ ...f, customer_id: c[0]?.id || '', app_id: a[0]?.id || '' }));
      if (PURPOSES[0]) loadTemplate(PURPOSES[0]);
    });
  }, []);

  async function loadTemplate(purpose) {
    const data = await api(`/api/ai/purpose-template/${encodeURIComponent(purpose)}`);
    setForm((f) => ({ ...f, purpose, legal_notice: data.notice }));
  }

  function toggleData(value) {
    setForm((f) => ({
      ...f,
      data: f.data.includes(value) ? f.data.filter((x) => x !== value) : [...f.data, value],
    }));
  }

  async function submit(e) {
    e.preventDefault();
    try {
      const out = await api('/api/consents', {
        method: 'POST',
        body: JSON.stringify({
          customer_id: Number(form.customer_id),
          app_id: Number(form.app_id),
          purpose: form.purpose,
          data_categories: form.data,
          retention_days: Number(form.retention_days),
          legal_notice: form.legal_notice,
        }),
      });
      setMessage(`${out.message} (ID: ${out.consent_id})`);
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <div className="grid-2">
      <section className="panel">
        <h3>Grant New Consent</h3>
        <form className="form" onSubmit={submit}>
          <label>Customer
            <select value={form.customer_id} onChange={(e) => setForm({ ...form, customer_id: e.target.value })} required>
              {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label>Application
            <select value={form.app_id} onChange={(e) => setForm({ ...form, app_id: e.target.value })} required>
              {apps.map((a) => <option key={a.id} value={a.id}>{a.name} — {a.category}</option>)}
            </select>
          </label>
          <label>Purpose
            <select value={form.purpose} onChange={(e) => loadTemplate(e.target.value)} required>
              {PURPOSES.map((p) => <option key={p}>{p}</option>)}
            </select>
          </label>
          <label>Data Categories
            <div className="checkbox-group">
              {DATA_OPTIONS.map((d) => (
                <label key={d}><input type="checkbox" checked={form.data.includes(d)} onChange={() => toggleData(d)} /> {d}</label>
              ))}
            </div>
          </label>
          <label>Retention (days)
            <input type="number" value={form.retention_days} onChange={(e) => setForm({ ...form, retention_days: e.target.value })} />
          </label>
          <label>Legal Notice
            <textarea rows={4} value={form.legal_notice} onChange={(e) => setForm({ ...form, legal_notice: e.target.value })} />
          </label>
          <div className="actions">
            <button type="button" className="btn secondary" onClick={() => loadTemplate(form.purpose)}>AI Generate Notice</button>
            <button type="submit" className="btn primary">Give Consent</button>
          </div>
        </form>
        {message && <div className="result-box">{message}</div>}
      </section>
      <section className="panel">
        <h3>DPDP Principles</h3>
        <div className="principles">
          {['Free', 'Specific', 'Informed', 'Unconditional', 'Unambiguous', 'Easy Withdrawal'].map((p) => (
            <div key={p} className={`pill ${p === 'Easy Withdrawal' ? 'highlight' : ''}`}>{p}</div>
          ))}
        </div>
      </section>
    </div>
  );
}
