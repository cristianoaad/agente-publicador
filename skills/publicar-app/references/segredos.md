# Chaves e segredos do app

**O valor de um segredo nunca passa pela conversa.** Não pedir, aceitar, repetir ou
transformar. Se o usuário colar uma chave: não repetir nenhuma parte, explicar que ela deve
ser tratada como exposta e orientar a revogar e criar outra.

## Ler o diagnóstico

Cada item de `environment.references` (com `--json`) traz só o nome e o destino:

| Campo | Significado |
| --- | --- |
| `exposure=public` | Nome `VITE_` ou `NEXT_PUBLIC_`: o valor fica visível a qualquer pessoa |
| `kind=secret` | Parece credencial e é lido no servidor |
| `kind=platform_provided` | O Supabase já fornece; não configurar |
| `destination` | Onde gravar: `vercel_public`, `vercel_server`, `supabase_function_secret`, `platform` ou `review` |

`review` exige decisão antes de publicar. O inventário não vê acessos montados em tempo de
execução; a falta de um nome não prova que ele não seja necessário.

## Gravar

O usuário copia o valor da página do fornecedor direto para o destino:

- **Vercel:** projeto → Settings → Environment Variables. Marcar como Sensitive, escolher
  Production e, se precisar, Preview. Para nomes públicos, sem Sensitive.
- **Supabase:** projeto → Edge Functions → Secrets. Se a ferramenta
  `create_edge_function_secret` do conector abrir a página do Supabase, também serve.

Informar o nome exato, o projeto e o ambiente. Não usar `create_project_env` para segredos:
o valor passaria pela conversa. Serve só para valores públicos.

Na Vercel, uma variável nova só vale depois de publicar de novo.

## Conferir sem ver o valor

Conferir pelo **nome**, na tela ou em listagem sem valores. Não usar `get_project_env`, que
mostra o valor. Só marcar como configurado depois de ver o nome no lugar certo.
