/* static/script.js – versão corrigida e completa */

let lastResult = null;

/* -------------------------------------------------
   CALCULA A OTIMIZAÇÃO
   ------------------------------------------------- */
async function calculate() {
    const materialLengthInput = document.getElementById("materialLength");
    const kerfWidthInput = document.getElementById("kerfWidth");
    const materialLength = parseFloat(materialLengthInput.value);
    const kerfWidth = parseFloat(kerfWidthInput.value);
    const pieces = [];
    const pieceNames = [];
    const errorMessage = document.getElementById("errorMessage");

    // limpa mensagens de erro
    errorMessage.classList.add("d-none");
    errorMessage.textContent = "";
    materialLengthInput.classList.remove("is-invalid");
    kerfWidthInput.classList.remove("is-invalid");
    document.querySelectorAll(".piece-name, .piece-length, .piece-qty")
            .forEach(i => i.classList.remove("is-invalid"));

    // validações básicas
    if (isNaN(materialLength) || materialLength <= 0) {
        materialLengthInput.classList.add("is-invalid");
        errorMessage.textContent = "Comprimento do material deve ser maior que 0.";
        errorMessage.classList.remove("d-none");
        return;
    }
    if (isNaN(kerfWidth) || kerfWidth < 0) {
        kerfWidthInput.classList.add("is-invalid");
        errorMessage.textContent = "Espessura do corte não pode ser negativa.";
        errorMessage.classList.remove("d-none");
        return;
    }

    let valid = true;
    document.querySelectorAll("#pieces .piece-row").forEach((row, idx) => {
        const name = row.querySelector(".piece-name").value.trim() || `Segmento ${idx + 1}`;
        const length = parseFloat(row.querySelector(".piece-length").value);
        const qty = parseInt(row.querySelector(".piece-qty").value);

        if (isNaN(length) || length <= 0) {
            row.querySelector(".piece-length").classList.add("is-invalid");
            valid = false;
        }
        if (isNaN(qty) || qty <= 0) {
            row.querySelector(".piece-qty").classList.add("is-invalid");
            valid = false;
        }
        if (valid) {
            for (let i = 0; i < qty; i++) {
                pieces.push(length);
                pieceNames.push(name);
            }
        }
    });

    if (!valid || pieces.length === 0) {
        errorMessage.textContent = "Por favor, insira pelo menos uma peça válida.";
        errorMessage.classList.remove("d-none");
        return;
    }

    try {
        const response = await fetch("/optimize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                material_length: materialLength,
                pieces: pieces,
                kerf: kerfWidth,
                stock: 500
            })
        });

        if (!response.ok) throw new Error(`Erro HTTP: ${response.status}`);

        const result = await response.json();
        if (result.error) throw new Error(result.error);

        // guarda nomes (não usado no PDF, mas pode ser útil)
        result.bars.forEach((bar, i) => bar.name = pieceNames[i] || `Segmento ${i + 1}`);

        displayResult(result);
        lastResult = result;

    } catch (err) {
        console.error(err);
        errorMessage.textContent = `Erro: ${err.message}. Verifique o console.`;
        errorMessage.classList.remove("d-none");
    }
}

/* -------------------------------------------------
   EXIBE O RESULTADO
   ------------------------------------------------- */
