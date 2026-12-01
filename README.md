# Inseta · Autenticação e Dashboard

Aplicação desenvolvida para o **Desafio Prático: Sistema de Autenticação e Dashboard**, conforme o PDF fornecido. Implementa cadastro, login, área restrita e logout com persistência em um banco SQLite local. A identidade visual usa elementos da natureza, em referência ao nome da pasta do projeto.

## Requisitos

- Python **3.10 ou superior**, com `pip` e `venv`.
- Um navegador atualizado.
- Internet apenas para instalar as dependências na primeira execução. A aplicação não depende de serviços, fontes ou imagens externos.

## Clonar do GitHub

Com o Git instalado, abra o terminal na pasta onde deseja salvar o projeto e execute:

```bash
git clone https://github.com/MatteusKobner/inseta-autenticacao-dashboard.git
cd inseta-autenticacao-dashboard
```

Depois siga os comandos para seu sistema operacional abaixo. Não é necessário configurar senhas de banco de dados nem serviços externos. Crie sua própria conta pela tela de cadastro ao abrir o sistema.

Também é possível baixar o código pelo botão **Code → Download ZIP** do GitHub, extrair os arquivos e abrir o terminal na pasta extraída.

## Executar no Windows (PowerShell)

Abra o terminal **na pasta deste projeto**, onde estão `app.py` e `requirements.txt`, e execute:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Abra **http://127.0.0.1:5000** no navegador. Use `Ctrl+C` no terminal para encerrar.

Esses comandos usam o Python do ambiente virtual diretamente; não é necessário ativar scripts nem alterar a política de execução do PowerShell. Em novas execuções, basta o último comando.

## Executar no Linux ou macOS

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

Abra **http://127.0.0.1:5000**. Se a porta estiver ocupada, use `python -m flask --app app run --host 127.0.0.1 --port 5001` com o executável do ambiente virtual e acesse a porta correspondente.

## Banco de dados

O SQLite já acompanha o Python; não é necessário instalar ou configurar um servidor de banco de dados.

