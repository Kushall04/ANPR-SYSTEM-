import { useEffect, useState } from 'react';
import { api, formatDate } from '../api/client';

export default function Consents() {
  const [customers, setCustomers] = useState([]);
  const [rows, setRows] = useState([]);
  const [customerId, setCustomerId] = useState('');
  const [status, setStatus] = useState('');

  async function load() {
    const params = new URLSearchParams();
    if (customerId) params.set('customer_id', customerId);
    if (status) params.set('status', status);
    const data = await api(`/api/consents?${params}`);
    setRows(data);
  }

  useEffect(() => {
    api('/api/customers').then(setCustomers);
  }, []);

  useEffect(() => { load().catch(console.error); }, [customerId, status]);

  async function withdraw(id) {
    if (!confirm('Withdraw this consent? RabbitMQ will notify connected apps.')) return;
    await api(`/api/consents/${id}/withdraw`, { method: 'POST' });
    await load();
  }

  return (
    <section className="panel">
      <div className="toolbar">
        <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
          <option value="">All Customers</option>
          {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="WITHDRAWN">Withdrawn</option>
        </select>
        <button className="btn secondary" onClick={load}>Refresh</button>
      </div>
      <div className="cards">
        {rows.map((c) => (
          <div className="card" key={c.id}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
              <h4>{c.app_name} <span className={`badge ${c.status.toLowerCase()}`}>{c.status}</span></h4>
              {c.status === 'ACTIVE' && <button className="btn danger" onClick={() => withdraw(c.id)}>Withdraw</button>}
            </div>
            <p><strong>Customer:</strong> {c.customer_name}</p>
            <p><strong>Purpose:</strong> {c.purpose}</p>
            <p><strong>Data:</strong> {(c.data_categories || []).join(', ')}</p>
            <p className="muted">Given: {formatDate(c.given_at)} | Expires: {formatDate(c.expires_at)}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
