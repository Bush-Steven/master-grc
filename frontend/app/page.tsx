"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { apiRequest } from "@/lib/api";

type Organization = {
  id: string;
  name: string;
  slug: string;
  is_active: boolean;
  created_at: string;
};

type Dashboard = {
  organization_id: string;
  risks: { total: number; by_level: Record<string, number>; by_status: Record<string, number> };
  compliance: {
    frameworks_total: number;
    controls_total: number;
    controls_by_status: Record<string, number>;
    compliance_percentage: number;
  };
  assessments: {
    total: number;
    by_status: Record<string, number>;
    items_total: number;
    items_by_result: Record<string, number>;
  };
  audits: {
    total: number;
    by_status: Record<string, number>;
    findings_total: number;
    findings_by_severity: Record<string, number>;
    findings_by_status: Record<string, number>;
  };
  corrective_actions: { total: number; by_status: Record<string, number> };
  policies: {
    total: number;
    by_status: Record<string, number>;
    assignments_total: number;
    acknowledged_total: number;
    acknowledgement_percentage: number;
  };
};

type Notification = {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  read_at: string | null;
  created_at: string;
};

const navigation = [
  ["⌂", "Dashboard"],
  ["◈", "Framework Explorer"],
  ["▤", "Evidence Library"],
  ["▱", "Assessments"],
  ["◎", "Risk Register"],
  ["⚙", "Audits & Findings"],
  ["▤", "Policies"],
  ["♧", "Notifications"],
];

const actions = [
  { icon: "✉", title: "Create a policy", detail: "Manage governance policies", prompt: "Help me create a security policy" },
  { icon: "▥", title: "Analyze risk", detail: "Review organizational risks", prompt: "Help me assess a cybersecurity risk" },
  { icon: "ⓘ", title: "Explain a control", detail: "Understand framework controls", prompt: "Explain an ISO 27001 control" },
  { icon: "⌁", title: "Generate report", detail: "Review GRC performance", prompt: "Help me generate a GRC report" },
];

