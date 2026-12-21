# VChek

Controle de contas do mês, cota diária de gastos, dívidas e investimentos.
Feito em Python com Streamlit. Funciona no celular (pelo navegador) e no computador.

## O que tem no app

**Como navegar:** no computador, o menu lateral mostra todas as telas. No celular, a barra de baixo tem Início, Contas, **+ Gasto**, Dívidas e **Mais** (o menu com as demais telas). Mês e ano ficam no topo de todas as telas.

| Tela | O que faz |
|---|---|
| **Dashboard** | "Você pode gastar hoje", streak e selo de mês positivo, 6 indicadores (salário, total em contas, pendente, saldo acumulado, cota por dia, gasto avulso), próximos vencimentos (marca como pago com um toque), gráficos, dívidas com abatimento por investimento e resumo de investimentos |
| **Contas do mês** | Contas por categoria, com "pago", e opção de repetir nos próximos meses |
| **Categorias** | Quanto vai para cada categoria, gráfico de pizza e as contas de cada uma |
| **Fixas e assinaturas** | Cadastre uma vez e o app repete nos meses seguintes |
| **Calendário** | Grade no computador e lista no celular |
| **Gastos diários** | Lança o gasto do dia, histórico e cota vs. gasto real |
| **Dívidas** | Progresso, previsão de quitação, pagamento extra e simulador "e se eu pagasse mais por mês?" |
| **Investimentos** | Aporte mensal e % do CDI, check-in de saldo real e vínculo com dívida |
| **Histórico** | Todos os meses, com selo nos que fecharam no positivo |
| **Conta e backup** | Sair, baixar backup (JSON ou planilhas) e ver onde os dados estão salvos |

Regra da cota: `(salário − contas − meta de economia) ÷ dias do mês`. O que você não gasta num dia vira saldo acumulado.

## Estrutura das pastas

```
vchek/
├── app.py                  # ponto de entrada (navegação, login, dados do mês)
├── auth.py                 # login com usuário e senha
├── database.py             # banco de dados (SQLite local ou Postgres na nuvem)
├── finance_logic.py        # cálculos (cota diária, dívidas, investimentos, fuso horário)
├── ui.py                   # cores, CSS, componentes visuais
├── views/                  # uma tela por arquivo
├── assets/                 # logo e favicon
├── tools/
│   ├── importar_dados.py   # traz os dados de um financas.db antigo
│   ├── gerar_hash.py       # gera a senha criptografada para o login
│   └── make_logo.py        # recria a logo (opcional)
├── .streamlit/
│   ├── config.toml         # tema e configurações
│   └── secrets.toml.example  # modelo dos segredos (NÃO é o arquivo real)
├── requirements.txt
└── .gitignore              # impede de subir banco local e senhas para o GitHub
```

## 1. Abrir e rodar no VS Code (no seu computador)

1. Instale o **Python 3.11 ou 3.12** (python.org) e o **VS Code**.
2. No VS Code: **File > Open Folder** e escolha a pasta `vchek`.
3. Abra o terminal (**Terminal > New Terminal**) e rode, um por vez:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   # source .venv/bin/activate   # Mac/Linux
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Abre em `http://localhost:8501`.

Rodando assim, o app usa um arquivo local (`financas.db`) e **não pede login**. Esses dados ficam só no seu computador e não aparecem no celular.

## 2. Publicar na nuvem (grátis)

Você vai usar três serviços gratuitos: **Neon** (banco de dados), **GitHub** (guarda o código) e **Streamlit Community Cloud** (hospeda o app).

### Passo 1: banco de dados no Neon
1. Crie uma conta em https://neon.tech e um projeto novo.
2. Copie a **connection string** (começa com `postgresql://`). Guarde, você vai colar nos Secrets.

### Passo 2: gerar sua senha criptografada
No terminal do VS Code (com o `.venv` ativo):

```bash
python tools/gerar_hash.py
```
Digite a senha duas vezes. Ele mostra uma linha `AUTH_PASSWORD_HASH = "..."`. Copie. Use uma senha forte, de preferência salva no chaveiro do seu celular.

### Passo 3: subir o código no GitHub (repositório PRIVADO)
1. Crie uma conta em https://github.com e um repositório **privado** chamado `vchek`.
2. No terminal da pasta do projeto:

   ```bash
   git init
   git add .
   git commit -m "VChek"
   git branch -M main
   git remote add origin https://github.com/SEU_USUARIO/vchek.git
   git push -u origin main
   ```
3. Confira no GitHub que **não** subiram `financas.db` nem `.streamlit/secrets.toml` (o `.gitignore` já bloqueia).

