import { useEffect, useState } from 'react';
import { api } from '../api/client';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api('/api/stats').then(setStats).catch(console.error);
    api('/api/health').then(setHealth).catch(console.error);
  }, []);

  if (!stats) return <div className="panel">Loading dashboard...</div>;

  return (
    <>
      <section className="hero">
        <h1>AI-Powered Consent Management</h1>
        <p>Enterprise stack: React frontend, FastAPI backend, PostgreSQL database, RabbitMQ event bus.</p>
      </section>

      {health && (
        <section className="panel">
          <h3>System Health</h3>
          <p>Database: <strong>{health.database}</strong> | RabbitMQ: <strong>{health.message_queue}</strong> | Frontend: <strong>{health.frontend}</strong></p>
        </section>
      )}

      <div className="stats-grid">
        <div className="stat-card"><span>Customers</span><h2>{stats.customers}</h2></div>
        <div className="stat-card green"><span>Active Consents</span><h2>{stats.active_consents}</h2></div>
        <div className="stat-card orange"><span>Withdrawn</span><h2>{stats.withdrawn}</h2></div>
        <div className="stat-card blue"><span>Audit Events</span><h2>{stats.audit_logs}</h2></div>
        <div className="stat-card"><span>Connected Apps</span><h2>{stats.connected_apps}</h2></div>
      </div>

      <section className="panel">
        <h3>Architecture Flow</h3>
        <div className="flow">
          <div>Customer</div><div>→</div>
          <div>React Portal</div><div>→</div>
          <div>FastAPI</div><div>→</div>
          <div>PostgreSQL</div><div>→</div>
          <div>RabbitMQ</div><div>→</div>
          <div>Bank/CRM Apps</div>
        </div>
      </section>
    </>
  );
}