function displayResult(result) {
    const resultDiv = document.getElementById('result');
    resultDiv.innerHTML = '';

    const materialLength = result.material_total / result.bars_needed;

    // === RESUMO EM CARDS ===
    const summaryCards = `
    <div class="row g-3 mb-5">
        <div class="col-md-3 col-6">
            <div class="card summary-card border-0 shadow-sm h-100">
                <div class="card-body text-center p-3">
                    <i class="bi bi-rulers fs-3 text-primary"></i>
                    <h6 class="mt-2 mb-1 text-muted">Material Total</h6>
                    <h5 class="text-primary fw-bold">${result.material_total.toLocaleString()} mm</h5>
                </div>
            </div>
        </div>
        <div class="col-md-3 col-6">
            <div class="card summary-card border-0 shadow-sm h-100">
                <div class="card-body text-center p-3">
                    <i class="bi bi-check2-circle fs-3 text-success"></i>
                    <h6 class="mt-2 mb-1 text-muted">Utilizado</h6>
                    <h5 class="text-success fw-bold">${result.material_used.toLocaleString()} mm</h5>
                </div>
            </div>
        </div>
        <div class="col-md-3 col-6">
            <div class="card summary-card border-0 shadow-sm h-100">
                <div class="card-body text-center p-3">
                    <i class="bi bi-exclamation-triangle fs-3 text-warning"></i>
                    <h6 class="mt-2 mb-1 text-muted">Desperdício</h6>
                    <h5 class="text-warning fw-bold">${result.total_waste.toLocaleString()} mm</h5>
                </div>
            </div>
        </div>
        <div class="col-md-3 col-6">
            <div class="card summary-card border-0 shadow-sm h-100">
                <div class="card-body text-center p-3">
                    <i class="bi bi-graph-up-arrow fs-3 text-info"></i>
                    <h6 class="mt-2 mb-1 text-muted">Eficiência</h6>
                    <h5 class="text-info fw-bold">${result.efficiency.toFixed(1)}%</h5>
                </div>
            </div>
        </div>
    </div>`;

    // === DETALHAMENTO DAS BARRAS (INDEPENDENTES, SEM PROGRESS BAR) ===
    let barsHTML = `
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h4 class="mb-0 text-primary"><i class="bi bi-list-ul"></i> Detalhamento por Barra</h4>
        <button class="btn btn-sm btn-outline-secondary" onclick="document.querySelectorAll('.accordion-button').forEach(b => b.click())">
            <i class="bi bi-chevron-up"></i> Recolher Tudo
        </button>
    </div>`;

    result.bars.forEach((bar, idx) => {
        const barraId = `barra-${idx}`;
        const usedPerBar = materialLength - bar.desperdicio;
        const usedPct = ((usedPerBar / materialLength) * 100).toFixed(1);
        const wastePct = (100 - usedPct).toFixed(1);

        const segHTML = bar.segmentos.map(s => `
            <span class="badge bg-light text-dark border me-2 mb-1">
                ${s.comprimento}mm × ${s.quantidade}
            </span>`).join('');

        barsHTML += `
        <div class="card mb-3 border-0 shadow-sm">
            <div class="card-header bg-transparent p-0">
                <h2 class="mb-0">
                    <button class="accordion-button fw-semibold p-3 rounded" type="button"
                            data-bs-toggle="collapse" data-bs-target="#${barraId}"
                            aria-expanded="true">
                        <div class="d-flex w-100 justify-content-between align-items-center">
                            <div>
                                Barra ${bar.barra}
                                <span class="badge bg-primary ms-2">x${bar.repeticao}</span>
                            </div>
                            <div class="text-end small">
                                <span class="text-success me-3">Usado: ${usedPerBar.toFixed(0)}mm</span>
                                <span class="text-danger">Desperdício: ${bar.desperdicio}mm</span>
                            </div>
                        </div>
                    </button>
                </h2>
            </div>
            <div id="${barraId}" class="collapse show">
                <div class="card-body pt-2">
                    <div class="d-flex flex-wrap gap-1 mb-3">${segHTML}</div>
                    <div class="text-muted small">
                        <strong>Eficiência da barra:</strong> ${usedPct}%
                        (Desperdício: ${wastePct}%)
                    </div>
                </div>
            </div>
        </div>`;
    });

    resultDiv.innerHTML = summaryCards + barsHTML;

    document.getElementById("export-btn").style.display = "inline-block";
}

/* -------------------------------------------------
   EXPORTAÇÃO DO PDF
   ------------------------------------------------- */
document.getElementById("export-btn").onclick = () => {
    if (!lastResult) {
        alert("Nenhum resultado disponível para exportar.");
        return;
    }

    fetch('/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(lastResult)
    })
    .then(r => {
        if (!r.ok) throw new Error('Erro ao gerar o PDF');
        return r.blob();
    })
    .then(blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = "relatorio_otimizacao.pdf";
        a.click();
        URL.revokeObjectURL(url);
    })
    .catch(err => alert("Erro ao exportar o PDF: " + err.message));
};

/* -------------------------------------------------
   ADICIONA NOVA LINHA DE PEÇA
   ------------------------------------------------- */
function addPiece() {
    const piecesDiv = document.getElementById("pieces");
    const newRow = document.createElement("div");
    newRow.className = "piece-row d-flex gap-2 mb-2 align-items-center"; // <-- alinhamento vertical
    newRow.innerHTML = `
        <input type="text" class="form-control piece-name" placeholder="Nome (ex: Porta)">
        <input type="number" class="form-control piece-length" placeholder="Comprimento" min="1">
        <input type="number" class="form-control piece-qty" placeholder="Qtd" value="1" min="1">
        <button class="btn btn-outline-danger btn-sm remove-btn" onclick="removePiece(this)">
            <i class="bi bi-trash"></i>
        </button>
    `;
    piecesDiv.appendChild(newRow);
}

/* -------------------------------------------------
   REMOVE LINHA DE PEÇA
   ------------------------------------------------- */
function removePiece(btn) {
    btn.parentElement.remove();
}

/* -------------------------------------------------
   LIMPA O FORMULÁRIO
   ------------------------------------------------- */
function clearForm() {
    document.getElementById("materialLength").value = "6000";
    document.getElementById("kerfWidth").value = "0";
    const piecesDiv = document.getElementById("pieces");
    piecesDiv.innerHTML = `
        <div class="piece-row d-flex gap-2 mb-2 align-items-center">
            <input type="text" class="form-control piece-name" placeholder="Nome (ex: Porta)">
            <input type="number" class="form-control piece-length" placeholder="Comprimento" min="1">
            <input type="number" class="form-control piece-qty" placeholder="Qtd" value="1" min="1">
            <button class="btn btn-outline-danger btn-sm remove-btn" onclick="removePiece(this)">
                <i class="bi bi-trash"></i>
            </button>
        </div>`;
    document.getElementById("result").innerHTML = "";
    document.getElementById("export-btn").style.display = "none";
    document.getElementById("errorMessage").classList.add("d-none");
    document.querySelectorAll(".is-invalid").forEach(el => el.classList.remove("is-invalid"));
}