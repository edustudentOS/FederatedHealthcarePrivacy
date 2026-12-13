import { Activity, AlertTriangle, Boxes, Clock3, LockKeyhole, Network, Radio, ShieldCheck, Workflow } from 'lucide-react';
import { Alert, PageHeader, Panel, StatCard } from '../../components/Ui';

const unavailable = 'Unavailable';

export function FederationPage() {
  return <div className="page-stack">
    <PageHeader title="Federation" subtitle="Review federation configuration, client participation and operational status." />
    <section className="welcome-banner"><div className="welcome-copy"><span className="welcome-kicker"><span className="live-dot"/> Federation infrastructure status</span><h2>Federated operations</h2><p>Production federation APIs and live hospital connectivity are not connected.</p><div className="welcome-meta"><span><ShieldCheck size={15}/> Human dashboard access uses FastAPI permissions</span><span>Flower prototype is separate from production operations</span></div></div><div className="network-illustration" aria-hidden="true"><div className="network-line"/><div className="hospital-node"><Network/></div><div className="shield-node"><LockKeyhole/></div><div className="hospital-node second"><Radio/></div><div className="network-dot one"/><div className="network-dot two"/></div></section>
    <div className="stats-grid">
      <StatCard label="Registered clients" value={unavailable} supporting="No federation client API" icon={Network}/>
      <StatCard label="Connected clients" value={unavailable} supporting="No heartbeat service" icon={Radio} tone="teal"/>
      <StatCard label="Active rounds" value={unavailable} supporting="No round coordinator API" icon={Workflow} tone="violet"/>
      <StatCard label="Completed / failed rounds" value={unavailable} supporting="No persisted round history" icon={Activity} tone="amber"/>
    </div>
    <Panel title="Operational status" subtitle="Current state from the inspected project"><Alert tone="warning"><AlertTriangle size={16}/> Production federation status is unavailable. No client registry, authenticated federation gateway, round coordinator, update validation service or production connectivity telemetry is implemented.</Alert><div className="detail-list top-gap"><div><span>Last successful aggregation</span><strong>Unavailable</strong></div><div><span>TLS and client identity</span><strong>Not connected to a production gateway</strong></div><div><span>Secure aggregation / differential privacy</span><strong>Not implemented or verified</strong></div></div></Panel>
    <div className="two-column">
      <Panel title="Educational Flower prototype" subtitle="Local simulation code; not production federation"><div className="detail-list"><div><span>Server strategy</span><strong>FedAvg</strong></div><div><span>Configured minimum clients</span><strong>3 simulated clients</strong></div><div><span>Configured rounds</span><strong>5 local simulation rounds</strong></div><div><span>Address</span><strong>127.0.0.1:8080</strong></div><div><span>Client data source</span><strong>Local hospital_1–3 CSV files</strong></div></div><Alert tone="info">These values describe the checked-in educational scripts, not connected hospitals or observed federation activity. The prototype has no TLS or client authentication, persistence, FastAPI integration, heartbeat, replay protection, or round audit history.</Alert></Panel>
      <Panel title="Production federation readiness" subtitle="Controls are not represented as active"><div className="detail-list"><div><span>Versioned federation configuration</span><strong>Unavailable</strong></div><div><span>Hospital client registration and ownership</span><strong>Unavailable</strong></div><div><span>Round membership and lifecycle</span><strong>Unavailable</strong></div><div><span>Update validation and acceptance rules</span><strong>Unavailable</strong></div><div><span>Credential rotation and revocation</span><strong>Unavailable</strong></div><div><span>Operational security event monitoring</span><strong>Unavailable</strong></div></div></Panel>
    </div>
    <div className="two-column">
      <Panel title="Hospital clients" subtitle="No production client records are available"><div className="state-card"><Boxes size={21}/><strong>Client registry unavailable</strong><span>No API provides authenticated hospital clients, ownership, connection state, heartbeat, software version or last successful round. No simulated clients are presented as hospitals.</span></div></Panel>
      <Panel title="Training rounds and aggregation" subtitle="Charts require persisted round telemetry"><div className="state-card"><Clock3 size={21}/><strong>Round history unavailable</strong><span>Participation, accepted or rejected updates, duration, aggregation outcomes, metrics and failure reasons are not exposed by the current backend.</span></div></Panel>
    </div>
    <Panel title="Configuration and security" subtitle="Read-only capability summary"><Alert tone="info">This page is intentionally read-only because no production federation configuration or client management endpoints exist. No credentials, private keys, tokens, patient data or other hospitals’ operational details are retrieved or displayed. Backend tenant isolation for federation records cannot be assessed until those APIs exist.</Alert></Panel>
  </div>;
}
