# 🍀 Gerador Mega-Sena Pro • Bolão

Aplicação web local desenvolvida em **Python puro** (sem dependências externas) para geração de palpites da Mega-Sena com entropia criptográfica, gestão financeira de bolões, controle nominal de participantes e conferência automática de resultados.

---

## ✨ Funcionalidades

* **Aleatoriedade Criptográfica:** Utiliza `secrets.SystemRandom()` (baseado na entropia do sistema operacional) para gerar dezenas únicas de `01` a `60` com alta imprevisibilidade.
* **Lançamento Multi-Lotes:** Permite configurar até **3 opções simultâneas** de volantes com diferentes quantidades de dezenas (de `6` a `20` números por jogo) no mesmo bolão.
* **Cálculo Oficial de Preços & Cotas:** Calcula automaticamente o custo unitário, subtotais por lote, valor total do bolão e divisão exata por participante com base na tabela oficial da Mega-Sena.
* **Sugestão por Orçamento Alvo:** Informe o valor total arrecadado pelo grupo para receber uma sugestão automática de distribuição de jogos dentro do limite financeiro.
* **Volante Interativo (Fixas e Excluídas):** Trave números da sorte para aparecerem em todos os volantes ou bloqueie dezenas indesejadas antes do sorteio.
* **Gestão Nominal de Participantes:** Lista sincronizada com edição de nomes e alternância rápida de status (**Pago** / **Pendente**), exibindo o saldo já arrecadado em tempo real.
* **Conferidor Oficial de Resultados:** Insira as 6 dezenas sorteadas para destacar os acertos nos volantes e identificar automaticamente prêmios de **Quadra**, **Quina** ou **Sena**.
* **Relatório & Comprovante:** Gera um resumo completo pronto para **copiar para o WhatsApp**, **baixar em `.txt`** ou **imprimir / salvar em PDF**.

---

## 🛠️ Requisitos

* **Python 3.10 ou superior**
* Navegador web moderno (Chrome, Edge, Firefox, Safari)
* **Nenhuma biblioteca externa necessária** (utiliza apenas módulos da biblioteca padrão: `http.server`, `secrets`, `json`, `urllib.parse`, `threading`, `webbrowser` e `datetime`).

---

## 🚀 Como Executar

1. **Clone este repositório** (ou baixe o arquivo `megasena_app.py`):
   ```bash
   git clone https://github.com/womoraes/gerador-megasena-pro.git
   cd gerador-megasena-pro

🏗️ Arquitetura do Projeto

O projeto foi desenhado em arquivo único (Single-File App) para facilitar a portabilidade e o estudo:
text
gerador-megasena-pro/
├── megasena_app.py   # Servidor HTTP, API REST local, regras de negócio e Front-end embutido
└── README.md         # Documentação do projeto

Endpoints da API Local


Método	Rota	Descrição
GET
	/	Serve a interface web (HTML5, CSS3 e JavaScript puro).
POST
	/api/gerar	Recebe os lotes, filtros e participantes; retorna os jogos sorteados e valores calculados em JSON.
POST
	/api/sugerir-orcamento	Recebe um valor alvo em reais e retorna uma sugestão de distribuição de volantes.

💡 Ideias para Melhorias (Roadmap)

Contribuições são bem-vindas! Se você quiser evoluir este projeto, aqui estão algumas sugestões de implementação:
• [ ] Persistência de Sessão (.json / SQLite): Salvar e carregar bolões anteriores para manter o histórico de participantes e jogos após fechar o servidor.
• [ ] Integração com API de Resultados: Buscar automaticamente o último concurso oficial da Mega-Sena para preencher o conferidor com um clique.
• [ ] Filtros Estatísticos Avançados: Opção para equilibrar dezenas pares/ímpares, soma total ou distribuição por quadrantes no volante.
• [ ] Desdobramentos e Fechamentos: Implementar matrizes combinatórias para garantir premiações mínimas mediante acertos parciais.
• [ ] Empacotamento Executável: Gerar binários standalone (.exe / .app) via PyInstaller para usuários sem Python instalado.

🤝 Como Contribuir

1. Faça um Fork do projeto.
2. Crie uma branch para sua funcionalidade (git checkout -b feature/nova-funcionalidade).
3. Faça o commit das suas alterações (git commit -m 'Adiciona nova funcionalidade').
4. Envie para o repositório remoto (git push origin feature/nova-funcionalidade).
5. Abra um Pull Request.

⚠️ Aviso Legal

Este software é uma ferramenta independente de apoio matemático e organização de bolões, sem vínculo com a Caixa Econômica Federal. As apostas geradas devem ser registradas oficialmente nos canais autorizados das Loterias CAIXA.

📄 Licença

Este projeto está sob a licença MIT. Sinta-se livre para usar, modificar e distribuir.