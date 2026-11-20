import { Alert, Badge, Form } from 'react-bootstrap';

import { MSG } from '../../messages';
import type { OrientadorAtivo } from '../../types/tcc';

// UC_004: CMB_ORIENTADOR / CMB_COORIENTADOR.
// RA01: abaixo do limite = verde; no limite ou acima = amarelo, mas
// a opção continua clicável (RN01: nunca bloqueia).
interface Props {
  id: string;
  label: string;
  placeholder: string;
  orientadores: OrientadorAtivo[];
  value: string;
  onChange: (valor: string) => void;
  excluirIds?: number[];
  mostrarAlerta?: boolean; // banner ALT_SOBRECARGA_DOCENTE (só p/ orientador)
  mostrarAfinidade?: boolean;
  erro?: string;
  disabled?: boolean;
}

function rotulo(d: OrientadorAtivo, mostrarAfinidade: boolean) {
  const titulo = d.titulacao ? `${d.titulacao} ` : '';
  const carga = `(${d.qtd_orientandos}/${d.limite} orientandos)`;
  const alerta = d.acima_limite ? ` — ${MSG.vinculo.acimaDoLimite}` : '';
  const afinidade =
    mostrarAfinidade && d.afinidade > 0 ? ` — ${d.afinidade} área(s) em comum` : '';
  return `${titulo}${d.nome} ${carga}${alerta}${afinidade}`;
}

export default function OrientadorSelect({
  id,
  label,
  placeholder,
  orientadores,
  value,
  onChange,
  excluirIds = [],
  mostrarAlerta = false,
  mostrarAfinidade = false,
  erro,
  disabled,
}: Props) {
  const opcoes = orientadores.filter((d) => !excluirIds.includes(d.id));
  const selecionado = orientadores.find((d) => String(d.id) === value);

  return (
    <Form.Group controlId={id}>
      <Form.Label>{label}</Form.Label>
      <Form.Select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        isInvalid={!!erro}
        disabled={disabled}
      >
        <option value="">{placeholder}</option>
        {opcoes.map((d) => (
          <option key={d.id} value={d.id}>
            {rotulo(d, mostrarAfinidade)}
          </option>
        ))}
      </Form.Select>
      <Form.Control.Feedback type="invalid">{erro}</Form.Control.Feedback>

      {selecionado && (
        <div className="mt-2 small">
          <Badge bg={selecionado.acima_limite ? 'warning' : 'success'} text={selecionado.acima_limite ? 'dark' : undefined}>
            {selecionado.qtd_orientandos}/{selecionado.limite} orientandos
          </Badge>{' '}
          {selecionado.areas.length > 0 && (
            <span className="text-muted">Áreas: {selecionado.areas.join(', ')}</span>
          )}
          {selecionado.url_lattes && (
            <>
              {' · '}
              <a href={selecionado.url_lattes} target="_blank" rel="noreferrer">
                Lattes
              </a>
            </>
          )}
        </div>
      )}

      {mostrarAlerta && selecionado?.acima_limite && (
        <Alert variant="warning" className="mt-2 mb-0">
          {MSG.vinculo.MSG02(selecionado.limite)}
        </Alert>
      )}
    </Form.Group>
  );
}