- O arquivo **`instance/inseta.sqlite3`** e as tabelas são criados automaticamente na primeira inicialização.
- O script de criação está em **`schema.sql`**. `CREATE TABLE IF NOT EXISTS` preserva os dados existentes.
- A tabela `users` contém nome, e-mail único, hash da senha e datas de criação e último acesso.
- A tabela `sessions` contém sessões com expiração e hash dos tokens de autenticação.
- A chave de assinatura dos cookies é gerada em `instance/.secret_key` e reutilizada após reinicializações. Também pode ser fornecida pela variável `INSETA_SECRET_KEY`.
- Para recriar apenas tabelas ausentes, sem apagar contas, execute:

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
```

Para levar a aplicação a outra máquina **com os usuários já cadastrados**, pare o servidor e copie também a pasta `instance`. Para uma entrega limpa, envie o código sem essa pasta; um banco vazio será criado automaticamente. A pasta `instance` contém dados privados e não deve ser publicada no Git.

## Como avaliar o fluxo

1. Acesse `/dashboard` sem login. O servidor deve redirecionar para `/login`.
2. Clique em **Criar conta**. Informe nome, e-mail, senha de pelo menos 8 caracteres e confirmação. Todos os campos são obrigatórios e validados também no servidor.
3. Após o cadastro, a aplicação retorna ao login e confirma a criação da conta.
4. Tente uma senha incorreta: deve aparecer uma mensagem clara, sem liberar o dashboard.
5. Entre com as credenciais cadastradas. O sistema redireciona para `/dashboard` e mostra **Olá, [Nome]**, dados da conta e informações reais da sessão.
6. Acesse **Minha conta** para consultar seus dados e a validade do acesso.
7. Clique em **Sair**. A sessão é invalidada no banco e a aplicação volta ao login. Acesso direto ao dashboard volta a ser bloqueado.
8. Pare e reinicie a aplicação. O usuário continua cadastrado e pode entrar novamente.
9. Tente cadastrar o mesmo e-mail, inclusive com letras maiúsculas: a duplicação deve ser rejeitada.

Não há conta ou senha padrão. Crie uma conta pela interface.

## Segurança implementada

- Senhas armazenadas com **scrypt**, usando `generate_password_hash` e `check_password_hash` do Werkzeug, com salt individual.
- Consultas SQL parametrizadas e restrição de unicidade do e-mail no próprio banco.
- Dashboard e página da conta protegidos no servidor; nenhum dado privado depende apenas de redirecionamentos no JavaScript.
- Sessões com tokens aleatórios, hash armazenado no SQLite e validade máxima de **8 horas**, sem renovação automática desse prazo. O logout revoga o token, inclusive contra reutilização do cookie anterior.
- Rotação da sessão e do token CSRF ao entrar; todos os formulários de alteração exigem CSRF válido. Logout usa `POST`.
- Cookies `HttpOnly` e `SameSite=Lax`; respostas sem cache e cabeçalhos contra incorporação em frames e execução de recursos externos.
- Escape automático dos dados exibidos nos templates. Senhas nunca são preenchidas novamente após um erro.
- Apenas os dados da conta autenticada são consultados nas páginas privadas.

O comando de execução inicia o servidor de desenvolvimento local do Flask, com debug desligado e acesso limitado a `127.0.0.1`. Para uma eventual hospedagem HTTPS, a variável `INSETA_HTTPS=1` habilita a flag `Secure` do cookie; uma implantação pública também exige servidor apropriado, HTTPS e proteção contra tentativas repetidas de login. Hospedagem pública não faz parte desta entrega local.

## Testes automatizados

Na pasta do projeto:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

No Linux/macOS, substitua o executável por `./.venv/bin/python`.

Os testes usam bancos temporários isolados e verificam o fluxo completo, persistência após reinicialização, validações no servidor, cadastro concorrente com e-mail duplicado, acesso direto sem login, isolamento entre contas, CSRF, expiração, escape de HTML, hash de senhas, cabeçalhos e revogação de sessão após logout. Não alteram o banco da aplicação.

Validação realizada nesta entrega: **36 testes automatizados aprovados** e fluxo completo conferido no Chrome. As telas de login, cadastro, dashboard, conta, conquistas e arena foram verificadas nas larguras de **320, 390, 768, 1024 e 1440 pixels**, sem rolagem horizontal, imagens ausentes ou erros de JavaScript. O teste de navegador também verifica busca, combate sem recarregar a página, cliques duplicados, recuperação após falha de rede, movimento reduzido, cargas e intenção do adversário.

## Conquistas e Arena

- **Conquistas** (`/conquistas`) reúne 20 espécies de importância médica, com nome científico, descrição de risco e link para a fonte. A ordem da coleção define os desbloqueios do jogo e não é um ranking de risco médico.
- Comece com três espécies. Cada vitória na **Arena** (`/arena`) libera a próxima, até completar as 20. As informações educativas ficam visíveis no catálogo; as espécies bloqueadas não podem ser selecionadas para jogar.
- Escolha uma espécie e clique em **Começar batalha**. O adversário é escolhido automaticamente. **Atacar** causa dano e gera uma carga. **Especial** exige e consome três cargas, com 12 de dano extra. A partida começa sem cargas; defender ou esperar nunca carrega o especial.
- **Defender** não cura: reduz 60% do impacto na primeira guarda e somente 35% ao defender em turnos consecutivos. O adversário pressiona a guarda repetida. Suas vidas e as do adversário nunca se regeneram durante a batalha.
- Leia a **intenção do adversário** e as faixas de dano antes de agir. Ele alterna aproximação, investida forte e recuperação. A investida pode ser fatal se ignorada; a recuperação abre uma janela sem contra-ataque e com 6 de dano extra para você. Escolha entre bloquear, aproveitar a abertura ou tentar finalizar o combate.
- Partidas, vitórias e desbloqueios são salvos por conta no SQLite. Sair, reiniciar ou perder uma batalha não apaga conquistas. É possível retomar a partida ativa ao entrar novamente. **Desistir** encerra a partida atual.
- Os atributos, golpes e batalhas são fictícios. As ilustrações SVG são estilizadas. O jogo não requer bibliotecas, downloads ou serviços externos.
- A Arena tem cenário de mata, ilustrações detalhadas, movimentos de ataque, bloqueio, especial e contadores de dano. Os turnos são confirmados pelo servidor antes das animações. Cliques repetidos são bloqueados e falhas de conexão oferecem atualização segura da partida, sem reenviar o turno automaticamente. A preferência de movimento reduzido do navegador é respeitada. Sem JavaScript, os formulários continuam permitindo jogar.
- A expansão cria ou migra automaticamente a tabela `battles` ao reiniciar, adicionando `charge` e `guard_streak` sem apagar contas, sessões, partidas ou conquistas. Partidas antigas mantêm a vida atual e passam a usar as novas regras com zero cargas. O campo legado `cooldown` é preservado por compatibilidade e não controla o especial.
- As ações exigem login e CSRF; o servidor calcula o resultado e impede turnos duplicados, inclusive entre abas concorrentes. Testes cobrem cargas, defesa sem cura, previsões de dano, janela de recuperação, finalização sem contra-ataque, migração do banco e isolamento entre contas.

### Verificação de balanceamento

As regras ficam em `inseta/combat.py`, usadas tanto pelo jogo quanto pelos testes. Uma simulação de 30.400 partidas (20 espécies, todos os 380 confrontos distintos, 20 sementes por confronto e quatro estratégias) produziu:

| Estratégia simulada | Vitórias |
| --- | --- |
| Defender e usar especial quando disponível, sem ataques básicos | 0% |
| Somente atacar | 3,5% |
| Repetir ataque e especial sem observar a intenção | 24,8% |
| Observar a intenção, bloquear investidas e buscar finalizações | 72,0% |

Esses resultados medem estratégias específicas, não a taxa de vitória de jogadores reais nem uma garantia de dificuldade. Os testes de regressão repetem uma amostra determinística para impedir que defesa infinita ou repetição de ataques volte a dominar o jogo.

## Organização

```text
app.py                  Entrada da aplicação
requirements.txt        Dependências com versões fixadas
schema.sql              Script de criação do banco
inseta/
  __init__.py           Fábrica da aplicação e configurações
  db.py                 Conexão SQLite e inicialização
  auth.py               Cadastro, login, CSRF e logout
  dashboard.py          Rotas privadas e página inicial
  templates/            Páginas e componentes Jinja
  static/               CSS, JavaScript e ilustrações SVG locais
tests/
  test_auth.py          Testes funcionais e de segurança
instance/               Gerada localmente; ignorada pelo Git
```

## Correspondência com o enunciado

| Requisito do PDF | Implementação |
| --- | --- |
| Cadastro com nome, e-mail e senha | `/cadastro`, com validação no cliente e no servidor |
| Login e mensagem para credenciais incorretas | `/login` |
| Dashboard restrito com boas-vindas | `/dashboard`, protegido por `login_required` |
| Logout e retorno ao login | `POST /logout`, com revogação da sessão |
| Banco local e persistência | SQLite em `instance/inseta.sqlite3` |
| Código-fonte completo | Todos os arquivos desta pasta, exceto os gerados localmente |
| Script de criação do banco | `schema.sql` |
| Instruções exatas para executar | Este `README.md` |
