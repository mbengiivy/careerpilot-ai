const API_BASE = "";

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  candidate_id: number | null;
  role: string;
}

export interface CurrentUser {
  id: number;
  email: string;
  role: "candidate" | "reviewer";
  candidate_id: number | null;
  is_active: boolean;
  created_at: string;
}

export interface CandidateProfile {
  id: number;
  full_name: string;
  location: string | null;
  headline: string | null;
  summary: string | null;
  target_roles: string[];
  skills: string[];
  certifications: string[];
  created_at: string;
}

export interface Job {
  id: number;
  source: string;
  title: string;
  company: string;
  location: string | null;
  workplace_type: string | null;
  employment_type: string | null;
  description: string | null;
  application_url: string;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  posted_at: string | null;
  status: string;
  created_at: string;
}

export interface JobMatch {
  id: number;
  candidate_id: number;
  job_id: number;
  score: number;
  matched_skills: string[];
  missing_skills: string[];
  breakdown: Record<string, unknown>;
  rationale: string;
  created_at: string;
}

export interface Application {
  id: number;
  candidate_id: number;
  job_id: number;
  status: string;
  approval_requested_at: string | null;
  approved_at: string | null;
  rejected_at: string | null;
  submitted_at: string | null;
  approval_note: string | null;
  submission_reference: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationDocument {
  id: number;
  application_id: number;
  document_type: string;
  filename: string;
  content_sha256: string;
  file_size_bytes: number;
  validation_report: Record<string, unknown> | null;
  created_at: string;
}

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = sessionStorage.getItem("careerpilot_token");
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const body = await response.json() as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the HTTP status message when the response is not JSON.
    }
    if (response.status === 401) {
      sessionStorage.removeItem("careerpilot_token");
      message = "Your session has expired. Please sign in again.";
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    if (response.status === 401) throw new Error("Incorrect email or password.");
    throw new Error(`Login failed (${response.status}). Please try again.`);
  }
  return response.json() as Promise<TokenResponse>;
}

export async function getCurrentUser(token: string): Promise<CurrentUser> {
  const response = await fetch(`${API_BASE}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error("Your session has expired. Please sign in again.");
  return response.json() as Promise<CurrentUser>;
}

export function getJobs(): Promise<Job[]> {
  return apiRequest<Job[]>("/jobs/?limit=100");
}

export function getCandidate(candidateId: number): Promise<CandidateProfile> {
  return apiRequest<CandidateProfile>(`/candidates/${candidateId}`);
}

export function getMatches(candidateId: number): Promise<JobMatch[]> {
  return apiRequest<JobMatch[]>(`/matches/${candidateId}`);
}

export function getApplications(candidateId: number): Promise<Application[]> {
  return apiRequest<Application[]>(`/applications/candidate/${candidateId}`);
}

export function createApplicationFromMatch(matchId: number): Promise<Application> {
  return apiRequest<Application>(`/applications/from-match/${matchId}`, { method: "POST" });
}

export function getApplicationDocuments(applicationId: number): Promise<ApplicationDocument[]> {
  return apiRequest<ApplicationDocument[]>(`/applications/${applicationId}/documents`);
}

export function generateApplicationDocument(
  applicationId: number,
  documentType: "cv" | "cover-letter",
): Promise<unknown> {
  return apiRequest(`/applications/${applicationId}/generate-${documentType}`, { method: "POST" });
}

export function requestApplicationApproval(applicationId: number): Promise<Application> {
  return apiRequest<Application>(`/applications/${applicationId}/request-approval`, { method: "POST" });
}

export function decideApplication(
  applicationId: number,
  decision: "approve" | "reject",
): Promise<Application> {
  return apiRequest<Application>(`/applications/${applicationId}/${decision}`, {
    method: "POST",
    body: JSON.stringify({ approval_note: null }),
  });
}

export function recordApplicationSubmission(applicationId: number): Promise<Application> {
  return apiRequest<Application>("/applications/" + applicationId + "/submit", {
    method: "POST",
    body: JSON.stringify({ submission_reference: null }),
  });
}

export async function downloadApplicationDocument(applicationId: number, documentId: number, filename: string): Promise<void> {
  const token = sessionStorage.getItem("careerpilot_token");
  const response = await fetch("/applications/" + applicationId + "/documents/" + documentId + "/download", {
    headers: token ? { Authorization: "Bearer " + token } : {},
  });
  if (!response.ok) {
    if (response.status === 401) sessionStorage.removeItem("careerpilot_token");
    throw new Error(response.status === 404 ? "The document file could not be found." : "Download failed (" + response.status + ").");
  }
  const file = await response.blob();
  const url = window.URL.createObjectURL(file);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export function logout(): void {
  sessionStorage.removeItem("careerpilot_token");
}
