
import { useState } from "react";
import {
  Activity, ArrowUpRight, BriefcaseBusiness, CheckCircle2,
  ChevronRight, FileText, LayoutDashboard, Search, Settings,
  ShieldCheck, Sparkles, Target, UserRound, Bell, Menu, X,
  MapPin, Clock3, SlidersHorizontal
} from "lucide-react";

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Discover jobs", icon: Search },
  { label: "My matches", icon: Target },
  { label: "Applications", icon: BriefcaseBusiness },
  { label: "Documents", icon: FileText },
  { label: "My profile", icon: UserRound },
];

const sampleJobs = [
  {
    company: "Kiwami",
    role: "DevOps Engineer",
    location: "Remote · Africa",
    type: "Full-time",
    score: 74,
    color: "purple",
    skills: ["Kubernetes", "Networking", "IAM"],
  },
  {
    company: "CloudWorks",
    role: "Junior Cloud Engineer",
    location: "Nairobi, Kenya",
    type: "Full-time",
    score: 68,
    color: "orange",
    skills: ["AWS", "Linux", "Terraform"],
  },
  {
    company: "InfraStack",
    role: "Site Reliability Engineer",
    location: "Remote · EMEA",
    type: "Full-time",
    score: 62,
    color: "green",
    skills: ["Monitoring", "Linux", "Docker"],
  },
];

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [search, setSearch] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const filteredJobs = sampleJobs.filter((job) =>
    `${job.company} ${job.role} ${job.location} ${job.skills.join(" ")}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">C</div>
          <span>career<span className="brand-light">pilot</span></span>
          <button className="mobile-close" onClick={() => setSidebarOpen(false)}>
            <X size={19} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>
        <nav className="nav-list">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${activePage === label ? "active" : ""}`}
              onClick={() => {
                setActivePage(label);
                setSidebarOpen(false);
              }}
            >
              <Icon size={18} strokeWidth={1.9} />
              <span>{label}</span>
              {label === "Applications" && <span className="nav-count">2</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace-label">PREFERENCES</div>
          <button className="nav-item" onClick={() => setActivePage("Settings")}>
            <Settings size={18} />
            <span>Settings</span>
          </button>
          <div className="profile-mini">
            <div className="avatar">IM</div>
            <div className="profile-mini-copy">
              <strong>Ivy Mbengi</strong>
              <span>Candidate account</span>
            </div>
            <ChevronRight size={17} />
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setSidebarOpen(true)}>
            <Menu size={21} />
          </button>
          <div className="breadcrumb">Workspace <span>/</span> {activePage}</div>
          <div className="topbar-actions">
            <span className="preview-label">DESIGN PREVIEW</span>
            <button className="icon-button" aria-label="Notifications">
              <Bell size={19} />
              <i />
            </button>
            <div className="top-avatar">IM</div>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-row">
            <div>
              <div className="eyebrow"><span className="eyebrow-dot" /> YOUR CAREER COMMAND CENTRE</div>
              <h1>Make your <span>next move.</span></h1>
              <p className="welcome-subtitle">
                Your search, your opportunities, your next chapter.
              </p>
            </div>
            <div className="date-chip"><Activity size={15} /> Career search workspace</div>
          </section>

          <section className="hero-card">
            <div className="hero-copy">
              <div className="hero-kicker"><Sparkles size={15} /> YOUR CAREER SNAPSHOT</div>
              <h2>Big goals.<br />Smart moves.</h2>
              <p>
                Find opportunities that match your skills, build stronger
                applications and keep every next step in one place.
              </p>
              <button className="hero-button" onClick={() => setActivePage("Discover jobs")}>
                Explore opportunities <ArrowUpRight size={17} />
              </button>
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="orbit orbit-one" />
              <div className="orbit orbit-two" />
              <div className="orbit-core"><Target size={52} strokeWidth={1.4} /></div>
              <div className="orbit-tag tag-one">YOUR NEXT ROLE</div>
              <div className="orbit-tag tag-two">LEVEL UP ↗</div>
              <div className="orbit-star">✳</div>
            </div>
            <div className="hero-index">01 / THE JOURNEY</div>
          </section>

          <section className="stats-grid">
            <article className="stat-card stat-purple">
              <div className="stat-top"><span>JOBS DISCOVERED</span><Search size={18} /></div>
              <div className="stat-number">56</div>
              <div className="stat-foot">Opportunities in your search pool</div>
              <div className="stat-decoration">✳</div>
            </article>
            <article className="stat-card stat-orange">
              <div className="stat-top"><span>YOUR MATCHES</span><Target size={18} /></div>
              <div className="stat-number">12</div>
              <div className="stat-foot">Roles aligned with your profile</div>
              <div className="stat-decoration">◎</div>
            </article>
            <article className="stat-card stat-green">
              <div className="stat-top"><span>AWAITING REVIEW</span><ShieldCheck size={18} /></div>
              <div className="stat-number">02</div>
              <div className="stat-foot">Applications need your approval</div>
              <div className="stat-decoration">↗</div>
            </article>
            <article className="stat-card stat-pink">
              <div className="stat-top"><span>SUBMITTED</span><CheckCircle2 size={18} /></div>
              <div className="stat-number">08</div>
              <div className="stat-foot">Applications sent to employers</div>
              <div className="stat-decoration">✦</div>
            </article>
          </section>

          <section className="content-grid">
            <div className="panel jobs-panel">
              <div className="panel-heading">
                <div>
                  <div className="section-kicker">THE OPPORTUNITY BOARD</div>
                  <h3>Roles worth a look<span>.</span></h3>
                </div>
                <button className="text-link" onClick={() => setActivePage("Discover jobs")}>
                  View all <ArrowUpRight size={15} />
                </button>
              </div>

              <div className="search-row">
                <Search size={17} />
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search roles, companies or skills..."
                />
                <SlidersHorizontal size={17} className="filter-icon" />
              </div>

              <div className="job-list">
                {filteredJobs.map((job) => (
                  <article className="job-row" key={job.company}>
                    <div className={`company-mark ${job.color}`}>
                      {job.company.slice(0, 1)}
                    </div>
                    <div className="job-main">
                      <div className="job-company">{job.company}</div>
                      <h4>{job.role}</h4>
                      <div className="job-meta">
                        <span><MapPin size={13} /> {job.location}</span>
                        <span><Clock3 size={13} /> {job.type}</span>
                      </div>
                      <div className="skill-list">
                        {job.skills.map((skill) => <span key={skill}>{skill}</span>)}
                      </div>
                    </div>
                    <div className="match-score">
                      <strong>{job.score}%</strong>
                      <span>MATCH</span>
                    </div>
                  </article>
                ))}
                {filteredJobs.length === 0 && (
                  <div className="empty-state">No sample roles match that search.</div>
                )}
              </div>
              <div className="sample-note">Sample content for the initial interface preview.</div>
            </div>

            <div className="right-column">
              <article className="panel focus-panel">
                <div className="section-kicker">YOUR FOCUS</div>
                <h3>Cloud &<br /><span>DevOps.</span></h3>
                <p>Keep your search focused on the roles and skills that move you forward.</p>
                <div className="focus-tags">
                  <span>AWS</span><span>Linux</span><span>Kubernetes</span>
                  <span>Terraform</span><span>Networking</span>
                </div>
                <div className="focus-footer"><Target size={16} /> TARGET ROLE COLLECTION</div>
              </article>

              <article className="panel next-panel">
                <div className="section-kicker">NEXT UP</div>
                <h3>Keep the momentum.</h3>
                <div className="next-step">
                  <div className="next-icon"><FileText size={18} /></div>
                  <div><strong>Review your documents</strong><span>Make sure your CV is ready.</span></div>
                  <ChevronRight size={17} />
                </div>
                <div className="next-step">
                  <div className="next-icon green-icon"><CheckCircle2 size={18} /></div>
                  <div><strong>Check your applications</strong><span>Stay on top of every update.</span></div>
                  <ChevronRight size={17} />
                </div>
              </article>
            </div>
          </section>

          <footer className="footer">
            <span>CAREERPILOT AI</span>
            <span>BUILT FOR YOUR NEXT CHAPTER <span className="footer-star">✳</span></span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
