from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import threading
import urllib.parse
import webbrowser

rng_seguro = secrets.SystemRandom()

TABELA_PRECOS = {
    6: 6.00,
    7: 42.00,
    8: 168.00,
    9: 504.00,
    10: 1260.00,
    11: 2772.00,
    12: 5544.00,
    13: 10296.00,
    14: 18018.00,
    15: 30030.00,
    16: 48048.00,
    17: 74256.00,
    18: 111384.00,
    19: 162792.00,
    20: 232560.00,
}


def sugerir_combinacao_orcamento(orcamento: float) -> dict:
    if orcamento < 6.0:
        raise ValueError("O orçamento mínimo para uma aposta simples é de R$ 6,00.")

    restante = round(orcamento, 2)
    lotes_sugeridos = []

    for dezenas in sorted(TABELA_PRECOS.keys(), reverse=True):
        preco = TABELA_PRECOS[dezenas]
        if restante >= preco and len(lotes_sugeridos) < 3:
            qtd = min(50, int(restante // preco))
            if qtd > 0:
                lotes_sugeridos.append({"dezenas": dezenas, "qtd": qtd})
                restante = round(restante - (qtd * preco), 2)

    while len(lotes_sugeridos) < 3:
        lotes_sugeridos.append({"dezenas": 6, "qtd": 0})

    gasto_total = round(orcamento - restante, 2)
    return {
        "lotes": lotes_sugeridos,
        "gasto_total": gasto_total,
        "troco": restante,
    }


def gerar_bolao_multilotes(
    lotes: list[dict],
    participantes: int = 1,
    fixas: list[int] | None = None,
    excluidas: list[int] | None = None,
) -> dict:
    participantes = max(1, min(participantes, 100))
    set_fixas = {n for n in (fixas or []) if 1 <= n <= 60}
    set_excluidas = {n for n in (excluidas or []) if 1 <= n <= 60} - set_fixas

    pool_disponivel = [
        n for n in range(1, 61) if n not in set_fixas and n not in set_excluidas
    ]

    lotes_ativos = [l for l in lotes if int(l.get("qtd", 0)) > 0]
    if not lotes_ativos:
        raise ValueError("Informe pelo menos 1 jogo em um dos lotes.")

    vistos_global = set()
    resultado_lotes = []
    valor_total = 0.0
    total_jogos = 0

    for idx_lote, lote in enumerate(lotes_ativos, start=1):
        qtd = max(1, min(int(lote["qtd"]), 50))
        dezenas = max(6, min(int(lote["dezenas"]), 20))

        if len(set_fixas) > dezenas:
            raise ValueError(
                f"Lote {idx_lote}: há {len(set_fixas)} dezenas fixas, mas o jogo tem apenas {dezenas}."
            )

        faltam_sortear = dezenas - len(set_fixas)
        if len(pool_disponivel) < faltam_sortear:
            raise ValueError(
                f"Lote {idx_lote}: não há dezenas disponíveis suficientes após as exclusões."
            )

        jogos_lote = []
        tentativas = 0
        max_tentativas = qtd * 30

        while len(jogos_lote) < qtd and tentativas < max_tentativas:
            tentativas += 1
            sorteadas = rng_seguro.sample(pool_disponivel, faltam_sortear)
            jogo = tuple(sorted(list(set_fixas) + sorteadas))
            if jogo not in vistos_global:
                vistos_global.add(jogo)
                jogos_lote.append(list(jogo))

        valor_unit = TABELA_PRECOS[dezenas]
        subtotal = valor_unit * len(jogos_lote)
        valor_total += subtotal
        total_jogos += len(jogos_lote)

        resultado_lotes.append({
            "lote": idx_lote,
            "dezenas": dezenas,
            "valor_unitario": valor_unit,
            "subtotal": subtotal,
            "jogos": jogos_lote,
        })

    return {
        "lotes": resultado_lotes,
        "total_jogos": total_jogos,
        "valor_total": valor_total,
        "participantes": participantes,
        "valor_por_cota": valor_total / participantes,
        "gerado_em": datetime.now().strftime("%d/%m/%Y às %H:%M"),
    }


HTML_FRONTEND = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gerador Mega-Sena Pro • Bolão Completo</title>
    <style>
        :root {
            --bg: #0f172a;
            --card: #1e293b;
            --primary: #10b981;
            --primary-hover: #059669;
            --accent: #38bdf8;
            --fixed: #f59e0b;
            --excluded: #ef4444;
            --hit: #a855f7;
            --text: #f8fafc;
            --muted: #94a3b8;
            --border: #334155;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
        body {
            background: radial-gradient(circle at top, #1e293b, #0f172a);
            color: var(--text);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 2rem 1rem;
        }
        .container {
            width: 100%;
            max-width: 960px;
            background: rgba(30, 41, 59, 0.9);
            backdrop-filter: blur(12px);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 2rem;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.45);
        }
        header { text-align: center; margin-bottom: 1.75rem; }
        .badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.15);
            color: var(--primary);
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.3rem 0.8rem;
            border-radius: 999px;
            margin-bottom: 0.6rem;
            text-transform: uppercase;
        }
        h1 { font-size: 1.8rem; font-weight: 700; margin-bottom: 0.3rem; }
        p.subtitle { color: var(--muted); font-size: 0.92rem; }

        .section-box {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.25rem;
            margin-bottom: 1.25rem;
        }
        .section-title {
            font-size: 0.92rem;
            font-weight: 700;
            color: var(--accent);
            margin-bottom: 0.9rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
        }

        .top-row {
            display: grid;
            grid-template-columns: 2fr 1fr 1.5fr;
            gap: 1rem;
            margin-bottom: 1.25rem;
        }
        @media (max-width: 680px) { .top-row { grid-template-columns: 1fr; } }

        .budget-row {
            display: flex;
            gap: 0.6rem;
            align-items: flex-end;
        }

        .lotes-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
            margin-bottom: 1.25rem;
        }
        @media (max-width: 720px) { .lotes-grid { grid-template-columns: 1fr; } }

        .lote-card {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 1rem;
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }
        .lote-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.85rem;
            font-weight: 700;
            color: var(--accent);
        }
        .lote-subtotal { font-size: 0.82rem; color: var(--primary); font-weight: 700; }
        .lote-inputs { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }

        .input-group { display: flex; flex-direction: column; gap: 0.35rem; flex: 1; }
        label { font-size: 0.78rem; color: var(--muted); font-weight: 600; }
        input[type="number"], input[type="text"] {
            background: #1e293b;
            border: 1px solid var(--border);
            color: var(--text);
            padding: 0.65rem 0.8rem;
            border-radius: 10px;
            font-size: 0.95rem;
            outline: none;
            width: 100%;
        }
        .top-row input { background: #0f172a; }
        input:focus { border-color: var(--primary); }

        .cost-banner {
            background: rgba(15, 23, 42, 0.92);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 1rem 1.25rem;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 1rem;
            margin-bottom: 1.25rem;
        }
        .cost-item { display: flex; flex-direction: column; }
        .cost-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; }
        .cost-value { font-size: 1.15rem; font-weight: 700; color: var(--primary); }
        .cost-value.cota { color: var(--accent); }

        /* Participantes */
        .participant-add {
            display: flex;
            gap: 0.6rem;
            margin-bottom: 0.85rem;
        }
        .participant-list {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
            gap: 0.5rem;
        }
        .participant-item {
            background: #1e293b;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 0.55rem 0.8rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
            font-size: 0.88rem;
        }
        .participant-left { display: flex; align-items: center; gap: 0.45rem; flex: 1; }
        .status-pill {
            font-size: 0.72rem;
            font-weight: 700;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
            cursor: pointer;
            white-space: nowrap;
        }
        .status-paid { background: rgba(16, 185, 129, 0.2); color: var(--primary); }
        .status-pending { background: rgba(245, 158, 11, 0.2); color: var(--fixed); }
        .btn-remove-p {
            background: transparent;
            border: none;
            color: var(--muted);
            cursor: pointer;
            font-size: 0.9rem;
            padding: 0 0.25rem;
        }
        .btn-remove-p:hover { color: var(--excluded); }

        /* Volante */
        .legend { display: flex; gap: 0.8rem; font-size: 0.78rem; color: var(--muted); }
        .legend span { display: inline-flex; align-items: center; gap: 0.35rem; }
        .dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }

        .grid-60 {
            display: grid;
            grid-template-columns: repeat(10, 1fr);
            gap: 0.45rem;
        }
        @media (max-width: 540px) { .grid-60 { grid-template-columns: repeat(6, 1fr); } }
        .num-btn {
            aspect-ratio: 1;
            border-radius: 10px;
            border: 1px solid var(--border);
            background: #1e293b;
            color: var(--text);
            font-weight: 600;
            font-size: 0.88rem;
            cursor: pointer;
            transition: all 0.15s;
        }
        .num-btn:hover { border-color: var(--text); }
        .num-btn.fixed { background: var(--fixed); color: #0f172a; border-color: var(--fixed); font-weight: 800; }
        .num-btn.excluded {
            background: rgba(239, 68, 68, 0.2);
            color: #fca5a5;
            border-color: var(--excluded);
            text-decoration: line-through;
        }

        /* Conferidor */
        .checker-inputs {
            display: grid;
            grid-template-columns: repeat(6, 1fr);
            gap: 0.5rem;
            max-width: 420px;
        }
        .checker-inputs input {
            text-align: center;
            font-weight: 700;
            font-size: 1rem;
            padding: 0.6rem 0.2rem;
        }
        .checker-summary {
            margin-top: 0.75rem;
            font-size: 0.88rem;
            font-weight: 600;
            color: var(--primary);
        }

        .actions { display: flex; gap: 0.75rem; margin-bottom: 1.5rem; flex-wrap: wrap; }
        button.action-btn {
            cursor: pointer;
            border: none;
            border-radius: 12px;
            font-weight: 600;
            font-size: 0.92rem;
            padding: 0.8rem 1.2rem;
            transition: all 0.2s;
        }
        .btn-generate { background: var(--primary); color: #064e3b; flex: 2; min-width: 190px; }
        .btn-generate:hover { background: var(--primary-hover); color: #fff; }
        .btn-report { background: rgba(56, 189, 248, 0.15); border: 1px solid var(--accent) !important; color: var(--accent); flex: 1; min-width: 160px; }
        .btn-report:hover { background: var(--accent); color: #0f172a; }
        .btn-secondary { background: transparent; border: 1px solid var(--border) !important; color: var(--muted); }
        .btn-secondary:hover { color: var(--text); border-color: var(--text) !important; }
        .btn-small {
            background: var(--accent);
            color: #0f172a;
            border: none;
            border-radius: 10px;
            padding: 0.65rem 1rem;
            font-weight: 700;
            font-size: 0.85rem;
            cursor: pointer;
            white-space: nowrap;
        }

        .error-msg {
            background: rgba(239, 68, 68, 0.15);
            border: 1px solid var(--excluded);
            color: #fca5a5;
            padding: 0.75rem 1rem;
            border-radius: 10px;
            font-size: 0.88rem;
            margin-bottom: 1rem;
            display: none;
        }

        .lote-group { margin-bottom: 1.25rem; }
        .lote-group-title {
            font-size: 0.85rem;
            font-weight: 700;
            color: var(--accent);
            margin-bottom: 0.6rem;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }
        .results { display: flex; flex-direction: column; gap: 0.75rem; }
        .game-row {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 0.9rem 1.15rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            flex-wrap: wrap;
        }
        .game-row.has-prize { border-color: var(--hit); box-shadow: 0 0 15px rgba(168, 85, 247, 0.25); }
        .game-meta { display: flex; align-items: center; gap: 0.6rem; min-width: 110px; }
        .game-label { font-size: 0.82rem; color: var(--muted); font-weight: 600; }
        .prize-badge {
            font-size: 0.72rem;
            font-weight: 800;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
            background: var(--hit);
            color: #fff;
            text-transform: uppercase;
        }
        .hit-count {
            font-size: 0.75rem;
            color: var(--muted);
            font-weight: 600;
        }
        .balls { display: flex; gap: 0.45rem; flex-wrap: wrap; justify-content: flex-end; flex: 1; }
        .ball {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: linear-gradient(145deg, #10b981, #047857);
            color: #fff;
            font-weight: 700;
            font-size: 0.9rem;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .ball.is-fixed { background: linear-gradient(145deg, #f59e0b, #d97706); color: #0f172a; }
        .ball.is-hit {
            background: linear-gradient(145deg, #c084fc, #7e22ce) !important;
            color: #fff !important;
            transform: scale(1.1);
            box-shadow: 0 0 12px rgba(168, 85, 247, 0.7);
        }

        /* Relatório */
        .report-card {
            display: none;
            margin-top: 1.75rem;
            background: #f8fafc;
            color: #0f172a;
            border-radius: 16px;
            padding: 1.5rem;
            border: 2px dashed #94a3b8;
        }
        .report-header {
            border-bottom: 1px solid #cbd5e1;
            padding-bottom: 0.75rem;
            margin-bottom: 1rem;
        }
        .report-header h2 { font-size: 1.2rem; color: #064e3b; }
        .report-meta { font-size: 0.82rem; color: #475569; }
        .report-summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 0.75rem;
            background: #e2e8f0;
            padding: 0.85rem;
            border-radius: 10px;
            margin-bottom: 1rem;
            font-size: 0.88rem;
        }
        .report-games {
            font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
            font-size: 0.88rem;
            line-height: 1.65;
            background: #fff;
            border: 1px solid #cbd5e1;
            border-radius: 10px;
            padding: 1rem;
            margin-bottom: 1rem;
            white-space: pre-wrap;
        }
        .report-actions { display: flex; gap: 0.6rem; flex-wrap: wrap; }
        .btn-dark {
            background: #0f172a;
            color: #fff;
            border: none;
            border-radius: 10px;
            padding: 0.65rem 1rem;
            font-size: 0.85rem;
            font-weight: 600;
            cursor: pointer;
        }
        .btn-dark:hover { background: #1e293b; }

        @media print {
            body { background: #fff; padding: 0; }
            .container { box-shadow: none; border: none; background: #fff; max-width: 100%; }
            header, .top-row, .lotes-grid, .cost-banner, .section-box, .actions, #resultsContainer, .report-actions { display: none !important; }
            .report-card { display: block !important; border: 1px solid #000; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <span class="badge">Entropia Criptográfica • Bolão Completo</span>
            <h1>Gerador Mega-Sena Pro</h1>
            <p class="subtitle">Multi-lotes, orçamento alvo, lista nominal de pagamentos e conferidor oficial</p>
        </header>

        <div class="top-row">
            <div class="input-group">
                <label for="nomeBolao">Nome do Bolão</label>
                <input type="text" id="nomeBolao" placeholder="Ex: Bolão Especial da Mega" oninput="atualizarRelatorio()">
            </div>
            <div class="input-group">
                <label for="participantes">Qtd. Participantes</label>
                <input type="number" id="participantes" value="5" min="1" max="100" oninput="atualizarCusto()">
            </div>
            <div class="budget-row">
                <div class="input-group">
                    <label for="orcamentoAlvo">Orçamento Alvo (R$)</label>
                    <input type="number" id="orcamentoAlvo" placeholder="Ex: 500" min="6" step="6">
                </div>
                <button type="button" class="btn-small" onclick="aplicarOrcamento()">💡 Sugerir</button>
            </div>
        </div>

        <div class="lotes-grid">
            <div class="lote-card">
                <div class="lote-card-header">
                    <span>OPÇÃO 1</span>
                    <span class="lote-subtotal" id="sub1">R$ 24,00</span>
                </div>
                <div class="lote-inputs">
                    <div class="input-group">
                        <label for="dez1">Dezenas (6-20)</label>
                        <input type="number" id="dez1" value="6" min="6" max="20" oninput="atualizarCusto()">
                    </div>
                    <div class="input-group">
                        <label for="qtd1">Qtd. Jogos</label>
                        <input type="number" id="qtd1" value="4" min="0" max="50" oninput="atualizarCusto()">
                    </div>
                </div>
            </div>

            <div class="lote-card">
                <div class="lote-card-header">
                    <span>OPÇÃO 2</span>
                    <span class="lote-subtotal" id="sub2">R$ 336,00</span>
                </div>
                <div class="lote-inputs">
                    <div class="input-group">
                        <label for="dez2">Dezenas (6-20)</label>
                        <input type="number" id="dez2" value="8" min="6" max="20" oninput="atualizarCusto()">
                    </div>
                    <div class="input-group">
                        <label for="qtd2">Qtd. Jogos</label>
                        <input type="number" id="qtd2" value="2" min="0" max="50" oninput="atualizarCusto()">
                    </div>
                </div>
            </div>

            <div class="lote-card">
                <div class="lote-card-header">
                    <span>OPÇÃO 3</span>
                    <span class="lote-subtotal" id="sub3">R$ 0,00</span>
                </div>
                <div class="lote-inputs">
                    <div class="input-group">
                        <label for="dez3">Dezenas (6-20)</label>
                        <input type="number" id="dez3" value="10" min="6" max="20" oninput="atualizarCusto()">
                    </div>
                    <div class="input-group">
                        <label for="qtd3">Qtd. Jogos</label>
                        <input type="number" id="qtd3" value="0" min="0" max="50" oninput="atualizarCusto()">
                    </div>
                </div>
            </div>
        </div>

        <div class="cost-banner">
            <div class="cost-item">
                <span class="cost-label">Total de Volantes</span>
                <span class="cost-value" id="totalJogos">6 jogos</span>
            </div>
            <div class="cost-item">
                <span class="cost-label">Custo Total do Bolão</span>
                <span class="cost-value" id="valorTotal">R$ 360,00</span>
            </div>
            <div class="cost-item">
                <span class="cost-label">Valor por Participante</span>
                <span class="cost-value cota" id="valorCota">R$ 72,00</span>
            </div>
            <div class="cost-item">
                <span class="cost-label">Arrecadado (Pagos)</span>
                <span class="cost-value" id="valorArrecadado">R$ 0,00 (0/5)</span>
            </div>
        </div>

        <!-- Lista Nominal de Participantes -->
        <div class="section-box">
            <div class="section-title">
                <span>👥 Lista Nominal de Participantes (Controle de Pagamento)</span>
                <span style="font-size:0.78rem; color: var(--muted);">Edite os nomes ou clique no status para alternar Pago / Pendente</span>
            </div>
            <div class="participant-add">
                <input type="text" id="novoParticipante" placeholder="Adicionar novo participante..." onkeydown="if(event.key==='Enter') adicionarParticipante()">
                <button type="button" class="btn-small" onclick="adicionarParticipante()">+ Adicionar</button>
            </div>
            <div class="participant-list" id="listaParticipantes"></div>
        </div>

        <!-- Volante Fixas/Excluídas -->
        <div class="section-box">
            <div class="section-title">
                <span>🎯 Volante Global (1 clique = Fixar • 2 cliques = Excluir • 3 cliques = Limpar)</span>
                <div class="legend">
                    <span><i class="dot" style="background: var(--fixed);"></i> Fixa (<b id="countFixas">0</b>)</span>
                    <span><i class="dot" style="background: var(--excluded);"></i> Excluída (<b id="countExcluidas">0</b>)</span>
                </div>
            </div>
            <div class="grid-60" id="grid60"></div>
        </div>

        <!-- Conferidor de Resultado -->
        <div class="section-box">
            <div class="section-title">
                <span>🏆 Conferidor de Resultado (Digite as 6 dezenas sorteadas)</span>
                <button type="button" class="btn-secondary" style="padding:0.3rem 0.7rem; font-size:0.78rem; border-radius:8px; cursor:pointer;" onclick="limparConferidor()">Limpar Dezenas</button>
            </div>
            <div class="checker-inputs" id="checkerInputs">
                <input type="number" min="1" max="60" placeholder="01" oninput="conferirResultados()">
                <input type="number" min="1" max="60" placeholder="02" oninput="conferirResultados()">
                <input type="number" min="1" max="60" placeholder="03" oninput="conferirResultados()">
                <input type="number" min="1" max="60" placeholder="04" oninput="conferirResultados()">
                <input type="number" min="1" max="60" placeholder="05" oninput="conferirResultados()">
                <input type="number" min="1" max="60" placeholder="06" oninput="conferirResultados()">
            </div>
            <div class="checker-summary" id="checkerSummary"></div>
        </div>

        <div id="errorBox" class="error-msg"></div>

        <div class="actions">
            <button class="action-btn btn-generate" onclick="gerarJogos()">🎲 Sortear Todos os Lotes</button>
            <button class="action-btn btn-report" onclick="alternarRelatorio()">📄 Relatório do Bolão</button>
            <button class="action-btn btn-secondary" onclick="limparSelecao()">🧹 Limpar Filtros</button>
        </div>

        <div id="resultsContainer"></div>

        <div id="reportCard" class="report-card">
            <div class="report-header">
                <h2 id="repTitulo">Comprovante • Bolão Mega-Sena</h2>
                <span class="report-meta" id="repData"></span>
            </div>
            <div class="report-summary" id="repResumo"></div>
            <div class="report-games" id="repJogos"></div>
            <div class="report-actions">
                <button class="btn-dark" id="btnCopiarRelatorio" onclick="copiarRelatorio()">📋 Copiar Relatório (WhatsApp)</button>
                <button class="btn-dark" onclick="baixarTxt()">⬇️ Baixar Relatório (.txt)</button>
                <button class="btn-dark" onclick="window.print()">🖨️ Imprimir / Salvar PDF</button>
            </div>
        </div>
    </div>

    <script>
        const PRECOS = {
            6: 6, 7: 42, 8: 168, 9: 504, 10: 1260,
            11: 2772, 12: 5544, 13: 10296, 14: 18018, 15: 30030,
            16: 48048, 17: 74256, 18: 111384, 19: 162792, 20: 232560
        };

        const estados = {};
        let ultimosDados = null;
        let participantesLista = [];

        function formatarBRL(valor) {
            return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
        }

        function lerLotesUI() {
            const lotes = [];
            for (let i = 1; i <= 3; i++) {
                const dez = Math.max(6, Math.min(20, parseInt(document.getElementById(`dez${i}`).value) || 6));
                const qtd = Math.max(0, Math.min(50, parseInt(document.getElementById(`qtd${i}`).value) || 0));
                lotes.push({ lote: i, dezenas: dez, qtd });
            }
            return lotes;
        }

        function sincronizarParticipantes() {
            const qtdDesejada = Math.max(1, Math.min(100, parseInt(document.getElementById('participantes').value) || 1));

            while (participantesLista.length < qtdDesejada) {
                const numero = String(participantesLista.length + 1).padStart(2, '0');
                participantesLista.push({ nome: `Participante ${numero}`, pago: false });
            }

            if (participantesLista.length > qtdDesejada) {
                participantesLista = participantesLista.slice(0, qtdDesejada);
            }

            renderizarParticipantes();
        }

        function atualizarCusto() {
            sincronizarParticipantes();
            const lotes = lerLotesUI();
            const p = participantesLista.length;

            let totalJogos = 0;
            let totalValor = 0;

            lotes.forEach((l, idx) => {
                const sub = PRECOS[l.dezenas] * l.qtd;
                document.getElementById(`sub${idx + 1}`).textContent = formatarBRL(sub);
                totalJogos += l.qtd;
                totalValor += sub;
            });

            const cota = totalValor / p;
            const pagos = participantesLista.filter(item => item.pago).length;

            document.getElementById('totalJogos').textContent = `${totalJogos} ${totalJogos === 1 ? 'jogo' : 'jogos'}`;
            document.getElementById('valorTotal').textContent = formatarBRL(totalValor);
            document.getElementById('valorCota').textContent = formatarBRL(cota);
            document.getElementById('valorArrecadado').textContent = `${formatarBRL(pagos * cota)} (${pagos}/${p})`;

            if (ultimosDados) {
                ultimosDados.participantes = p;
                ultimosDados.valor_por_cota = ultimosDados.valor_total / p;
                atualizarRelatorio();
            }
        }

        async function aplicarOrcamento() {
            const val = parseFloat(document.getElementById('orcamentoAlvo').value);
            const errorBox = document.getElementById('errorBox');
            errorBox.style.display = 'none';

            if (isNaN(val) || val < 6) {
                errorBox.textContent = 'Informe um orçamento alvo de pelo menos R$ 6,00.';
                errorBox.style.display = 'block';
                return;
            }

            const res = await fetch('/api/sugerir-orcamento', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ orcamento: val })
            });
            const data = await res.json();
            if (!res.ok) {
                errorBox.textContent = data.erro;
                errorBox.style.display = 'block';
                return;
            }

            data.lotes.forEach((l, idx) => {
                document.getElementById(`dez${idx + 1}`).value = l.dezenas;
                document.getElementById(`qtd${idx + 1}`).value = l.qtd;
            });
            atualizarCusto();
            gerarJogos();
        }

        function adicionarParticipante() {
            const input = document.getElementById('novoParticipante');
            const nome = input.value.trim();
            const numero = String(participantesLista.length + 1).padStart(2, '0');

            participantesLista.push({
                nome: nome || `Participante ${numero}`,
                pago: false
            });
            input.value = '';
            document.getElementById('participantes').value = participantesLista.length;
            atualizarCusto();
        }

        function editarNomeParticipante(idx, novoNome) {
            const limpo = novoNome.trim();
            const numero = String(idx + 1).padStart(2, '0');
            participantesLista[idx].nome = limpo || `Participante ${numero}`;
            atualizarRelatorio();
        }

        function alternarPagamento(idx) {
            participantesLista[idx].pago = !participantesLista[idx].pago;
            atualizarCusto();
        }

        function removerParticipante(idx) {
            if (participantesLista.length <= 1) return;
            participantesLista.splice(idx, 1);
            document.getElementById('participantes').value = participantesLista.length;
            atualizarCusto();
        }

        function renderizarParticipantes() {
            const container = document.getElementById('listaParticipantes');
            container.innerHTML = '';
            participantesLista.forEach((p, idx) => {
                const div = document.createElement('div');
                div.className = 'participant-item';
                div.innerHTML = `
                    <div class="participant-left">
                        <span style="color: var(--muted); font-weight: 600;">${String(idx + 1).padStart(2, '0')}.</span>
                        <input type="text" value="${p.nome}"
                               onchange="editarNomeParticipante(${idx}, this.value)"
                               style="padding: 0.25rem 0.45rem; font-size: 0.85rem; background: #0f172a;">
                    </div>
                    <span class="status-pill ${p.pago ? 'status-paid' : 'status-pending'}" onclick="alternarPagamento(${idx})">
                        ${p.pago ? '✅ Pago' : '⏳ Pendente'}
                    </span>
                    <button type="button" class="btn-remove-p" onclick="removerParticipante(${idx})" title="Remover">✕</button>
                `;
                container.appendChild(div);
            });
        }

        function montarVolante() {
            const grid = document.getElementById('grid60');
            for (let i = 1; i <= 60; i++) {
                estados[i] = 0;
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'num-btn';
                btn.id = `n-${i}`;
                btn.textContent = String(i).padStart(2, '0');
                btn.onclick = () => alternarNumero(i);
                grid.appendChild(btn);
            }
        }

        function alternarNumero(num) {
            estados[num] = (estados[num] + 1) % 3;
            const btn = document.getElementById(`n-${num}`);
            btn.className = 'num-btn' + (estados[num] === 1 ? ' fixed' : estados[num] === 2 ? ' excluded' : '');
            document.getElementById('countFixas').textContent = Object.values(estados).filter(v => v === 1).length;
            document.getElementById('countExcluidas').textContent = Object.values(estados).filter(v => v === 2).length;
        }

        function limparSelecao() {
            for (let i = 1; i <= 60; i++) {
                estados[i] = 0;
                document.getElementById(`n-${i}`).className = 'num-btn';
            }
            document.getElementById('countFixas').textContent = '0';
            document.getElementById('countExcluidas').textContent = '0';
            document.getElementById('errorBox').style.display = 'none';
        }

        function lerDezenasSorteadas() {
            const inputs = document.querySelectorAll('#checkerInputs input');
            const sorteadas = new Set();
            inputs.forEach(inp => {
                const v = parseInt(inp.value);
                if (!isNaN(v) && v >= 1 && v <= 60) sorteadas.add(v);
            });
            return sorteadas;
        }

        function limparConferidor() {
            document.querySelectorAll('#checkerInputs input').forEach(inp => inp.value = '');
            document.getElementById('checkerSummary').textContent = '';
            renderizarResultados();
        }

        function conferirResultados() {
            renderizarResultados();
        }

        async function gerarJogos() {
            const lotes = lerLotesUI();
            const participantes = parseInt(document.getElementById('participantes').value) || 1;
            const fixas = Object.keys(estados).filter(k => estados[k] === 1).map(Number);
            const excluidas = Object.keys(estados).filter(k => estados[k] === 2).map(Number);

            const errorBox = document.getElementById('errorBox');
            errorBox.style.display = 'none';

            const res = await fetch('/api/gerar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ lotes, participantes, fixas, excluidas })
            });
            const data = await res.json();

            if (!res.ok) {
                errorBox.textContent = data.erro || 'Erro ao gerar jogos.';
                errorBox.style.display = 'block';
                return;
            }

            ultimosDados = { ...data, fixas };
            atualizarCusto();
            renderizarResultados();
            atualizarRelatorio();
        }

        function renderizarResultados() {
            if (!ultimosDados) return;
            const sorteadas = lerDezenasSorteadas();
            const container = document.getElementById('resultsContainer');
            container.innerHTML = '';

            let quadras = 0, quinas = 0, senas = 0;
            let contadorGlobal = 1;

            ultimosDados.lotes.forEach(grupo => {
                const wrapper = document.createElement('div');
                wrapper.className = 'lote-group';

                const title = document.createElement('div');
                title.className = 'lote-group-title';
                title.textContent = `Opção ${grupo.lote} • ${grupo.jogos.length} jogo(s) de ${grupo.dezenas} dezenas (${formatarBRL(grupo.subtotal)})`;
                wrapper.appendChild(title);

                const listDiv = document.createElement('div');
                listDiv.className = 'results';

                grupo.jogos.forEach(jogo => {
                    const acertos = jogo.filter(n => sorteadas.has(n)).length;
                    let premio = '';
                    if (acertos === 4) { premio = 'QUADRA!'; quadras++; }
                    else if (acertos === 5) { premio = 'QUINA!'; quinas++; }
                    else if (acertos >= 6) { premio = 'SENA!'; senas++; }

                    const row = document.createElement('div');
                    row.className = 'game-row' + (premio ? ' has-prize' : '');

                    const meta = document.createElement('div');
                    meta.className = 'game-meta';

                    const label = document.createElement('span');
                    label.className = 'game-label';
                    label.textContent = `JOGO ${String(contadorGlobal++).padStart(2, '0')}`;
                    meta.appendChild(label);

                    if (premio) {
                        const badge = document.createElement('span');
                        badge.className = 'prize-badge';
                        badge.textContent = premio;
                        meta.appendChild(badge);
                    } else if (sorteadas.size > 0) {
                        const hc = document.createElement('span');
                        hc.className = 'hit-count';
                        hc.textContent = `(${acertos} acerto${acertos === 1 ? '' : 's'})`;
                        meta.appendChild(hc);
                    }

                    const ballsDiv = document.createElement('div');
                    ballsDiv.className = 'balls';

                    jogo.forEach(num => {
                        const ball = document.createElement('div');
                        const isFixed = ultimosDados.fixas && ultimosDados.fixas.includes(num);
                        const isHit = sorteadas.has(num);
                        ball.className = 'ball' + (isFixed ? ' is-fixed' : '') + (isHit ? ' is-hit' : '');
                        ball.textContent = String(num).padStart(2, '0');
                        ballsDiv.appendChild(ball);
                    });

                    row.appendChild(meta);
                    row.appendChild(ballsDiv);
                    listDiv.appendChild(row);
                });

                wrapper.appendChild(listDiv);
                container.appendChild(wrapper);
            });

            const summaryEl = document.getElementById('checkerSummary');
            if (sorteadas.size > 0) {
                summaryEl.textContent = `Resultado da conferência (${sorteadas.size} dezenas digitadas): ${senas} Sena(s) • ${quinas} Quina(s) • ${quadras} Quadra(s)`;
            } else {
                summaryEl.textContent = '';
            }
        }

        function alternarRelatorio() {
            const card = document.getElementById('reportCard');
            card.style.display = card.style.display === 'block' ? 'none' : 'block';
            if (card.style.display === 'block') {
                atualizarRelatorio();
                card.scrollIntoView({ behavior: 'smooth' });
            }
        }

        function gerarTextoRelatorio() {
            if (!ultimosDados) return '';
            const nome = document.getElementById('nomeBolao').value.trim() || 'Bolão Mega-Sena';
            let contador = 1;
            const blocos = ultimosDados.lotes.map(grupo => {
                const cabecalho = `📌 *Opção ${grupo.lote} (${grupo.dezenas} dezenas - ${formatarBRL(grupo.subtotal)}):*`;
                const linhas = grupo.jogos
                    .map(j => `Jogo ${String(contador++).padStart(2, '0')}: ${j.map(n => String(n).padStart(2, '0')).join(' - ')}`)
                    .join('\\n');
                return `${cabecalho}\\n${linhas}`;
            }).join('\\n\\n');

            let blocoParticipantes = '';
            if (participantesLista.length > 0) {
                const linhasP = participantesLista
                    .map((p, i) => `${String(i + 1).padStart(2, '0')}. ${p.nome} — ${p.pago ? '✅ PAGO' : '⏳ PENDENTE'}`)
                    .join('\\n');
                blocoParticipantes = `\\n----------------------------------------\\n👥 *PARTICIPANTES (${participantesLista.length}):*\\n${linhasP}`;
            }

            return [
                `🍀 *${nome.toUpperCase()}*`,
                `📅 Gerado em: ${ultimosDados.gerado_em}`,
                `----------------------------------------`,
                `• Total de Volantes: ${ultimosDados.total_jogos}`,
                `• Valor Total do Bolão: ${formatarBRL(ultimosDados.valor_total)}`,
                `• Participantes: ${ultimosDados.participantes}`,
                `• Valor por Participante: ${formatarBRL(ultimosDados.valor_por_cota)}`,
                `----------------------------------------`,
                blocos + blocoParticipantes
            ].join('\\n');
        }

        function atualizarRelatorio() {
            if (!ultimosDados) return;
            const nome = document.getElementById('nomeBolao').value.trim() || 'Bolão Mega-Sena';
            document.getElementById('repTitulo').textContent = `Comprovante • ${nome}`;
            document.getElementById('repData').textContent = `Gerado em ${ultimosDados.gerado_em}`;
            document.getElementById('repResumo').innerHTML = `
                <div><strong>Total de Volantes:</strong> ${ultimosDados.total_jogos}</div>
                <div><strong>Custo Total:</strong> ${formatarBRL(ultimosDados.valor_total)}</div>
                <div><strong>Participantes:</strong> ${ultimosDados.participantes}</div>
                <div><strong>Por Pessoa:</strong> ${formatarBRL(ultimosDados.valor_por_cota)}</div>
            `;

            let contador = 1;
            let textoJogos = ultimosDados.lotes.map(grupo => {
                const titulo = `[Opção ${grupo.lote} - ${grupo.dezenas} dezenas | Subtotal: ${formatarBRL(grupo.subtotal)}]`;
                const linhas = grupo.jogos
                    .map(j => `Jogo ${String(contador++).padStart(2, '0')}:  ${j.map(n => String(n).padStart(2, '0')).join('  •  ')}`)
                    .join('\\n');
                return `${titulo}\\n${linhas}`;
            }).join('\\n\\n');

            if (participantesLista.length > 0) {
                const linhasP = participantesLista
                    .map((p, i) => `${String(i + 1).padStart(2, '0')}. ${p.nome.padEnd(22, ' ')} [${p.pago ? 'PAGO' : 'PENDENTE'}]`)
                    .join('\\n');
                textoJogos += `\\n\\n[CONTROLE DE PARTICIPANTES]\\n${linhasP}`;
            }

            document.getElementById('repJogos').textContent = textoJogos;
        }

        function copiarRelatorio() {
            navigator.clipboard.writeText(gerarTextoRelatorio());
            const btn = document.getElementById('btnCopiarRelatorio');
            btn.textContent = '✅ Relatório Copiado!';
            setTimeout(() => btn.textContent = '📋 Copiar Relatório (WhatsApp)', 2200);
        }

        function baixarTxt() {
            const texto = gerarTextoRelatorio().replace(/\\*/g, '');
            const blob = new Blob([texto], { type: 'text/plain;charset=utf-8' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'relatorio_bolao_megasena.txt';
            a.click();
            URL.revokeObjectURL(url);
        }

        montarVolante();
        sincronizarParticipantes();
        atualizarCusto();
        gerarJogos();
    </script>
</body>
</html>
"""


class MegaSenaHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_FRONTEND.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            payload = json.loads(body) if body else {}
            if self.path == "/api/gerar":
                resultado = gerar_bolao_multilotes(
                    lotes=payload.get("lotes", []),
                    participantes=int(payload.get("participantes", 1)),
                    fixas=payload.get("fixas", []),
                    excluidas=payload.get("excluidas", []),
                )
            elif self.path == "/api/sugerir-orcamento":
                resultado = sugerir_combinacao_orcamento(
                    orcamento=float(payload.get("orcamento", 0))
                )
            else:
                self.send_response(404)
                self.end_headers()
                return

            self.send_response(200)
            self.send_header("Content-type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(resultado).encode("utf-8"))

        except (ValueError, json.JSONDecodeError) as err:
            self.send_response(400)
            self.send_header("Content-type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"erro": str(err)}).encode("utf-8"))

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    PORTA = 8080
    servidor = HTTPServer(("127.0.0.1", PORTA), MegaSenaHandler)
    url = f"http://127.0.0.1:{PORTA}"
    print(f"Servidor rodando em {url} (Pressione Ctrl+C para encerrar)")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
        servidor.server_close()
