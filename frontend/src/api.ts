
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

export async function login(
  email: string,
  password: string,
): Promise<TokenResponse> {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Incorrect email or password.");
    }
    throw new Error(`Login failed (${response.status}). Please try again.`);
  }

  return response.json() as Promise<TokenResponse>;
}

export async function getCurrentUser(token: string): Promise<CurrentUser> {
  const response = await fetch(`${API_BASE}/auth/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error("Your session has expired. Please sign in again.");
  }

  return response.json() as Promise<CurrentUser>;
}

export function logout(): void {
  sessionStorage.removeItem("careerpilot_token");
}
