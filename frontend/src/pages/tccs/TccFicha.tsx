import { Badge, Card, Col, Row } from 'react-bootstrap';

import type { DocenteVinculo, Tcc } from '../../types/tcc';

// UC_003, Fluxo Principal passo 3: ficha estrutural do trabalho.
function Docente({ titulo, docente }: { titulo: string; docente: DocenteVinculo | null }) {
  return (
    <>
      <dt className="col-sm-4">{titulo}</dt>
      <dd className="col-sm-8">
        {docente ? (
          <>
            {docente.titulacao && `${docente.titulacao} `}
            {docente.nome}{' '}
            <small className="text-muted">({docente.email})</small>
            {docente.url_lattes && (
              <>
                {' · '}
                <a href={docente.url_lattes} target="_blank" rel="noreferrer">
                  Lattes
                </a>
              </>
            )}
            {docente.ind_alerta_sobrecarga && (
              <Badge bg="warning" text="dark" className="ms-2">
                Acima do limite ideal
              </Badge>
            )}
          </>
        ) : (
          <span className="text-muted">Não informado</span>
        )}
      </dd>
    </>
  );
}

export default function TccFicha({ tcc }: { tcc: Tcc }) {
  const modalidade =
    tcc.tp_modalidade === 'MONOGRAFIA'
      ? 'Monografia'
      : tcc.st_artigo === 'PUBLICADO'
        ? 'Artigo publicado'
        : 'Artigo a submeter';

  return (
    <Card>
      <Card.Body>
        <div className="d-flex flex-wrap gap-2 align-items-center mb-2">
          <Badge bg="primary">{tcc.nivel_tcc}</Badge>
          <small className="text-muted">
            Turma {tcc.cod_turma} · {tcc.ano_letivo}/{tcc.periodo_letivo}
          </small>
        </div>

        <Card.Title className="mb-0">{tcc.txt_titulo}</Card.Title>
        {tcc.txt_subtitulo && <Card.Subtitle className="mt-1 text-muted">{tcc.txt_subtitulo}</Card.Subtitle>}

        <Row as="dl" className="mt-3 mb-0">
          <dt className="col-sm-4">Aluno</dt>
          <dd className="col-sm-8">
            {tcc.nome_aluno} <small className="text-muted">({tcc.email_aluno})</small>
          </dd>

          <dt className="col-sm-4">Curso de origem</dt>
          <dd className="col-sm-8">{tcc.curso_origem}</dd>

          <dt className="col-sm-4">Área de interesse/tema</dt>
          <dd className="col-sm-8">{tcc.txt_area_interesse}</dd>

          <Docente titulo="Orientador" docente={tcc.orientador} />
          <Docente titulo="Coorientador" docente={tcc.coorientador} />

          <dt className="col-sm-4">Modalidade</dt>
          <dd className="col-sm-8">{modalidade}</dd>

          {tcc.st_artigo === 'PUBLICADO' && (
            <>
              <dt className="col-sm-4">Publicação</dt>
              <dd className="col-sm-8">{tcc.txt_obs_artigo}</dd>

              <dt className="col-sm-4">Link</dt>
              <dd className="col-sm-8 text-break">
                <a href={tcc.url_link_artigo} target="_blank" rel="noreferrer">
                  {tcc.url_link_artigo}
                </a>
              </dd>

              <dt className="col-sm-4">DOI</dt>
              <dd className="col-sm-8">{tcc.cod_doi}</dd>
            </>
          )}

          {tcc.txt_resumo && (
            <Col xs={12}>
              <dt>Resumo</dt>
              <dd style={{ whiteSpace: 'pre-wrap' }}>{tcc.txt_resumo}</dd>
            </Col>
          )}
        </Row>
      </Card.Body>
    </Card>
  );
}
