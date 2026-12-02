import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowUpRight, BriefcaseBusiness, CheckCircle2, ChevronRight,
  FileText, LayoutDashboard, Search, Target, UserRound, Bell,
  Menu, X, MapPin, Clock3, LogOut, RefreshCw, ExternalLink, Sparkles,
} from "lucide-react";
import {
  createApplicationFromMatch, decideApplication, downloadApplicationDocument, generateApplicationDocument,
  getApplications, getApplicationDocuments, getCandidate, getJobs, getMatches,
  recordApplicationSubmission, requestApplicationApproval, type Application, type ApplicationDocument,
  type CandidateProfile, type Job, type JobMatch,
} from "./api";

interface DashboardProps {
  candidateId: number;
  onLogout: () => void;
}

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Discover jobs", icon: Search },
  { label: "My matches", icon: Target },
  { label: "Applications", icon: BriefcaseBusiness },
  { label: "Review & approve", icon: CheckCircle2 },
  { label: "Documents", icon: FileText },
  { label: "My profile", icon: UserRound },
];

const statusLabel: Record<string, string> = {
  draft: "Draft",
  pending_approval: "Awaiting your review",
  approved: "Approved",
  rejected: "Rejected",
  submitted: "Submitted",
};

export default function Dashboard({ candidateId, onLogout }: DashboardProps) {
  const [activePage, setActivePage] = useState("Overview");
  const [search, setSearch] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [candidate, setCandidate] = useState<CandidateProfile | null>(null);
  const [documents, setDocuments] = useState<Record<number, ApplicationDocument[]>>({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [actionId, setActionId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const loadWorkspace = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true);
    else setLoading(true);
    setError("");
    try {
      const [jobRows, matchRows, applicationRows, profile] = await Promise.all([
        getJobs(),
        getMatches(candidateId),
        getApplications(candidateId),
        getCandidate(candidateId),
      ]);
      setJobs(jobRows);
      setMatches(matchRows);
      setApplications(applicationRows);
      setCandidate(profile);

      const documentEntries = await Promise.all(
        applicationRows.map(async (application) => {
          try {
            return [application.id, await getApplicationDocuments(application.id)] as const;
          } catch {
            return [application.id, []] as const;
          }
        }),
      );
      setDocuments(Object.fromEntries(documentEntries));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load your workspace.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [candidateId]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const jobById = useMemo(() => new Map(jobs.map((job) => [job.id, job])), [jobs]);
  const matchByJobId = useMemo(() => new Map(matches.map((match) => [match.job_id, match])), [matches]);
  const filteredJobs = jobs.filter((job) =>
    `${job.company} ${job.title} ${job.location ?? ""} ${job.description ?? ""}`
      .toLowerCase().includes(search.toLowerCase()),
  );
  const filteredMatches = matches.filter((match) => {
    const job = jobById.get(match.job_id);
    return job && `${job.company} ${job.title} ${job.location ?? ""}`
      .toLowerCase().includes(search.toLowerCase());
  });
  const pendingApplications = applications.filter((item) => item.status === "pending_approval");
  const submittedApplications = applications.filter((item) => item.status === "submitted");

  async function runAction(id: number, action: () => Promise<unknown>) {
    setActionId(id);
    setError("");
    try {
      await action();
      await loadWorkspace(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "That action could not be completed.");
    } finally {
      setActionId(null);
    }
  }

  function goTo(page: string) {
    setActivePage(page);
    setSidebarOpen(false);
    setSearch("");
  }

  function renderJob(job: Job, match?: JobMatch) {
    const existingApplication = applications.find((item) => item.job_id === job.id);
    return (
      <article className="job-row" key={job.id}>
        <div className="company-mark purple">{job.company.slice(0, 1).toUpperCase()}</div>
        <div className="job-main">
          <div className="job-company">{job.company}</div>
          <h4>{job.title}</h4>
          <div className="job-meta">
            <span><MapPin size={13} /> {job.location || "Location not specified"}</span>
            <span><Clock3 size={13} /> {job.employment_type || job.workplace_type || "Not specified"}</span>
          </div>
          {match && (
            <div className="skill-list">
              {match.matched_skills.slice(0, 5).map((skill) => <span key={skill}>{skill}</span>)}
            </div>
          )}
          {job.salary_min !== null && job.salary_max !== null && (
            <div className="job-company" style={{ marginTop: 8 }}>
              Salary: {job.salary_currency || ""} {job.salary_min.toLocaleString()}–{job.salary_max.toLocaleString()}
            </div>
          )}
        </div>
        <div className="job-actions">
          {match && <div className="match-score"><strong>{match.score}%</strong><span>MATCH</span></div>}
          <a className="text-link" href={job.application_url} target="_blank" rel="noreferrer">
            View role <ExternalLink size={14} />
          </a>
          {match && (
            existingApplication ? (
              <span className="job-company">Application: {statusLabel[existingApplication.status] || existingApplication.status}</span>
            ) : (
              <button className="small-action" disabled={actionId === match.id}
                onClick={() => void runAction(match.id, () => createApplicationFromMatch(match.id))}>
                Prepare application
              </button>
            )
          )}
        </div>
      </article>
    );
  }

  function renderApplication(application: Application) {
    const job = jobById.get(application.job_id);
    const docs = documents[application.id] || [];
    const hasCv = docs.some((doc) => doc.document_type === "tailored_cv");
    const hasLetter = docs.some((doc) => doc.document_type === "tailored_cover_letter");
    return (
      <article className="panel application-card" key={application.id}>
        <div className="application-heading">
          <div>
            <div className="section-kicker">APPLICATION #{application.id}</div>
            <h3>{job?.title || `Job #${application.job_id}`}</h3>
            <p className="job-company">{job?.company || "Company unavailable"} · {job?.location || "Location not specified"}</p>
          </div>
          <span className={`status-pill status-${application.status}`}>{statusLabel[application.status] || application.status}</span>
        </div>
        <div className="application-meta">
          <span>Created {new Date(application.created_at).toLocaleDateString()}</span>
          <span>{docs.length} document{docs.length === 1 ? "" : "s"}</span>
        </div>
        {activePage !== "Review & approve" && (
          <div className="application-actions">
            {application.status === "draft" && (
              <>
                <button className="small-action" disabled={actionId === application.id}
                  onClick={() => void runAction(application.id, () => generateApplicationDocument(application.id, "cv"))}>
                  {hasCv ? "Regenerate CV draft" : "Generate CV draft"}
                </button>
                <button className="small-action secondary-action" disabled={actionId === application.id}
                  onClick={() => void runAction(application.id, () => generateApplicationDocument(application.id, "cover-letter"))}>
                  {hasLetter ? "Regenerate cover letter draft" : "Generate cover letter draft"}
                </button>
                <button className="small-action" disabled={actionId === application.id || !hasCv || !hasLetter}
                  title={!hasCv || !hasLetter ? "Generate both documents first" : "Send both documents for your review"}
                  onClick={() => void runAction(application.id, () => requestApplicationApproval(application.id))}>
                  Request my review
                </button>
              </>
            )}
            {application.status === "approved" && job && (
              <>
                <a className="small-action" href={job.application_url} target="_blank" rel="noreferrer">
                  Open employer application <ExternalLink size={14} />
                </a>
                <button className="small-action secondary-action" disabled={actionId === application.id}
                  onClick={() => { if (window.confirm("Have you completed the application on the employer site? This only updates CareerPilot; it will not submit anything.")) void runAction(application.id, () => recordApplicationSubmission(application.id)); }}>
                  I applied — record submission
                </button>
              </>
            )}
          </div>
        )}
        {docs.length > 0 && (
          <div className="document-list">
            {docs.map((doc) => (
              <div className="document-row" key={doc.id}>
                <FileText size={15} />
                <span>{doc.document_type === "tailored_cv" ? "Job-tailored CV" : doc.document_type === "tailored_cover_letter" ? "Cover letter" : doc.filename}</span>
                <small>{doc.filename}</small>
                <button className="document-download" disabled={actionId === doc.id} onClick={() => void runAction(doc.id, () => downloadApplicationDocument(application.id, doc.id, doc.filename))}>Download</button>
              </div>
            ))}
          </div>
        )}
        {application.status === "pending_approval" && activePage === "Review & approve" && (
          <div className="application-actions">
            <button className="small-action" disabled={actionId === application.id}
              onClick={() => void runAction(application.id, () => decideApplication(application.id, "approve"))}>
              Approve application
            </button>
            <button className="small-action danger-action" disabled={actionId === application.id}
              onClick={() => void runAction(application.id, () => decideApplication(application.id, "reject"))}>
              Reject
            </button>
          </div>
        )}
        {application.status === "approved" && activePage === "Review & approve" && (
          <p className="job-company">Approved. You can now open the employer’s application page and apply manually.</p>
        )}
      </article>
    );
  }

  function renderContent() {
    if (loading) return <div className="panel loading-panel">Loading your CareerPilot workspace…</div>;
    if (activePage === "My profile") {
      return (
        <section className="panel profile-panel">
          <div className="section-kicker">YOUR CANDIDATE PROFILE</div>
          <h3>{candidate?.full_name || "Candidate profile"}</h3>
          <p>{candidate?.headline || "Add a professional headline to your profile."}</p>
          <p className="job-company">{candidate?.location || "Location not specified"}</p>
          <h4>Target roles</h4>
          <div className="focus-tags">{(candidate?.target_roles || []).map((role) => <span key={role}>{role}</span>)}</div>
          <h4>Skills</h4>
          <div className="focus-tags">{(candidate?.skills || []).map((skill) => <span key={skill}>{skill}</span>)}</div>
          <h4>Certifications</h4>
          <div className="focus-tags">{(candidate?.certifications || []).map((cert) => <span key={cert}>{cert}</span>)}</div>
          {candidate?.summary && <p className="profile-summary">{candidate.summary}</p>}
          <p className="job-company">Profile editing will be added after the core application workflow is verified.</p>
        </section>
      );
    }
    if (activePage === "Discover jobs") {
      return (
        <section className="panel">
          <div className="panel-heading"><div><div className="section-kicker">LIVE FROM YOUR DATABASE</div><h3>Discovered opportunities</h3></div><span className="job-company">{jobs.length} jobs</span></div>
          <div className="search-row"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search roles, companies or locations…" /></div>
          {filteredJobs.map((job) => renderJob(job, matchByJobId.get(job.id)))}
          {filteredJobs.length === 0 && <div className="empty-state">No discovered jobs match this search.</div>}
        </section>
      );
    }
    if (activePage === "My matches") {
      return (
        <section className="panel">
          <div className="panel-heading"><div><div className="section-kicker">MATCHED TO YOUR PROFILE</div><h3>Your strongest opportunities</h3></div><span className="job-company">{matches.length} matches</span></div>
          <div className="search-row"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search your matches…" /></div>
          {filteredMatches.map((match) => {
            const job = jobById.get(match.job_id);
            return job ? renderJob(job, match) : null;
          })}
          {filteredMatches.length === 0 && <div className="empty-state">No matches are available yet. Your next discovery run may add more.</div>}
        </section>
      );
    }
    if (activePage === "Review & approve") {
      return (
        <section className="application-stack">
          <div className="section-kicker">YOUR DECISION, ALWAYS</div>
          <h3>Review before anything is submitted.</h3>
          <p className="welcome-subtitle">Only applications you explicitly approve can move to the approved stage. CareerPilot does not submit applications automatically.</p>
          {pendingApplications.length ? pendingApplications.map(renderApplication) : <div className="panel empty-state">Nothing is waiting for your review. Prepare an application and request your review when its documents are ready.</div>}
          {applications.filter((item) => item.status === "approved").map(renderApplication)}
        </section>
      );
    }
    if (activePage === "Documents") {
      return (
        <section className="application-stack">
          <div className="section-kicker">YOUR GENERATED FILES</div>
          <h3>Application documents</h3>
          <p className="welcome-subtitle">CVs are tailored to each vacancy by ranking your verified experience, projects, skills and certifications against the job description. Your original facts are preserved; download and review every document before using it.</p>
          {applications.filter((item) => (documents[item.id] || []).length > 0).map(renderApplication)}
          {!applications.some((item) => (documents[item.id] || []).length > 0) && <div className="panel empty-state">No generated documents yet. Start by preparing an application from one of your matches.</div>}
        </section>
      );
    }
    if (activePage === "Applications") {
      return (
        <section className="application-stack">
          <div className="section-kicker">YOUR APPLICATION PIPELINE</div>
          <h3>Every application, in one place.</h3>
          {applications.length ? applications.map(renderApplication) : <div className="panel empty-state">No applications yet. Open My matches and choose an opportunity to prepare your first application.</div>}
        </section>
      );
    }
    return (
      <>
        <section className="welcome-row">
          <div>
            <div className="eyebrow"><span className="eyebrow-dot" /> YOUR CAREER COMMAND CENTRE</div>
            <h1>Make your <span>next move.</span></h1>
            <p className="welcome-subtitle">{candidate?.headline || "Your search, your opportunities, your next chapter."}</p>
          </div>
          <button className="small-action secondary-action" onClick={() => void loadWorkspace(true)} disabled={refreshing}>
            <RefreshCw size={14} /> {refreshing ? "Refreshing…" : "Refresh"}
          </button>
        </section>
        <section className="hero-card">
          <div className="hero-copy">
            <div className="hero-kicker"><Sparkles size={15} /> YOUR CAREER SNAPSHOT</div>
            <h2>Find the role.<br />Own the process.</h2>
            <p>Discover relevant jobs, prepare truthful application documents and personally review every application before you apply.</p>
            <button className="hero-button" onClick={() => goTo("My matches")}>Explore your matches <ArrowUpRight size={17} /></button>
          </div>
          <div className="hero-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit-core"><Target size={52} strokeWidth={1.4} /></div><div className="orbit-tag tag-one">YOUR NEXT ROLE</div><div className="orbit-tag tag-two">YOUR DECISION</div><div className="orbit-star">✳</div></div>
          <div className="hero-index">01 / THE JOURNEY</div>
        </section>
        <section className="stats-grid">
          <article className="stat-card stat-purple"><div className="stat-top"><span>JOBS DISCOVERED</span><Search size={18} /></div><div className="stat-number">{jobs.length}</div><div className="stat-foot">Available opportunities</div></article>
          <article className="stat-card stat-orange"><div className="stat-top"><span>YOUR MATCHES</span><Target size={18} /></div><div className="stat-number">{matches.length}</div><div className="stat-foot">Roles matched to your profile</div></article>
          <article className="stat-card stat-green"><div className="stat-top"><span>AWAITING REVIEW</span><CheckCircle2 size={18} /></div><div className="stat-number">{pendingApplications.length}</div><div className="stat-foot">Applications need your decision</div></article>
          <article className="stat-card stat-pink"><div className="stat-top"><span>SUBMITTED</span><BriefcaseBusiness size={18} /></div><div className="stat-number">{submittedApplications.length}</div><div className="stat-foot">Manually recorded as submitted</div></article>
        </section>
        <section className="content-grid">
          <div className="panel jobs-panel">
            <div className="panel-heading"><div><div className="section-kicker">YOUR BEST MATCHES</div><h3>Roles worth a look<span>.</span></h3></div><button className="text-link" onClick={() => goTo("My matches")}>View all <ArrowUpRight size={15} /></button></div>
            {matches.slice(0, 4).map((match) => { const job = jobById.get(match.job_id); return job ? renderJob(job, match) : null; })}
            {matches.length === 0 && <div className="empty-state">No matches yet. Check back after your next matching run.</div>}
          </div>
          <div className="right-column">
            <article className="panel focus-panel"><div className="section-kicker">YOUR FOCUS</div><h3>Cloud &<br /><span>DevOps.</span></h3><p>Roles and skills aligned with your career direction.</p><div className="focus-tags">{(candidate?.target_roles || []).slice(0, 5).map((role) => <span key={role}>{role}</span>)}</div><div className="focus-footer"><Target size={16} /> YOUR TARGET ROLES</div></article>
            <article className="panel next-panel"><div className="section-kicker">NEXT UP</div><h3>Keep the momentum.</h3><button className="next-step next-step-button" onClick={() => goTo("Applications")}><div className="next-icon"><FileText size={18} /></div><div><strong>Manage applications</strong><span>Prepare and track each role.</span></div><ChevronRight size={17} /></button><button className="next-step next-step-button" onClick={() => goTo("Review & approve")}><div className="next-icon green-icon"><CheckCircle2 size={18} /></div><div><strong>Review your applications</strong><span>Your approval is required.</span></div><ChevronRight size={17} /></button></article>
          </div>
        </section>
      </>
    );
  }

  return (
    <div className="app-shell">
      {sidebarOpen && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand"><div className="brand-mark">C</div><span>career<span className="brand-light">pilot</span></span><button className="mobile-close" onClick={() => setSidebarOpen(false)}><X size={19} /></button></div>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="nav-list">
          {navigation.map(({ label, icon: Icon }) => <button key={label} className={`nav-item ${activePage === label ? "active" : ""}`} onClick={() => goTo(label)}><Icon size={18} strokeWidth={1.9} /><span>{label}</span>{label === "Review & approve" && pendingApplications.length > 0 && <span className="nav-count">{pendingApplications.length}</span>}</button>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="workspace-label">ACCOUNT</div>
          <button className="nav-item" onClick={onLogout}><LogOut size={18} /><span>Sign out</span></button>
          <div className="profile-mini"><div className="avatar">{(candidate?.full_name || "CP").split(" ").map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</div><div className="profile-mini-copy"><strong>{candidate?.full_name || "Candidate"}</strong><span>Candidate workspace</span></div></div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar"><button className="mobile-menu" onClick={() => setSidebarOpen(true)}><Menu size={21} /></button><div className="breadcrumb">Workspace <span>/</span> {activePage}</div><div className="topbar-actions"><span className="preview-label">CANDIDATE WORKSPACE</span><button className="icon-button" aria-label="Refresh workspace" onClick={() => void loadWorkspace(true)}><Bell size={19} /></button><div className="top-avatar">{(candidate?.full_name || "CP").split(" ").map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</div></div></header>
        <div className="page-content">
          {error && <div className="workspace-error" role="alert">{error}</div>}
          {renderContent()}
          <footer className="footer"><span>CAREERPILOT AI</span><span>YOUR SEARCH. YOUR DECISION. YOUR NEXT CHAPTER <span className="footer-star">✳</span></span></footer>
        </div>
      </main>
    </div>
  );
}
