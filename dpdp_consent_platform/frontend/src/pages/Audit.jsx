import { useEffect, useState } from 'react';
import { api, formatDate } from '../api/client';

export default function Audit() {
  const [rows, setRows] = useState([]);

  useEffect(() => {
    api('/api/audit').then(setRows).catch(console.error);
  }, []);

  return (
    <section className="panel table-wrap">
      <table>
        <thead>
          <tr><th>Time</th><th>Action</th><th>Actor</th><th>Details</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{formatDate(r.created_at)}</td>
              <td>{r.action}</td>
              <td>{r.actor}</td>
              <td>{r.details || '-'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
