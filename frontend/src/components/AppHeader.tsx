import { useState } from 'react';
import { ChevronDown, LogOut, Menu } from 'lucide-react';
import type { UserProfile } from '../types/api';

export function AppHeader({ title, profile, onLogout, onOpenMenu }: { title: string; profile: UserProfile; onLogout: () => void; onOpenMenu: () => void }) {
  const [menuOpen, setMenuOpen] = useState(false);
  return <header className="topbar"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={onOpenMenu}><Menu /></button><div className="topbar-title"><span className="muted small">Platform workspace</span><strong>{title}</strong></div><div className="profile-menu-wrap"><button className="profile-chip profile-trigger" aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}><div className="avatar">{profile.name.trim().slice(0, 1).toUpperCase() || 'U'}</div><div className="profile-info"><strong>{profile.name}</strong><span>{profile.roles.join(', ') || 'Authenticated user'}</span></div><ChevronDown size={15} /></button>{menuOpen && <div className="profile-dropdown"><strong>{profile.name}</strong><span>{profile.email}</span><span>{profile.roles.join(', ') || 'No roles returned'}</span><button onClick={onLogout}><LogOut size={15} /> Log out</button></div>}</div></header>;
}
