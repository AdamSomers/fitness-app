import { createContext, useContext, useState, useCallback } from 'react';
import { isLoggedIn, getUser, logout as doLogout, setTokens } from './auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => (isLoggedIn() ? getUser() : null));

  const handleLogin = useCallback((authData) => {
    setTokens(authData);
    setUser({ user_id: authData.user_id, email: authData.email });
  }, []);

  const handleLogout = useCallback(() => {
    doLogout();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, login: handleLogin, logout: handleLogout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
