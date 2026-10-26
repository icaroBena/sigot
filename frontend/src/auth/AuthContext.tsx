import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from '../api/client';
import type { Usuario } from '../types/auth';
import { tokens } from './tokenStorage';

interface AuthContextData {
  usuario: Usuario | null;
  carregando: boolean;
  login: (email: string, senha: string) => Promise<void>;
  logout: () => void;
  temPerfil: (perfil: string) => boolean;
}

const AuthContext = createContext<AuthContextData | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(true);

  async function carregarUsuario() {
    const { data } = await api.get<Usuario>('/auth/me/');
    setUsuario(data);
  }

  useEffect(() => {
    if (!tokens.getAccess()) {
      setCarregando(false);
      return;
    }
    carregarUsuario()
      .catch(() => tokens.clear())
      .finally(() => setCarregando(false));
  }, []);

  async function login(email: string, senha: string) {
    tokens.clear();
    const { data } = await api.post('/auth/login/', {
      username: email.trim().toLowerCase(),
      password: senha,
    });
    tokens.set(data.access, data.refresh);
    await carregarUsuario();
  }

  function logout() {
    tokens.clear();
    setUsuario(null);
  }

  const temPerfil = (perfil: string) => !!usuario?.perfis.includes(perfil);

  return (
    <AuthContext.Provider value={{ usuario, carregando, login, logout, temPerfil }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error('useAuth deve ser usado dentro de AuthProvider');
  return contexto;
}