### Passo 4: publicar no Streamlit Cloud
1. Entre em https://share.streamlit.io com sua conta do GitHub.
2. **Create app**, escolha o repositório `vchek`, branch `main`, arquivo `app.py`.
3. Em **Advanced settings**, escolha Python 3.12 e cole nos **Secrets**:

   ```toml
   DATABASE_URL = "postgresql://...a connection string do Neon..."
   AUTH_USERNAME = "seu_usuario"
   AUTH_NAME = "Seu Nome"
   AUTH_PASSWORD_HASH = "$2b$12$...o hash do passo 2..."
   AUTH_COOKIE_KEY = "uma-frase-longa-e-aleatoria-so-sua"
   AUTH_COOKIE_DAYS = 365
   ```
4. **Deploy**. Em alguns minutos você recebe o link do app.

Para atualizar depois: edite, `git add .`, `git commit -m "..."`, `git push`. O Streamlit republica sozinho.

## Trazer os dados de uma versão antiga (1.x)

Se você já usou uma versão anterior e tem o arquivo `financas.db` de backup, dá para trazer tudo (meses, contas, gastos, dívidas, investimentos e contas fixas):

```bash
# 1) simulação, não grava nada
python tools/importar_dados.py caminho/do/financas_antigo.db --dry-run

# 2) importar de verdade
python tools/importar_dados.py caminho/do/financas_antigo.db
```

- Por padrão ele importa para o arquivo local da versão nova. Para importar para a **nuvem (Neon)**, defina antes a `DATABASE_URL` (a mesma dos Secrets): no PowerShell `$env:DATABASE_URL="postgresql://..."`, no Mac/Linux `export DATABASE_URL="postgresql://..."`.
- Pode rodar mais de uma vez: o que já foi importado não é duplicado.
- O arquivo antigo não é alterado. Mesmo assim, guarde uma cópia dele.
- O arquivo é o **`financas.db`**, não o `database.py` (que é só o código).

## 3. Usar no iPhone e no PC do trabalho

**iPhone:** abra o link no **Safari**, toque em Compartilhar e em **Adicionar à Tela de Início**. Vira um ícone que abre em tela cheia. Não é um app da App Store e não envia notificações.

**Login lembrado:** depois do primeiro login, o aparelho fica logado (até 365 dias, conforme `AUTH_COOKIE_DAYS`). O Safari do iPhone pode apagar cookies de sites que ficam muito tempo sem uso, então se pedir o login de novo, é isso.

**PC do trabalho:** funciona, mas a rede da empresa pode bloquear `streamlit.app`. Em computador que não é seu, use **Mais > Conta e backup > Sair** ao terminar, ou uma janela anônima. Cada aparelho faz seu próprio login.

**Sincronização:** celular e PC usam o mesmo banco na nuvem, então um gasto lançado em um aparece no outro. A tela não atualiza sozinha: troque de aba ou recarregue.

## 4. Segurança

- Repositório **privado** e segredos só nos **Secrets** (nunca no código).
- Sem `AUTH_USERNAME` e senha configurados, o app abre **sem login**. Na nuvem, sempre configure.
- Seus dados ficam no Neon. Faça backup de vez em quando em **Mais > Conta e backup**.
- O plano gratuito do Neon e do Streamlit tem limites e pode mudar. Confira as condições atuais nos sites deles.

## 5. Fuso horário

O servidor roda em horário de Londres. O app usa `America/Sao_Paulo` para saber "hoje". Para mudar, defina `VCHEK_TZ` nos Secrets (ex.: `VCHEK_TZ = "America/Manaus"`).

## 6. Problemas comuns

| Sintoma | O que fazer |
|---|---|
| `ModuleNotFoundError` | Ative o `.venv` e rode `pip install -r requirements.txt` |
| Menu lateral só com bolinhas, ou visual estranho | Rode `pip install -r requirements.txt`. O `requirements.txt` fixa a versão do Streamlit com a qual o visual foi testado (veja **Mais > Conta e backup > Sobre**) |
| Tela pede para "acordar" o app | Normal no plano gratuito após horas sem uso. Clique no botão e aguarde |
| Dados do PC não aparecem no celular | Você abriu o app local. Use o link da nuvem nos dois |
| Cotações indisponíveis | A API gratuita pode estar fora do ar ou sem internet. Não afeta o resto |
| Esqueci a senha | Gere um novo hash com `tools/gerar_hash.py` e troque nos Secrets |

## Trocar a logo

Edite as cores em `tools/make_logo.py` e rode `python tools/make_logo.py`. Ele recria os arquivos de `assets/`.