export default function Home() {
  const [sessionReady, setSessionReady] = useState(false);
  const [userEmail, setUserEmail] = useState("");
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [active, setActive] = useState("Dashboard");
  const [assistant, setAssistant] = useState("");
  const [message, setMessage] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showNotifications, setShowNotifications] = useState(false);

  const loadOrganizations = useCallback(async () => {
    const result = await apiRequest<Organization[]>("/organizations");
    setOrganizations(result);
    setOrganization((current) => {
      if (current && result.some((item) => item.id === current.id)) return current;
      return result[0] || null;
    });
  }, []);

  const loadWorkspace = useCallback(async (org: Organization) => {
    const [dashboardData, notificationData, unreadData] = await Promise.all([
      apiRequest<Dashboard>(`/organizations/${org.id}/dashboard`),
      apiRequest<Notification[]>(`/organizations/${org.id}/notifications`),
      apiRequest<{ unread_count: number }>(
        `/organizations/${org.id}/notifications/unread-count`
      ),
    ]);
    setDashboard(dashboardData);
    setNotifications(notificationData);
    setUnreadCount(unreadData.unread_count);
  }, []);

  useEffect(() => {
    let mounted = true;

    async function initialize() {
      const { data } = await supabase.auth.getSession();
      if (!mounted) return;

      if (data.session) {
        setUserEmail(data.session.user.email || "");
        try {
          const result = await apiRequest<Organization[]>("/organizations");
          if (!mounted) return;
          setOrganizations(result);
          setOrganization(result[0] || null);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Unable to load organizations");
        }
      }
      setSessionReady(true);
    }

    initialize();

    const { data: listener } = supabase.auth.onAuthStateChange(
      (_event, session) => {
        if (!mounted) return;
        setUserEmail(session?.user.email || "");
        if (!session) {
          setOrganizations([]);
          setOrganization(null);
          setDashboard(null);
          setNotifications([]);
          setUnreadCount(0);
        }
      }
    );

    return () => {
      mounted = false;
      listener.subscription.unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (!organization) return;

    let cancelled = false;

    Promise.resolve()
      .then(() => {
        if (cancelled) return;
        setLoading(true);
        setError("");
        return loadWorkspace(organization);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Unable to load workspace");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [organization, loadWorkspace]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");

    const { data, error: authError } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (authError) {
      setError(authError.message);
      setLoading(false);
      return;
    }

    setUserEmail(data.user?.email || "");
    try {
      await loadOrganizations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load organizations");
    }
    setLoading(false);
  }

  async function createOrganization(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (organizationName.trim().length < 2) {
      setError("Organization name must contain at least 2 characters.");
      return;
    }

    setLoading(true);
    setError("");

    const slug = organizationName
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "");

    try {
      const created = await apiRequest<Organization>("/organizations", {
        method: "POST",
        body: JSON.stringify({ name: organizationName.trim(), slug }),
      });
      setOrganizations((items) => [...items, created]);
      setOrganization(created);
      setOrganizationName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create organization");
    } finally {
      setLoading(false);
    }
  }

  async function signOut() {
    await supabase.auth.signOut();
    setDashboard(null);
    setOrganizations([]);
    setOrganization(null);
    setNotifications([]);
    setUnreadCount(0);
  }

  async function markRead(item: Notification) {
    if (!organization || item.read_at) return;
    try {
      await apiRequest(
        `/organizations/${organization.id}/notifications/${item.id}/read`,
        { method: "PATCH" }
      );
      setNotifications((items) =>
        items.map((notification) =>
          notification.id === item.id
            ? { ...notification, read_at: new Date().toISOString() }
            : notification
        )
      );
      setUnreadCount((count) => Math.max(0, count - 1));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update notification");
    }
  }

  async function markAllRead() {
    if (!organization || unreadCount === 0) return;
    try {
      await apiRequest(
        `/organizations/${organization.id}/notifications/read-all`,
        { method: "PATCH" }
      );
      setNotifications((items) =>
        items.map((item) => ({ ...item, read_at: item.read_at || new Date().toISOString() }))
      );
      setUnreadCount(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update notifications");
    }
  }

  function submitAssistant(value = assistant) {
    if (!value.trim()) return;
    setMessage(value.trim());
    setAssistant("");
  }

  if (!sessionReady) {
    return <main className="auth-screen"><div className="auth-card">Loading Master GRC...</div></main>;
  }

  if (!userEmail) {
    return (
      <main className="auth-screen">
        <form className="auth-card" onSubmit={signIn}>
          <div className="brand-mark auth-mark">✦</div>
          <h1>Master GRC</h1>
          <p>Sign in to your governance workspace</p>
          {error && <div className="error-message">{error}</div>}
          <label>Email address</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="you@company.com" />
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required placeholder="Your password" />
          <button className="auth-submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </button>
          <small>Authentication is securely handled by Supabase.</small>
        </form>
      </main>
    );
  }

  if (!organization) {
    return (
      <main className="auth-screen">
        <form className="auth-card" onSubmit={createOrganization}>
          <div className="brand-mark auth-mark">✦</div>
          <h1>Create your workspace</h1>
          <p>Start managing your governance, risk and compliance.</p>
          {error && <div className="error-message">{error}</div>}
          <label>Organization name</label>
          <input value={organizationName} onChange={(e) => setOrganizationName(e.target.value)} required minLength={2} placeholder="Acme Corporation" />
          <button className="auth-submit" disabled={loading}>
            {loading ? "Creating..." : "Create workspace"}
          </button>
          <button type="button" className="auth-secondary" onClick={signOut}>Sign out</button>
        </form>
      </main>
    );
  }

  const metricCards = [
    ["Risk register", dashboard?.risks.total ?? "—", "Total recorded risks", "◎"],
    ["Compliance controls", dashboard?.compliance.controls_total ?? "—", `${dashboard?.compliance.compliance_percentage ?? 0}% compliant`, "◈"],
    ["Assessments", dashboard?.assessments.total ?? "—", `${dashboard?.assessments.items_total ?? 0} assessment items`, "▤"],
    ["Audit findings", dashboard?.audits.findings_total ?? "—", `${dashboard?.audits.total ?? 0} audits`, "⌁"],
    ["Corrective actions", dashboard?.corrective_actions.total ?? "—", "Tracked remediation actions", "↗"],
    ["Policies", dashboard?.policies.total ?? "—", `${dashboard?.policies.acknowledgement_percentage ?? 0}% acknowledged`, "▱"],
  ];

  return (
    <main className="app-shell">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <div className="dashboard-frame">
        <aside className="sidebar">
          <div className="brand">
            <div className="brand-mark">✦</div>
            <div><strong>Master GRC</strong><small>GOVERNANCE · RISK · COMPLIANCE</small></div>
          </div>

          <nav className="navigation">
            {navigation.map(([icon, label]) => (
              <button key={label} onClick={() => setActive(label)} className={`nav-item ${active === label ? "selected" : ""}`}>
                <span className="nav-icon">{icon}</span>{label}
                {label === "Notifications" && unreadCount > 0 && <b className="nav-count">{unreadCount}</b>}
              </button>
            ))}
          </nav>

          <div className="recent-heading"><span>WORKSPACE</span><span>◈</span></div>
          <div className="recent-list">
            {organizations.map((item) => (
              <button className="recent-item" key={item.id} onClick={() => setOrganization(item)}>
                <span>{item.name}</span><small>{item.id === organization.id ? "Selected" : "Switch"}</small>
              </button>
            ))}
          </div>

          <div className="sidebar-user">
            <div className="avatar">{userEmail.charAt(0).toUpperCase()}</div>
            <div><strong>{userEmail}</strong><small>{organization.name}</small></div>
            <button className="user-menu" onClick={signOut} title="Sign out">↗</button>
          </div>
        </aside>

        <section className="main-content">
          <header className="topbar">
            <div className="search-box">
              <span>⌕</span>
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search risks, controls, policies, evidence..." />
            </div>
            <div className="top-actions">
              <button className="new-assessment" onClick={() => setActive("Assessments")}>＋ New Assessment</button>
              <button className="notification" aria-label="Notifications" onClick={() => setShowNotifications(!showNotifications)}>
                ♧{unreadCount > 0 && <i className="notification-dot" />}
              </button>
              <div className="profile-avatar">{userEmail.charAt(0).toUpperCase()}</div>
            </div>
          </header>

          {showNotifications && (
            <div className="notification-panel">
              <div className="notification-panel-heading">
                <strong>Notifications ({unreadCount} unread)</strong>
                <button onClick={markAllRead}>Mark all read</button>
              </div>
              {notifications.length === 0 && <p>No notifications yet.</p>}
              {notifications.map((item) => (
                <button key={item.id} className={`notification-item ${item.read_at ? "read" : ""}`} onClick={() => markRead(item)}>
                  <strong>{item.title}</strong><span>{item.message}</span>
                  <small>{new Date(item.created_at).toLocaleString()}</small>
                </button>
              ))}
            </div>
          )}

          <div className="workspace">
            <div className="welcome">
              <div className="eyebrow">YOUR GOVERNANCE WORKSPACE</div>
              <h1>What would you like<br />to secure today?</h1>
              <p>{organization.name} · Your governance, risk and compliance workspace.</p>
            </div>

            {error && <div className="error-message inline-error">{error}</div>}
            {loading && <div className="loading-note">Loading live workspace data...</div>}

            <div className="assistant-panel">
              <textarea value={assistant} onChange={(e) => setAssistant(e.target.value)} onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submitAssistant(); }
              }} placeholder="Ask Master GRC about risks, compliance, controls or policies..." />
              <div className="assistant-bottom">
                <span className="input-hint">↗ GRC ASSISTANT</span>
                <button className="send-button" onClick={() => submitAssistant()}>↑</button>
              </div>
            </div>

            {message && <div className="demo-response"><strong>Request received</strong><span>{message}</span><small>AI assistant integration is not enabled yet.</small></div>}

            <div className="quick-actions">
              {[["◈", "Assess Risk"], ["▤", "Analyze Compliance"], ["♧", "Review Findings"], ["⠿", "More GRC Tools"]].map(([icon, label]) => (
                <button key={label} onClick={() => setActive(label)}><span>{icon}</span>{label}</button>
              ))}
            </div>

            <div className="section-heading"><span>WORKSPACE OVERVIEW</span><small>LIVE DATA</small></div>
            <div className="metric-grid">
              {metricCards.map(([label, value, detail, icon]) => (
                <div className="metric-card" key={label}>
                  <span className="metric-icon">{icon}</span>
                  <small>{label}</small>
                  <strong>{value}</strong>
                  <span className="metric-detail">{detail}</span>
                </div>
              ))}
            </div>

            <div className="action-grid">
              {actions.map((item) => (
                <button className="action-card" key={item.title} onClick={() => submitAssistant(item.prompt)}>
                  <span className="action-icon">{item.icon}</span><strong>{item.title}</strong><small>{item.detail}</small><span className="card-arrow">↗</span>
                </button>
              ))}
            </div>
          </div>

          <footer className="main-footer">
            <span>Master GRC Workspace</span><span><i /> Connected to live API</span>
          </footer>
        </section>

        <aside className="right-column">
          <div className="glass-card posture-card">
            <div className="panel-heading"><span>GRC POSTURE</span><span className="sparkle">✦</span></div>
            <h2>Security overview</h2>
            <p>{organization.name}</p>
            <div className="posture-visual">
              <div className="orbit orbit-one" /><div className="orbit orbit-two" />
              <div className="posture-symbol">⬡</div><div className="orbit-dot" />
            </div>
            <div className="posture-footer"><span><i /> Workspace connected</span><span>LIVE</span></div>
          </div>

          <div className="glass-card framework-card">
            <div className="panel-heading">COMPLIANCE OVERVIEW <span>⌁</span></div>
            <div className="framework-row">
              <div><span>Frameworks</span><b>{dashboard?.compliance.frameworks_total ?? "—"}</b></div>
            </div>
            <div className="framework-row">
              <div><span>Total controls</span><b>{dashboard?.compliance.controls_total ?? "—"}</b></div>
              <div className="progress-track"><i style={{ width: `${dashboard?.compliance.compliance_percentage ?? 0}%` }} /></div>
            </div>
            <div className="framework-row">
              <div><span>Compliant controls</span><b>{dashboard?.compliance.controls_by_status.compliant ?? 0}</b></div>
            </div>
            <div className="framework-row">
              <div><span>Non-compliant controls</span><b>{dashboard?.compliance.controls_by_status.non_compliant ?? 0}</b></div>
            </div>
          </div>

          <div className="glass-card activity-card">
            <div className="panel-heading">RISK OVERVIEW <span>↗</span></div>
            {Object.entries(dashboard?.risks.by_level || {}).map(([level, count]) => (
              <div className="activity-row" key={level}><span>{level.replaceAll("_", " ")}</span><strong>{count}</strong></div>
            ))}
            {Object.keys(dashboard?.risks.by_level || {}).length === 0 && <p>No risks recorded yet.</p>}
            <div className="activity-row"><span>Open findings</span><strong>{dashboard?.audits.findings_by_status.open ?? 0}</strong></div>
            <div className="activity-row"><span>Open corrective actions</span><strong>{dashboard?.corrective_actions.by_status.open ?? 0}</strong></div>
          </div>

          <div className="glass-card plan-card">
            <div className="plan-icon">✦</div>
            <div><strong>{organization.name}</strong><small>{userEmail}</small></div>
            <button className="plan-arrow" onClick={signOut} title="Sign out">↗</button>
          </div>
        </aside>
      </div>
    </main>
  );
}
