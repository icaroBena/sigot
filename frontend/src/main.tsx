import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import 'bootstrap/dist/css/bootstrap.min.css';
// Tema do SIGOT: precisa vir DEPOIS do Bootstrap para sobrescrevê-lo.
import './styles/fontes.css';
import './styles/tokens.css';
import './styles/bootstrap-tema.css';
import './styles/sigot.css';
import './styles/portal.css';
import App from './App';
import { AuthProvider } from './auth/AuthContext';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);