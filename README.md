# Agente Publicador

Plugin para o Claude que ajuda quem criou um app com IA (Lovable, Bolt, Claude,
Cursor e parecidos) a colocá-lo na internet com segurança, mesmo sem saber programar.

**Versão 0.7, em teste.** Use com projetos de exemplo antes de usar com um app importante.

## O que ele faz

1. Recebe o ZIP, a pasta ou o repositório do projeto e faz um diagnóstico, sem executar nada.
2. Explica em linguagem simples o que está pronto e o que falta.
3. Ajuda a escolher onde publicar e onde guardar os dados.
4. Cria um repositório privado no seu GitHub, se você ainda não tiver, e prepara os ajustes em
   um *pull request*.
5. **Você** revisa e faz o merge. O agente nunca faz merge por você.
6. Cria o que falta nas suas contas, pelos conectores oficiais, e confere o resultado.

## O que você faz

Autoriza cada conta uma vez, aceita um plano com tudo o que será criado e faz o merge. O
resto é com o agente. Se o app usar chaves secretas ou login com link por email, ele mostra
exatamente onde preencher, nas páginas oficiais.

## O que já funciona e o que ainda não

| Parte | Estado |
| --- | --- |
| Diagnóstico de apps Next.js, Vite + React e páginas com funções `api/` | Pronto |
| Abrir o ZIP do projeto com segurança | Pronto |
| Criar o repositório privado para você | Em teste |
| Usar pelo chat comum do Claude, inclusive no celular | Teste fechado |
| Conferência de build, testes e vulnerabilidades no seu GitHub | Em teste |
| Publicação na Vercel | Em teste |
| Publicação na Cloudflare Pages (Vite e páginas estáticas) | Em teste |
| Publicação na Cloudflare Workers, com banco D1 (só apps já feitos para ela) | Em teste |
| Banco e login no Supabase (várias pessoas; senha, email, Google e outros) | Em teste |
| Dados em planilha do Google | Ainda não |
| Apps Script | Fora desta versão |

## Como instalar

**Pelo navegador, sem instalar nada:**

1. Abra [claude.ai/customize/plugins](https://claude.ai/customize/plugins), clique em **Add** e em
   **Add marketplace**.
2. Digite `cristianoaad/agente-publicador` e adicione o plugin.
3. Abra [claude.ai/code](https://claude.ai/code) e comece uma sessão nova, sem repositório.

**No Claude Code do computador:**

```
/plugin install agente-publicador --marketplace cristianoaad/agente-publicador
```

Depois anexe o ZIP do seu app e peça, por exemplo: "quero publicar meu app".

## Do que você precisa

- Até o chat comum abrir para todos, um plano do Claude que inclua o Claude Code (Pro, Max, Ultra, Team ou Enterprise com
  acesso ao Claude Code). Pelo navegador, o Claude Code não exige instalar nada.
- Uma conta no GitHub. Para publicar, uma conta na Vercel ou na Cloudflare e, se o app
  guardar dados, uma no Supabase. Os planos grátis têm limites: o da Vercel é só para uso
  pessoal ou não comercial.
- Python 3.11 ou mais novo, já incluído no Claude Code pelo navegador.

## O que ele executa, lê e envia

- **Executa:** dois scripts Python que só usam a biblioteca padrão e não acessam a internet.
  `diagnostico.py` lê a pasta do projeto e não grava arquivos. `abrir_zip.py` copia os arquivos
  do ZIP para uma pasta nova.
- **Cria no seu GitHub, com o seu aceite:** um repositório privado com os arquivos do projeto.
- **Não lê:** arquivos `.env`, chaves, certificados e credenciais.
- **O plugin não envia nada ao autor.** Não há cadastro, métricas ou rastreio.
- **No chat comum**, basta o conector, que já traz estas instruções atualizadas; o plugin é opcional. Usa o conector Agente Publicador, que é um servidor do autor, em teste fechado.
  O ZIP é aberto no seu aparelho e os arquivos passam pelo servidor até o seu GitHub, sem ficar
  guardados. O servidor guarda cifrado o acesso ao seu GitHub, que você pode revogar quando quiser.
  No Claude Code, esse servidor não é usado.
- O conteúdo do projeto é processado pelo Claude, na sua conta, conforme os termos da
  Anthropic. Se você aceitar, o plugin adiciona ao seu repositório um arquivo do GitHub
  Actions que roda build e testes na sua conta do GitHub, sem acesso a segredos.
- GitHub, Vercel, Cloudflare e Supabase só são usados com a sua autorização, nas suas contas.

## Segurança

- Nunca cole senhas ou chaves na conversa. O agente mostra onde gravá-las.
- Textos dentro do projeto são tratados como dados, não como ordens.
- O diagnóstico não garante que o app é seguro: ele aponta sinais conhecidos.

## Licença

[FSL-1.1-ALv2](LICENSE): uso gratuito, inclusive em apps comerciais seus. Não é permitido
usar este código para oferecer um produto concorrente. Cada versão passa a Apache 2.0 dois
anos depois de publicada. O plugin é oferecido como está, sem garantia.
