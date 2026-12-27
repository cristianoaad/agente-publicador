# Sessões e AutoFill em apps web e PWA

Usar ao implementar ou corrigir autenticação do aplicativo. OAuth administrativo
do MCP e sessão do usuário são fluxos distintos; esta referência não amplia acesso.
Antes do ajuste, conferir a última revisão remota/publicada e capturar cópia
gerenciada dessa fonte. Não sobrescrever mudanças recentes com candidato antigo.

## Diagnosticar antes de alterar prazos

- Separar TTL do JWT, prazo/inatividade da sessão no provedor, persistência no
  navegador e suspensão/retomada do app. Pedir o evento observável e o contexto:
  recarga, fechamento, segundo plano, Safari ou PWA instalado; não pedir tokens.
- Persistência não estende a validade do JWT: o SDK usa refresh token para renová-lo.
  Não aumentar TTL ou mudar settings remotos para mascarar perda de armazenamento
  ou falha de retomada. Alterações de política/custo exigem o plano correspondente.
- No plano grátis do Supabase a sessão não tem prazo: limite de tempo, de inatividade
  e de sessão única são recursos pagos. Login pedido de novo em app grátis aponta
  primeiro para o código do app ou para armazenamento perdido, não para o provedor.
- O projeto grátis do Supabase pausa com pouco uso do banco em 7 dias; pausado, tratar o
  login como indisponível. Ele avisa por email e volta por "Resume project" no painel. Conferir isso antes de
  mudar código quando ninguém consegue entrar. App que usa só o Auth pode pausar.
- Causa comum: o app sai da conta no primeiro 401 do backend. O SDK renova antes de
  vencer (supabase-js 2.118: 90 s), mas um 401 ainda ocorre com relógio do aparelho
  diferente, troca da chave de assinatura ou renovação falha que devolve a sessão no
  fim da validade. Procurar `signOut` em tratamento de 401 antes de propor prazo.
- Conferir versão instalada, documentação e comportamento do SDK no browser.
  Supabase já gerencia visibilidade; chamar startAutoRefresh/stopAutoRefresh
  manualmente pode remover seu listener. Não copiar receitas de React Native para
  PWA sem assumir e testar todo o ciclo de visibilidade nessa versão.

## Persistência e ciclo do cliente

- Ao iniciar no modo de sessão vigente, mostrar restauração enquanto a sessão é indeterminada;
  ausência real leva ao login e erro transitório à reconexão, sem espera indefinida.
  Recuperação usa seu próprio fluxo; dados privados aguardam autorização do backend.
- Reabrir sem tela de espera: com sessão persistida no aparelho, mostrar logo a interface e
  o rascunho local da mesma identidade, e conferir o acesso em segundo plano. Dados do
  servidor continuam só depois da autorização. Não abrir cedo em link de login ou
  recuperação, nem quando um envio anterior ficou sem resposta. Uma lista ainda não
  carregada nunca pode ser gravada de volta como se fosse vazia.
- Falha de rede não é saída: no supabase-js 2.118, abrir sem conexão com o JWT vencido emite
  INITIAL_SESSION com sessão nula, mas mantém a sessão no armazenamento. Só tratar como
  saída quando o armazenamento também estiver vazio; senão, manter aberto e tentar de novo.
- Guardar no aparelho o que está em andamento (tela, formulário), por usuário e com prazo:
  o iOS descarta apps em segundo plano e a volta é uma recarga completa.
- Respeitar a escolha de “Manter conectado” e explicar o que cada opção conserva.
  Não impor a todos os clientes o default ou a duração escolhidos em outro piloto.
  localStorage pode persistir sessões do SDK; memória dura só enquanto a página
  existe. sessionStorage sobrevive à recarga, mas pode ser copiado por opener.
- Se o usuário optar por acesso privado, não reutilizar sessão/chave/canal do modo
  persistente. Isolar BroadcastChannel e impedir herança por aba duplicada/opener;
  memória é uma opção quando a perda no reload foi explicada e aceita.
- Nunca persistir senha. Ao trocar modo/cliente, retirar listeners/canais/timers
  pelos mecanismos da versão instalada. dispose não aborta fetches em andamento:
  aposentar o adapter de armazenamento ou isolar a chave para bloquear escrita tardia.
  Invalidar também callbacks antigos; só ignorar eventos não bloqueia escrita de
  credenciais após saída ou troca de modo.
- Para a mesma identidade, TOKEN_REFRESHED e SIGNED_IN repetidos atualizam token/
  estado necessário; não repetem operações de negócio ou consultas Sheets por evento.
  Evitar reentrância do SDK no callback; despachar trabalho após ele quando necessário.
- Ao sair ou trocar de identidade, invalidar respostas pendentes e limpar dados
  privados imediatamente, antes de aguardar nova autorização. Não manter histórico
  da identidade anterior visível durante falha de rede ou tentativa de reconexão.

## Autorização e falhas transitórias

