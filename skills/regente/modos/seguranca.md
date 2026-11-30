---
nome: Segurança
tipo: varredura
prefixo: SEG
foco: vulnerabilidades exploráveis por alguém de fora ou por um usuário com menos permissão
---

# Modo Segurança

## O que procurar (foco)
- **Injeção:** SQL/NoSQL montado com texto do usuário; comando de shell (`subprocess(shell=True)`,
  `os.system`, `exec`, `child_process.exec`); `eval`/`Function`/`pickle`/`yaml.load` com dado externo;
  template montado com entrada do usuário (SSTI).
- **XSS:** HTML montado com dado externo (`innerHTML`, `dangerouslySetInnerHTML`, template sem escape,
  `v-html`), URL `javascript:` aceita.
- **Autenticação e autorização:** rota sem checagem de login; checagem só no front; IDOR (usa o id da
  URL/corpo sem conferir dono); papel/cargo confiado do cliente; comparação de senha/token sem tempo
  constante; JWT sem verificação de assinatura ou com `alg: none`; sessão que não expira.
- **Segredos:** chave, token ou senha no código ou em arquivo versionado; segredo em log; chave do
  servidor enviada ao cliente.
- **Arquivos e caminhos:** path traversal (`../`) em download/upload; upload sem limite de tipo/tamanho;
  arquivo servido de pasta controlada pelo usuário.
- **Rede:** SSRF (servidor busca URL vinda do usuário); CORS `*` com credenciais; redirecionamento aberto;
  verificação TLS desligada (`verify=False`, `rejectUnauthorized: false`).
- **Dados sensíveis:** dado pessoal ou financeiro em log, resposta de erro ou URL; falta de mascaramento.
- **Abuso:** login, envio de mensagem ou cobrança sem limite de tentativas; valor monetário ou
  quantidade aceita do cliente sem validação (negativo, zero, enorme).
- **Criptografia fraca:** MD5/SHA1 para senha, `random` para token, chave/IV fixos.

## Como julgar a gravidade
- **crítica:** explorável sem login ou dá acesso a dados/dinheiro de outros, ou executa código.
- **alta:** explorável por usuário logado contra outros usuários, ou vaza segredo real.
- **média:** precisa de condição extra (usuário interno, configuração específica) ou impacto limitado.
- **baixa:** endurecimento (defesa em profundidade), sem caminho de ataque demonstrado.

## Regras deste modo
- Só é achado se houver **caminho de ataque**: de onde vem o dado controlado pelo atacante
  (`arquivo:linha` da entrada) até onde ele causa dano (`arquivo:linha` do ponto vulnerável).
  Sem esse caminho, no máximo é **baixa** ("endurecimento").
- Antes de reportar, procure a proteção: validação, escape, ORM parametrizado, middleware de auth,
  framework que já escapa por padrão. Se existir, não é achado.
- Código de teste, exemplo, fixture e script local de desenvolvedor: só reporte se for usado em produção.
- Falso positivo é o maior risco deste modo: na dúvida, `confianca: "baixa"` (o verificador decide).
