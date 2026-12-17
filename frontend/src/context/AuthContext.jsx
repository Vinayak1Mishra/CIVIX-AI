import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api, { TOKEN_KEY } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [offline, setOffline] = useState(false);

  const loadUser = useCallback(async () => {
    setOffline(false);
    if (!localStorage.getItem(TOKEN_KEY)) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      setUser((await api.get('/api/auth/me')).data);
    } catch (err) {
      // Only a refused token signs the user out; a server that is down does not
      if (err.response?.status !== 401) setOffline(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUser();
    const signedOut = () => setUser(null);
    window.addEventListener('civix:signed-out', signedOut);
    return () => window.removeEventListener('civix:signed-out', signedOut);
  }, [loadUser]);

  const startSession = ({ access_token, user: userData }) => {
    localStorage.setItem(TOKEN_KEY, access_token);
    setUser(userData);
    return userData;
  };

  const login = async (email, password) => startSession((await api.post('/api/auth/login', { email, password })).data);
  const register = async (data) => startSession((await api.post('/api/auth/register', data)).data);
  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, offline, retry: loadUser, login, logout, register }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