- O backend recebe o token atual e mantém a verificação confiável de identidade e
  a autorização existente: proprietário, email confirmado, papel ou política aplicável.
  getSession/decodificação local não substituem verificação remota quando ela é
  exigida. Não trocar credencial de serviço Sheets nem chamar dados antes do gate.
- Distinguir indisponibilidade upstream de credencial rejeitada. Uma falha transitória
  de Auth pode retornar 503 sanitizado, sem liberar acesso, tocar dados ou destruir
  a sessão local. Não converter toda exceção de rede/5xx em 401 e logout definitivo.
- Manter 401 para sessão inválida/ausente e 403 para falta de autorização comprovadas.
  Preservar erros genéricos de credenciais e controles de tentativa existentes.
- Padrão para não forçar novo login: antes de cada chamada, renovar se o JWT vence em
  menos de 60 s; no 401, renovar uma vez pelo SDK e repetir a chamada uma vez. Vale
  também para POST/PUT/DELETE somente quando o backend confere a sessão antes de
  qualquer efeito: 401 garante que nada foi executado. Testar essa ordem no backend.
- Não repetir operação de negócio após 5xx, timeout ou falha de rede (resultado
  incerto). Sair da conta só quando o provedor recusar a renovação; um 401 isolado
  não apaga a sessão guardada. 403 informa falta de permissão sem renovar em laço.

## Formulário e iOS

- Usar form, labels associados, IDs/nomes estáveis e compatíveis; por exemplo,
  name=username com type=email/autocomplete=username e name=password com
  type=password/autocomplete=current-password. Criação/troca usa new-password.
  Ausência de name não prova a causa: Apple também documenta exemplos com ID apenas.
- Em formulários tratados por JavaScript, tornar credenciais/submissão inertes até
  o cliente e handlers estarem prontos,
  inclusive sem bundle/SDK. Cancelar submit nativo e prevenir credenciais em GET;
  method=post é defesa adicional, não autorização de enviar senha por fallback.
- No sucesso, ocultar o formulário validado antes de limpar a senha; limpar também
  em falha/saída. Não substituir inputs nem interromper foco durante AutoFill.
- Workarounds de teclado/viewport não devem ocultar body/área de autenticação quando
  ela está visível ou envolvida no foco. Conferir origem, destino e foco ativo,
  também no callback atrasado: AutoFill/Face ID pode atravessar estados temporários.
- Verificar domínio da credencial salva e configuração AutoFill no aparelho sem
  coletar senha. Safari e PWA podem ter armazenamento isolado; não prometer
  compartilhamento contínuo ou apresentar associated domains nativos como requisito
  universal de um site. O Safari pode apagar dados de um site não aberto por 7 dias;
  para uso espaçado no iPhone, recomendar instalar o app na tela de início, isento dessa
  regra, e chamar navigator.storage.persist(), que o navegador pode recusar. Marcação adequada melhora compatibilidade, sem garanti-la.

## Evidências e encerramento

- Executar código do app apenas no isolamento autorizado, em cópia da fonte revisada.
  Testar o SDK real fixado com fetch falso e credenciais sintéticas, sem conta externa:
  JWT expirado fora da tolerância, hidden→visible, falha transitória, modos persistente/
  privado, dispose com refresh pendente, logout e troca de identidade com resposta tardia,
  401 seguido de renovação e repetição única, e renovação recusada levando ao login.
- Testar preenchimento sem eventos de digitação, submit inerte sem SDK, transição de
  foco/viewport durante autenticação e ausência de chamadas de negócio duplicadas.
  Não substituir esses casos por asserts de texto/regex ou apenas mocks do wrapper.
- WebKit desktop/emulação móvel não exercitam Keychain, Face ID e ciclo real do iOS.
  Testar Safari e PWA no dispositivo; identificar relatos humanos como USER_REPORTED,
  separados dos testes offline. Recarga bem-sucedida não prova refresh com JWT expirado.
- Registrar NOT_RUN/limitações, revisão publicada e retorno possível. Não declarar
  segurança, suporte geral ou homologação comercial a partir de um piloto.

## Fontes oficiais; conferir novamente ao implementar

- Supabase: [sessões](https://supabase.com/docs/guides/auth/sessions),
  [auto-refresh](https://supabase.com/docs/reference/javascript/auth-startautorefresh),
  [stop](https://supabase.com/docs/reference/javascript/auth-stopautorefresh),
  [dispose](https://supabase.com/docs/reference/javascript/auth-dispose),
  [getUser](https://supabase.com/docs/reference/javascript/auth-getuser).
- Apple: [campos AutoFill](https://developer.apple.com/documentation/security/enabling-password-autofill-on-an-html-input-element),
  [formulários](https://developer.apple.com/documentation/safari-developer-tools/autofill).
- WebKit: [estado de apps Home Screen](https://webkit.org/blog/14787/webkit-features-in-safari-17-2/).
- MDN: [sessionStorage e opener](https://developer.mozilla.org/en-US/docs/Web/API/Window/sessionStorage).
