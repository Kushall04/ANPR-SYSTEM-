import { NavLink } from 'react-router-dom';

export default function Navbar() {
  return (
    <nav className="navbar">
      <div className="brand">
        <span className="logo">🛡️</span>
        <div>
          <strong>ConsentGuard AI</strong>
          <small>React + FastAPI + PostgreSQL + RabbitMQ</small>
        </div>
      </div>
      <div className="nav-links">
        <NavLink to="/" end>Dashboard</NavLink>
        <NavLink to="/portal">Consent Portal</NavLink>
        <NavLink to="/consents">My Consents</NavLink>
        <NavLink to="/audit">Audit Trail</NavLink>
        <NavLink to="/ai">AI Center</NavLink>
      </div>
    </nav>
  );
}
