import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { Activity, ShieldCheck } from 'lucide-react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from './AuthProvider';
import { formatApiError } from '../../lib/api';

const schema = z.object({ email: z.string().email('Enter a valid work email.'), password: z.string().min(1, 'Password is required.') });
type FormValues = z.infer<typeof schema>;

export function LoginPage() {
  const { login, authenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [serverError, setServerError] = useState('');
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormValues>({ resolver: zodResolver(schema) });
  if (authenticated) return <Navigate to="/" replace />;

  return <main className="login-screen"><div className="login-decoration"><div className="login-brand"><div className="brand-mark"><ShieldCheck /></div><div><strong>Federated</strong><span>HealthcarePrivacy</span></div></div><p>Secure research operations<br />across participating hospitals.</p><div className="login-orbit"><div className="orbit-core"><ShieldCheck size={36} /></div><span className="orbit-node node-a"><Activity /></span><span className="orbit-node node-b"><ShieldCheck /></span><span className="orbit-node node-c"><Activity /></span></div><small>Privacy-aware collaboration starts with trusted access.</small></div>
    <div className="login-side"><div className="login-form-wrap"><p className="eyebrow">FederatedHealthcarePrivacy</p><h1>Welcome back</h1><p className="muted">Sign in with your authorized platform account.</p><form className="form-stack login-form" onSubmit={handleSubmit(async ({ email, password }) => { setServerError(''); try { await login(email, password); navigate((location.state as { from?: string } | null)?.from || '/', { replace: true }); } catch (error) { setServerError(formatApiError(error)); } })}>
      <label>Email address<input type="email" autoComplete="username" {...register('email')} aria-invalid={Boolean(errors.email)} />{errors.email && <span className="field-error">{errors.email.message}</span>}</label>
      <label>Password<input type="password" autoComplete="current-password" {...register('password')} aria-invalid={Boolean(errors.password)} />{errors.password && <span className="field-error">{errors.password.message}</span>}</label>
      {serverError && <div role="alert" className="alert error">{serverError}</div>}
      <button className="button primary full" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Signing in…' : 'Sign in securely'}</button>
    </form><div className="login-note"><ShieldCheck size={16} /> Tokens remain in memory for this browser session.</div></div><div className="login-footer">FastAPI authentication · Server-enforced permissions</div></div></main>;
}
