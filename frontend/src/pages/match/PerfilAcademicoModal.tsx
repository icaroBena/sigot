import { useEffect, useState } from 'react';
import { Alert, Badge, Modal, Spinner } from 'react-bootstrap';

import { docentesApi } from '../../api/tccs';
import type { PerfilAcademico } from '../../types/tcc';

// UC_005 FA01: "Ver perfil" acadêmico do docente (somente leitura).
export default function PerfilAcademicoModal({ idDocente, onHide }: { idDocente: number | null; onHide: () => void }) {
  const [perfil, setPerfil] = useState<PerfilAcademico | null>(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    if (idDocente === null) return;
    setPerfil(null);
    setErro('');
    docentesApi
      .perfilAcademico(idDocente)
      .then(setPerfil)
      .catch(() => setErro('Não foi possível carregar o perfil do docente.'));
  }, [idDocente]);

  return (
    <Modal show={idDocente !== null} onHide={onHide} centered size="lg" scrollable>
      <Modal.Header closeButton>
        <Modal.Title>{perfil ? `${perfil.titulacao ? perfil.titulacao + ' ' : ''}${perfil.nome}` : 'Perfil acadêmico'}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {erro && <Alert variant="danger">{erro}</Alert>}
        {!perfil && !erro && <div className="text-center"><Spinner animation="border" /></div>}

        {perfil && (
          <>
            <p className="small text-muted mb-2">
              {perfil.email}
              {perfil.url_lattes && (
                <> · <a href={perfil.url_lattes} target="_blank" rel="noreferrer">Currículo Lattes</a></>
              )}
            </p>

            <h6>Áreas de interesse</h6>
            <div className="d-flex flex-wrap gap-1 mb-3">
              {perfil.areas.length ? perfil.areas.map((a) => <Badge key={a} bg="secondary" className="fw-normal">{a}</Badge>) : <span className="text-muted small">Não informadas.</span>}
            </div>

            {perfil.linhas_pesquisa && (
              <>
                <h6>Linhas de pesquisa</h6>
                <p className="small">{perfil.linhas_pesquisa}</p>
              </>
            )}

            {perfil.formacao.length > 0 && (
              <>
                <h6>Formação</h6>
                <ul className="small">
                  {perfil.formacao.map((f, i) => (
                    <li key={i}>{f.nivel} em {f.curso} — {f.instituicao}{f.concluido ? (f.ano_conclusao ? ` (${f.ano_conclusao})` : '') : ' (em andamento)'}</li>
                  ))}
                </ul>
              </>
            )}

            {perfil.artigos.length > 0 && (
              <>
                <h6>Artigos recentes <small className="text-muted">({perfil.total_artigos} no total)</small></h6>
                <ul className="small">
                  {perfil.artigos.map((a, i) => (
                    <li key={i}>{a.titulo}{a.periodico && ` — ${a.periodico}`}{a.ano && ` (${a.ano})`}</li>
                  ))}
                </ul>
              </>
            )}

            {perfil.projetos.length > 0 && (
              <>
                <h6>Projetos de pesquisa <small className="text-muted">({perfil.total_projetos} no total)</small></h6>
                <ul className="small">
                  {perfil.projetos.map((p, i) => (
                    <li key={i}>{p.nome}{p.ano_inicio && ` (${p.ano_inicio}${p.ano_fim ? `–${p.ano_fim}` : '–atual'})`}</li>
                  ))}
                </ul>
              </>
            )}

            {!perfil.dt_importacao_lattes && (
              <p className="small text-muted mb-0">Este docente ainda não importou os dados do Lattes.</p>
            )}
          </>
        )}
      </Modal.Body>
    </Modal>
  );
}
