import { ShieldAlert } from 'lucide-react';
import { Link } from 'react-router-dom';
export function ForbiddenPage() { return <div className="standalone-state"><div className="state-icon danger-icon"><ShieldAlert /></div><h1>Access denied</h1><p className="muted">Your account does not have permission to open this resource.</p><Link className="button secondary" to="/">Return to overview</Link></div>; }
