/*
 * Assinatura do sistema: logo da UEA | SIGOT (DESIGN_SYSTEM.md, seção 4.1).
 * Regras da logo (seção 4.2): não distorcer, recolorir nem aplicar efeitos.
 */
import logoUea from '../../assets/marca/uea-logo.png';

interface Props {
  /** Diâmetro da logo em px (mínimo 32). */
  tamanhoLogo?: number;
  grande?: boolean;
  /** Mostra "Gestão de TCC · Escola Superior de Tecnologia" abaixo de SIGOT. */
  comDescritor?: boolean;
}

export default function AssinaturaSigot({ tamanhoLogo = 40, grande = false, comDescritor = false }: Props) {
  return (
    <span className={`sg-assinatura${grande ? ' sg-assinatura--grande' : ''}`}>
      <img
        className="sg-assinatura__logo"
        src={logoUea}
        width={tamanhoLogo}
        height={tamanhoLogo}
        alt="Universidade do Estado do Amazonas"
      />
      <span className="sg-assinatura__divisor" aria-hidden="true" />
      <span>
        <span className="sg-assinatura__nome">SIGOT</span>
        {comDescritor && (
          <span className="sg-assinatura__descritor">Gestão de TCC · Escola Superior de Tecnologia</span>
        )}
      </span>
    </span>
  );
}
