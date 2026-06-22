import {
  createContext,
  useContext,
  useState,
  useEffect,
  type ReactNode,
} from "react";

interface AuthContextType {
  loggedInUser: string | null;
  isLoading: boolean;
  isAdmin: boolean;
  isClubAdmin: boolean;
  myClubName: string | null;
  myClubId: number | null;
  login: (token: string, name: string, isAdmin: boolean) => void;
  logout: () => void;
  refreshClubStatus: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loggedInUser, setLoggedInUser] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isAdmin, setIsAdmin] = useState(false);
  const [isClubAdmin, setIsClubAdmin] = useState(false);
  const [myClubName, setMyClubName] = useState<string | null>(null);
  const [myClubId, setMyClubId] = useState<number | null>(null);

  const clearAuthState = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("userName");
    localStorage.removeItem("is_admin");
    setLoggedInUser(null);
    setIsAdmin(false);
    setIsClubAdmin(false);
    setMyClubName(null);
    setMyClubId(null);
  };

  const fetchClubStatus = async (token: string): Promise<boolean> => {
    try {
      const res = await fetch("/api/profile/club-status", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        return false;
      }
      const data = await res.json();
      setIsClubAdmin(data.is_club_admin ?? false);
      setMyClubName(data.club_name ?? null);
      setMyClubId(data.club_id ?? null);
      return true;
    } catch {
      setIsClubAdmin(false);
      setMyClubName(null);
      setMyClubId(null);
      return true;
    }
  };

  useEffect(() => {
    const token = localStorage.getItem("token");
    const name = localStorage.getItem("userName");
    const admin = localStorage.getItem("is_admin") === "true";
    const bootstrapAuth = async () => {
      if (!token || !name) {
        setIsLoading(false);
        return;
      }
      const tokenOk = await fetchClubStatus(token);
      if (!tokenOk) {
        clearAuthState();
        setIsLoading(false);
        return;
      }

      setLoggedInUser(name);
      setIsAdmin(admin);
      setIsLoading(false);
    };

    void bootstrapAuth();
  }, []);

  const login = (token: string, name: string, admin: boolean) => {
    localStorage.setItem("token", token);
    localStorage.setItem("userName", name);
    localStorage.setItem("is_admin", String(admin));
    setLoggedInUser(name);
    setIsAdmin(admin);
    void fetchClubStatus(token);
  };

  const logout = () => {
    clearAuthState();
  };

  const refreshClubStatus = async () => {
    const token = localStorage.getItem("token");
    if (token) await fetchClubStatus(token);
  };

  return (
    <AuthContext.Provider
      value={{
        loggedInUser,
        isLoading,
        isAdmin,
        isClubAdmin,
        myClubName,
        myClubId,
        login,
        logout,
        refreshClubStatus,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Hook to access the authentication context.
 * Must be used within an AuthProvider.
 *
 * @returns {AuthContextType} The authentication context value.
 * @throws {Error} if used outside of AuthProvider.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
