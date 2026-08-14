import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import Portal from './pages/Portal';
import Consents from './pages/Consents';
import Audit from './pages/Audit';
import AICenter from './pages/AICenter';
import './App.css';

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/portal" element={<Portal />} />
          <Route path="/consents" element={<Consents />} />
          <Route path="/audit" element={<Audit />} />
          <Route path="/ai" element={<AICenter />} />
        </Routes>
      </main>
      <footer className="footer">DPDP-compliant consent lifecycle • React + FastAPI + PostgreSQL + RabbitMQ</footer>
    </BrowserRouter>
  );
}
